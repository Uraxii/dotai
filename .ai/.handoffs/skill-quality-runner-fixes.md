# Handoff: flow-runner review fixes, then tasks 4 (rest) to 7

## Objective

Continue the plan `.ai/plans/skill-quality-scripts-and-flows.md` (source of
truth; read it in full, including "Agent trials" and the 2026-12-03 decision
log). This handoff replaces `skill-quality-execute-plan.md`.

## Status

- Branch `claude/dotai-skill-quality-docs-mcplih`, pushed. Head: the
  fix-round commit `fix(skill-quality): close 12 review findings in the flow
  runner`. Its parent is `1755b63`.
- Done: tasks 1, 2, 3 (commits 417b3de, 424bf74, c7d42b5, review fix
  d233a9d). Task 4 core runner: 0614207, 149e917, 9b67ad6, 5418ae1. The fix
  round below: all 12 findings, each with a behavior test.
  134 runner tests pass; `bash scripts/run-hook-tests.sh` passes; skill lint
  0 failed, 0 warnings.
- Not done: the fresh `ocr` review of the fix commit
  (`/open-code-review:delegate-review --from 1755b63 --to <head>`).
- Runner master copy: `plugins/skills/skills/skill-quality/scripts/flow/`.
  Tests: `plugins/skills/tests/flow-runner/` (fixture
  `fixtures/critical-vulns`). Run: `python3 -m unittest discover -s
  plugins/skills/tests/flow-runner -t plugins/skills/tests/flow-runner`.
- Design came from an architect arena. The design files were in the
  scratchpad and are not durable; the decision log holds the result.

## Fix round result (for the reviewer)

Where the fix differs from the finding text below:

- 1: a held lock is refused, for readers too (`LOCK_SH | LOCK_NB`). A reader
  does not wait for a command that runs.
- 3: the smallest secret is 8 characters. Only the header `inputs` are
  redacted in `state.json`; the other header fields are ids and paths.
- 4: `KeyboardInterrupt` still leaves the run open (crash recovery needs
  it). Every other `BaseException` is journaled as `$failed`. The validator
  fails on the names `SystemExit`, `exit` and `quit` anywhere.
- 5: `failed()` stops the flow with a signal that no `except` catches. A
  direct `raise FlowFailed(...)` stays a normal exception.
- 6: 4000 characters, not bytes. `Result.json` is `None` over the bound; a
  declared `returns` type is parsed from the full stdout. Each output line
  is cut at 4000 characters, the DONE line too.
- 7: the id pattern is `[A-Za-z0-9][A-Za-z0-9._-]*`, because run ids hold
  `T` and `Z`. No resolved-parent check: the pattern leaves no path.
- 9: runtime refusal (Fixable), not a validator WARN. Only a plain `str`
  that fills a whole argv item; a Branded value may start with `-`.
- 11, 12: `--skill` is optional for `next`, `done`, `step` and `vars`.

## Done: the fix round on the runner (the findings as reviewed)

From the independent review of 645201d..5418ae1 (ocr ran, 16/31 files; the
rest hand-reviewed). "Repro" = the reviewer reproduced it.

1. High, repro. `cli.py:72`, `journal.py:115-118`: `Journal.load` cuts a
   torn last line before the lock is taken; `vars` and `step` take no lock.
   A concurrent read cuts a line that the lock holder is still writing, and
   the journal is corrupt for good. `next`/`done` can also load a stale
   journal before they lock. Fix: open and load only under the lock. Readers
   take `LOCK_SH` and never repair; only an `LOCK_EX` holder repairs.
2. Medium, repro. `codec.py:256-266`: redaction matches the raw and
   once-escaped value only. Command tails hold JSON text, which the journal
   escapes again, so a secret with `"`, `\`, control or non-ASCII characters
   is stored in clear and shown by `flow vars`. Fix: redact each string
   value before `json.dumps` (walk the record).
3. Medium, repro. `codec.py:262-264`, `journal.py:139,199`: substring
   replace over the whole JSON text (keys too), applied in sequence, so a
   short secret (`t`, `true`, `admin`) corrupts `state.json`. Fix: as 2,
   and refuse very short secret values.
4. Medium, repro. `engine.py:509-524`: `_drive` catches `Exception` only;
   `SystemExit`/`exit()` in a flow gives exit 0, no output, empty journal.
   Fix: catch `BaseException` except the runner's own halt and journal
   `$failed`; validator FAIL on `raise SystemExit`, `exit()`, `quit()`.
5. Medium, repro. `engine.py:396-399`: `self.failed()` raises an
   `Exception`, so `try/except Exception` around it then `self.done()` gives
   DONE. Fix: latch in `fail()` (or journal `$failed` before raising).
6. Medium, repro. `engine.py:149-150,312-321`, `cli.py:37-41`: output is
   not bounded in bytes. One 2 MB stdout line goes into the journal and the
   card. Fix: cap tails and `Result.json` in bytes (about 4 KB, with a
   "N chars cut" marker); cap line width in `emit`.
7. Low, repro. `journal.py:223-228`: `--run` id is not checked, so
   `../../..` reaches a run outside `.flow/`. Fix: require
   `^[a-z0-9-]+$` and a resolved parent of `.flow/runs`.
8. Low, read. `engine.py:525-541`: `done --dry-run` replays with effects
   before the dry-run check. Fix: read-only replay for dry runs.
9. Low, read. `engine.py:299-300`: a filled value that starts with `-`
   becomes a script option. Fix: validator WARN for a standalone `{name}`
   argv item with a non-Branded type, or refuse leading `-` unless allowed.
10. Low, read. `cli.py:240-245`: the internal-error path prints the
    traceback without redaction. Fix: build the redactor early; redact it.

From the agent trials (fatal, haiku):

11. The card's "Answer with" line drops the `--skill` prefix that the run
    needs. Fix: the run header stores the skill root; `done`/`next` read it
    from `.flow/current`, so the printed command works as printed.
12. A wrong skill root gives "flows/ changed after run started". Fix: a
    clear error that names the run's skill root. Also: `flow start` while a
    run waits must warn and name the waiting run.

Cosmetic: fixture stub `ox-app.py` prints FAIL on stdout (fine; the card
reads `stdout_tail`).

Next: fresh `ocr` review of the fix commit
(`/open-code-review:delegate-review --from 1755b63 --to <head>`), fix or
answer each finding.

## Then

- Task 4 rest: rerun the haiku recovery trial with a stand-in tool whose
  source and counter the agent cannot read (the first haiku run read the
  stub and bypassed the forced exit 1). Harness (scratch, may be gone):
  rebuild from the plan's "Agent trials" text. Then Router, Parallel, pmap.
- Tasks 5, 6, 7 as the plan says. Helper skill name: `runbook-builder` in
  `plugins/skills/skills/` (user choice).
- Before merge: a fresh agent runs `/open-code-review:delegate-review` on
  the whole branch (base `origin/develop`). ocr skips Markdown, so a fresh
  agent also hand-reviews the Markdown. Open a PR only when the user asks.

## Suggested skills

- `pstack:poteto-mode`: load first; routes the work.
- `pstack:principle-fix-root-causes`, `pstack:principle-boundary-discipline`,
  `pstack:principle-test-behavior-not-implementation`: the fix round.
- `pstack:tdd`: one failing test per finding before each fix.
- `open-code-review:delegate-review`: required after the fix round and
  before merge.
- `pstack:architect`: Router, Parallel and pmap, before code.
- `skills:skill-quality`: run its lint after each change; tasks 5 and 6.
- `pstack:technical-writing`, `asd-ste100:asd-ste100`, `pstack:unslop`:
  runbook guidance (task 5) and the `runbook-builder` skill (task 7).

## Binding constraints

- Main thread is Zakia: code and config edits go to a delegate
  (`pstack:poteto-agent`, per the user: always use poteto agents). Reviews
  by fresh agents only, never the author.
- Reply to the user in ASD-STE100. Ask before design decisions that belong
  to the user; present options.
- Do not edit `README.md` by hand (generated). `metadata.version` is 1.4.0.
- Commit trailers per the session's attribution reminder; no model names in
  committed text.
