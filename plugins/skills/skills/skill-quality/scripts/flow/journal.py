"""Run state on disk. The journal is the only file that changes after `start`.

.flow/
  current                       run id of the active run
  runs/<run-id>/
    state.json                  written once by start: Header
    journal.jsonl               append-only: one record per line
    logs/<seq>.log              full stdout and stderr of a Command
    lock                        flock, held for one CLI invocation

The journal is read only under the lock (`opened`). A command that can write
holds it exclusive. A command that only reads holds it shared and never
changes the file, so it cannot cut a line that a writer has not finished.

Status, the pending step and every variable are derived from the journal by
replay. Nothing else stores them, so nothing can disagree with the journal.
A record is an `entry` (the final outcome of one core call), an `intent`
(a command is about to run) or a `reject` (one invalid answer).

Secrets: the runner works with real values. What it stores is redacted: the
journal redacts each value it writes, and `create_run` the inputs in
state.json. Ids (paths, seq, fingerprints, kinds, times) stay whole. When the
engine reads a stored value back for use, `Run.restore` puts each secret back
in place of its marker, from the environment.
"""
from __future__ import annotations

import dataclasses
import fcntl
import hashlib
import json
import os
import re
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, NewType

from . import codec

StepPath = NewType("StepPath", str)   # "map-repo/attempt-2/find-app"; made by engine.Frame
Basis = Literal["rule", "agent", "human"]
Redact = Callable[[str], str]
DONE = StepPath("$done")
FAILED = StepPath("$failed")
_ATTEMPT = re.compile(r"attempt-\d+")
_ID_META = ("log", "stopped_at", "doc_sha")   # meta keys that hold ids, never redacted


def step_name(path: str) -> str:
    """The id an agent may type for a path: its last segment, or the one
    before it when the last is `attempt-<k>` (`review#2`, `find-app`)."""
    parts = path.split("/")
    return parts[-2] if len(parts) > 1 and _ATTEMPT.fullmatch(parts[-1]) else parts[-1]


class RunError(Exception):
    """The run cannot be used. The CLI prints both lines and exits 2."""

    def __init__(self, message: str, fix: str):
        super().__init__(message)
        self.fix = fix


class RunBusy(RunError):
    """Another flow command holds the lock of the run."""

    def __init__(self, run_id: str):
        super().__init__(f"another flow command holds the run {run_id}",
                         "wait for it to end, then run this command again")
        self.run_id = run_id


@dataclass(frozen=True)
class Header:
    run_id: str               # <flow-id>-<UTC yyyymmddThhmmssZ>-<4 hex>
    flow_id: str
    flow_file: str            # relative to the skill root
    source_sha: str           # sha256 over flows/*.py; a mismatch fails closed
    inputs: Any               # dumped Inputs
    started_at: str
    skill_root: str           # absolute; `next` and `done` find the skill here
    secrets: list[str] = field(default_factory=list)   # names only


@dataclass(frozen=True)
class Ok:
    value: Any


@dataclass(frozen=True)
class Err:
    type: str                 # StepFailed subclass name
    kind: int                 # Exit value
    reason: str
    result: Any = None        # dumped Result of a Command


@dataclass(frozen=True)
class Entry:
    """The final outcome of one core call."""
    seq: int
    path: StepPath
    kind: str                 # run collect do decide ask sleep now note done failed
    basis: Basis
    fingerprint: str          # replay must reproduce it
    started_at: str           # UTC ISO 8601
    ended_at: str
    outcome: Ok | Err
    meta: Mapping[str, Any] = field(default_factory=dict)   # source_tool, cite, doc_sha, log


def _entry_from(record: Mapping[str, Any]) -> Entry:
    outcome: Ok | Err = (Ok(record["ok"]["value"]) if "ok" in record
                         else codec.parse(Err, record["err"]))
    return Entry(record["seq"], StepPath(record["path"]), record["kind"], record["basis"],
                 record["fingerprint"], record["started_at"], record["ended_at"], outcome,
                 record.get("meta", {}))


class Journal:
    """Lookup by path is the hot access (once per core call per replay): a
    dict. Listing in order is dict order, because entries are only appended."""

    def __init__(self, file: Path, redact: Redact = str):
        self.file, self.redact = file, redact
        self.entries: dict[StepPath, Entry] = {}
        self.rejects: dict[StepPath, list[str]] = {}
        self.intents: set[StepPath] = set()
        self.records = 0          # lines in the file
        self.repaired = False     # load cut a torn last line

    @classmethod
    def load(cls, file: Path, redact: Redact = str, *, repair: bool = False) -> Journal:
        """Read every whole line. A torn last line (crash mid-write) is never
        read. `repair` also cuts it from the file, so that a later append
        starts on a new line. Only the holder of the exclusive lock may
        repair: without that lock, the torn line can be a write in progress."""
        journal = cls(file, redact)
        if not file.exists():
            return journal
        data = file.read_bytes()
        whole = data[:data.rfind(b"\n") + 1]
        if repair and len(whole) != len(data):
            os.truncate(file, len(whole))
            journal.repaired = True
        for number, line in enumerate(whole.decode().splitlines(), start=1):
            try:
                journal._index(json.loads(line))
            except (ValueError, KeyError, TypeError) as error:
                raise RunError(f"{file}: line {number} is not a journal record ({error})",
                               "start a new run with `flow start`") from None
        return journal

    def _index(self, record: Mapping[str, Any]) -> None:
        path = StepPath(record["path"])
        if record["t"] == "reject":
            self.rejects.setdefault(path, []).append(record["reason"])
        elif record["t"] == "intent":
            self.intents.add(path)
        elif path in self.entries:
            raise ValueError(f"two entries for {path}")
        else:
            self.entries[path] = _entry_from(record)
        self.records += 1

    def _write(self, record: Mapping[str, Any]) -> None:
        """One line, flushed and synced. The index is built from the stored
        text, so the journal in memory holds the redacted values too."""
        line = json.dumps(record, separators=(",", ":"))
        self.file.parent.mkdir(parents=True, exist_ok=True)
        with self.file.open("a", encoding="utf-8") as out:
            out.write(line + "\n")
            out.flush()
            os.fsync(out.fileno())
        self._index(json.loads(line))

    def stored(self, outcome: Ok | Err) -> Ok | Err:
        """The outcome as the journal keeps it: its values redacted. The
        redaction leaves markers as they are, so it never nests one."""
        return _changed(outcome, self.redact)

    def get(self, path: StepPath) -> Entry | None:
        return self.entries.get(path)

    @property
    def next_seq(self) -> int:
        return len(self.entries) + 1

    def append(self, path: StepPath, kind: str, basis: Basis, fingerprint: str,
               started_at: str, ended_at: str, outcome: Ok | Err,
               meta: Mapping[str, Any] | None = None) -> Entry:
        """Refuses a path that already has an entry."""
        if path in self.entries:
            raise RunError(f"journal already has an entry for {path}", "run `flow next`")
        record: dict[str, Any] = {
            "t": "entry", "seq": self.next_seq, "path": path, "kind": kind, "basis": basis,
            "fingerprint": fingerprint, "started_at": started_at, "ended_at": ended_at}
        outcome = self.stored(outcome)
        if isinstance(outcome, Ok):
            record["ok"] = {"value": outcome.value}
        else:
            record["err"] = codec.dump(outcome)
        if meta:
            record["meta"] = {k: v if k in _ID_META else codec.map_strings(v, self.redact)
                              for k, v in meta.items()}
        self._write(record)
        return self.entries[path]

    def intent(self, path: StepPath, at: str) -> None:
        """Write-ahead mark: the command at `path` is about to run."""
        self._write({"t": "intent", "path": path, "at": at})

    def reject(self, path: StepPath, reason: str, at: str) -> int:
        """Record one invalid answer. Returns the count for the path."""
        self._write({"t": "reject", "path": path, "reason": self.redact(reason), "at": at})
        return len(self.rejects[path])

    @property
    def terminal(self) -> Entry | None:
        """The $done or $failed entry, if the run has ended."""
        return self.entries.get(DONE) or self.entries.get(FAILED)


def _changed(outcome: Ok | Err, change: Redact) -> Ok | Err:
    """`change` applied to each value in the outcome; its ids stay whole."""
    if isinstance(outcome, Ok):
        return Ok(codec.map_strings(outcome.value, change))
    return dataclasses.replace(outcome, reason=change(outcome.reason),
                               result=codec.map_strings(outcome.result, change))


@dataclass(frozen=True)
class Run:
    dir: Path
    header: Header
    journal: Journal
    skill_root: Path
    redact: Redact
    restore: Redact

    def restored(self, outcome: Ok | Err) -> Ok | Err:
        """A stored outcome with each secret put back, for the flow to use.
        Raises RunError when a secret in it is not set now."""
        return _changed(outcome, self.restore)

    def restored_inputs(self) -> Any:
        """The start inputs with each secret put back. It restores every
        stored value once, so a secret that a replay needs and that is not
        set fails here, before the flow runs."""
        stored = [self.header.inputs, *map(codec.dump, self.journal.entries.values())]
        return self.restored(Ok(stored)).value[0]


def source_sha(skill_root: Path) -> str:
    """sha256 over the names and bytes of flows/*.py, sorted by name."""
    digest = hashlib.sha256()
    for file in sorted((skill_root / "flows").glob("*.py")):
        digest.update(file.name.encode() + b"\0" + file.read_bytes() + b"\0")
    return digest.hexdigest()


def flow_root() -> Path:
    """`.flow/` under the current directory (the user's project, not the skill)."""
    return Path.cwd() / ".flow"


def secret_filter(names: list[str]) -> Redact:
    """Redaction for the values of the named environment variables."""
    return codec.redactor({name: os.environ.get(name, "") for name in names})


def secret_restorer(names: list[str]) -> Redact:
    """The inverse of `secret_filter`: each marker of a named secret becomes
    its value in the environment. A marker of a secret that is not set now
    raises RunError, because the run cannot get its real value back."""
    def value(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in names:
            return match.group()
        if not os.environ.get(name):
            raise RunError(f"the run holds a value of the secret {name}, and {name} is not set",
                           f"set {name} to its value at `flow start`, then run the command again")
        return os.environ[name]
    return lambda text: codec.MARKER.sub(value, text)


def create_run(header: Header, root: Path) -> Run:
    """Make the run directory, write state.json once, point `current` at it.
    Secret values in the inputs are redacted before they are stored."""
    redact = secret_filter(header.secrets)
    stored = dataclasses.replace(header, inputs=codec.map_strings(header.inputs, redact))
    run_dir = root / "runs" / header.run_id
    run_dir.mkdir(parents=True)
    (root / ".gitignore").write_text("*\n", encoding="utf-8")
    text = json.dumps(codec.dump(stored), indent=2)
    (run_dir / "state.json").write_text(text + "\n", encoding="utf-8")
    (root / "current").write_text(header.run_id + "\n", encoding="utf-8")
    return Run(run_dir, stored, Journal(run_dir / "journal.jsonl", redact),
               Path(header.skill_root), redact, secret_restorer(header.secrets))


def _read_header(run_id: str | None, root: Path) -> tuple[Path, Header]:
    """`run_id` None reads `.flow/current`."""
    if run_id is None:
        current = root / "current"
        if not current.exists():
            raise RunError(f"no run in {root}", "start one with `flow start <flow-id>`")
        run_id = current.read_text(encoding="utf-8").strip()
    run_dir = root / "runs" / run_id
    state = run_dir / "state.json"
    if not state.exists():
        raise RunError(f"no run {run_id} in {root}", "start one with `flow start <flow-id>`")
    try:
        return run_dir, codec.parse(Header, json.loads(state.read_text(encoding="utf-8")))
    except ValueError as error:
        raise RunError(f"{state}: not a run header ({error})",
                       "start a new run with `flow start`") from None


@contextmanager
def opened(run_id: str | None, skill_root: Path | None, root: Path, *,
           write: bool) -> Iterator[Run]:
    """The run, with its journal loaded under the lock, for the length of the
    block. The skill root comes from the run header. `skill_root` is what the
    user named, or None; a different skill than the run's is refused. A flow
    source that changed since `start` fails closed."""
    run_dir, header = _read_header(run_id, root)
    home = Path(header.skill_root)
    if skill_root is not None and skill_root != home:
        raise RunError(f"run {header.run_id} belongs to the skill {home}, not {skill_root}",
                       f"run the command again without --skill, or with --skill {home}")
    if header.source_sha != source_sha(home):
        raise RunError(f"flows/ changed after run {header.run_id} started",
                       "start a new run with `flow start`; the old run cannot continue")
    redact = secret_filter(header.secrets)
    with locked(run_dir, exclusive=write):
        journal = Journal.load(run_dir / "journal.jsonl", redact, repair=write)
        yield Run(run_dir, header, journal, home, redact, secret_restorer(header.secrets))


def waiting_run(root: Path) -> str | None:
    """The id of the current run when it has not ended. A run that cannot be
    opened cannot continue, so it does not wait. A busy run raises RunBusy."""
    try:
        with opened(None, None, root, write=False) as run:
            return None if run.journal.terminal else run.header.run_id
    except RunBusy:
        raise
    except RunError:
        return None


@contextmanager
def locked(run_dir: Path, *, exclusive: bool = True) -> Iterator[None]:
    """One writer per run, or any number of readers. Nobody waits: a held lock
    is refused. The kernel drops the lock when the process dies, so a crash
    never leaves a stale lock."""
    mode = fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH
    with (run_dir / "lock").open("a") as handle:
        try:
            fcntl.flock(handle, mode | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RunBusy(run_dir.name) from None
        yield
