---
name: workflow-hand-off
description: "Playbook of the hand-off workflow. Use when principle-pick-a-workflow selects it: the user stops for now, or the context is almost full and the work continues in a new session."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Uraxii, Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/poteto-mode/playbooks/pause-safely.md
---

# Hand off

Record the work so that a new session can continue it without this conversation.

This workflow starts no run of its own. It uses the active run, the one that `.ai/runs/active` names. If no run is active, make one run directory for the open work, with `hand-off` as the workflow in its name and in `run.json`. The state branch and the patch need a run directory.

It makes no commit on the work branch.

## Stages

Copy the stage names to the task tool, but not to `tasks.md` or `run.json`. Those two files hold the work that the next session continues.

1. Reach a safe point
2. Record the state and the open tasks
3. Write the handoff
4. Save to the state branch
5. Tell the user

You do all stages.

### Reach a safe point

Let the agent that works now finish, and start no new stage. Then look at `git status --short`.

**If there are changes that are not committed,** save them as a patch. Run this as one command at the root of the repository:

```bash
( export GIT_INDEX_FILE="$(mktemp -d)/index" &&
  git read-tree HEAD &&
  git add --all &&
  git diff-index --cached --binary HEAD -- . ':!.ai/runs' ':!.ai/.handoffs' > .ai/runs/<name>/uncommitted.patch )
git rev-parse HEAD
git apply --stat .ai/runs/<name>/uncommitted.patch
```

The patch has changed, deleted, and new files. The files, the index, and the branch do not change. The second line gives the commit that the patch starts from. The last line lists the files. If a file has secrets, add `':!<path>'` after the other two and make the patch again, because the state branch is pushed.

**If there are none,** remove an `uncommitted.patch` that an earlier handoff left in the run directory.

### Record the state and the open tasks

Bring `run.json`, `tasks.md`, and `decisions.md` up to date. A stage that is not complete stays `running` or `pending`.

### Write the handoff

Write `.ai/.handoffs/handoff_<unix time>_<short_name>.md`. Refer to files by path and do not copy them. Leave out secrets. If a section is empty, write "None". An earlier handoff is a record: do not edit it, write a new one.

```markdown
# Handoff: <the goal in one line>

- Run: `.ai/runs/<name>/`
- Workflow, tier, and the stage to continue: <...>
- Branch: `<branch>`, at commit `<full commit id>`, <pushed | not pushed>
- Patch: `uncommitted.patch`, starts from commit `<full commit id>`, or "None"
- Earlier handoff: `<path>`, or "None"

## Next action
<The first thing to do, exact enough to start with no question.>

## Done
- <work>: <the check that proves it, and its result>

## Decisions that stay
- <what the user decided or approved>

## What not to try again
- <approach>: <the exact reason that it failed>

## Open or not checked
- <question, risk, or check that did not run>
```

### Save to the state branch

Write `stateBranch` in `run.json`. Then run the `save` command of the state branch script, with the handoff file as its second argument. Keep `.ai/runs/active`, because the run is not complete.

### Tell the user

Give the name of the run, where it is saved, and the first action of the next session. If the branch has commits that are not pushed, say so, because a different checkout does not have them. Give the text that starts the next session:

> Resume the run `<name>`.

## Gates

None. If the push of the state branch fails, the `state:` commit that `save` makes needs no gate.

## Result

The run directory with the patch, and the handoff file, saved on the state branch or in the `state:` commit.
