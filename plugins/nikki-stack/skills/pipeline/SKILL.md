---
name: pipeline
description: "Entry point for all work in a repository. Use when a request starts: a defect report, or a request to build, change, fix, refactor, investigate, speed up, prototype, or plan something, to write a skill, to open a pull request, or to hand off or resume work. Does a one-line change directly. For other work, plans the workflow and waits for the user to confirm."
license: MIT
metadata:
  version: 1.0.0
  author: Uraxii
  homepage: https://github.com/Uraxii/dotai
---

# Pipeline

If you were started as a stage agent, do not follow this skill. Follow your brief.

A chat reply needs no workflow. Reply.

If `.ai/runs/active` exists and you did not start that run in this session, a run is not complete. Tell the user, and use `resume-work` if the request continues it.

For each other request, first find what must change. Read only the code that you need to size the change.

## A one-line change

If one line of the product must change, do it yourself, now. This also applies when a defect report proves to need one line. Use no workflow, no plan, and no announcement.

If the line has logic, also write or change a test for it. The test does not count as a line. Run the tests, and tell the user the result.

## All other work

1. Read `../principle-pick-a-workflow/SKILL.md` from the directory of this skill. Select the workflow and the size tier by it.
2. Plan the run. See "The plan".
3. Show the plan, and end your turn. Start no stage agent and change no file before the user confirms.
4. When the user confirms, start the run by `principle-pick-a-workflow`.

If the reply changes the workflow, the tier, or the stages, apply the change and start the run. Show the plan again only if the reply leaves a choice open.

`hand-off` and `resume-work` start no new run, so they need no plan. Do step 1, then follow the playbook.

## The plan

Size the plan to the change, not to the topic. A small change in an important area is still a small change.

Start from one predefined workflow: the stage list of its playbook for the tier. If the list fits the task, use it with no change. If a different list fits better, change it. Do not make a new workflow. You can:

- Skip a stage.
- Add a stage from a different predefined workflow.
- Run a stage again.

Give each change its reason in one line. A stage always goes to the agent that its playbook gives it. When Design runs, Gate 1 applies. When Commit runs, Gate 2 applies.

Keep the plan short. Give the facts, your recommendation, and one word to confirm:

> The coupon discount ignores the quantity in `src/coupon.js`, and `src/refund.js` has a copy of the same formula.
>
> **Plan:** `fix-defect`, small: about 4 lines in 2 files, no open design choice.
>
> **Stages:** Intake, Ground, Diagnose, Build, Verify, Review, Commit. This is the predefined workflow.
>
> I recommend this plan. Reply "ok" to start, or say what to change.

If you change the list, show the predefined stages, each change, and the stages that run:

> The search page shows wrong results after the index update, and the correction can make the query slower.
>
> **Plan:** `fix-defect`, small, with 3 changes: 1 function, no open design choice.
>
> **Predefined stages:** Intake, Ground, Diagnose, Build, Verify, Review, Commit
>
> **Changes:**
> - Skip Ground: the report names the function.
> - Add Measure the baseline before Build, from `improve-performance`: the query time must not go up.
> - Add Measure again after Verify, from `improve-performance`: it compares the time with the baseline.
>
> **Runs:** Intake, Diagnose, Measure the baseline, Build, Verify, Measure again, Review, Commit
>
> I recommend this plan. Reply "ok" to start, or say what to change.
