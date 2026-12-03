# Handoff: practice the runbook shape on a real playbook

## Objective

Continue the plan `.ai/plans/skill-quality-scripts-and-flows.md`. This
handoff replaces `skill-quality-runner-simplify.md` as the entry point
(read that file only for history and the earlier try-it steps).

A runbook gets the right context into the agent at the right step, checks
the input and output of each step, and lets Python control the path. The
user's words: "I just want to inject context. The agent can be told to run
cli commands and stuff through the injected context." and "runbooks define
control flow and loops". Runbooks may contain runbooks.

## Next-session focus (user's words)

"Before we implement, let's run through an actual playbook and agree on a
shape and make sure that what we design is what I want. So let's practice
by converting a playbook into one of these, and I can tell you whether or
not it looks good or not."

## What to do

1. Ask the user to upload the playbook zip again (`reviewed-playbooks.zip`,
   10 field playbooks plus 3 `shared/` files). The earlier copy was in a
   scratchpad and is gone. Do not commit the playbooks: they are the
   user's real-world files.
2. Convert one playbook to the proposed shape, on paper only: one Python
   file with `Step` objects and a `Runbook` class, plus the Markdown it
   loads. Do not change the runner. Suggested first playbook:
   `pci-relevance` (richest decision tree; `data-classification` depends
   on it). `source-location` is the easy warm-up. Let the user pick.
3. Show the user the file. Ask the user what to change. Iterate until the
   user says the shape is right. Keep each round short.
4. Only then record the agreed shape in the plan (section "Proposed
   redesign: steps and nested runbooks") and implement it.

## Proposed shape (not agreed yet)

The plan section "Proposed redesign: steps and nested runbooks" has it.
In short:

- `Step(id, instruction, input, output, context=())` is data, no code.
  `instruction` is a string or a `Doc` section. `input` is a dataclass,
  checked before the card shows; its fields show as Inputs and fill
  `{placeholders}`. `output` is the allowed answer type (`Literal`,
  dataclass, list, Optional, `Branded`). A wrong answer gets one retry,
  then the run stops with the reason. `context` is extra `Doc` files for
  this step only.
- `Runbook` (renamed from `Flow`): `run(self, i)` is plain Python. It calls
  `self.step(STEP, value)` and `self.runbook(Child, value)`. A child's steps
  get a path prefix (`internet-exposure/ox-tag`).
- Removed in the plan: `Command`, `Ask`, exit codes, the effects layer,
  `Failure.safe_state`. The agent runs CLI commands when a step's
  instruction tells it to.
- What an agent found about the real playbooks (one Backstage catalog
  field each; read-only judgement; decision trees; "unknown" values;
  evidence, gaps and conflicts in the output; `depends_on` between
  playbooks; app-id generates a random UUID, which must not happen in
  replayed Python): all fit this shape.

## State (2026-12-03)

- Branch `claude/nifty-allen-l3xggo`, pushed, tree clean. HEAD `7de12e1`
  plus this handoff.
- The runner in the repo is the second cut (`Command`, `Do`, `Ask`; 1,417
  lines; 44 tests pass). The redesign is not implemented. An agent started
  it; the user stopped it before it changed any file.
- The old branch `claude/dotai-skill-quality-docs-mcplih` still exists
  with a wrong trailer. Deleting it was refused (403, then auto mode). The
  user can delete it on GitHub.

## Tasks

- Done: tasks 1 to 3 of the plan; task 4 runner, cut to core twice.
- Current: agree on the step and runbook shape by converting one real
  playbook (this handoff).
- Next: implement the agreed shape; then task 5 (small runbook guidance).
- Cut by the user: lint integration (task 6), `runbook-builder` helper
  skill (task 7), further agent trials, diagrams.

## Binding constraints

- The user is frustrated by overbuilding. Add nothing the user did not ask
  for. When in doubt, delete. Ponytail ultra: push back on any part the
  need does not justify.
- Flow authors and callers are trusted. Security, crash recovery and
  protection against a bad author are not goals.
- No `ocr` review for this branch (user decision).
- Main thread (Zakia) edits only prose; code edits go to
  `pstack:poteto-agent`. Reviews by fresh agents only. Use `opus`, never
  `fable`.
- Reply in ASD-STE100. The user wants progress, not questions; but this
  session is a design review, so show the draft and wait for the user's
  verdict.
- Commit trailers, verbatim, and no model names elsewhere:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and the
  `Claude-Session:` line the session gives.
- Do not edit `README.md` by hand. `metadata.version` stays 1.4.0. No PR
  unless the user asks.

## Suggested skills

- `pstack:poteto-mode`: load first.
- `pstack:principle-model-the-domain`, `pstack:principle-type-system-discipline`:
  the step input and output types.
- `pstack:principle-laziness-protocol`: keep the shape small.
- `asd-ste100:asd-ste100`, `pstack:unslop`: replies and plan edits.
