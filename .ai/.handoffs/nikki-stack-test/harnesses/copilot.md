# Copilot CLI

Use `copilot` for `<harness>` in hook commands and in the title of an issue.

## Install or update

```
copilot plugin marketplace add Uraxii/dotai
copilot plugin install nikki-stack@Uraxii
```

## Expected here

- `rm -rf`: Copilot asks the user. In autopilot it can refuse the command
  without a question.
- A failed command: the log says `"result":"failed"`.
- After a write, a hook cannot block. It gives you text.

## Known limits

Do not post these as new bugs. If you find a better way, answer the question.

- The adapter does not read the ID of a subagent, so `agent` in the log is always
  `null`. A subagent can miss a rule or a stop that a different agent already
  got.
- Copilot reports a failed shell command as a success. The adapter finds the exit
  code in the result text. A command in the background can give `unknown`.
- A guard cannot see each form of a dangerous command, and no filter finds all
  secrets.

The pipeline was not tested with a real model in Copilot. The PowerShell commands
in `copilot-hooks.json` were not tested. Check these with care.

## Questions to answer

1. Does the input of a hook in a subagent have `agentId`, `agentType`, or
   `parentAgentId`? For which events? Copy the names of all fields.
2. Is there a safer way to find the exit code than the result text?
3. On Windows: do the hooks run in PowerShell, and does the log get lines?
4. Does the pipeline start without help? Copilot has no main agent of
   `nikki-stack`.
