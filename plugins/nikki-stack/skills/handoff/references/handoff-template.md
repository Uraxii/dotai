# Handoff template

## Fill it out

Write the template below into the handoff file. Then fill it out:

- `title`: the handoff title.
- `created_unix`: the Unix time from the file name.
- `repository`: `git remote get-url origin`, without credentials.
- `branch`: `git symbolic-ref --short -q HEAD`, in the worktree of the run.
- `commit`: `git rev-parse --short HEAD`, in the worktree of the run.
- `previous`: the earlier handoff this one continues, or empty.
- `next_session_name`: a short, specific name for the next session.
- Each section: replace the placeholder text. Keep the notice below the header.

## Template

````markdown
---
title: ""
created_unix: ""
repository: ""
branch: ""
commit: ""
previous: ""
next_session_name: ""
---

> This handoff is a record from an earlier session. If you received it, do not edit it. To continue the chain, write a new handoff and set `previous` to this file.

## Objective

The overarching goal of the workstream.

## Next-session focus

What the next session does first.

## Workstream status

- Done: tasks that are complete.
- Current: the task in progress, and where it stopped.
- Remaining: tasks not started.

## Decisions and constraints

Decisions, conventions, and constraints that bind every task.

## Open items

Questions and risks that are not resolved.

## References

Paths or URLs of specs, plans, ADRs, issues, commits, and diffs.

## Suggested skills

Skills the next agent loads with the Skill tool, and why.
````
