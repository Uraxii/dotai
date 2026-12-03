"""Cards: the text an agent reads. Pure text from a Pending, a Visit or a
final outcome. The CLI prints it on stdout. A stored value comes redacted; a
value from the replay (arguments, a prior failure) is redacted here."""
from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from . import codec, loader
from .engine import Done, Failed, Pending, Visit
from .journal import Entry, Ok, Run, step_name
from .model import Asked, Command, StepFailed

MAX_DETAIL_LINES = 10
MAX_STEPS_LISTED = 30
MAX_VALUE_CHARS = 120


def _indent(text: str, limit: int = MAX_DETAIL_LINES) -> list[str]:
    return [f"  {line}".rstrip() for line in text.splitlines()[-limit:]]


def _shown(args: Mapping[str, Any], run: Run) -> dict[str, Any]:
    """The arguments as a card shows them. A value with a secret in it becomes
    its JSON form with each secret redacted; other values stay as they are."""
    shown = {}
    for name, value in args.items():
        dumped = codec.dump(value)
        clean = codec.map_strings(dumped, run.redact)
        shown[name] = value if clean == dumped else clean
    return shown


def _inputs(args: Mapping[str, Any]) -> list[str]:
    shown = (f"{name}={value if isinstance(value, str) else codec.canonical(value)}"
             for name, value in args.items())
    return [f"Inputs: {', '.join(shown)}"] if args else []


def _position(run: Run, path: str) -> str:
    """`step 2 of 3`: the place of the step's call in the flow file."""
    ids = loader.site_ids(run.skill_root / run.header.flow_file)
    bare = step_name(path).split("#")[0]
    return f"step {ids.index(bare) + 1} of {len(ids)}" if bare in ids else f"{len(ids)} steps"


def _prior(failure: StepFailed, run: Run) -> list[str]:
    result = failure.result
    detail = (result.stderr_tail or result.stdout_tail) if result else ""
    return [f"Previous attempt failed: {failure.step_path}: {run.redact(failure.reason)}",
            *_indent(run.redact(detail))]


def step_card(pending: Pending, run: Run) -> str:
    """Lines in brackets appear only when they apply:

        COLLECT find-app (critical-vulns, step 1 of 3[, attempt 2 of 2])
        [Path: map-repo/attempt-2/find-app]
        Inputs: repo=github.com/acme/billing-api
        [Previous attempt failed: <path>: <reason>, then its output tail]
        [Your last answer was invalid. This is the last try. Then the finding]
        <the spec's own lines>
        Answer with: flow done <path> <how>
    """
    spec, name, args = pending.spec, pending.name, _shown(pending.args, run)
    attempt = f", attempt {pending.attempt[0]} of {pending.attempt[1]}" if pending.attempt else ""
    lines = [f"{spec.title} {name} ({run.header.flow_id}, {_position(run, pending.path)}{attempt})"]
    if pending.path != name:
        lines.append(f"Path: {pending.path}")
    lines += _inputs(args)
    if pending.prior_failure is not None:
        lines += _prior(pending.prior_failure, run)
    if pending.rejected is not None:
        lines += ["Your last answer was invalid. This is the last try.",
                  *_indent(pending.rejected)]
    lines += spec.card_lines(args, run.skill_root)
    lines.append(f"Answer with: flow done {pending.path} {spec.answer_hint()}".rstrip())
    return "\n".join(lines)


def done_card(done: Done, flow_id: str) -> str:
    return f"DONE {flow_id}\n{json.dumps(done.output)}"


def _ran(entry: Entry) -> str:
    if entry.basis != "rule":
        how = entry.basis
    else:
        how = "ok" if isinstance(entry.outcome, Ok) else entry.outcome.type.lower()
    return f"{entry.path} ({how})"


def failed_card(failed: Failed, run: Run) -> str:
    """Facts only: the reason, the steps that ran, where the record is. It
    says nothing about the state of the world unless the flow author did."""
    failure = failed.failure
    lines = [f"FAILED {run.header.flow_id}", f"Reason: {failure.reason}",
             *_indent(str(failure.record.get("detail", "")))]
    if failure.safe_state:
        lines.append(f"Safe state: {failure.safe_state}")
    ran = [_ran(entry) for entry in run.journal.entries.values() if entry.kind != "failed"]
    earlier = len(ran) - MAX_STEPS_LISTED
    listed = ([f"... {earlier} earlier"] if earlier > 0 else []) + ran[-MAX_STEPS_LISTED:]
    lines.append(f"Steps that ran: {', '.join(listed) or 'none'}")
    lines.append(f"Record: {os.path.relpath(run.dir)}")
    lines.append("Next: stop. Do not retry. Report the reason to the user.")
    return "\n".join(lines)


def value_text(entry: Entry) -> str:
    """One bounded line for an entry's outcome."""
    text = (json.dumps(entry.outcome.value) if isinstance(entry.outcome, Ok)
            else f"{entry.outcome.type}: {entry.outcome.reason}")
    return codec.clip(text, MAX_VALUE_CHARS)


def vars_table(run: Run) -> str:
    """`flow vars`: one line per journal entry, in order."""
    rows = [(e.path, e.kind, e.basis, value_text(e)) for e in run.journal.entries.values()]
    widths = [max((len(row[n]) for row in rows), default=0) for n in range(3)]
    return "\n".join("  ".join([*(cell.ljust(width) for cell, width in zip(row, widths)), row[3]])
                     for row in rows)


def visit_card(visit: Visit, run: Run) -> str:
    """`flow step`: what one step was given and what it produced."""
    spec, args = visit.spec, _shown(visit.args, run)
    title = spec.title if isinstance(spec, Asked) else visit.kind.upper()
    lines = [f"{title} {step_name(visit.path)} ({run.header.flow_id})", f"Path: {visit.path}",
             *_inputs(args)]
    if isinstance(spec, Asked):
        lines += spec.card_lines(args, run.skill_root)
    elif isinstance(spec, Command):
        argv = [codec.fill(item, args) for item in spec.argv]
        lines.append(f"Argv: {json.dumps(argv)}")
    entry = visit.entry
    lines.append(f"Outcome: {value_text(entry) if entry else 'none yet'}")
    if entry and "log" in entry.meta:
        lines.append(f"Log: {Path(os.path.relpath(run.dir)) / entry.meta['log']}")
    return "\n".join(lines)
