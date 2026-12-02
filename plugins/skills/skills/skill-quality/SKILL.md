---
name: skill-quality
description: >-
  Reviews or authors SKILL.md, skill reference files, and bundled scripts for
  actionable skill smells and focused repairs. Use when writing, changing, or
  reviewing a skill.
compatibility: Requires bash 3.2+ for the lint scripts.
metadata:
  version: 1.4.0
  author: Uraxii
  homepage: https://github.com/Uraxii/dotai
---

# Skill quality

Use when authoring, changing, or reviewing `SKILL.md` or its reference files.
Find smell. Make smallest repair. Smell = heuristic, never excuse to add
needless ceremony.

## Create a skill

When creating a skill, use `references/skill-frontmatter-template.md`.

## Verify

After each change, run `scripts/lint-skills.sh <skill-dir>`. Expect exit 0.

- Exit 0: no `FAIL` line. Repair each `WARN`, or keep it only for a real
  reason. Done.
- Exit 1: repair each `FAIL`, then run the script again.
- Exit 2: if the message is the usage line, correct the command. Otherwise
  stop and report the error message.

Each check is own script in `scripts/checks/`. Run one alone with
`scripts/checks/<check>.sh <skill-dir>`.

## Under-specified guidance

- **Stepless workflow.** Multi-step workflow = prose block. Split where order
  changes work.
- **Option buffet.** Many tools, no default. Pick default. Name alternative's
  trigger.
- **Missing decision tree.** Material branch, no chooser. Add short rule there.

## Script and tool smells

Read `references/scripts-and-tools.md` when you add, change, or review a
script or CLI in a skill.

- **Missing utility script.** Repeated deterministic work belongs in script.
  Add only when repeat or verification earns it. Each test run writes same
  helper code? Move it to script.
- **Prose doing a script's job.** Prose makes agent parse, count, compare,
  or validate. Move that work to script. Keep judgment in prose.
- **Unclear execution intent.** Prose names script, but not run or read.
  Use the reference's run form.
- **Unlisted script.** No file names script or when to run it. Add route,
  or delete script.
- **Interactive script.** Script waits for prompt. Take input from
  arguments, flags, stdin, or the environment.
- **Opaque failure.** Failure gives no cause or fix. Print cause and fix.
  Exit nonzero.
- **Unstructured or unbounded output.** Free-form or unlimited output. Print
  fixed line format or JSON. Cap size. Say what was cut.
- **Undeclared dependency.** Script needs runtime or tool that
  `compatibility` does not name with minimum version. Name each runtime and
  each non-POSIX tool with its minimum version, for example "Requires Python
  3.12+". POSIX utilities, such as awk, grep, and sed, are exempt.
- **Unsafe rerun.** Second run breaks or duplicates state change. Make script
  idempotent. Add `--dry-run`.
- **Script restated in prose.** Prose repeats script logic. Cut it. Keep the
  run form.

## Over-prescribed guidance

- **Series of commands.** Fixed commands, paths, or args block adaptation.
  State goal + invariant. Exact commands stay for fragile or safety work.
- **Unexplained absolute rule.** MUST or NEVER with no reason, outside safety
  or fragile step. Give reason, or soften.

## Missing verification and feedback

- **No validation step.** One-shot artifact. Add check on real result.
- **Execute without a plan.** Complex, costly-to-reverse task skips plan or
  mid-course validation. Add one.
- **Never asks human.** Workflow needs taste, authority, or missing context;
  no ask route. Not for autonomous work with complete inputs + authority.
  Irreversible step keeps its pause, even then.

## Missing follow-through guards

- **Rationalization loophole.** Required work skipped as unnecessary. State
  observable completion condition.
- **No progress tracking.** Long workflow loses its place. Add minimal state
  only when that risk exists.

## Context bloat

- **Undelegated detail.** Conditional, low-level detail in entrypoint. Move to
  reference or script. Keep always-needed instructions inline.
- **Unrouted reference.** Link gives no load trigger. Add one: "Read
  `references/<topic>.md` when Y." README link does not route a reference.
- **Duplicated reference.** Same detail in `SKILL.md` and reference. Keep one.
- **Inline-only reference.** Every run must read reference. Move its text into
  `SKILL.md`. Put a decision that controls which reference to load in
  `SKILL.md`, before the load instruction.
- **Non-actionable context.** Omit sources, history, and rationale unless they
  help the agent make a decision and the user has explicitly approved them.
- **Confusing skill description.** Missing what, when, or discovery keywords.
  Add missing part.

## Missing safeguards

- **No guardrails.** No constraint against real bad/impossible work. Add only
  for real failure mode.
- **Buried gotchas.** Critical warning easy to miss. Put beside constrained
  decision under clear heading.
- **Missing usage rules.** No trigger, scope, or permission rule. Add minimum.
- **Surprising behavior.** Skill does what description does not state. State
  it in description, or cut it.
- **Missing caveats.** Common failure case has no resolution. Add only when
  likely and action-changing.

## Inadequate contextual grounding

- **Missing example.** Example would clarify input/output; none exists. Add
  smallest representative example, not tutorial two.
- **Time-sensitive skill.** File embeds decaying fact. Query source at use,
  name update rule, or cut claim.

## Convention and style violations

- **Unclear skill name.** Name hides capability or action. Rename for cold
  reader.
- **Non-third-person description.** Description not third person. Rewrite as
  capability statement.
- **Non-imperative instructions.** Steps describe instead of command. Use
  imperative form.

## Regular skill or router

Start with a regular skill. Count the procedures the proposed router would
cover, including procedures from sibling skills. Keep a regular skill when
there are one to three procedures, a request usually needs several procedures,
or every run needs all the text. These rules take precedence even if the
skill listing drops descriptions.

Otherwise, choose a router when each request needs only one procedure, each
procedure can run on its own, and at least one of these conditions applies:

- The skill you are writing or reviewing has four or more procedures.
- Ten or more sibling skills share a topic and their descriptions overlap.
- The skill listing omits descriptions that agents need to select a procedure.

Keep the router only if at least 80% of held-out queries reach the correct
route, including the default route.

## Write a playbook or router

Read `references/playbook-building-blocks.md` when you write or review
playbook steps. Read `references/router-rules.md` after you choose a router.
Follow [Compose a playbook](references/playbook-building-blocks.md#compose-a-playbook)
when you write a new playbook or router. Start from the template for the task:

- New behavior: `examples/build-and-verify.md`.
- Defect: `examples/diagnose-loop.md`.
- Irreversible steps: `examples/ordered-irreversible.md`.
- Question: `examples/read-only-answer.md`.
- Long run to a condition: `examples/run-to-predicate.md`.
- Router: `examples/router-entry.md`.

### Playbook and router smells

- **No stop predicate.** Unbounded loop, or gate with no runnable check. Add
  limit or check.
- **Compound branch.** One condition joins two tests with "and" or "or".
  Give each test its own branch.
- **Step without expected state.** Step names no state to check. Add it.
- **Critical item late.** Critical step or warning comes late. Move it first.
- **Unvalidated agent-written playbook.** No baseline, no paired test. Add
  both.
- **Overlapping routes.** Two routes match one request. Add "not X, see Y".
- **No default route.** Request that matches no route has nowhere to go. Add
  default route.

## Unstructured output

- **Missing template.** Specific output format, no template. Add minimum
  format or canonical source.
