---
name: workflow-resume-work
description: "Playbook of the resume-work workflow. Use when principle-pick-a-workflow selects it: the user wants to continue earlier work from a handoff, a state branch, or a run directory."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Uraxii, Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/poteto-mode/playbooks/session-pickup.md
---

# Resume work

Restore a run, check its record against the repository, and continue it.

This workflow starts no run of its own. It continues the run that it restores.

If the user wants work that has no earlier run or handoff, select the workflow for that work.

## Stages

Copy the stage names to the task tool, but not to `tasks.md` or `run.json`.

1. Restore the run directory
2. Read the handoff and the record
3. Check each claim against the repository
4. Load the open tasks
5. Announce the workflow and the stage

You do all stages. The `builder` applies the patch, because the patch changes code.

### Restore the run directory

1. Find the name of the run: from the user, from the handoff file, or from `.ai/runs/active`. If none gives it, run `git ls-remote --heads origin 'nikki-stack-state/*'`. If more than one run fits, ask the user which one.
2. If `.ai/runs/<name>/` is not in this checkout, run the `restore` command of the state branch script. If it finds nothing, the run can be in a `state:` commit on the work branch. Switch to that branch and run `restore` again. Leave the `state:` commit there.
3. If this checkout is not on the `branch` of `run.json`, switch to it: `git fetch origin <branch>:<branch>`, then `git switch <branch>`. If the fetch fails and the branch exists here, only switch. If step 2 restored the run, run `restore` again after the switch, because this branch can have a newer `state:` commit. If there are changes that are not committed, stop first and ask the user.
4. If the handoff file names a patch, the `builder` applies it at the root of the repository:

   `git apply --check .ai/runs/<name>/uncommitted.patch && git apply .ai/runs/<name>/uncommitted.patch`

   If the check fails, find out why before you do more:
   - `git apply --check --reverse .ai/runs/<name>/uncommitted.patch` passes: the changes are already in the files. Continue.
   - The branch moved after the handoff: use `git apply --3way .ai/runs/<name>/uncommitted.patch`, and report each conflict.
5. Write the name of the run to `.ai/runs/active`, and the new session id to `run.json`.

### Read the handoff and the record

Read the newest handoff file of the run, then `run.json`, `tasks.md`, and `decisions.md`. Read an `output-<agent>.md` only when the next stage needs it. Obey "What not to try again". If a file is missing or damaged, say so, and rebuild that part from the other files and from Git.

### Check each claim against the repository

- The branch and the commit agree with the handoff: `git log --oneline -5` and `git status --short`.
- For each task that is marked as done, the change is there and its check passes now.
- An approval counts only if `decisions.md`, the handoff, or a completed stage records it. If there is no record, the gate comes again.

The repository is right when it disagrees with the record. Open the task again in `tasks.md`.

### Load the open tasks

Put the stages and tasks of `tasks.md` that are not done into the task tool. Completed work stays completed.

### Announce the workflow and the stage

Send one line, and continue with no wait:

> Resumed: fix-defect, small. Continue at Verify (5/7). 1 task opened again: the check of the token test fails.

Read the playbook of that workflow, and continue at the first stage that is not done. If the workflow in `run.json` is `hand-off`, the tasks have no workflow yet. Show the plan for them by `pipeline`. If the restored run is a completed `plan-project` run, show the plan for the next group of tasks by `pipeline`, with the workflow that the group names.

## Gates

None of its own. The next gate of the continued workflow stops the work.

## Result

The run directory, the handoff file, the code changes of the patch, the open tasks in the task tool, and the work continues.
