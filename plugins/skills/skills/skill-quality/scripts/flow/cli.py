"""Command line. Thin: parse arguments, call the engine, print, exit.

Exit codes, the same for every command:
  0  it worked: a step card, DONE, or the requested data is on stdout
  1  the caller can fix it: an invalid answer (the card is printed again),
     or FAIL lines from validate or test
  2  stop: usage error, missing run, changed flow source, diverged replay,
     missing tool, or the run ended FAILED
  130  interrupted (Ctrl-C); the run stays open for `flow next`
stdout carries cards and data. stderr carries progress lines (`# ...`) and
error messages.
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from . import card, codec, engine, journal, loader, show, testing, validate
from .docs import DocError
from .effects import LiveEffects
from .engine import Done, Replay, ReplayDiverged, Suspended, UsageError
from .journal import Run, RunError

SKILL_ROOT = Path(__file__).resolve().parent.parent.parent   # <skill>/scripts/flow/cli.py
MAX_LINES = 200            # every command cuts its output here
MAX_LINE_CHARS = 4000
EXIT_INTERRUPTED = 130     # 128 + SIGINT, as a shell reports Ctrl-C


def bounded(text: str) -> str:
    lines = [codec.clip(line, MAX_LINE_CHARS) for line in text.splitlines()]
    cut = len(lines) - MAX_LINES
    return "\n".join(lines[:MAX_LINES] + ([f"... {cut} lines cut"] if cut > 0 else []))


def emit(text: str) -> None:
    """Print data on stdout, bounded. Each value in it comes redacted, so a
    card shows each step path whole."""
    print(bounded(text))


def problem(message: str, fix: str, redact: journal.Redact = str) -> int:
    print(bounded(redact(f"FAIL  {message}\n      fix: {fix}")), file=sys.stderr)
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


@contextmanager
def _open(args: argparse.Namespace, *, write: bool) -> Iterator[Run]:
    """The run that the command names, locked for the block. `args.redact`
    becomes the run's filter, so an error after this point is redacted too."""
    with journal.opened(args.run, args.skill, journal.flow_root(), write=write) as run:
        args.redact = run.redact
        if run.journal.repaired:
            LiveEffects().say("cut a torn last line from the journal")
        yield run


def _skill(args: argparse.Namespace) -> Path:
    return args.skill or SKILL_ROOT


def _findings(files: Sequence[Path], skill_root: Path, *, warnings: bool) -> tuple[int, int]:
    """Print the findings: all of them, or none unless one is a FAIL. Returns
    the count of FAIL and of WARN lines."""
    found = [finding for file in files for finding in validate.validate(file, skill_root)]
    fails = sum(finding.level == "FAIL" for finding in found)
    if found and (fails or warnings):
        emit("\n".join(finding.render() for finding in found))
    return fails, len(found) - fails


def cmd_validate(args: argparse.Namespace) -> int:
    skill = _skill(args)
    files = ([loader.find_flow(skill, args.flow)] if args.flow
             else sorted(set(loader.flow_ids(skill).values())))
    if not files:
        raise UsageError(f"no flow in {skill / 'flows'}", "name a flow id or a flow file")
    fails, warns = _findings(files, skill, warnings=True)
    print(f"flow validate: {fails} failed, {warns} warnings", file=sys.stderr)
    return 1 if fails else 0


def cmd_show(args: argparse.Namespace) -> int:
    skill = _skill(args)
    file = loader.find_flow(skill, args.flow)
    if _findings([file], skill, warnings=False)[0]:
        return 1
    src = validate.read(file, skill)
    assert isinstance(src, validate.FlowSource)
    emit(show.tree(src, loader.load_flow(file, skill)))
    return 0


def cmd_start(args: argparse.Namespace) -> int:
    skill, say = _skill(args), LiveEffects().say
    file = loader.find_flow(skill, args.flow)
    if _findings([file], skill, warnings=False)[0]:
        return problem(f"{args.flow} has FAIL lines; a run cannot start",
                       f"fix each FAIL line, then check with `flow validate {args.flow}`")
    flow_cls = loader.load_flow(file, skill)
    args.redact = journal.secret_filter([secret.name for secret in flow_cls.secrets])
    raw, text = _raw_value(args.set, args.json)
    try:
        inputs = codec.parse(flow_cls.inputs, raw or {}, text=text)
    except codec.CodecError as error:
        return problem(f"input {error.message(args.redact)}",
                       "pass each input as --set name=value", args.redact)
    if args.dry_run:
        emit(f"would start {flow_cls.id} with {args.redact(json.dumps(codec.dump(inputs)))}")
        return 0
    root = journal.flow_root()
    try:
        left = journal.waiting_run(root)
        state = f"run {left} still waits for an answer"
    except journal.RunBusy as busy:
        left, state = busy.run_id, f"another flow command still works on run {busy.run_id}"
    run_id = engine.start(flow_cls, file, inputs, skill, root, LiveEffects()).header.run_id
    say(f"run {run_id}")
    if left is not None:
        say(f"warning: {state}; `flow next --run {left}` goes back to it")
    args.run = run_id
    return cmd_next(args)


def cmd_next(args: argparse.Namespace) -> int:
    with _open(args, write=True) as run:
        return _report(run, engine.replay(run, LiveEffects()))


def cmd_done(args: argparse.Namespace) -> int:
    raw, text = _raw_value(args.values, args.json)
    with _open(args, write=not args.dry_run) as run:
        return _answer(run, args, raw, text)


def _answer(run: Run, args: argparse.Namespace, raw: Any, text: bool) -> int:
    answered = engine.answer(run, args.path, raw, LiveEffects(), text=text,
                             dry_run=args.dry_run)
    if answered.status == "dry-run":
        emit(f"would record {args.path}: {run.redact(answered.detail)}")
        return 0
    if answered.status == "rejected" and args.dry_run:
        emit(answered.detail)
        return 1
    if answered.status == "duplicate":
        LiveEffects().say(f"{answered.detail} already has an answer; nothing was recorded")
    code = _report(run, answered.replay)
    return 1 if answered.status == "rejected" else code


def cmd_vars(args: argparse.Namespace) -> int:
    with _open(args, write=False) as run:
        emit(card.vars_table(run))
    return 0


def cmd_step(args: argparse.Namespace) -> int:
    with _open(args, write=False) as run:
        return _step(run, args.path)


def _step(run: Run, name: str) -> int:
    trace = engine.replay(run, LiveEffects(), read_only=True).trace
    found = [visit for visit in trace if name in (visit.path, journal.step_name(visit.path))]
    if not found:
        seen = ", ".join(visit.path for visit in trace) or "none"
        raise UsageError(f"the run has not reached a step `{name}` (reached: {seen})",
                         "name one of the reached steps")
    emit("\n\n".join(card.visit_card(visit, run) for visit in found))
    return 0


def cmd_test(args: argparse.Namespace) -> int:
    skill = _skill(args)
    file = loader.find_flow(skill, args.flow)
    flow_id = loader.load_flow(file, skill).id
    cases = ([Path(args.case)] if args.case
             else sorted((skill / "flows" / "tests" / flow_id).glob("*.json")))
    if not cases:
        raise UsageError(f"no test cases in flows/tests/{flow_id}/",
                         "add one JSON case file, or pass --case FILE")
    lines = testing.run_cases(file, cases, skill)
    emit("\n".join(lines))
    return 1 if any(line.startswith("FAIL") for line in lines) else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="flow", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Walk a runbook flow one bounded step at a time.",
        epilog="\n\n".join((__doc__ or "").split("\n\n")[1:]))
    parser.add_argument("--skill", type=lambda text: Path(text).resolve(),
                        help="skill root (default: the skill of the run, or for a command "
                             "without a run, the skill that holds this runner)")
    parser.set_defaults(redact=str)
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
    check = add("validate", cmd_validate, "check flow files against the flow rules")
    check.add_argument("flow", nargs="?", help="flow id or flow file (default: every flow)")
    tree = add("show", cmd_show, "print the static tree of a flow")
    tree.add_argument("flow", help="flow id, or a path to a flow file")
    tree.add_argument("--tree", action="store_true", help="the tree form (the default)")
    test = add("test", cmd_test, "run a flow's test cases with fake answers and exits")
    test.add_argument("flow", help="flow id, or a path to a flow file")
    test.add_argument("--case", metavar="FILE", help="one case file (default: all cases)")
    return parser


def main(argv: Sequence[str]) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.handler(args)
    except (RunError, UsageError) as error:
        return problem(str(error), error.fix, args.redact)
    except (loader.FlowNotFound, DocError) as error:
        return problem(str(error), "check the flow id and the files in the skill", args.redact)
    except KeyboardInterrupt:
        problem("flow was interrupted; the run is still open",
                "run `flow next` to go on with the run")
        return EXIT_INTERRUPTED
    except ReplayDiverged as error:
        return problem(f"replay diverged: {error}",
                       "start a new run with `flow start`; this run cannot continue", args.redact)
    except Exception as error:   # the CLI boundary: an internal error must exit 2, not 1
        print(args.redact(traceback.format_exc()), file=sys.stderr, end="")
        return problem(f"flow stopped on an internal error: {type(error).__name__}: {error}",
                       "report this error with the traceback above", args.redact)
