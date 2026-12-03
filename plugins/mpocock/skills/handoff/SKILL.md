---
name: handoff
description: Compact the current conversation into a handoff document for another agent to pick up.
argument-hint: "What will the next session be used for?"
disable-model-invocation: true
compatibility: Needs write access to a handoffs directory, and git for the metadata header. Run it by hand; the model does not load it.
license: MIT
metadata:
  version: 1.2.0
  author: Matt Pocock
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/mattpocock/skills/tree/abeeaf95660ba9e8b7c753eb38f441ca707a8823/skills/productivity/handoff
---

Write a handoff document summarizing the objective plus the next-session focus.

Write handoffs into the directory the user's or project's instructions name for handoffs. If they name none, use `.handoffs/` at the project root.

## Create the file

1. Get the current Unix time in seconds.
2. Name the file `handoff_<unix seconds>_<name>.md`. `<name>` uses only `a-z`, `0-9`, and `_`.
3. Write and fill the file as [references/handoff-template.md](references/handoff-template.md) says.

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

Always deliver the handoff as a file. Do not paste the full document in chat.

1. If you have a tool that sends files to the user, send the file with it.
2. A hook can give you the reply text after you write the file. Write that text exactly.
3. If no hook text arrived, write the reply in the same form yourself:

````
Handoff: <title>
Next session name: <next session name>

```
@<absolute path>
```
````

Your turn ends with the `@<absolute path>` line in a code block. Write nothing after the code block.
