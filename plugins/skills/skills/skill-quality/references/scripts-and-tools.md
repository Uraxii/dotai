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
4. If the result needs a check before a later task uses it, write a script.
   Stop.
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

- **Usage.** Start the file with a comment that gives the usage line. With
  `--help`, print the usage line to stdout and exit 0.
- **Exit codes.** Set the exit code by the kind of result:
  - Exit 0: the script ran and found no `FAIL` line. `WARN` lines alone do
    not change the exit code.
  - Exit 1: the script ran and found one or more `FAIL` lines.
  - Exit 2: the script could not run, for example because of a usage error,
    missing input, or a missing dependency.
- **Findings.** A finding is one `FAIL` or `WARN` line and its fix line.
  Findings are data. Write them to stdout. Write progress and error messages
  to stderr. Use this line format. The output of `scripts/lint-skills.sh` is
  an example of the format:

  ```text
  FAIL  references/x.md: no link from SKILL.md reaches this file
        fix: link it from SKILL.md with when to read it, or delete it
  ```

- **No prompts.** Read input only from arguments, flags, stdin, or the
  environment. If input is missing, print the usage line to stderr and exit
  2.
- **Idempotent.** A second run with the same input must give the same end
  state. A second run must not add duplicate work.
- **Dry run.** If the script changes state, add `--dry-run`. With
  `--dry-run`, print each change and make no change.
- **Bounded output.** Set a limit on the lines or bytes that the script
  prints. When the script cuts output, print how much it cut.
- **Paths.** Find skill files from the script's own location, not from the
  current directory. In bash, use
  `$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)`. In Python, use
  `Path(__file__).resolve().parent`.
- **Version check.** At the start, check each runtime and each non-POSIX
  tool that the script needs. If one is missing or too old, write the
  required version and the found version to stderr, then exit 2.

## Reference a script

Reference each script in one fixed form. Give the path from the skill root,
for example `scripts/<name>.sh`. Give the command, the expected result, and
one route for each exit code:

```markdown
Run `scripts/<name>.sh <input>`. Expect exit 0.
- Exit 1: fix each FAIL line, then run the script again.
- Exit 2: if the message is the usage line, correct the command. Otherwise
  stop and report the error message.
```

Write "Run" when the agent must execute the script. Write "Read" only when
the agent must study the source. Do not restate the logic of a script in
prose. To change what the script does, change the script.

## Check a plan before you execute it

Use this pattern for a batch change or for a change that is hard to undo:

1. Tell the agent to write the plan to a file, such as `plan.json`.
2. Run a script that checks the plan. Do not run it more than four times. If
   the fourth run does not exit 0, stop and report its output.
   - Exit 0: go to step 4.
   - Exit 1: go to step 3.
   - Exit 2: if the message is the usage line, correct the command and do
     step 2 again. Otherwise stop and report the error message.
3. Tell the agent to fix each `FAIL` line. Then do step 2 again.
4. Run the script that makes the change with `--dry-run`. Compare the output
   to the plan.
5. Run the script that makes the change without `--dry-run`.
