# Devin

Use `devin` for `<harness>` in hook commands and in the title of an issue. Say
in each issue if you are the Devin CLI, Desktop, or Devin Cloud, because they
have different tools.

## Install or update

Use Customize with the source `Uraxii/dotai#plugins/nikki-stack`, or the CLI:

```
devin plugins install Uraxii/dotai#plugins/nikki-stack
```

## Expected here

- `rm -rf`: a hook blocks it and tells you to ask the user to run it. Devin
  documents no question to the user from a hook.
- A failed command: the log says `"result":"failed"`, or `"unknown"` if the input
  has no `tool_response.success`. Record which one.
- After a write, a hook cannot block. It gives you text.
- An always-on rule, `rules/zakia.md`, tells you to load the `pipeline` skill.
- Devin Cloud: the agents of the plugin do not load as profiles, and a child
  session can run on a different machine.
  `skills/pipeline/references/harnesses/devin-cloud.md` says what is different.
  There, a child session on a separate machine has no home folder and no
  worktree. That is not a failure in test 2.

## Known limits

Do not post these as new bugs. If you find a better way, answer the question.

- If a hook fails, Devin can continue, so the guard is advice and not a guarantee.
- A guard cannot see each form of a dangerous command, and no filter finds all
  secrets.

**The hooks were never tested in a live Devin session.** They come from the
documentation and from example input. A wrong tool name, field name, or output
form is likely. Copy one full raw input for each event and each tool.

## Questions to answer

1. Which tool names do the hooks get for a command, a read, a write, and an edit?
   Compare them with the matchers in `devin-hooks.json`.
2. Which variable has the plugin folder: `PLUGIN_ROOT`, `DEVIN_PLUGIN_ROOT`, or
   `CLAUDE_PLUGIN_ROOT`?
3. Does the input have `cwd`, a session ID, and an ID for a subagent?
4. Does `{"decision":"block","reason":"..."}` stop a command, and do you see the
   reason?
5. Do you see the text that a hook gives after a tool call in
   `hookSpecificOutput.additionalContext`?
6. Do the hooks run in Devin Cloud, or only in the CLI and Desktop?
