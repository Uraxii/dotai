"""`flow test`: the real engine, a temp run directory, a fake world, scripted answers.

A case never bypasses replay: each fake answer goes through engine.answer,
which validates it, appends it and replays main() from the top. After the run
ends, the case replays it once more with every effect sealed. The same outcome
and no new journal record prove that the flow is deterministic.
"""
from __future__ import annotations

import json
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import codec, engine, loader
from .effects import RawExec
from .engine import Done, Failed, Replay, Suspended
from .journal import Run, StepPath, step_name

FIRST_INSTANT = datetime(2026, 1, 1, tzinfo=timezone.utc)


@dataclass(frozen=True)
class FakeExec:
    exit: int = 0
    stdout: Any = ""          # a str, or a JSON value that is dumped
    stderr: str = ""
    timed_out: bool = False


@dataclass(frozen=True)
class Expect:
    status: str = "done"                     # done | failed
    output: Any = None                       # compared with the dumped Output
    reason_contains: str = ""                # for failed
    steps: list[str] | None = None           # exact journal order of step paths


@dataclass(frozen=True)
class Case:
    """Queues are keyed by step id (the literal in the flow, `review#2` in a
    loop), one item per time that step is asked or executed."""
    inputs: Any
    answers: dict[str, list[Any]] = field(default_factory=dict)
    commands: dict[str, list[FakeExec]] = field(default_factory=dict)
    expect: Expect = Expect()


class FakeEffects:
    """engine.Effects. exec pops the next FakeExec for the step being run;
    sleep returns at once; now() counts seconds from a fixed instant."""

    def __init__(self, commands: Mapping[str, Sequence[FakeExec]] | None = None):
        self.queues = {name: list(items) for name, items in (commands or {}).items()}
        self.ran: list[list[str]] = []
        self.said: list[str] = []
        self.slept: list[float] = []
        self.ticks = 0

    def exec(self, path: StepPath, argv: Sequence[str], *, timeout: float,
             env: Mapping[str, str] | None, cwd: Path) -> RawExec:
        queue = self.queues.get(step_name(path))
        if not queue:
            raise LookupError(f"no fake command result is left for {path}")
        fake = queue.pop(0)
        self.ran.append(list(argv))
        stdout = fake.stdout if isinstance(fake.stdout, str) else json.dumps(fake.stdout)
        return RawExec(fake.exit, stdout, fake.stderr, 0.0, fake.timed_out)

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)

    def now(self) -> datetime:
        self.ticks += 1
        return FIRST_INSTANT + timedelta(seconds=self.ticks)

    def say(self, line: str) -> None:
        self.said.append(line)


class SealedEffects(FakeEffects):
    """Any effect is an error. Used to replay a finished run."""

    def exec(self, path: StepPath, argv: Sequence[str], **_: Any) -> RawExec:
        raise LookupError(f"replay ran the command at {path} again")

    def sleep(self, seconds: float) -> None:
        raise LookupError("replay slept again")

    def now(self) -> datetime:
        raise LookupError("replay read the clock again")


def drive(run: Run, case: Case, effects: FakeEffects, max_turns: int) -> Replay | str:
    """Answer pending steps from the case until the run ends. Returns the
    last replay, or one FAIL message."""
    answers = {name: list(items) for name, items in case.answers.items()}
    replayed = engine.replay(run, effects)
    for _ in range(max_turns):
        if not isinstance(replayed.outcome, Suspended):
            break
        pending = replayed.outcome.pending[0]
        if not answers.get(pending.name):
            return f"no fake answer is left for {pending.path}"
        replayed = engine.answer(run, pending.path, answers[pending.name].pop(0), effects).replay
    unused = [f"answer for {name}" for name, items in answers.items() if items]
    unused += [f"command result for {name}" for name, items in effects.queues.items() if items]
    return f"the flow did not use: {', '.join(unused)}" if unused else replayed


def check(run: Run, replayed: Replay, expect: Expect) -> list[str]:
    """Compare the outcome and the journal with the case, then replay sealed."""
    outcome, problems = replayed.outcome, []
    status = {Done: "done", Failed: "failed", Suspended: "waiting"}[type(outcome)]
    reason = outcome.failure.reason if isinstance(outcome, Failed) else ""
    if status != expect.status:
        problems.append(f"status: expected {expect.status}, got {status} {reason}".rstrip())
    if isinstance(outcome, Done) and expect.output is not None and outcome.output != expect.output:
        problems.append(f"output: expected {json.dumps(expect.output)}, "
                        f"got {json.dumps(outcome.output)}")
    if expect.reason_contains not in reason:
        problems.append(f"reason: expected text `{expect.reason_contains}`, got `{reason}`")
    steps = list(run.journal.entries)
    if expect.steps is not None and steps != expect.steps:
        problems.append(f"steps: expected {expect.steps}, got {steps}")
    records = run.journal.records
    try:
        again = engine.replay(run, SealedEffects(), rerun=True).outcome
    except engine.ReplayDiverged as diverged:
        again = str(diverged)
    if again != outcome or run.journal.records != records:
        problems.append("replay is not deterministic: a second replay of the finished run "
                        f"gave {again!r} and {run.journal.records - records} new records")
    return problems


def run_case(case: Case, flow_file: Path, skill_root: Path) -> list[str]:
    """One case in a temp run directory. Returns FAIL messages; empty is a pass."""
    flow_cls = loader.load_flow(flow_file, skill_root)
    effects = FakeEffects(case.commands)
    with tempfile.TemporaryDirectory(prefix="flow-test-") as tmp:
        inputs = codec.parse(flow_cls.inputs, case.inputs)
        run = engine.start(flow_cls, flow_file, inputs, skill_root, Path(tmp), effects)
        try:
            result = drive(run, case, effects, flow_cls.limits.max_steps)
        except engine.ReplayDiverged as diverged:
            result = f"replay diverged: {diverged}"
        return [result] if isinstance(result, str) else check(run, result, case.expect)


def run_cases(flow_file: Path, case_files: Sequence[Path], skill_root: Path) -> list[str]:
    """Output lines: `ok    <case>` or a FAIL line and a fix line per problem."""
    lines: list[str] = []
    for file in case_files:
        try:
            case = codec.parse(Case, json.loads(file.read_text(encoding="utf-8")))
            problems = run_case(case, flow_file, skill_root)
        except ValueError as error:
            problems = [f"not a test case: {error}"]
        lines += [f"ok    {file.stem}"] if not problems else [
            f"FAIL  {file.stem}: {problem}\n      fix: change the flow or the case file {file.name}"
            for problem in problems]
    return lines
