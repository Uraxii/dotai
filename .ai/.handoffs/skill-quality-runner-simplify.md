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

## State (2026-12-03, second session)

- Branch `claude/nifty-allen-l3xggo` (the session branch; it holds all the
  work of `claude/dotai-skill-quality-docs-mcplih` plus the commits below).
  The old branch still has the wrong trailer on its copy of `ae2ef56`.
- Steps 1 to 5 are done. Runner 3,043 lines before, 1,629 now. Tests with
  fixtures 2,008 before, 986 now. 51 runner tests, 171 hook tests pass.
  Lint: 0 failed, 0 warnings. The try-it steps give `DONE critical-vulns`
  with `"critical": 3` (`OX_API_KEY=dummy` is still needed; the stub
  script exits 2 without it, on purpose).
- A fresh-agent review of the cut ran. Its two bugs are fixed (a non-object
  Collect answer crashed; `check=False` stopped on unknown exit codes). Its
  unused code is deleted.
- Kept, but the reviewer named them as candidates to delete. They are the
  user's call: the step `Retry` and attempt machinery, the `Collect`,
  `Decide` and `Ask` step kinds, and `Failure.safe_state`.
- Not done: the `ocr` review of the whole branch before merge. Tasks 5, 6
  and 7 wait until the user has tried the runner.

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
