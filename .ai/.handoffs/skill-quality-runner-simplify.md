# Handoff: simplify the flow runner to its core

## Objective

Continue the plan `.ai/plans/skill-quality-scripts-and-flows.md` (read
"Objective", "Tasks", "Flow-runner design" and the "Decision log"). This
handoff replaces `skill-quality-runner-round2.md` as the entry point.

## Next-session focus (user's words)

"Yes, simplify it to that. We are starting small."

"That" is this goal, which the user agreed to:

> A runbook lets a person write a playbook as a small Python flow that
> controls the path: order of steps, conditions, loops, variables between
> steps. The agent never decides what comes next; it does one bounded step
> at a time. A script step runs a command. An agent step gives one
> instruction and its context, then waits for an answer. The runner gives
> each step structured inputs, expects a typed output, and validates it
> before the next step uses it. A wrong answer gets one retry, then the run
> stops with a clear reason. The goal is not security, crash recovery, or
> protection against a bad author.

The user's own summary: "It is flow control with input and output
structuring + validation."

## What to do

1. Keep the existing code (user: "keep what we have"). Do not rewrite from
   scratch, and do not run an arena or a multi-model panel. One architect,
   then implementation.
2. Strip the runner (`plugins/skills/skills/skill-quality/scripts/flow/`,
   about 3,000 lines) down to: flow control, typed inputs and outputs,
   validation of outputs, step cards with Markdown context, and the CLI the
   agent needs to move through a run. Keep the minimum state that lets
   `flow done` record an answer and the run go on.
3. Remove unless the core above needs it. The user did not approve these;
   most came from an agent arena or from review rounds:
   - secrets and redaction (user decision: remove; scripts read their own
     secrets from the environment)
   - write-ahead intent records and the crash-rerun notice
   - the `begin` record that fails closed for irreversible steps
   - file locking (writer and reader locks), busy-run warning
   - flow-file and Markdown hash checks; replay fingerprints and "replay
     diverged"
   - output byte caps and the 100,000-character value limit
   - Ctrl-C exit 130 handling; `exit()`/`SystemExit` capture and its
     validator rule; the `failed()` latch
   - `done --dry-run`; the argv leading-`-` check; skill root stored in the
     run header
   - validator rules that exist only for the items above
   Ask the user only if a removal would break the core goal.
4. Delete the tests of removed features. Keep behavior tests of the core.
5. Rewrite the plan's "Flow-runner design" section and decision log to
   match: record "simplified to core (user decision, 2026-12-03)" and drop
   or mark the arena and hardening entries as removed.

## State (paused 2026-12-03)

- Branch `claude/dotai-skill-quality-docs-mcplih`, pushed. The cut is in
  five commits after `6c48d4f`: `f809897` (secrets), `63aa312` (author
  tools: `validate.py`, `testing.py`, `show.py`), `c922cba` (crash
  recovery, locks), `63005d2` (replay checks, caps, guards), `71c7619`
  (API trim). Tree clean.
- Runner: 3,043 lines before, 1,710 now (`engine.py` 596 to 400). Tests:
  1,925 lines before, 998 now. 53 runner tests pass.
- Not done yet:
  - The agent was stopped as it began a further `engine.py` cut. Read
    `engine.py`, `effects.py`, `docs.py` and `journal.py` once more against
    the core goal. Cut only what the core does not need.
  - Step 5: the plan's "Flow-runner design" and decision log are not
    changed yet.
  - Not run yet: `run-hook-tests.sh`, `lint-skills.sh`, the try-it steps.
    The try-it steps may no longer need `OX_API_KEY`.
  - No fresh-agent review of the cut yet.
  - SKILL.md and references may still name removed features (`validate`,
    `testing`, secrets). Check with grep.
- Tasks 1, 2, 3 of the plan: done. Task 4: runner exists, now being cut
  down. Tasks 5, 6, 7 (guidance, `runbook-builder` helper skill): not
  started. Do them only after the runner is simple and the user has tried
  it.
- Try-it steps for the user (they worked on `5d6c9d6`; check them again
  after the cut): copy `plugins/skills/tests/flow-runner/fixtures/critical-vulns`
  to a temp dir, `cd` there, `export OX_API_KEY=dummy`, run
  `flow --skill <copy> start critical-vulns --set repo=github.com/acme/billing-api`,
  then `flow done map-repo/attempt-1/find-app --json '{"app_id":"5f3a9c0de1b2a3c4d5e6f7a8","name":"billing-api","matched_on":"repo_url","source_tool":"mcp__ox-security__getApplications"}'`.
  Expect `DONE critical-vulns` with `"critical": 3`. Then `flow vars`,
  `flow step criticals`. The runner keeps runs in `.flow/` in the current
  directory.

## Verify

- `python3 -m unittest discover -s plugins/skills/tests/flow-runner -t plugins/skills/tests/flow-runner`
- `bash scripts/run-hook-tests.sh`
- `plugins/skills/skills/skill-quality/scripts/lint-skills.sh plugins/skills/skills/skill-quality`:
  0 failed, 0 warnings.
- Run the try-it steps above by hand. Report line counts before and after.

## Binding constraints

- The user is frustrated by overbuilding. Add no feature, guard or rule
  that the user did not ask for. Review findings outside the core goal are
  closed, not fixed. When in doubt, delete.
- Flow authors and callers are trusted (decision log, 2026-12-03).
- Do not use the `fable` model for any agent. Use `opus`.
- Main thread (Zakia) delegates code edits to `pstack:poteto-agent`.
  Reviews by fresh agents only.
- Reply to the user in ASD-STE100. The user wants progress, not questions.
- Commit trailers, verbatim, and no model names elsewhere:
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>` and
  `Claude-Session: https://claude.ai/code/session_0168pULxob6iDbDWrd1mCCqQ`.
- Do not edit `README.md` by hand. `metadata.version` is 1.4.0. No PR
  unless the user asks. Before merge: fresh-agent ocr review of the whole
  branch (base `origin/develop`).

## Open decision (user's)

Commit `ae2ef56` has a wrong `Co-Authored-By` trailer. Fixing it needs a
rebase and force-push. No answer yet. Do not force-push without a yes.

## Suggested skills

- `pstack:poteto-mode`: load first.
- `pstack:architect`: one architect pass (no panel) to name the core shape
  before cutting.
- `pstack:principle-laziness-protocol`,
  `pstack:principle-subtract-before-you-add`: the cut.
- `pstack:principle-test-behavior-not-implementation`,
  `pstack:principle-code-quality`: the remaining tests and code.
- `pstack:principle-prove-it-works`: run the try-it steps yourself.
- `skills:skill-quality`: lint.
- `asd-ste100:asd-ste100`, `pstack:unslop`: the plan edits and replies.
