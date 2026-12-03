"""Command line. Thin: parse arguments, call the engine, print, exit.

Exit codes, the same for every command:
  0  it worked: a step card, DONE, or the requested data is on stdout
  1  the caller can fix it: an invalid answer (the card is printed again)
  2  stop: usage error, missing run, changed flow source, diverged replay,
     missing tool, or the run ended FAILED
stdout carries cards and data. stderr carries progress lines (`# ...`) and
error messages.
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from . import card, codec, engine, journal, loader
from .docs import DocError
from .effects import LiveEffects
from .engine import Done, Replay, ReplayDiverged, Suspended, UsageError
from .journal import Run, RunError

SKILL_ROOT = Path(__file__).resolve().parent.parent.parent   # <skill>/scripts/flow/cli.py
MAX_LINES = 200            # every command cuts its output here
MAX_LINE_CHARS = 4000


def bounded(text: str) -> str:
    lines = [codec.clip(line, MAX_LINE_CHARS) for line in text.splitlines()]
    cut = len(lines) - MAX_LINES
    return "\n".join(lines[:MAX_LINES] + ([f"... {cut} lines cut"] if cut > 0 else []))


def emit(text: str) -> None:
    """Print data on stdout, bounded."""
    print(bounded(text))


def problem(message: str, fix: str) -> int:
    print(bounded(f"FAIL  {message}\n      fix: {fix}"), file=sys.stderr)
    return 2


def _pairs(items: Sequence[str]) -> dict[str, str]:
    for item in items:
        if "=" not in item:
            raise UsageError(f"`{item}` is not name=value",
                             "write each value as name=value, or pass one --json value")
    return dict(item.split("=", 1) for item in items)


def _raw_value(items: Sequence[str], as_json: str | None) -> tuple[Any, bool]:
    """The value from `k=v ...` or `--json`, and whether it is text to convert."""
    if as_json is not None and items:
        raise UsageError("both --json and name=value were given", "pass one of them")
    if as_json is None:
        return (_pairs(items), True) if items else (None, False)
    try:
        return json.loads(as_json), False
    except ValueError as error:
        raise UsageError(f"--json is not valid JSON ({error})",
                         "pass one JSON value in single quotes") from None


def _report(run: Run, replayed: Replay) -> int:
    """Print the card for the outcome. A failed run exits 2: it is over."""
    LiveEffects().say(f"replayed {replayed.replayed}, executed {replayed.executed}")
    outcome = replayed.outcome
    if isinstance(outcome, Suspended):
        for pending in outcome.pending:
            emit(card.step_card(pending, run))
        return 0
    if isinstance(outcome, Done):
        emit(card.done_card(outcome, run.header.flow_id))
        return 0
    emit(card.failed_card(outcome, run))
    return 2


def _open(args: argparse.Namespace) -> Run:
    """The run that the command names."""
    return journal.open_run(args.run, args.skill, journal.flow_root())


def _skill(args: argparse.Namespace) -> Path:
    return args.skill or SKILL_ROOT


def cmd_start(args: argparse.Namespace) -> int:
    skill, say = _skill(args), LiveEffects().say
    file = loader.find_flow(skill, args.flow)
    flow_cls = loader.load_flow(file, skill)
    raw, text = _raw_value(args.set, args.json)
    try:
        inputs = codec.parse(flow_cls.inputs, raw or {}, text=text)
    except codec.CodecError as error:
        return problem(f"input {error.message()}", "pass each input as --set name=value")
    if args.dry_run:
        emit(f"would start {flow_cls.id} with {json.dumps(codec.dump(inputs))}")
        return 0
    run_id = engine.start(flow_cls, file, inputs, skill, journal.flow_root(),
                          LiveEffects()).header.run_id
    say(f"run {run_id}")
    args.run = run_id
    return cmd_next(args)


def cmd_next(args: argparse.Namespace) -> int:
    run = _open(args)
    return _report(run, engine.replay(run, LiveEffects()))


def cmd_done(args: argparse.Namespace) -> int:
    raw, text = _raw_value(args.values, args.json)
    return _answer(_open(args), args, raw, text)


def _answer(run: Run, args: argparse.Namespace, raw: Any, text: bool) -> int:
    answered = engine.answer(run, args.path, raw, LiveEffects(), text=text,
                             dry_run=args.dry_run)
    if answered.status == "dry-run":
        emit(f"would record {args.path}: {answered.detail}")
        return 0
    if answered.status == "rejected" and args.dry_run:
        emit(answered.detail)
        return 1
    if answered.status == "duplicate":
        LiveEffects().say(f"{answered.detail} already has an answer; nothing was recorded")
    code = _report(run, answered.replay)
    return 1 if answered.status == "rejected" else code


def cmd_vars(args: argparse.Namespace) -> int:
    emit(card.vars_table(_open(args)))
    return 0


def cmd_step(args: argparse.Namespace) -> int:
    return _step(_open(args), args.path)


def _step(run: Run, name: str) -> int:
    trace = engine.replay(run, LiveEffects(), read_only=True).trace
    found = [visit for visit in trace if name in (visit.path, journal.step_name(visit.path))]
    if not found:
        seen = ", ".join(visit.path for visit in trace) or "none"
        raise UsageError(f"the run has not reached a step `{name}` (reached: {seen})",
                         "name one of the reached steps")
    emit("\n\n".join(card.visit_card(visit, run) for visit in found))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="flow", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Walk a runbook flow one bounded step at a time.",
        epilog="\n\n".join((__doc__ or "").split("\n\n")[1:]))
    parser.add_argument("--skill", type=lambda text: Path(text).resolve(),
                        help="skill root (default: the skill of the run, or for a command "
                             "without a run, the skill that holds this runner)")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")

    def add(name: str, handler: Any, text: str, run: bool = False) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=text, description=text)
        sub.set_defaults(handler=handler)
        if run:
            sub.add_argument("--run", metavar="ID", help="run id (default: the current run)")
        return sub

    start = add("start", cmd_start, "start a run of a flow and print its first card")
    start.add_argument("flow", help="flow id, or a path to a flow file")
    start.add_argument("--set", action="append", default=[], metavar="NAME=VALUE",
                       help="one input field; repeat for each field")
    start.add_argument("--json", metavar="OBJECT", help="all inputs as one JSON object")
    start.add_argument("--dry-run", action="store_true", help="check the inputs; start nothing")
    add("next", cmd_next, "print the card of the step that waits; run what can run", run=True)
    done = add("done", cmd_done, "record the answer for a waiting step, then go on", run=True)
    done.add_argument("path", help="the step path or id from the card")
    done.add_argument("values", nargs="*", metavar="NAME=VALUE", help="the answer as fields")
    done.add_argument("--json", metavar="VALUE", help="the answer as one JSON value")
    done.add_argument("--dry-run", action="store_true", help="check the answer; record nothing")
    step = add("step", cmd_step, "show what one reached step was given and produced", run=True)
    step.add_argument("path", help="a step path or id")
    add("vars", cmd_vars, "list every recorded value of the run", run=True)
    return parser


def main(argv: Sequence[str]) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except (RunError, UsageError) as error:
        return problem(str(error), error.fix)
    except (loader.FlowNotFound, DocError) as error:
        return problem(str(error), "check the flow id and the files in the skill")
    except ReplayDiverged as error:
        return problem(f"replay diverged: {error}",
                       "start a new run with `flow start`; this run cannot continue")
    except Exception as error:   # the CLI boundary: an internal error must exit 2, not 1
        print(traceback.format_exc(), file=sys.stderr, end="")
        return problem(f"flow stopped on an internal error: {type(error).__name__}: {error}",
                       "report this error with the traceback above")
