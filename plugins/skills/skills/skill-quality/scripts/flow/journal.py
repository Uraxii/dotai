"""Run state on disk. The journal is the only file that changes after `start`.

.flow/
  current                       run id of the active run
  runs/<run-id>/
    state.json                  written once by start: Header
    journal.jsonl               append-only: one record per line
    logs/<seq>.log              full stdout and stderr of a Command

Status, the pending step and every variable are derived from the journal by
replay. Nothing else stores them, so nothing can disagree with the journal.
A record is an `entry` (the final outcome of one core call) or a `reject`
(one invalid answer).
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, NewType

from . import codec

StepPath = NewType("StepPath", str)   # "map-repo/attempt-2/find-app"; made by engine.Frame
Basis = Literal["rule", "agent", "human"]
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
    skill_root: str           # absolute; `next` and `done` find the skill here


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

    def __init__(self, file: Path):
        self.file = file
        self.entries: dict[StepPath, Entry] = {}
        self.rejects: dict[StepPath, list[str]] = {}

    @classmethod
    def load(cls, file: Path) -> Journal:
        journal = cls(file)
        if not file.exists():
            return journal
        for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), start=1):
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
        elif path in self.entries:
            raise ValueError(f"two entries for {path}")
        else:
            self.entries[path] = _entry_from(record)

    def _write(self, record: Mapping[str, Any]) -> None:
        line = json.dumps(record, separators=(",", ":"))
        with self.file.open("a", encoding="utf-8") as out:
            out.write(line + "\n")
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


def source_sha(skill_root: Path) -> str:
    """sha256 over the names and bytes of flows/*.py, sorted by name."""
    digest = hashlib.sha256()
    for file in sorted((skill_root / "flows").glob("*.py")):
        digest.update(file.name.encode() + b"\0" + file.read_bytes() + b"\0")
    return digest.hexdigest()


def flow_root() -> Path:
    """`.flow/` under the current directory (the user's project, not the skill)."""
    return Path.cwd() / ".flow"


def create_run(header: Header, root: Path) -> Run:
    """Make the run directory, write state.json once, point `current` at it."""
    run_dir = root / "runs" / header.run_id
    run_dir.mkdir(parents=True)
    (root / ".gitignore").write_text("*\n", encoding="utf-8")
    text = json.dumps(codec.dump(header), indent=2)
    (run_dir / "state.json").write_text(text + "\n", encoding="utf-8")
    (root / "current").write_text(header.run_id + "\n", encoding="utf-8")
    return Run(run_dir, header, Journal(run_dir / "journal.jsonl"), Path(header.skill_root))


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


def open_run(run_id: str | None, skill_root: Path | None, root: Path) -> Run:
    """The run with its journal loaded. The skill root comes from the run header. `skill_root` is what the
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
    return Run(run_dir, header, Journal.load(run_dir / "journal.jsonl"), home)
