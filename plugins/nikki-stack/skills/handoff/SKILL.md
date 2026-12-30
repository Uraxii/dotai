---
name: handoff
description: "Records the state and the open tasks for a new session. Use when the user asks to hand off."
argument-hint: "What will the next session be used for?"
disable-model-invocation: true
license: MIT
metadata:
  version: 1.0.2
  author: Michael Denyer, Matt Pocock
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/Uraxii/dotai/tree/5a1d921/plugins/pstack/skills/poteto-mode/playbooks/pause-safely.md, https://github.com/Uraxii/dotai/tree/5a1d921/plugins/mpocock/skills/handoff
---

# Hand off

**You own a clean stop. Leave a checkpoint a cold-start agent can resume from.** This is explicit only. On "keep going", "going to bed, keep going", or "don't stop", do not pause.

1. Stop at a safe boundary. Finish the current atomic step or back out of it. Start nothing new, and cancel any nested subagents.
2. Take no irreversible action to pause. No PR and no push unless you already had one out.
3. Write the handoff off-context. Capture intent, what you were doing, progress and what's verified, current state, next steps, key files, and gotchas. It must survive the expected interruption.
4. Preserve artifacts the user explicitly requested for use after resume, such as questions, an acceptance checklist, or a procedure. Reuse the existing artifact when there is one; otherwise save the requested material beside the handoff and link it. Preserve exact wording, completeness, and order when requested. Then read it using only the project directory and check the requested contents before declaring the checkpoint ready. Ten requested questions means all ten are reachable from the note alone. This does not require archiving every aside or pausing an ongoing task.
5. Make the work durable. Commit the work that is required to pick up the session, with the handoff, to a throwaway branch and push it. Commit in the worktree of the run. First copy the handoff and the necessary record files to the same `.ai/` paths in it. Do not commit the entire `.ai` folder, and do not commit a file that has a secret. If Git ignores the handoff or a file that it needs, add that file by name with force. Stay on that branch. Name that branch in the handoff and in the reply. This push is an exception to step 2. If the tree is broken, say so in the commit body in one line.

## The run

- A handoff starts no new run, so it needs no plan. It asks for no approval of a commit.
- Use the directory of the current run.
- Keep its `active` file, because the run is not complete.
- The steps go only to the task tool, not to `tasks.md`. That file holds the work that continues.

## Create the file

Write a handoff document summarizing the objective plus the next-session focus.

Write handoffs into the directory the user's or project's instructions name for handoffs. If they name none, use `.ai/.handoffs/` at the project root.

1. Get the current Unix time in seconds.
2. Name the file `handoff_<unix seconds>_<name>.md`. `<name>` uses only `a-z`, `0-9`, and `_`.
3. Write and fill the file as [handoff-template.md](references/handoff-template.md) says.

Rules:

- Do not rename the file.
- Do not edit a handoff that an earlier session wrote. Write a new handoff, and set `previous` to the earlier file.

## Content

When this handoff is one link in a sequence, capture the whole workstream: overarching goal, full task list with done / current / remaining status, and every decision, convention, or constraint agreed up front that binds all tasks. That is carry-forward context and it must survive the entire chain.

In the "Suggested skills" section, name which skills the next agent should call the Skill tool for.

Do not duplicate content already captured in other artifacts (specs, plans, ADRs, issues, commits, diffs). Reference them by path or URL instead.

Redact any sensitive information, such as API keys, passwords, or personally identifiable information.

If the user passed arguments, treat them as a description of what the next session will focus on and tailor the doc accordingly.

## Deliver the handoff

Deliver the handoff as a file. Do not paste the full document in chat.

**Reply:** where you are in the loop, what's on disk versus still in your head (paths, no diff dumps), the commits you made and whether the tree is clean, and the first action on resume. This is a pause, not a final report.

1. If you have a tool that sends files to the user, send the file with it.
2. End your turn with this reply. Write nothing after it.

````
Handoff: <title>
Next session name: <next session name>
Branch: <throwaway branch>

```
@<absolute path>
```
````
