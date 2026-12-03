"""Run state on disk. The journal is the only file that changes after `start`.

.flow/
  current                       run id of the active run
  runs/<run-id>/
    state.json                  written once by start: Header
    journal.jsonl               append-only: one record per line

Status, the pending step and every variable are derived from the journal by
replay. Nothing else stores them, so nothing can disagree with the journal.
A record is an `entry` (the final outcome of one core call) or a `reject`
(one invalid answer).
"""
from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, NewType

from . import codec

StepPath = NewType("StepPath", str)   # "find-app", "review#2"; made by Runtime.path
Basis = Literal["rule", "agent", "human"]
DONE = StepPath("$done")
FAILED = StepPath("$failed")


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
    inputs: Any               # dumped Inputs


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
    path: StepPath
    kind: str                 # run do ask done failed
    basis: Basis
    outcome: Ok | Err
    meta: Mapping[str, Any] = field(default_factory=dict)   # failure


def _entry_from(record: Mapping[str, Any]) -> Entry:
    outcome: Ok | Err = (Ok(record["ok"]["value"]) if "ok" in record
                         else codec.parse(Err, record["err"]))
    return Entry(StepPath(record["path"]), record["kind"], record["basis"], outcome,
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
        for line in file.read_text(encoding="utf-8").splitlines():
            journal._index(json.loads(line))
        return journal

    def _index(self, record: Mapping[str, Any]) -> None:
        path = StepPath(record["path"])
        if record["t"] == "reject":
            self.rejects.setdefault(path, []).append(record["reason"])
        else:
            self.entries[path] = _entry_from(record)

    def _write(self, record: Mapping[str, Any]) -> None:
        line = json.dumps(record, separators=(",", ":"))
        with self.file.open("a", encoding="utf-8") as out:
            out.write(line + "\n")
        self._index(json.loads(line))

    def get(self, path: StepPath) -> Entry | None:
        return self.entries.get(path)

    def append(self, path: StepPath, kind: str, basis: Basis, outcome: Ok | Err,
               meta: Mapping[str, Any] | None = None) -> Entry:
        record: dict[str, Any] = {
            "t": "entry", "path": path, "kind": kind, "basis": basis}
        if isinstance(outcome, Ok):
            record["ok"] = {"value": outcome.value}
        else:
            record["err"] = codec.dump(outcome)
        if meta:
            record["meta"] = dict(meta)
        self._write(record)
        return self.entries[path]

    def reject(self, path: StepPath, reason: str) -> int:
        """Record one invalid answer. Returns the count for the path."""
        self._write({"t": "reject", "path": path, "reason": reason})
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


def flow_root() -> Path:
    """`.flow/` under the current directory (the user's project, not the skill)."""
    return Path.cwd() / ".flow"


def create_run(header: Header, root: Path, skill_root: Path) -> Run:
    """Make the run directory, write state.json once, point `current` at it."""
    run_dir = root / "runs" / header.run_id
    run_dir.mkdir(parents=True)
    (root / ".gitignore").write_text("*\n", encoding="utf-8")
    text = json.dumps(codec.dump(header), indent=2)
    (run_dir / "state.json").write_text(text + "\n", encoding="utf-8")
    (root / "current").write_text(header.run_id + "\n", encoding="utf-8")
    return Run(run_dir, header, Journal(run_dir / "journal.jsonl"), skill_root)


def _read_header(root: Path) -> tuple[Path, Header]:
    """The run that `.flow/current` names."""
    current = root / "current"
    if not current.exists():
        raise RunError(f"no run in {root}", "start one with `flow start <flow-id>`")
    run_id = current.read_text(encoding="utf-8").strip()
    run_dir = root / "runs" / run_id
    state = run_dir / "state.json"
    if not state.exists():
        raise RunError(f"no run {run_id} in {root}", "start one with `flow start <flow-id>`")
    return run_dir, codec.parse(Header, json.loads(state.read_text(encoding="utf-8")))


def open_run(skill_root: Path, root: Path) -> Run:
    """The current run with its journal loaded."""
    run_dir, header = _read_header(root)
    return Run(run_dir, header, Journal.load(run_dir / "journal.jsonl"), skill_root)
