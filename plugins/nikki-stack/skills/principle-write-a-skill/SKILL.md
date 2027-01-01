---
name: principle-write-a-skill
description: >-
  Apply when you write, change, or review a skill, its SKILL.md or its
  reference files. Find actionable skill smells and make the smallest repair.
user-invocable: false
compatibility: The lint scripts need bash.
metadata:
  version: 1.6.0
  author: Uraxii
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/Uraxii/dotai/tree/f19323e/plugins/skills/skills/skill-quality
---

# Write a skill

Use when authoring, changing, or reviewing `SKILL.md` or its reference files.
Find smell. Make smallest repair. Smell = heuristic, never excuse to add
needless ceremony.

Also covers harness hooks and the guidance that a hook gives. First choose in
[Text, CLI tool, or hook](#text-cli-tool-or-hook). Then:

- Read `references/build-a-hook.md` when building hook, wiring it, or adding
  hooks to plugin.
- Read `references/hook-checks.md` when writing or changing guidance file, or
  the check that leads to it: text pattern, linter, Opengrep rule.

## Create a skill

When creating a skill, use `references/skill-frontmatter-template.md`.

One purpose for each file. If a skill already covers the subject, change that
skill.

If a file is generated, edit its source and run the generator.

## Verify

After each change, run `scripts/lint-skills.sh <skill-dir>`. Done = exit 0.
Repair each `FAIL`. Repair each `WARN`, or keep it only for a real reason.
Each check is own script in `scripts/checks/`. Run one alone with
`scripts/checks/<check>.sh <skill-dir>`. Scripts own: frontmatter, name and
description length, XML in description, body length, backslash paths, broken
links, orphan references, playbook shape.

After change to hook starter, also run
`node --test assets/hook-starter/hooks/tests/*.test.mjs`. Done = `fail 0`.

## Under-specified guidance

- **Stepless workflow.** Multi-step workflow = prose block. Split where order
  changes work.
- **Option buffet.** Many tools, no default. Pick default. Name alternative's
  trigger.
- **Missing utility script.** Repeated deterministic work belongs in script.
  Add only when repeat or verification earns it. Each test run writes same
  helper code? Move it to script.
- **Missing decision tree.** Material branch, no chooser. Add short rule there.

## Text, CLI tool, or hook

Prefer text.

- **Write text** by default: the order of steps, who does a step, what to
  record, when to stop. Agent follows it, and adjusts it when user says so.
  Example: picking up a run.
- **Write a CLI tool** when the action must be deterministic, or when the
  tool saves a substantial number of tokens. One job. Prints its result.
  Example: generating the run id.
- **Write a hook that gives guidance** when the rule must reach agent with no
  skill loaded, or agent cannot see the fact: context size, repeat count,
  changed-file count. One event, one message, at the moment it applies.
- **Write a hook that blocks** when the action is hard to undo or breaks a
  safety rule. The message names the rule and the safe way.

Chooser:

1. Text can do it? Text.
2. Must be deterministic, or saves substantial tokens? CLI tool.
3. Must apply with no skill loaded, or needs a fact agent cannot see? Hook
   that gives guidance.
4. Hard to undo or unsafe? Hook that blocks.

Hook chosen? Start from `assets/hook-starter/`, not from zero. One hook for all
harnesses, in Node.

## Over-prescribed guidance

State the target, not the fault. Keep a prohibition for a hard limit.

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
- **Repeated trigger.** Description names one situation two times. Name each
  one time.
- **Copied fact.** Text holds what agent can find with one command. Cut it.
- **Duplicated reference.** Same detail in `SKILL.md` and reference. Keep one.
- **Inline-only reference.** Every run must read reference. Move its text into
  `SKILL.md`. Put a decision that controls which reference to load in
  `SKILL.md`, before the load instruction.
- **Empty reference.** Reference has no new content. Delete it. Do not leave a
  stub.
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

## Procedure smells

### Regular skill or router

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

### What to read

When writing or reviewing playbook steps, read
`references/playbook-building-blocks.md`. After you choose a router, read
`references/router-rules.md` for route lines. When writing a new playbook or
router, follow [Compose a playbook](references/playbook-building-blocks.md#compose-a-playbook)
and use the nearest template. Playbook templates:
`examples/build-and-verify.md`, `examples/diagnose-loop.md`,
`examples/ordered-irreversible.md`, `examples/read-only-answer.md`,
`examples/run-to-predicate.md`. Router template: `examples/router-entry.md`.
- No stop predicate. Unbounded loop. Gate without runnable check.
- Compound branch: and/or in one condition. Step without expected state.
- Critical item late: move it first.
- Unvalidated agent-written playbook: no baseline, no paired test. Add both.
- Overlapping routes: add "not X, see Y". No default route: add one.

## Unstructured output

- **Missing template.** Specific output format, no template. Add minimum
  format or canonical source.
