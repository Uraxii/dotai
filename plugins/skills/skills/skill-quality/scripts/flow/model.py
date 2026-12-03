"""The public object model. A flow author reads this file and no other.

Everything here is data or a thin delegate. The engine (engine.py) owns replay,
the journal and suspension. A step spec is a frozen value: it never runs itself.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import IntEnum
from pathlib import Path
from typing import TYPE_CHECKING, Any, ClassVar, NoReturn, TypeVar

from . import codec, docs
from .codec import Branded, CodecError, JsonValue
from .docs import Doc
from .journal import Basis

if TYPE_CHECKING:
    from .engine import Runtime

__all__ = ["Branded", "Doc"]
T = TypeVar("T")


class Exit(IntEnum):
    OK = 0
    FIXABLE = 1
    FATAL = 2

    @classmethod
    def of(cls, code: int) -> Exit:
        """Map a process exit code. A code that is not a member is FATAL."""
        return cls(code) if code in cls._value2member_map_ else cls.FATAL


@dataclass(frozen=True)
class Result:
    """What a Command produced. Stored in the journal as-is."""
    exit_code: int
    json: Any                   # parsed stdout; None when it is not JSON
    stdout: str
    stderr: str
    duration: float

    @property
    def kind(self) -> Exit:
        return Exit.of(self.exit_code)


class FlowError(Exception):
    """Base. Flow code may catch any subclass. It does not catch a suspension:
    the engine stops a replay with a BaseException."""


class StepFailed(FlowError):
    def __init__(self, step_path: str, kind: Exit, result: Result | None = None,
                 reason: str = ""):
        super().__init__(f"{step_path}: {reason}")
        self.step_path, self.kind, self.result, self.reason = step_path, kind, result, reason


class Fixable(StepFailed): ...
class Fatal(StepFailed): ...
class InvalidAnswer(StepFailed): ...    # the second invalid answer for one step


STEP_ERRORS: dict[str, type[StepFailed]] = {cls.__name__: cls for cls in (
    StepFailed, Fixable, Fatal, InvalidAnswer)}
BY_EXIT: dict[Exit, type[StepFailed]] = {Exit.FIXABLE: Fixable, Exit.FATAL: Fatal}


@dataclass(frozen=True)
class Failure:
    reason: str
    safe_state: str = ""                         # what is true about the world now
    record: dict[str, Any] = field(default_factory=dict)


class FlowFailed(FlowError):
    """Raise it, or call `self.failed(...)`, to end the run with a Failure."""

    def __init__(self, failure: Failure):
        super().__init__(failure.reason)
        self.failure = failure


@dataclass(frozen=True)
class Command:
    """The runner runs it. argv items may hold {name} placeholders. No shell.
    With `check=False` a non-zero exit returns a Result and `returns` is not used."""
    argv: Sequence[str]
    timeout: float = 60
    check: bool = True
    returns: Any = None              # parse stdout JSON into this type

    @property
    def value_type(self) -> Any:
        return self.returns if self.check and self.returns is not None else Result


def _section_lines(label: str, doc: Doc, args: Mapping[str, Any], skill_root: Path) -> list[str]:
    text = codec.fill(docs.load(doc, skill_root), args, strict=False).splitlines()
    return [f"{label}: {doc.label}", *(f"  {line}".rstrip() for line in text)]


class Asked:
    """A step that somebody else answers. The kinds differ only in the methods
    below, so the engine never switches on kind."""
    title: ClassVar[str]             # DO, ASK
    basis: ClassVar[Basis]
    returns: Any

    @property
    def kind(self) -> str:
        return self.title.lower()

    def card_lines(self, args: Mapping[str, Any], skill_root: Path) -> list[str]:
        """Kind-specific card body."""
        raise NotImplementedError

    def accept(self, raw: JsonValue, args: Mapping[str, Any], *, text: bool = False) -> JsonValue:
        """Parse and check a raw answer into its journal value. Raises
        CodecError when it is wrong."""
        raise NotImplementedError

    def answer_hint(self) -> str:
        """What follows `flow done <path>` on the card."""
        return "--json '<value>'"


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

    def accept(self, raw: JsonValue, args: Mapping[str, Any], *, text: bool = False) -> JsonValue:
        if self.returns is None and raw is not None:
            raise CodecError("", "no value (this step only needs `flow done`)", raw)
        return codec.dump(codec.parse(self.returns, raw, text=text))

    def answer_hint(self) -> str:
        return "" if self.returns is None else "--json '<value>'"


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

    def accept(self, raw: JsonValue, args: Mapping[str, Any], *, text: bool = False) -> JsonValue:
        return _label(raw, "answer", self.options)

    def answer_hint(self) -> str:
        return "answer=<label>" if self.options else "--json '\"<the user's answer>\"'"


class Flow:
    id: ClassVar[str]
    inputs: ClassVar[Any]
    output: ClassVar[Any]

    _rt: Runtime     # set by the engine before main() runs

    def main(self, i: Any) -> Any:
        raise NotImplementedError

    # `args` fill {name} placeholders and show on the card as Inputs.
    # The same id again (a `for` loop) gets the path `<id>#2`, `<id>#3`.
    def run(self, id: str, spec: Command, **args: Any) -> Any:
        """Returns spec.returns parsed from stdout, or a Result when it is None."""
        return self._rt.command(id, spec, args)

    def do(self, id: str, spec: Do, **args: Any) -> Any:
        return self._rt.asked(id, spec, args)

    def ask(self, id: str, spec: Ask, **args: Any) -> str:
        return self._rt.asked(id, spec, args)

    def done(self, output: T) -> T:
        """Terminal. Journals `$done`. Use as `return self.done(...)`."""
        return self._rt.finish_done(output)

    def failed(self, failure: Failure) -> NoReturn:
        """Terminal. Raises FlowFailed; the engine journals `$failed`."""
        raise FlowFailed(failure)
