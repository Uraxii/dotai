"""Replay engine. One CLI invocation = one replay of main() from the top.

The whole runtime is two primitives over one journal:
  effect(...)  the runner produces the value   (Command, sleep, now, note)
  asked(...)   somebody else produces the value (Do, Collect, Decide, Ask)
Both make the path, then look in the journal. A hit returns or raises the
recorded outcome. A miss runs the effect and appends, or suspends.
A value always reaches the flow through its journal entry, so the first run
and every replay see the same value, with each secret restored (journal.py).
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import secrets
import shutil
import traceback
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Literal, NoReturn, TypeVar

from . import codec, loader
from .codec import CodecError
from .effects import Effects, RawExec
from .journal import (DONE, FAILED, Entry, Err, Header, Ok, Run, RunError, StepPath,
                      create_run, source_sha, step_name)
from .model import (BY_EXIT, MAX_OUTPUT_CHARS, MAX_VALUE_STDOUT_CHARS, STEP_ERRORS, TAIL_LINES,
                    Asked, Command, Exit, Failure, Fatal, Fixable, Flow, FlowFailed, InvalidAnswer,
                    Limits, Rejected, Result, Retry, Scope, StepFailed, Timeout)

T = TypeVar("T")
TRACEBACK_TAIL_LINES = 6


# --- stops that flow code cannot catch --------------------------------------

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


class Halt(BaseException):
    """Ends a replay. A BaseException on purpose: `except Exception` and
    `except FlowError` in a flow cannot swallow it."""


class Suspend(Halt):
    """`pending` is a tuple so Parallel can carry several."""
    def __init__(self, pending: tuple[Pending, ...]):
        super().__init__("suspended")
        self.pending = pending


class LimitReached(Halt):
    def __init__(self, path: StepPath, reason: str):
        super().__init__(reason)
        self.path, self.reason = path, reason


class FailRequested(Halt):
    """The flow called failed(). The run ends FAILED whatever the flow does next."""
    def __init__(self, failure: Failure):
        super().__init__(failure.reason)
        self.failure = failure


class ReplayDiverged(Halt):
    """The flow did not repeat its journaled path. The run fails closed."""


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
    replayed: int = 0               # core calls answered from the journal
    executed: int = 0               # effects that ran in this replay


# --- the runtime ------------------------------------------------------------

@dataclass
class Frame:
    """One open scope. Paths are made here and nowhere else."""
    prefix: str = ""                          # "" or "map-repo/attempt-2/"
    seen: dict[str, int] = field(default_factory=dict)
    attempt: tuple[int, int] | None = None
    prior_failure: StepFailed | None = None
    irreversible: bool = False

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


def fingerprint(kind: str, spec: Any, args: Mapping[str, Any]) -> str:
    """Hash of the kind, the spec's declared fields and the arguments. Doc text
    is left out: a markdown edit must not diverge a run."""
    fields = ({f.name: getattr(spec, f.name) for f in dataclasses.fields(spec)}
              if dataclasses.is_dataclass(spec) else {})
    text = codec.canonical([kind, fields, codec.dump(args)])
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _tail(text: str) -> str:
    """The last TAIL_LINES lines, cut to their last MAX_OUTPUT_CHARS characters."""
    tail = "\n".join(text.splitlines()[-TAIL_LINES:])
    cut = len(tail) - MAX_OUTPUT_CHARS
    return tail if cut <= 0 else f"... {cut} chars cut\n{tail[-MAX_OUTPUT_CHARS:]}"


def _argv(path: StepPath, spec: Command, args: Mapping[str, Any]) -> list[str]:
    """The filled argv. A plain text value that fills a whole argv item must
    not start with `-`: the script would read it as an option. A Branded
    value may, because its pattern is the author's decision."""
    for item in spec.argv:
        for name in codec.placeholders(item):
            value = args[name]
            if item == f"{{{name}}}" and type(value) is str and value.startswith("-"):
                raise Fixable(path, Exit.FIXABLE, None, f"the value of {{{name}}} starts "
                              "with `-`; the script would read it as an option")
    return [codec.fill(item, args) for item in spec.argv]


def _error_of(entry: Entry, err: Err) -> StepFailed:
    result = None if err.result is None else codec.parse(Result, err.result)
    return STEP_ERRORS[err.type](entry.path, Exit(err.kind), result, err.reason)


class Runtime:
    """Mutable state of ONE replay. Built fresh per CLI invocation, never shared."""

    def __init__(self, run: Run, effects: Effects, flow: type[Flow], read_only: bool = False):
        self.run, self.effects, self.flow, self.read_only = run, effects, flow, read_only
        self.limits: Limits = flow.limits
        self.journal = run.journal
        self.frames: list[Frame] = [Frame()]
        self.trace: list[Visit] = []
        self.halt: Halt | None = None
        self.finished: Done | None = None
        self.calls = self.replayed = self.executed = 0

    def _stop(self, halt: Halt) -> NoReturn:
        """Latch: after this, every core call raises the same Halt, so a
        `finally:` block in the flow cannot run a command or end the run."""
        self.halt = halt
        raise halt

    def _now(self) -> str:
        return self.effects.now().isoformat()

    def _lookup(self, path: StepPath, kind: str, mark: str, spec: Any,
                args: Mapping[str, Any]) -> Entry | None:
        if self.halt is not None:
            raise self.halt
        self.calls += 1
        if self.calls > self.limits.max_steps:
            self._stop(LimitReached(path, f"limit of {self.limits.max_steps} steps reached"))
        entry = self.journal.get(path)
        self.trace.append(Visit(path, kind, spec, args, entry))
        if entry is None:
            self._miss(path)
            return None
        if entry.fingerprint != mark or entry.kind != kind:
            self._stop(ReplayDiverged(
                f"{path}: the flow asked for a different step than the journal holds "
                f"(journal: {entry.kind})"))
        self.replayed += 1
        return entry

    def _miss(self, path: StepPath) -> None:
        """Checks before a step with no entry may run or suspend."""
        ended = self.journal.terminal
        if ended is not None:
            if ended.meta.get("stopped_at") == path:
                self._stop(LimitReached(path, ended.outcome.reason))   # type: ignore[union-attr]
            self._stop(ReplayDiverged(f"{path}: the run ended, but this step has no entry"))
        if self.read_only:
            return
        age = self.effects.now() - datetime.fromisoformat(self.run.header.started_at)
        if age > timedelta(minutes=self.limits.max_minutes):
            self._stop(LimitReached(
                path, f"limit of {self.limits.max_minutes} minutes reached"))

    def _replayed(self, entry: Entry, returns: Any) -> Any:
        outcome = self.run.restored(entry.outcome)
        if isinstance(outcome, Err):
            raise _error_of(entry, outcome)
        return codec.parse(returns, outcome.value)

    def effect(self, path: StepPath, kind: str, spec: Any, args: Mapping[str, Any],
               thunk: Callable[[dict[str, Any]], Any], returns: Any = None) -> Any:
        """`thunk(meta)` makes the value or raises StepFailed; either way the
        outcome is appended before the flow sees it."""
        mark = fingerprint(kind, spec, args)
        entry = self._lookup(path, kind, mark, spec, args)
        if entry is None:
            if self.read_only:
                self._stop(Suspend(()))
            started, meta = self._now(), {}
            try:
                outcome: Ok | Err = Ok(codec.dump(thunk(meta)))
            except StepFailed as error:
                outcome = Err(type(error).__name__, error.kind, error.reason,
                              None if error.result is None else codec.dump(error.result))
            entry = self.journal.append(path, kind, "rule", mark, started, self._now(),
                                        outcome, meta)
            self.executed += 1
        return self._replayed(entry, returns)

    def path(self, step_id: str) -> StepPath:
        return self.frames[-1].path(step_id)

    def sleep(self, step_id: str, seconds: float) -> None:
        self.effect(self.path(step_id), "sleep", None, {"seconds": seconds},
                    lambda meta: self.effects.sleep(seconds))

    def now(self, step_id: str) -> datetime:
        return self.effect(self.path(step_id), "now", None, {},
                           lambda meta: self.effects.now(), datetime)

    def note(self, step_id: str, text: str) -> None:
        self.effect(self.path(step_id), "note", None, {"text": text}, lambda meta: text)

    def command(self, step_id: str, spec: Command, args: Mapping[str, Any],
                retry: Retry | None) -> Any:
        def one(at: Attempt) -> Any:
            return self.effect(at.path, "run", spec, args,
                               lambda meta: self._exec(at.path, spec, args, meta),
                               spec.value_type)
        return self._attempts(self.path(step_id), retry, one)

    def _exec(self, path: StepPath, spec: Command, args: Mapping[str, Any],
              meta: dict[str, Any]) -> Any:
        argv = _argv(path, spec, args)
        if path in self.journal.intents:
            if self.frames[-1].irreversible:
                raise Fatal(path, Exit.FATAL, None, "unknown outcome: an earlier run stopped "
                            "inside this irreversible step before its result was recorded")
            self.effects.say(f"run again {path}: an earlier run stopped before its result "
                             "was recorded")
        else:
            self.journal.intent(path, self._now())
        env = None if spec.env is None else {
            **os.environ, **{k: codec.fill(v, args) for k, v in spec.env.items()}}
        raw = self.effects.exec(path, argv, timeout=spec.timeout, env=env,
                                cwd=self.run.skill_root / (spec.cwd or ""))
        redact = self.run.redact     # before the cuts in _judge, so no cut splits a secret
        raw = dataclasses.replace(raw, stdout=redact(raw.stdout), stderr=redact(raw.stderr))
        self._log(raw, argv, meta)
        return self._judge(path, spec, raw)

    def _log(self, raw: RawExec, argv: Sequence[str], meta: dict[str, Any]) -> None:
        """Write the full output to logs/<seq>.log."""
        log = Path("logs") / f"{self.journal.next_seq}.log"
        (self.run.dir / "logs").mkdir(exist_ok=True)
        text = (f"argv: {json.dumps(list(argv))}\n--- stdout\n{raw.stdout}\n"
                f"--- stderr\n{raw.stderr}\n")
        (self.run.dir / log).write_text(self.run.redact(text), encoding="utf-8")
        meta["log"] = str(log)

    def _judge(self, path: StepPath, spec: Command, raw: RawExec) -> Any:
        """The step's value, or the StepFailed for its exit. The Result keeps
        bounded output only; a declared type is parsed from all of stdout."""
        try:
            parsed = json.loads(raw.stdout)
        except ValueError:
            parsed = None
        result = Result(raw.exit_code, parsed if len(raw.stdout) <= MAX_OUTPUT_CHARS else None,
                        _tail(raw.stdout), _tail(raw.stderr), round(raw.duration, 3))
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
        if len(raw.stdout) > MAX_VALUE_STDOUT_CHARS:
            raise Fatal(path, Exit.FATAL, result, f"stdout has {len(raw.stdout)} characters; a "
                        f"step value may have {MAX_VALUE_STDOUT_CHARS} at most")
        try:
            return codec.parse(spec.returns, parsed)
        except CodecError as error:
            raise Fatal(path, Exit.FATAL, result, f"stdout is not the declared type: {error}")

    def asked(self, step_id: str, spec: Asked, args: Mapping[str, Any],
              retry: Retry | None) -> Any:
        def one(at: Attempt) -> Any:
            entry = self._lookup(at.path, spec.kind, fingerprint(spec.kind, spec, args),
                                 spec, args)
            if entry is None:
                rejects = self.journal.rejects.get(at.path, [])
                self._stop(Suspend((Pending(at.path, spec, args, at.attempt, at.prior_failure,
                                            rejects[-1] if rejects else None),)))
            recorded = entry.meta.get("doc_sha")
            if recorded and recorded != spec.doc_sha(self.run.skill_root):
                self.effects.say(f"warning: the markdown for {at.path} changed after its answer")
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
            self.frames.append(Frame(
                f"{at.path}/", attempt=at.attempt, prior_failure=at.prior_failure,
                irreversible=scope.irreversible or self.frames[-1].irreversible))
        try:
            if retry is not None and retry.delay and at.attempt and at.attempt[0] > 1:
                self.effect(StepPath(f"{at.path}/$delay"), "sleep", None,
                            {"seconds": retry.delay},
                            lambda meta: self.effects.sleep(retry.delay))
            return one(at)
        finally:
            if scope is not None:
                self.frames.pop()

    def finish_done(self, output: T) -> T:
        if self.halt is not None:
            raise self.halt
        dumped = codec.dump(codec.parse(self.flow.output, codec.dump(output)))
        self._terminal(DONE, "done", Ok(dumped), {})
        self.finished = self._ended(DONE, Done(dumped))
        return output

    def fail(self, failure: Failure) -> NoReturn:
        if self.halt is not None:
            raise self.halt
        self._stop(FailRequested(failure))

    def finish_failed(self, failure: Failure, stopped_at: StepPath | None = None) -> Failed:
        meta: dict[str, Any] = {"failure": codec.dump(failure)}
        if stopped_at is not None:
            meta["stopped_at"] = stopped_at
        self._terminal(FAILED, "failed", Err("FlowFailed", Exit.FATAL, failure.reason), meta)
        return self._ended(FAILED, Failed(failure))

    def _ended(self, path: StepPath, computed: T) -> T:
        """The recorded end of the run. A read-only replay may have none."""
        stored = self.journal.entries.get(path)
        return _outcome_of(stored) if stored else computed   # type: ignore[return-value]

    def _terminal(self, path: StepPath, kind: str, outcome: Ok | Err,
                  meta: Mapping[str, Any]) -> None:
        """Append the end of the run, or check it against the recorded end. A
        read-only replay appends nothing."""
        ended = self.journal.terminal
        if ended is None:
            if self.read_only:
                return
            now = self._now()
            self.journal.append(path, kind, "rule", "", now, now, outcome, meta)
        elif ended.path != path or ended.outcome != self.journal.stored(outcome):
            self._stop(ReplayDiverged("the flow ended in a different way than the journal holds"))


def _outcome_of(terminal: Entry) -> Outcome:
    if isinstance(terminal.outcome, Ok):
        return Done(terminal.outcome.value)
    return Failed(codec.parse(Failure, terminal.meta["failure"]))


def _failure_of(error: StepFailed) -> Failure:
    record: dict[str, Any] = {"step": error.step_path, "kind": error.kind.name,
                              "error": type(error).__name__}
    if error.result is not None:
        record["exit_code"] = error.result.exit_code
        record["detail"] = error.result.stderr_tail or error.result.stdout_tail
    return Failure(str(error), record=record)


def _crash_of(error: BaseException) -> Failure:
    lines = "".join(traceback.format_exception(error)).splitlines()
    return Failure(f"uncaught {type(error).__name__} in the flow code: {error}",
                   record={"error": type(error).__name__,
                           "detail": "\n".join(lines[-TRACEBACK_TAIL_LINES:])})


# --- entry points used by cli.py and testing.py -----------------------------

def start(flow_cls: type[Flow], flow_file: Path, inputs: Any, skill_root: Path, root: Path,
          effects: Effects) -> Run:
    """Check `requires`, build the header, create the run. `inputs` is a parsed
    `flow_cls.inputs` value."""
    for tool in flow_cls.requires:
        if shutil.which(tool.name) is None:
            needs = f" {tool.min_version} or later" if tool.min_version else ""
            raise RunError(f"{flow_cls.id} needs {tool.name}{needs}; it is not installed",
                           f"install {tool.name}, then run `flow start` again")
    now = effects.now()
    run_id = f"{flow_cls.id}-{now:%Y%m%dT%H%M%SZ}-{secrets.token_hex(2)}"
    header = Header(run_id, flow_cls.id, str(flow_file.relative_to(skill_root)),
                    source_sha(skill_root), codec.dump(inputs), now.isoformat(),
                    str(skill_root), [secret.name for secret in flow_cls.secrets])
    return create_run(header, root)


def replay(run: Run, effects: Effects, *, rerun: bool = False, read_only: bool = False) -> Replay:
    """Run main() from the top against the journal. A run that has ended
    returns its recorded outcome without running main(), unless `rerun`
    (the determinism check) or `read_only` (inspection) asks for the walk."""
    ended = run.journal.terminal
    if ended is not None and not rerun and not read_only:
        return Replay(_outcome_of(ended), [])
    inputs = run.restored_inputs()   # before main(): its RunError must not end the run
    flow_cls = loader.load_flow(run.skill_root / run.header.flow_file, run.skill_root)
    runtime = Runtime(run, effects, flow_cls, read_only)
    flow = flow_cls()
    flow._rt = runtime
    outcome = _drive(flow, runtime, inputs)
    return Replay(outcome, runtime.trace, runtime.replayed, runtime.executed)


def _drive(flow: Flow, runtime: Runtime, inputs: Any) -> Outcome:
    failure: Failure | None = None
    try:
        flow.main(codec.parse(flow.inputs, inputs))
    except Halt:
        pass
    except FlowFailed as failed:
        failure = failed.failure
    except StepFailed as error:
        failure = _failure_of(error)
    except KeyboardInterrupt:
        raise
    except BaseException as error:   # also SystemExit: any other end of main() is on the record
        failure = _crash_of(error)
    halt = runtime.halt
    if isinstance(halt, Suspend):
        return Suspended(halt.pending)
    if isinstance(halt, LimitReached):
        record = {"step": halt.path, "kind": Exit.FATAL.name, "error": "LimitReached"}
        return runtime.finish_failed(Failure(halt.reason, record=record), halt.path)
    if isinstance(halt, FailRequested):
        return runtime.finish_failed(halt.failure)
    if halt is not None:
        raise halt
    if runtime.finished is not None:
        return runtime.finished
    return runtime.finish_failed(failure or Failure("main() returned without done()"))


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
    status: Literal["recorded", "rejected", "duplicate", "dry-run"]
    detail: str = ""                # the stored value for dry-run, the finding for rejected


def answer(run: Run, name: str, raw: Any, effects: Effects, *, text: bool = False,
           dry_run: bool = False) -> Answered:
    """`flow done`: the only way an agent or human value enters the journal.
    A dry run replays read-only: it runs no command and appends nothing.
    The checks see the real answer; a finding redacts it before the cut."""
    before = replay(run, effects, read_only=dry_run)
    pending = before.outcome.pending if isinstance(before.outcome, Suspended) else ()
    target = resolve(run, pending, name)
    if not isinstance(target, Pending):
        return Answered(before, "duplicate", target)
    spec, path = target.spec, target.path
    try:
        accepted = spec.accept(raw, target.args, text=text)
    except CodecError as error:
        if dry_run:
            return Answered(before, "rejected", error.finding(run.redact))
        return _refuse(run, target, error, effects)
    except Rejected as error:
        outcome: Ok | Err = Err("Rejected", error.kind, error.reason)
        meta: dict[str, Any] = {}
    else:
        outcome = Ok(accepted.value)
        meta = {**accepted.meta, "doc_sha": spec.doc_sha(run.skill_root)}
    if dry_run:
        return Answered(before, "dry-run", json.dumps(dataclasses.asdict(outcome)))
    now = effects.now().isoformat()
    run.journal.append(path, spec.kind, spec.basis, fingerprint(spec.kind, spec, target.args),
                       now, now, outcome, {k: v for k, v in meta.items() if v is not None})
    return Answered(replay(run, effects), "recorded")


def _refuse(run: Run, target: Pending, error: CodecError, effects: Effects) -> Answered:
    """First invalid answer: show the card again. Second: the step fails."""
    now = effects.now().isoformat()
    finding = error.finding(run.redact)
    if run.journal.reject(target.path, finding, now) < 2:
        return Answered(replay(run, effects), "rejected", finding)
    spec, reason = target.spec, f"the answer was invalid twice ({error.message(run.redact)})"
    run.journal.append(
        target.path, spec.kind, spec.basis, fingerprint(spec.kind, spec, target.args), now, now,
        Err("InvalidAnswer", Exit.FIXABLE, reason))
    return Answered(replay(run, effects), "recorded")
