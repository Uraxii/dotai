"""The public object model. A flow author reads this file and no other.

Everything here is data or a thin delegate. The engine (engine.py) owns replay,
the journal and suspension. A step spec is a frozen value: it never runs itself.
"""
from __future__ import annotations

import dataclasses
import functools
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from enum import IntEnum
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, NoReturn, TypeVar
from zoneinfo import ZoneInfo

from . import codec, docs
from .codec import Branded, CodecError, JsonValue
from .docs import Doc
from .journal import Basis

if TYPE_CHECKING:
    from .engine import Runtime

__all__ = ["Branded", "Doc"]
T = TypeVar("T")
TAIL_LINES = 20
MAX_OUTPUT_CHARS = 4000    # of one Command's stdout or stderr that a Result keeps
MAX_VALUE_STDOUT_CHARS = 100_000   # stdout that a declared `returns` type is parsed from


class Exit(IntEnum):
    OK = 0
    FIXABLE = 1
    FATAL = 2
    TRANSIENT = 75

    @classmethod
    def of(cls, code: int) -> Exit:
        """Map a process exit code. A code that is not a member is FATAL."""
        return cls(code) if code in cls._value2member_map_ else cls.FATAL


@dataclass(frozen=True)
class Result:
    """What a Command produced. Stored in the journal as-is, so it is bounded.
    A Command that prints more JSON than the bound declares `returns`: the
    typed value is parsed from the full stdout."""
    exit_code: int
    json: Any                   # parsed stdout; None when it is not JSON or is over the bound
    stdout_tail: str            # last 20 lines, 4000 chars at most; all of it: logs/<seq>.log
    stderr_tail: str
    duration: float

    @property
    def kind(self) -> Exit:
        return Exit.of(self.exit_code)

    @property
    def ok(self) -> bool:
        return self.exit_code == 0

    def parse(self, tp: type[T]) -> T:
        return codec.parse(tp, self.json)


class FlowError(Exception):
    """Base. Flow code may catch any subclass. It can never catch a suspension:
    the engine stops a replay with a BaseException."""


class StepFailed(FlowError):
    def __init__(self, step_path: str, kind: Exit, result: Result | None = None,
                 reason: str = ""):
        super().__init__(f"{step_path}: {reason}")
        self.step_path, self.kind, self.result, self.reason = step_path, kind, result, reason


class Transient(StepFailed): ...
class Fixable(StepFailed): ...
class Fatal(StepFailed): ...
class Timeout(StepFailed): ...          # kind TRANSIENT
class Rejected(StepFailed): ...         # a Collect answer named a tool outside `use`
class InvalidAnswer(StepFailed): ...    # second invalid answer; a Retry does not retry it


STEP_ERRORS: dict[str, type[StepFailed]] = {cls.__name__: cls for cls in (
    StepFailed, Transient, Fixable, Fatal, Timeout, Rejected, InvalidAnswer)}
BY_EXIT: dict[Exit, type[StepFailed]] = {
    Exit.FIXABLE: Fixable, Exit.FATAL: Fatal, Exit.TRANSIENT: Transient}


@dataclass(frozen=True)
class Failure:
    reason: str
    safe_state: str = ""                         # what is true about the world now
    record: dict[str, Any] = field(default_factory=dict)


class FlowFailed(FlowError):
    """Raise it to end the run with a Failure. An `except` in the flow can
    catch it; `self.failed(...)` is the form that nothing can catch."""

    def __init__(self, failure: Failure):
        super().__init__(failure.reason)
        self.failure = failure


@dataclass(frozen=True)
class Limits:
    max_steps: int = 200       # core calls in one replay
    max_minutes: int = 60      # from the start of the run
    max_parallel: int = 1      # used when Parallel lands


@dataclass(frozen=True)
class Tool:
    name: str
    min_version: str = ""


@dataclass(frozen=True)
class Secret:
    name: str                  # environment variable; its value is redacted everywhere


@dataclass(frozen=True)
class Retry:
    """`retries` = extra attempts after the first. `until(value)` false means
    try again; `until=None` means "until the attempt raises no retryable
    StepFailed" (FIXABLE or TRANSIENT). FATAL is never retried."""
    until: Callable[[Any], bool] | None = None
    retries: int = 3
    delay: float = 0


@dataclass(frozen=True)
class Command:
    """The runner runs it. argv items may hold {name} placeholders. No shell.
    With `check=False` a non-zero exit returns a Result and `returns` is not used."""
    argv: Sequence[str]
    timeout: float = 60
    env: Mapping[str, str] | None = None
    cwd: str | None = None           # relative to the skill root; default: the skill root
    check: bool = True
    returns: Any = None              # parse stdout JSON into this type

    @property
    def value_type(self) -> Any:
        return self.returns if self.check and self.returns is not None else Result


@dataclass(frozen=True)
class Accepted:
    """A validated answer, ready for the journal."""
    value: JsonValue
    meta: Mapping[str, JsonValue] = field(default_factory=dict)   # source_tool, cite


def _section_lines(label: str, doc: Doc, args: Mapping[str, Any], skill_root: Path) -> list[str]:
    text = codec.fill(docs.load(doc, skill_root).text, args, strict=False).splitlines()
    cut = len(text) - docs.MAX_SECTION_LINES
    body = text[:docs.MAX_SECTION_LINES] + ([f"... {cut} lines cut"] if cut > 0 else [])
    return [f"{label}: {doc.label}", *(f"  {line}".rstrip() for line in body)]


class Asked:
    """A step that somebody else answers. The kinds differ only in the methods
    below, so the engine never switches on kind."""
    title: ClassVar[str]             # COLLECT, DO, DECIDE, ASK
    basis: ClassVar[Basis]
    returns: Any

    @property
    def kind(self) -> str:
        return self.title.lower()

    def card_lines(self, args: Mapping[str, Any], skill_root: Path) -> list[str]:
        """Kind-specific card body."""
        raise NotImplementedError

    def accept(self, raw: JsonValue, args: Mapping[str, Any], *, text: bool = False) -> Accepted:
        """Parse and check a raw answer. Raises CodecError when it is wrong."""
        raise NotImplementedError

    def answer_hint(self) -> str:
        """What follows `flow done <path>` on the card."""
        return "--json '<value>'"

    def doc_sha(self, skill_root: Path) -> str | None:
        return None


@dataclass(frozen=True)
class Do(Asked):
    doc: Doc
    context: Sequence[Doc] = ()      # shared reference sections shown under the instruction
    returns: Any = None              # None: the agent only marks the step done
    title = "DO"
    basis = "agent"

    def card_lines(self, args: Mapping[str, Any], skill_root: Path) -> list[str]:
        lines = _section_lines("From", self.doc, args, skill_root)
        for doc in self.context:
            lines += _section_lines("Context", doc, args, skill_root)
        return [*lines, f"Return: {codec.describe(self.returns)}"]

    def accept(self, raw: JsonValue, args: Mapping[str, Any], *, text: bool = False) -> Accepted:
        if self.returns is None and raw is not None:
            raise CodecError("", "no value (this step only needs `flow done`)", raw)
        return Accepted(codec.dump(codec.parse(self.returns, raw, text=text)))

    def answer_hint(self) -> str:
        return "" if self.returns is None else "--json '<value>'"

    def doc_sha(self, skill_root: Path) -> str | None:
        return docs.load(self.doc, skill_root).sha


@dataclass(frozen=True)
class Collect(Asked):
    """The answer is the `returns` object plus `source_tool`. When `returns`
    is not a dataclass the answer is {"value": ..., "source_tool": ...}."""
    doc: Doc
    use: Sequence[str]               # tool names; the answer's source_tool must be one
    returns: Any
    args: Mapping[str, str] | None = None     # suggested tool arguments, {name} filled
    forbid: Sequence[str] = ()
    title = "COLLECT"
    basis = "agent"

    @property
    def _wrapped(self) -> bool:
        return not dataclasses.is_dataclass(self.returns)

    def card_lines(self, args: Mapping[str, Any], skill_root: Path) -> list[str]:
        lines = _section_lines("From", self.doc, args, skill_root)
        lines.append(f"Use: {', '.join(self.use)}")
        if self.args:
            filled = (f"{k}={codec.fill(v, args)}" for k, v in self.args.items())
            lines.append(f"Suggested arguments: {', '.join(filled)}")
        if self.forbid:
            lines.append(f"Do not use: {', '.join(self.forbid)}")
        shape = codec.describe(self.returns)
        inner = f"value: {shape}" if self._wrapped else shape[1:-1]
        return [*lines, f"Return: {{{inner}, source_tool: one of Use}}"]

    def accept(self, raw: JsonValue, args: Mapping[str, Any], *, text: bool = False) -> Accepted:
        if not isinstance(raw, dict) or not isinstance(raw.get("source_tool"), str):
            raise CodecError("source_tool", f"one of {', '.join(self.use)}",
                             raw.get("source_tool") if isinstance(raw, dict) else raw)
        rest = {k: v for k, v in raw.items() if k != "source_tool"}
        if self._wrapped:
            if set(rest) != {"value"}:
                raise CodecError("", "an object with the keys value and source_tool", raw)
            rest = rest["value"]
        value = codec.dump(codec.parse(self.returns, rest, text=text))
        tool = raw["source_tool"]
        if tool not in self.use:
            raise Rejected("", Exit.FIXABLE, None,
                           f"the answer came from {tool}; this step allows only "
                           f"{', '.join(self.use)}")
        return Accepted(value, {"source_tool": tool})

    def answer_hint(self) -> str:
        return "--json '<object>'"

    def doc_sha(self, skill_root: Path) -> str | None:
        return docs.load(self.doc, skill_root).sha


def _option_lines(options: Mapping[str, str]) -> list[str]:
    return ["Options:", *(f"  {label}: {meaning}" for label, meaning in options.items())]


def _label(raw: JsonValue, key: str, options: Mapping[str, str] | None) -> str:
    """The chosen label from `"a"` or `{"<key>": "a"}`."""
    value = raw.get(key) if isinstance(raw, dict) else raw
    expected = f"one of {', '.join(options)}" if options else "text"
    if not isinstance(value, str) or (options is not None and value not in options):
        raise CodecError(key, expected, value)
    return value


@dataclass(frozen=True)
class Decide(Asked):
    question: str
    options: Mapping[str, str]       # {label: meaning}; the step returns the label
    facts: Sequence[str] = ()        # names of call arguments; the name is the fact ID
    cite: bool = False               # the answer must list fact IDs that exist
    returns = str
    title = "DECIDE"
    basis = "agent"

    def card_lines(self, args: Mapping[str, Any], skill_root: Path) -> list[str]:
        lines = [f"Question: {codec.fill(self.question, args)}"]
        if self.facts:
            lines.append("Facts:")
            lines += [f"  {name}: {codec.canonical(args[name])}" for name in self.facts]
        lines += _option_lines(self.options)
        return [*lines, "Cite: list the fact IDs that you used"] if self.cite else lines

    def accept(self, raw: JsonValue, args: Mapping[str, Any], *, text: bool = False) -> Accepted:
        label = _label(raw, "option", self.options)
        if not self.cite:
            return Accepted(label)
        cited = raw.get("cite") if isinstance(raw, dict) else None
        ok = isinstance(cited, list) and cited and all(c in self.facts for c in cited)
        if not ok:
            raise CodecError("cite", f"a list with one or more of {', '.join(self.facts)}", cited)
        return Accepted(label, {"cite": cited})

    def answer_hint(self) -> str:
        if self.cite:
            return """--json '{"option": "<label>", "cite": ["<fact id>"]}'"""
        return "option=<label>"


@dataclass(frozen=True)
class Ask(Asked):
    question: str
    options: Mapping[str, str] | None = None   # None: free text
    returns = str
    title = "ASK"
    basis = "human"

    def card_lines(self, args: Mapping[str, Any], skill_root: Path) -> list[str]:
        lines = ["Ask the user this question. Do not answer it yourself.",
                 f"Question: {codec.fill(self.question, args)}"]
        return lines + (_option_lines(self.options) if self.options else [])

    def accept(self, raw: JsonValue, args: Mapping[str, Any], *, text: bool = False) -> Accepted:
        return Accepted(_label(raw, "answer", self.options))

    def answer_hint(self) -> str:
        return "answer=<label>" if self.options else "--json '\"<the user's answer>\"'"


@dataclass(frozen=True)
class Scope:
    """What @step declared. `rollback` and `timeout` are stored, not acted on yet."""
    id: str
    retry: Retry | None = None
    irreversible: bool = False
    rollback: Callable[..., Any] | None = None
    timeout: float | None = None


def step(fn: Callable[..., T] | None = None, *, id: str | None = None,
         retry: Retry | None = None, irreversible: bool = False,
         rollback: Callable[..., Any] | None = None, timeout: float | None = None) -> Any:
    """Mark a method as a scope: its steps get the path prefix `<scope id>/`.
    The scope id is `id`, or the method name with `_` as `-`."""
    def wrap(method: Callable[..., T]) -> Callable[..., T]:
        scope = Scope(id or method.__name__.replace("_", "-"), retry, irreversible,
                      rollback, timeout)

        @functools.wraps(method)
        def scoped(self: Flow, *args: Any, **kwargs: Any) -> T:
            return self._rt.scope(scope, lambda: method(self, *args, **kwargs))
        scoped.__flow_scope__ = scope   # type: ignore[attr-defined]
        return scoped
    return wrap(fn) if fn is not None else wrap


def expect(condition: bool, reason: str) -> None:
    """Raise Fatal(reason) when the condition is false."""
    if not condition:
        raise Fatal("expect", Exit.FATAL, None, reason)


class Flow:
    id: ClassVar[str]
    version: ClassVar[str] = "0"
    trigger: ClassVar[str] = ""
    inputs: ClassVar[Any]
    output: ClassVar[Any]
    limits: ClassVar[Limits] = Limits()
    requires: ClassVar[Sequence[Tool]] = ()
    secrets: ClassVar[Sequence[Secret]] = ()
    workdir: ClassVar[str | None] = None
    writes: ClassVar[Sequence[str]] = ()

    _rt: Runtime     # set by the engine before main() runs

    def main(self, i: Any) -> Any:
        raise NotImplementedError

    # `args` fill {name} placeholders and show on the card as Inputs.
    def run(self, id: str, spec: Command, *, retry: Retry | None = None, **args: Any) -> Any:
        """Returns spec.returns parsed from stdout, or a Result when it is None."""
        return self._rt.command(id, spec, args, retry)

    def do(self, id: str, spec: Do, *, retry: Retry | None = None, **args: Any) -> Any:
        return self._rt.asked(id, spec, args, retry)

    def collect(self, id: str, spec: Collect, *, retry: Retry | None = None, **args: Any) -> Any:
        return self._rt.asked(id, spec, args, retry)

    def decide(self, id: str, spec: Decide, *, retry: Retry | None = None, **args: Any) -> str:
        return self._rt.asked(id, spec, args, retry)

    def ask(self, id: str, spec: Ask, *, retry: Retry | None = None, **args: Any) -> str:
        return self._rt.asked(id, spec, args, retry)

    def sleep(self, id: str, seconds: float) -> None:
        self._rt.sleep(id, seconds)

    def now(self, id: str, tz: str = "UTC") -> datetime:
        return self._rt.now(id).astimezone(ZoneInfo(tz))

    def note(self, id: str, text: str) -> None:
        self._rt.note(id, text)

    def done(self, output: T) -> T:
        """Terminal. Journals `$done`. Use as `return self.done(...)`."""
        return self._rt.finish_done(output)

    def failed(self, failure: Failure) -> NoReturn:
        """Terminal. Stops the flow; the engine journals `$failed`. No `except`
        in the flow can catch the stop, and a later done() cannot replace it."""
        self._rt.fail(failure)
