---
name: workflow-plan-project
description: "Playbook of the plan-project workflow. Use when principle-pick-a-workflow selects it: the work is too large for one session, so it must be split into tasks before any code."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Uraxii, Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/poteto-mode/playbooks/multi-phase-plan.md
---

# Plan a project

The work is too large for one session. Make a design, and split it into tasks that later runs build. Write no code.

**A different workflow is correct when:**

- The work fits one session: `add-feature`, or `build-from-spec` for a specification.
- One open question blocks the design, and only a test can answer it: propose a `prototype` run first.

## Stages

Copy the stage names of the tier to the task list.

| Tier | Stages |
|---|---|
| trivial, small | Intake, Ground, Split, Publish |
| standard, large | Intake, Ground, Challenge, Clarify, Design, Split, Publish |

At the trivial and small tiers, add Clarify or Design when it is relevant: a decision of the user is open, or the tasks depend on a structure that does not exist yet.

What is different from the shared pipeline:

- **Clarify:** also agree what is out of scope, and who must see the tasks.
- **Split:** you split the work by the rules below, and the user approves the split.
- **Publish:** you write the approved tasks to `tasks.md`. If other people must see them, also make one GitHub Issue for each task, blocking tasks first, so that each issue can name the issues that block it. Then save the run by "Save and restore a run" of `principle-pick-a-workflow`.

A `build-from-spec` run can continue here at Split. Its earlier outputs stay valid, so do not run its stages again.

## The split

Follow `principle-sequence-verifiable-units`. Also:

- A task is a thin, complete path that a person can see or a test can check. One layer of the product is not a task.
- A new agent can do the task in one session, with only the design and the text of the task.
- Work that makes later tasks easier comes first.
- Put the tasks into groups. Each group is one later run. Name its workflow, `build-from-spec` or `add-feature`.

Show the split as a numbered list, and wait for the approval of the user:

> 1. **Read the config file** (group A, `add-feature`)
>    - Delivers: `app --config x.json` starts with the values of the file
>    - Check: the end-to-end test for `--config` passes
>    - Blocked by: none

If the user wants a change, correct the list and show it again.

## Gates

Gate 1 at Design, each time Design runs. The user also approves the split before Publish. No Gate 2.

## Result

The approved design, if Design ran, and the tasks in `tasks.md` or GitHub Issues, saved on the state branch. The last stage line names this run and the first group that can start. Each later run reads the design and its group of tasks from the directory of this run.
