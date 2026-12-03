"""Replay engine. One CLI invocation = one replay of main() from the top.

The whole runtime is two primitives over one journal:
  effect(...)  the runner produces the value   (Command)
  asked(...)   somebody else produces the value (Do, Collect, Decide, Ask)
Both make the path, then look in the journal. A hit returns or raises the
recorded outcome. A miss runs the effect and appends, or suspends.
A value always reaches the flow through its journal entry, so the first run
and every replay see the same value.
"""
from __future__ import annotations

import json
import os
import secrets
import traceback
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal, TypeVar

from . import codec, loader
from .codec import CodecError
from .effects import Effects, RawExec
from .journal import (DONE, FAILED, Entry, Err, Header, Ok, Run, StepPath,
                      create_run, step_name)
from .model import (BY_EXIT, STEP_ERRORS, Asked, Command, Exit, Failure, Fatal, Flow,
                    FlowFailed, InvalidAnswer, Rejected, Result, Retry, Scope, StepFailed,
                    Timeout)

T = TypeVar("T")
TRACEBACK_TAIL_LINES = 6


@dataclass(frozen=True)
class Pending:
    """One unanswered step. Everything the card needs."""
    path: StepPath
    spec: Asked
    args: Mapping[str, Any]
    attempt: tuple[int, int] | None        # (k, total) inside a Retry, else None
    prior_failure: StepFailed | None       # why the previous attempt failed
    rejected: str | None                   # the finding for one invalid answer so far

    @property
    def name(self) -> str:
        return step_name(self.path)


class Suspend(BaseException):
    """Ends a replay at a step that waits for an answer. A BaseException on
    purpose: `except Exception` and `except FlowError` in a flow do not catch
    it. `pending` is empty for a read-only replay that reaches a command."""
    def __init__(self, pending: tuple[Pending, ...]):
        super().__init__("suspended")
        self.pending = pending


class UsageError(Exception):
    def __init__(self, message: str, fix: str):
        super().__init__(message)
        self.fix = fix


# --- outcome of one replay --------------------------------------------------

@dataclass(frozen=True)
class Suspended:
    pending: tuple[Pending, ...]


@dataclass(frozen=True)
class Done:
    output: Any                     # dumped Output


@dataclass(frozen=True)
class Failed:
    failure: Failure


Outcome = Suspended | Done | Failed


@dataclass(frozen=True)
class Visit:
    """One core call seen during a replay. Never stored."""
    path: StepPath
    kind: str
    spec: Any
    args: Mapping[str, Any]
    entry: Entry | None             # None for the step that has no outcome yet


@dataclass(frozen=True)
class Replay:
    outcome: Outcome
    trace: list[Visit]


# --- the runtime ------------------------------------------------------------

@dataclass
class Frame:
    """One open scope. Paths are made here and nowhere else."""
    prefix: str = ""                          # "" or "map-repo/attempt-2/"
    seen: dict[str, int] = field(default_factory=dict)
    attempt: tuple[int, int] | None = None
    prior_failure: StepFailed | None = None

    def path(self, step_id: str) -> StepPath:
        """The same id again in one frame (a `for` loop) gets `#2`, `#3`."""
        count = self.seen[step_id] = self.seen.get(step_id, 0) + 1
        return StepPath(self.prefix + (step_id if count == 1 else f"{step_id}#{count}"))


@dataclass(frozen=True)
class Attempt:
    """Where one try of a step or scope lives, and what its card must say."""
    path: StepPath
    attempt: tuple[int, int] | None
    prior_failure: StepFailed | None


def _error_of(entry: Entry, err: Err) -> StepFailed:
    result = None if err.result is None else codec.parse(Result, err.result)
    return STEP_ERRORS[err.type](entry.path, Exit(err.kind), result, err.reason)


class Runtime:
    """Mutable state of ONE replay. Built fresh per CLI invocation, never shared."""

    def __init__(self, run: Run, effects: Effects, flow: type[Flow], read_only: bool = False):
        self.run, self.effects, self.flow, self.read_only = run, effects, flow, read_only
        self.journal = run.journal
        self.frames: list[Frame] = [Frame()]
        self.trace: list[Visit] = []
        self.finished: Done | None = None

    def _lookup(self, path: StepPath, kind: str, spec: Any,
                args: Mapping[str, Any]) -> Entry | None:
        entry = self.journal.get(path)
        self.trace.append(Visit(path, kind, spec, args, entry))
        return entry

    def _replayed(self, entry: Entry, returns: Any) -> Any:
        outcome = entry.outcome
        if isinstance(outcome, Err):
            raise _error_of(entry, outcome)
        return codec.parse(returns, outcome.value)

    def effect(self, path: StepPath, kind: str, spec: Any, args: Mapping[str, Any],
               thunk: Callable[[], Any], returns: Any = None) -> Any:
        """`thunk()` makes the value or raises StepFailed; either way the
        outcome is appended before the flow sees it."""
        entry = self._lookup(path, kind, spec, args)
        if entry is None:
            if self.read_only:
                raise Suspend(())
            try:
                outcome: Ok | Err = Ok(codec.dump(thunk()))
            except StepFailed as error:
                outcome = Err(type(error).__name__, error.kind, error.reason,
                              None if error.result is None else codec.dump(error.result))
            entry = self.journal.append(path, kind, "rule", outcome)
        return self._replayed(entry, returns)

    def path(self, step_id: str) -> StepPath:
        return self.frames[-1].path(step_id)

    def command(self, step_id: str, spec: Command, args: Mapping[str, Any],
                retry: Retry | None) -> Any:
        def one(at: Attempt) -> Any:
            return self.effect(at.path, "run", spec, args,
                               lambda: self._exec(at.path, spec, args), spec.value_type)
        return self._attempts(self.path(step_id), retry, one)

    def _exec(self, path: StepPath, spec: Command, args: Mapping[str, Any]) -> Any:
        argv = [codec.fill(item, args) for item in spec.argv]
        env = None if spec.env is None else {
            **os.environ, **{k: codec.fill(v, args) for k, v in spec.env.items()}}
        raw = self.effects.exec(path, argv, timeout=spec.timeout, env=env,
                                cwd=self.run.skill_root / (spec.cwd or ""))
        return self._judge(path, spec, raw)

    def _judge(self, path: StepPath, spec: Command, raw: RawExec) -> Any:
        """The step's value, or the StepFailed for its exit."""
        try:
            parsed = json.loads(raw.stdout)
        except ValueError:
            parsed = None
        result = Result(raw.exit_code, parsed, raw.stdout, raw.stderr, round(raw.duration, 3))
        kind = result.kind
        known = raw.exit_code in Exit._value2member_map_
        label = kind.name.lower() if known else "unknown exit code, treated as fatal"
        reason = (f"timed out after {spec.timeout:g}s" if raw.timed_out
                  else f"exit {raw.exit_code} ({label})")
        self.effects.say(f"run {path} ... {reason if kind else 'exit 0'} ({raw.duration:.1f}s)")
        if raw.timed_out:
            raise Timeout(path, Exit.TRANSIENT, result, reason)
        if kind is not Exit.OK and (spec.check or not known):
            raise BY_EXIT[kind](path, kind, result, reason)
        if spec.value_type is Result:
            return result
        try:
            return codec.parse(spec.returns, parsed)
        except CodecError as error:
            raise Fatal(path, Exit.FATAL, result, f"stdout is not the declared type: {error}")

    def asked(self, step_id: str, spec: Asked, args: Mapping[str, Any],
              retry: Retry | None) -> Any:
        def one(at: Attempt) -> Any:
            entry = self._lookup(at.path, spec.kind, spec, args)
            if entry is None:
                rejects = self.journal.rejects.get(at.path, [])
                raise Suspend((Pending(at.path, spec, args, at.attempt, at.prior_failure,
                                       rejects[-1] if rejects else None),))
            return self._replayed(entry, spec.returns)
        return self._attempts(self.path(step_id), retry, one)

    def scope(self, scope: Scope, body: Callable[[], T]) -> T:
        return self._attempts(self.path(scope.id), scope.retry, lambda at: body(), scope=scope)

    def _attempts(self, base: StepPath, retry: Retry | None, one: Callable[[Attempt], T],
                  scope: Scope | None = None) -> T:
        """The one retry loop, for a step and for a scope. It writes nothing:
        its position is implied by which `attempt-<k>` paths have entries, so
        a replay walks the same attempts."""
        top = self.frames[-1]
        if retry is None:
            return self._attempt(Attempt(base, top.attempt, top.prior_failure), None, one, scope)
        total = retry.retries + 1
        last: StepFailed | None = None
        for k in range(1, total + 1):
            at = Attempt(StepPath(f"{base}/attempt-{k}"), (k, total), last)
            try:
                value = self._attempt(at, retry, one, scope)
            except StepFailed as error:
                if error.kind is Exit.FATAL or isinstance(error, InvalidAnswer):
                    raise
                last = error
                continue
            if retry.until is None or retry.until(value):
                return value
            last = StepFailed(at.path, Exit.FIXABLE, None, "the retry condition was false")
        assert last is not None
        raise last

    def _attempt(self, at: Attempt, retry: Retry | None, one: Callable[[Attempt], T],
                 scope: Scope | None) -> T:
        if scope is not None:
            self.frames.append(Frame(f"{at.path}/", attempt=at.attempt,
                                     prior_failure=at.prior_failure))
        try:
            return one(at)
        finally:
            if scope is not None:
                self.frames.pop()

    def finish_done(self, output: T) -> T:
        dumped = codec.dump(codec.parse(self.flow.output, codec.dump(output)))
        self._terminal(DONE, "done", Ok(dumped), {})
        self.finished = Done(dumped)
        return output

    def finish_failed(self, failure: Failure) -> Failed:
        self._terminal(FAILED, "failed", Err("FlowFailed", Exit.FATAL, failure.reason),
                       {"failure": codec.dump(failure)})
        return Failed(failure)

    def _terminal(self, path: StepPath, kind: str, outcome: Ok | Err,
                  meta: Mapping[str, Any]) -> None:
        """Append the end of the run. A read-only replay appends nothing."""
        if not self.read_only:
            self.journal.append(path, kind, "rule", outcome, meta)


def _outcome_of(terminal: Entry) -> Outcome:
    if isinstance(terminal.outcome, Ok):
        return Done(terminal.outcome.value)
    return Failed(codec.parse(Failure, terminal.meta["failure"]))


def _failure_of(error: StepFailed) -> Failure:
    record: dict[str, Any] = {"step": error.step_path, "kind": error.kind.name,
                              "error": type(error).__name__}
    if error.result is not None:
        record["exit_code"] = error.result.exit_code
        record["detail"] = error.result.stderr or error.result.stdout
    return Failure(str(error), record=record)


def _crash_of(error: BaseException) -> Failure:
    lines = "".join(traceback.format_exception(error)).splitlines()
    return Failure(f"uncaught {type(error).__name__} in the flow code: {error}",
                   record={"error": type(error).__name__,
                           "detail": "\n".join(lines[-TRACEBACK_TAIL_LINES:])})


# --- entry points used by cli.py --------------------------------------------

def start(flow_cls: type[Flow], flow_file: Path, inputs: Any, skill_root: Path,
          root: Path) -> Run:
    """Build the header and create the run. `inputs` is a parsed
    `flow_cls.inputs` value."""
    now = datetime.now(timezone.utc)
    run_id = f"{flow_cls.id}-{now:%Y%m%dT%H%M%SZ}-{secrets.token_hex(2)}"
    header = Header(run_id, flow_cls.id, str(flow_file.relative_to(skill_root)),
                    codec.dump(inputs))
    return create_run(header, root, skill_root)


def replay(run: Run, effects: Effects, *, read_only: bool = False) -> Replay:
    """Run main() from the top against the journal. A run that has ended
    returns its recorded outcome without running main(), unless `read_only`
    (inspection) asks for the walk."""
    ended = run.journal.terminal
    if ended is not None and not read_only:
        return Replay(_outcome_of(ended), [])
    flow_cls = loader.load_flow(run.skill_root / run.header.flow_file, run.skill_root)
    runtime = Runtime(run, effects, flow_cls, read_only)
    flow = flow_cls()
    flow._rt = runtime
    outcome = _drive(flow, runtime, run.header.inputs)
    return Replay(outcome, runtime.trace)


def _drive(flow: Flow, runtime: Runtime, inputs: Any) -> Outcome:
    try:
        flow.main(codec.parse(flow.inputs, inputs))
    except Suspend as suspend:
        return Suspended(suspend.pending)
    except FlowFailed as failed:
        return runtime.finish_failed(failed.failure)
    except StepFailed as error:
        return runtime.finish_failed(_failure_of(error))
    except Exception as error:
        return runtime.finish_failed(_crash_of(error))
    if runtime.finished is not None:
        return runtime.finished
    return runtime.finish_failed(Failure("main() returned without done()"))


def resolve(run: Run, pending: Sequence[Pending], name: str) -> Pending | StepPath:
    """The step that `flow done <name>` means: a waiting step, or the path of
    a step that already has its answer. `name` is a full path or a step id.
    An id that fits more than one of them is refused, so a repeated command
    can never answer a later attempt with an old answer."""
    waiting = {p.path: p for p in pending}
    answered = [e.path for e in run.journal.entries.values() if e.basis != "rule"]
    paths = [*waiting, *answered]
    matches = [name] if name in paths else [p for p in paths if step_name(p) == name]
    if len(matches) == 1:
        return waiting.get(StepPath(matches[0]), StepPath(matches[0]))
    if matches:
        raise UsageError(f"`{name}` names {len(matches)} steps: {', '.join(matches)}",
                         "name the step by its full path, as the card shows it")
    now = ", ".join(waiting) or "none"
    raise UsageError(f"no step `{name}` waits for an answer (waiting: {now})",
                     "run `flow next` to print the step that waits")


@dataclass(frozen=True)
class Answered:
    replay: Replay
    status: Literal["recorded", "rejected", "duplicate"]
    detail: str = ""                # the answered path for duplicate


def answer(run: Run, name: str, raw: Any, effects: Effects, *, text: bool = False) -> Answered:
    """`flow done`: the only way an agent or human value enters the journal."""
    before = replay(run, effects)
    pending = before.outcome.pending if isinstance(before.outcome, Suspended) else ()
    target = resolve(run, pending, name)
    if not isinstance(target, Pending):
        return Answered(before, "duplicate", target)
    spec, path = target.spec, target.path
    try:
        accepted = spec.accept(raw, target.args, text=text)
    except CodecError as error:
        return _refuse(run, target, error, effects)
    except Rejected as error:
        outcome: Ok | Err = Err("Rejected", error.kind, error.reason)
        meta: Mapping[str, Any] = {}
    else:
        outcome, meta = Ok(accepted.value), accepted.meta
    run.journal.append(path, spec.kind, spec.basis, outcome, meta)
    return Answered(replay(run, effects), "recorded")


def _refuse(run: Run, target: Pending, error: CodecError, effects: Effects) -> Answered:
    """First invalid answer: show the card again. Second: the step fails."""
    finding = error.finding()
    if run.journal.reject(target.path, finding) < 2:
        return Answered(replay(run, effects), "rejected", finding)
    reason = f"the answer was invalid twice ({error.message()})"
    run.journal.append(target.path, target.spec.kind, target.spec.basis,
                       Err("InvalidAnswer", Exit.FIXABLE, reason))
    return Answered(replay(run, effects), "recorded")
