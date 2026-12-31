# Codex

Use `codex` for `<harness>` in hook commands and in the title of an issue.

## Install or update

```
codex plugin marketplace add Uraxii/dotai --ref main
codex plugin add nikki-stack@uraxii
```

Codex can require that you trust the hooks of a plugin before they run. If no
hook runs, check that first.

## Expected here

- `rm -rf`: a hook blocks it and tells you to ask the user to run it. Codex has
  no question to the user from a hook that we know of.
- The Bash rules come after the first edit, not after a read.
- A failed command: the log says `"result":"unknown"`.
- The agents are not agent types. `skills/pipeline/references/harnesses/codex.md`
  says how to start them.

## Known limits

Do not post these as new bugs. If you find a better way, answer the question.

- The hook does not know if a command failed.
- `.git` can be read-only in the sandbox, so `git worktree add` and a commit can
  need an approval.
- A guard cannot see each form of a dangerous command, and no filter finds all
  secrets.

The pipeline was not tested with a real model in Codex. Check it with care.

## Questions to answer

1. Does the input after a command have a field that shows if it failed? Copy the
   names of all fields.
2. Can a hook now ask the user before a command, in your version?
3. Does each subagent give a different `agent_id` to the hooks?
4. Can you make the worktree of the pipeline without a problem with the sandbox?
