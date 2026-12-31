# Claude Code

Use `claude` for `<harness>` in hook commands, and `Claude Code` in the title of an issue.

## Install or update

```
/plugin marketplace add Uraxii/dotai
/plugin install nikki-stack@Uraxii
```

If it is installed already, update the marketplace and the plugin in `/plugin`,
then start a new session.

## Expected here

- `rm -rf`: Claude Code asks the user.
- A failed command: the log says `"result":"failed"`.
- `agent` in the log is `null` for the main session, and has an ID for a subagent.

## Known limits

- A guard cannot see each form of a dangerous command, such as one in a script
  file.
- The log shows which hook gave guidance, but not which code-quality rule.
- No filter finds all secrets.

## Questions to answer

1. In your permission mode, does the user still get the question about `rm -rf`?
2. Does the pipeline start without help if `nikki-stack:zakia` is not the main
   agent?
