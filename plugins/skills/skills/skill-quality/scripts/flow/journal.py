"""Run state on disk. The journal is the only file that changes after `start`.

.flow/
  current                       run id of the active run
  runs/<run-id>/
    state.json                  written once by start: Header
    journal.jsonl               append-only: one record per line
    logs/<seq>.log              full stdout and stderr of a Command
    lock                        flock, held for one CLI invocation

Status, the pending step and every variable are derived from the journal by
replay. Nothing else stores them, so nothing can disagree with the journal.
A record is an `entry` (the final outcome of one core call), an `intent`
(a command is about to run) or a `reject` (one invalid answer).
"""
from __future__ import annotations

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


@dataclass(frozen=True)
class Header:
    run_id: str               # <flow-id>-<UTC yyyymmddThhmmssZ>-<4 hex>
    flow_id: str
    flow_file: str            # relative to the skill root
    source_sha: str           # sha256 over flows/*.py; a mismatch fails closed
    inputs: Any               # dumped Inputs
    started_at: str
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
        self.file = file
        self.redact = redact
        self.entries: dict[StepPath, Entry] = {}
        self.rejects: dict[StepPath, list[str]] = {}
        self.intents: set[StepPath] = set()
        self.records = 0          # lines in the file
        self.repaired = False     # load cut a torn last line

    @classmethod
    def load(cls, file: Path, redact: Redact = str) -> Journal:
        """Read every line. A torn last line (crash mid-write) is cut from the
        file before anything is appended after it."""
        journal = cls(file, redact)
        if not file.exists():
            return journal
        data = file.read_bytes()
        whole = data[:data.rfind(b"\n") + 1]
        if len(whole) != len(data):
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
        """One line, redacted, flushed and synced. The index is built from the
        stored text, so memory never holds a value the file does not."""
        line = self.redact(json.dumps(record, separators=(",", ":")))
        self.file.parent.mkdir(parents=True, exist_ok=True)
        with self.file.open("a", encoding="utf-8") as out:
            out.write(line + "\n")
            out.flush()
            os.fsync(out.fileno())
        self._index(json.loads(line))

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
        if isinstance(outcome, Ok):
            record["ok"] = {"value": outcome.value}
        else:
            record["err"] = codec.dump(outcome)
        if meta:
            record["meta"] = dict(meta)
        self._write(record)
        return self.entries[path]

    def intent(self, path: StepPath, at: str) -> None:
        """Write-ahead mark: the command at `path` is about to run."""
        self._write({"t": "intent", "path": path, "at": at})

    def reject(self, path: StepPath, reason: str, at: str) -> int:
        """Record one invalid answer. Returns the count for the path."""
        self._write({"t": "reject", "path": path, "reason": reason, "at": at})
        return len(self.rejects[path])

    @property
    def terminal(self) -> Entry | None:
        """The $done or $failed entry, if the run has ended."""
        return self.entries.get(DONE) or self.entries.get(FAILED)


@dataclass(frozen=True)
class Run:
    dir: Path
    header: Header
    journal: Journal
    skill_root: Path
    redact: Redact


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


def create_run(header: Header, skill_root: Path, root: Path) -> Run:
    """Make the run directory, write state.json once, point `current` at it.
    Secret values in the inputs are redacted before they are stored."""
    redact = secret_filter(header.secrets)
    run_dir = root / "runs" / header.run_id
    run_dir.mkdir(parents=True)
    (root / ".gitignore").write_text("*\n", encoding="utf-8")
    text = redact(json.dumps(codec.dump(header), indent=2))
    (run_dir / "state.json").write_text(text + "\n", encoding="utf-8")
    (root / "current").write_text(header.run_id + "\n", encoding="utf-8")
    stored = codec.parse(Header, json.loads(text))
    return Run(run_dir, stored, Journal(run_dir / "journal.jsonl", redact), skill_root, redact)


def open_run(run_id: str | None, skill_root: Path, root: Path) -> Run:
    """`run_id` None reads `.flow/current`. A flow source that changed since
    `start` fails closed."""
    current = root / "current"
    if run_id is None:
        if not current.exists():
            raise RunError(f"no run in {root}", "start one with `flow start <flow-id>`")
        run_id = current.read_text(encoding="utf-8").strip()
    run_dir = root / "runs" / run_id
    state = run_dir / "state.json"
    if not state.exists():
        raise RunError(f"no run {run_id} in {root}", "start one with `flow start <flow-id>`")
    try:
        header = codec.parse(Header, json.loads(state.read_text(encoding="utf-8")))
    except ValueError as error:
        raise RunError(f"{state}: not a run header ({error})",
                       "start a new run with `flow start`") from None
    if header.source_sha != source_sha(skill_root):
        raise RunError(f"flows/ changed after run {run_id} started",
                       "start a new run with `flow start`; the old run cannot continue")
    redact = secret_filter(header.secrets)
    journal = Journal.load(run_dir / "journal.jsonl", redact)
    return Run(run_dir, header, journal, skill_root, redact)


@contextmanager
def locked(run_dir: Path) -> Iterator[None]:
    """One writer per run. The kernel drops the lock when the process dies, so
    a crash never leaves a stale lock."""
    with (run_dir / "lock").open("a") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RunError(f"another flow command holds the run {run_dir.name}",
                           "wait for it to end, then run `flow next`") from None
        yield
