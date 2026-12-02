# Scripts and tools

Use this file when you add, change, or review a script or CLI in a skill. A
script is a file in the skill's `scripts/` directory. A CLI is an installed
command-line tool, such as `git`, `gh`, or `jq`.

## Contents

- [Choose a script, a CLI, or prose](#choose-a-script-a-cli-or-prose)
- [Give the agent only judgment](#give-the-agent-only-judgment)
- [Follow the script contract](#follow-the-script-contract)
- [Reference a script](#reference-a-script)
- [Check a plan before you execute it](#check-a-plan-before-you-execute-it)

## Choose a script, a CLI, or prose

Split the work into tasks. For each task, do these steps in order:

1. If the task needs judgment, keep it in prose. Stop.
2. If one CLI command does the task, name the command in prose. Stop.
3. If the agent does the task more than one time, write a script. Stop.
4. If a later task uses the result, and the result needs a check, write a
   script. Stop.
5. Keep the task in prose.

A task needs judgment when it needs intent, taste, or a decision about
unclear input. If several scripts share state or arguments, make one script
with subcommands.

## Give the agent only judgment

Put this work in a script:

- Parse a file, a log, or command output.
- Count, sort, compare, or filter.
- Check a value against a rule or a schema.
- Collect facts, such as the git state, a file list, or tool versions.
- Make a file from a template.
- Run a fixed sequence of commands.
- Format the output.

Keep this work with the agent:

- Find the intent of the request.
- Choose between options that need taste.
- Write prose, and design code.
- Read unclear output and decide what it means.
- Decide when to ask the human.
- Fix the cause of a fixable failure.

When the agent extracts a value, make a script check the value before a later
step uses it.

## Follow the script contract

Each script in a skill obeys these rules:

- **Usage.** Start the file with a comment that gives the usage line. Make
  `--help` print the usage and exit 0.
- **Exit codes.** Exit 0 on success. Exit 1 when a check fails and the agent
  can fix the cause. Exit 2 on a usage error, a missing dependency, or a
  problem that the agent cannot fix.
- **Streams.** Write data to stdout. Write progress and diagnostics to stderr.
- **Findings.** Write each finding as one `FAIL` or `WARN` line and one fix
  line. Use the format of `scripts/lint-skills.sh`:

  ```text
  FAIL  references/x.md: no link from SKILL.md reaches this file
        fix: link it from SKILL.md with when to read it, or delete it
  ```

- **No prompts.** Read input only from arguments, flags, stdin, or the
  environment. If input is missing, print the usage to stderr and exit 2.
- **Idempotent.** Make a second run with the same input give the same end
  state. A second run must not add duplicate work.
- **Dry run.** If the script changes state, add `--dry-run`. With
  `--dry-run`, print each change and make no change.
- **Bounded output.** Set a limit on the lines or bytes that the script
  prints. When the script cuts output, print how much it cut.
- **Paths.** Find skill files from the script's own location, not from the
  current directory. In bash, use `${BASH_SOURCE[0]%/*}`. In Python, use
  `Path(__file__).resolve().parent`.
- **Version check.** At the start, check each runtime and tool that the
  script needs. If one is missing or too old, name the required version and
  the found version on stderr, then exit 2.

## Reference a script

Reference each script in one fixed form. Give the command, the expected
result, and one route for each exit code:

```markdown
Run `scripts/lint-skills.sh <skill-dir>`. Expect exit 0.
- Exit 1: fix each FAIL line, then run the script again.
- Exit 2: stop, and report the error line to the user.
```

Write "Run" when the agent must execute the script. Write "Read" only when
the agent must study the source. Do not restate the logic of a script in
prose. To change what the script does, change the script.

## Check a plan before you execute it

Use this pattern for a batch change or for a change that is hard to undo:

1. Make the agent write the plan to a file, such as `plan.json`.
2. Run a script that checks the plan. If it exits 0, go to step 4.
3. Make the agent fix each error that the script lists. Then do step 2
   again. After three fixes, stop and report the errors.
4. Run the change script with `--dry-run`. Compare the output to the plan.
5. Run the change script without `--dry-run`.
