# Build a hook

Use this file to make a new hook, or to add one to a plugin. Copy from the
starter, `assets/hook-starter/` in this skill. It has three example hooks
that work, with their guidance files, wiring, and tests. Hooks need Node 22 or
later.

## Contents

- [Select the type](#select-the-type)
- [Select the tools](#select-the-tools)
- [Which files](#which-files)
- [One hook for all harnesses](#one-hook-for-all-harnesses)
- [The examples](#the-examples)
- [Names that must agree](#names-that-must-agree)
- [Add a hook to a plugin](#add-a-hook-to-a-plugin)
- [Limits of a guard](#limits-of-a-guard)
- [Limits of a rule](#limits-of-a-rule)
- [When something fails](#when-something-fails)
- [Harness limits](#harness-limits)
- [The IDs for a log](#the-ids-for-a-log)

## Select the type

The type is the function that the logic calls. The functions are in
`give-guidance.mjs`.

| Type | Function | Use when | How often | The text says |
|---|---|---|---|---|
| Rule | `giveOnce` | The agent must know a rule for a file that it reads or edits | One time for each session and agent. Again after a compaction or a clear | The rule, and one reason |
| Correction | `correctNow` | A check can find the error in a written file | After each edit with a hit | What to change, and what to use. Then: correct the lines that you wrote, and report the others |
| Stop one time | `stopOnce` | A file needs care before an edit, and no check can find the error | One time for each session, agent, and file | The points to check, then "do it again and it will pass" |
| Stop, then ask | `stopThenAsk` | A command can destroy work, but is sometimes necessary | Stops one time for each session, agent, and guidance file. Then asks each time | The danger, the safe way, and "run the command again. The user then decides" |
| Always stop | `alwaysStop` | A command is never correct, and a different method exists | Each time | The rule, and the correct method |

Use `severity: warn` for a rule and for a stop one time. Use `severity: block`
for the other three. Put two commands in one guidance file only if the danger and
the safe way are the same, because the first stop then counts for both.

A correction is advice (`context`), also with `severity: block`. To block, pass
`{ block: true }` as the fourth value of `correctNow`. Select it only if the
agent must not continue with such a line: a hit can be on a line that a
different agent wrote.

Read [hook-checks.md](hook-checks.md) to select the check
and to write the guidance file.

For a warning from a count, such as repeated calls, keep the count with
`readState` and `writeState` from `session-state.mjs`, and give `{ context }`.

## Select the tools

The matcher of a wiring entry selects the tools after which the hook starts.

| Case | Start the hook |
|---|---|
| A missed case is worse than an extra message, such as with a rule | After all tools, with no matcher. The cost is one Node start for each call |
| The logic needs the input of certain tools, such as with a checker or a guard | Only after those tools |

The starter reads only shell, read, and file-edit calls. For a different tool,
the logic must read `event.toolInput`.

## Which files

| What the hook does | Files |
|---|---|
| Gives text: a rule, a stop one time | Each file, also outside the project and in an excluded folder |
| Starts a checker, which starts a program | Only a file of the project, not in `EXCLUDED_PATH`, and only after an edit with a file tool that did not fail |

- **A hook that starts after a shell command starts no program and no config
  code of the project.** The command can have brought them there, for example
  with `git clone`.
- **A hook that checks files after a shell command does not know who wrote
  them.** It can tell an agent to correct the code of a different agent that
  works in the same folder. Give advice, not a block, and tell the agent to
  correct only its own lines.

## One hook for all harnesses

Write the logic one time, in Node. `harness-adapters.mjs` changes the input of
Claude Code, Codex, Copilot, and Devin to one event, and changes the result
back. If a tool or a field is missing, add it to the adapter, not to the logic.
Write a separate hook only for an event that the adapter cannot translate.

If a part needs the tools of a different language, the Node logic starts that
part. `ruff_runner.py` is an example. If the tools are missing, the hook
continues and gives a note.

The logic file exports `profiles` and `run(event)`.

| In the event | Value |
|---|---|
| `type` | `session-start`, `prompt`, `pre-tool`, `post-tool`, or `post-tool-failure` |
| `sessionId`, `agentId`, `source`, `prompt` | Text, or `null` |
| `cwd` | An absolute path |
| `tool` | `{ kind: 'shell', command }`, `{ kind: 'read', path }`, `{ kind: 'edit', fileChanges }`, or `{ kind: 'other' }`. `null` for the first two event types |

Each item of `fileChanges` has `action` (`write`, `edit`, or `delete`), `path`,
and `newText`.

`run` gives `null` to do nothing, or one of these: `{ deny }` before or after a
tool call, `{ confirm }` only before a tool call, or `{ context }`. After
`post-tool-failure`, give only `{ context }`.

`profiles` says when the hook is on. Use `['minimal', 'standard', 'strict']`
for a guard and `['standard', 'strict']` for each other hook. The user selects
one in `<NAME>_HOOK_PROFILE`, and `standard` is the default. The user turns off
one hook with its ID in `<NAME>_DISABLED_HOOKS`. `<NAME>` is the plugin name in
capitals, with `_` for each `-`.

## The examples

| Hook ID | Types | Wired to |
|---|---|---|
| `example:guard-command` | Always stop. Stop, then ask | Before a command |
| `example:stop-edit` | Stop one time | Before an edit |
| `example:file-rules` | Rule. Correction | After a read, an edit, or a shell command, also one that failed, and at session start |

Each example has these parts:

- `logic/example-<name>.mjs`
- `guidance/example-<name>/`
- One entry for each event in each of the four wiring files:
  `hooks/<harness>-hooks.json`, and `hooks.json` at the plugin root for Devin
- Its tests in `tests/example-hooks.test.mjs`

Change these parts of the files that you keep:

- **Each logic file:** the guidance folder in `DIRECTORY`, and the state name, to
  the name of your hook. In `example-file-rules.mjs`, also `HEADER`.
- **`example-guard-command.mjs`:** `PROGRAM`, and the two tables. Each code in a
  table is in the `detectors` of a guidance file, as `command:<code>`.
- **An opengrep `.yaml` file:** the rule. Its `id` is the code in `detectors` and
  the name of the file, with no dots.
- **`tests/example-hooks.test.mjs`:** the hook IDs, then the commands, files, and
  guidance IDs of the tests.

All text after the frontmatter of a guidance file goes to the agent, so put no
note for the author in it.

Remove what your hook does not use:

- **A guard with one table:** the other table, its call in `run`, and each import
  and function that only it used, such as `hasOption`.
- **Only corrections:** use `example:file-rules` with no `warn` file. Remove the
  tests "a file gets its rule one time", "a shell command that names a file",
  "a file outside the project", and "a failed shell command". Remove the read
  and shell tools from each matcher, and each entry for a failed call. Keep
  `run` and the session-start entry, because the hook also gives the notes about
  missing checkers.

## Names that must agree

| Name | Form |
|---|---|
| Hook ID | `<group>:<name>`, in lower case. For `<group>`, use the word of the present hooks with the same event and matcher. If there are none, use one word for what the hook does, such as `guard` or `check` |
| Logic file | `logic/<group>-<name>.mjs`. The runner finds it by this name |
| Guidance folder | `guidance/<group>-<name>/`, also in `DIRECTORY` in the logic |
| State name | `<group>-<name>`, in `STATE` in the logic. Two hooks must not share it |
| Wiring | The hook ID in each command. Copilot has it in `bash` and in `powershell` |
| Test | The hook ID in the constant `GUARD`, `STOP_EDIT`, or `FILE_RULES` |
| Guidance file | Its `id`, with `-` for each `.`, then `.md`. The ID is unique in the plugin |
| Command code | `command:<code>` in `detectors`, and the key `'<code>'` in a table of the logic, in single quotes |
| Plugin name | In `plugin-name.mjs`, and in the message of each command in `hooks.json` |

**A test with an old hook ID is skipped. It does not fail.** The test looks for
the logic file of the constant. If you rename the logic file and do not change
the constant, `fail 0` proves nothing about your hook.

## Add a hook to a plugin

If a present hook has the same type, event, and purpose, add a guidance file to
it, and for a guard also a row in its table. If this changes what the hook does
now, ask the user first. Two hooks must not find the same command. If no hook
fits, make a new one. Run each command from the root of the plugin.

1. If the plugin has tests, run them. Record the names of the tests that fail
   already.
2. If `hooks.json` at the plugin root has Copilot wiring
   (`{"version":1,"hooks":{...}}`), first move it to `hooks/copilot-hooks.json`
   and give that path in `plugin.json`. Change each test or script that reads the
   old path. If you do not move the file, `cp -n` does not copy the Devin wiring.

   Copy the shared files, also if the plugin has hooks. `-n` does not write over
   a present file. Ignore its warning `behavior of -n is non-portable`.

   ```bash
   STARTER="<path of this skill>/assets/hook-starter/hooks"
   mkdir -p hooks/logic hooks/guidance hooks/tests
   cp -n "$STARTER"/*.mjs "$STARTER"/*.json "$STARTER"/ruff_runner.py "$STARTER"/NOTICE.md hooks/
   cp -n "$STARTER"/../hooks.json .
   cp -n "$STARTER"/tests/harness-calls.mjs "$STARTER"/tests/{give-guidance,checks,guidance-files}.test.mjs hooks/tests/
   ```

   Keep all of them, also the ones that your hook does not use. The license
   requires `NOTICE.md` in each copy.
3. Change `my-plugin` to the name of the plugin in `hooks/plugin-name.mjs` and
   in each command of `hooks.json`. No test finds an old name, so run
   `grep -rn my-plugin hooks hooks.json`. Expect no output.
4. Copy the logic file and the guidance folder of one example to the same paths
   in `hooks/`, with the names of your hook. Copy `tests/example-hooks.test.mjs`
   to `hooks/tests/<group>-<name>.test.mjs`, and set the constant to your hook
   ID. Remove the tests of the other examples, and the constants, functions, and
   imports that only they use. Keep the test with the guidance folder deleted for
   a guard, and the test for a missing checker for a hook with a checker.
5. If a manifest names a different wiring file, keep it and use it as the
   present file. Remove the starter file that it replaces, and read the present
   file in `wiringOf` of the test. Devin is the exception: its wiring goes in
   `hooks.json` at the plugin root, so move a different Devin file there. Add
   the wiring to the file of each of the four harnesses:
   - **A file from the starter:** change the ID of the example that you use.
     Remove the entries of the other examples, and each event with no entry.
   - **A present file:** add the entries that the starter has for the example,
     with your hook ID and plugin name. If the event has an item with the same
     matcher, put the entry last in its `hooks` list. If not, and always for
     Copilot, add a new item after the last one with that matcher, or at the end
     of the event. If a present test has a list of the hooks, add your ID at the
     same place.
   - A hook with `giveOnce` also needs the session-start entry.
6. Set `hooks` in each manifest, but keep a name that step 5 kept. Give
   `.devin-plugin/plugin.json` no `hooks` field: in one Devin Cloud test, hooks
   from a path in the manifest did not run.

   | Manifest | Value of `hooks` |
   |---|---|
   | `.claude-plugin/plugin.json` | `"./hooks/claude-hooks.json"` |
   | `.codex-plugin/plugin.json` | `"./hooks/codex-hooks.json"` |
   | `plugin.json` (Copilot) | `"./hooks/copilot-hooks.json"` |
   | `.devin-plugin/plugin.json` | No `hooks` field. Devin loads `hooks.json` |

   If `.devin-plugin/plugin.json` is missing, make it with the
   `name`, `version`, and `description` of the Claude manifest. If a generator
   writes a manifest or the README, change its source. If you do not have the
   source, tell the user that the next run removes your change.
7. Change the cases in the test to your commands or files, and run it. Expect
   that each case that must give guidance fails because the guidance is missing.
   A failure in `wiringOf` shows an error in step 5 and proves nothing about the
   hook.
8. Change the logic and the guidance.
9. Run `node --test hooks/tests/*.test.mjs`. Expect `fail 0`, or only the names
   from step 1. Then read the `skipped` count and each reason. Expect no
   `no logic file for`. If a test of your hook is skipped because its checker is
   not installed, report that it did not run.
10. Correct the text for users in the README, and in each description in the
    manifests that names or counts the hooks. The README tells what the hook
    does, that hooks need Node 22 or later on `PATH`, which checkers they need,
    and how to turn a hook off.
11. Run the checks of the repository. Correct each list of hooks, manifest, or
    version that they report.
12. Install the plugin in each harness. Make the hook run one time, for example
    with a file that breaks the rule, and see its message in the session. For a
    harness that is not available, report `not tested`. A pass of `node --test`
    does not prove that a harness loads the hook.

## Limits of a guard

The tables in the logic find the command. Thus a broken guidance file cannot
hide a dangerous command. Keep `askIfFails` around `run`. The guard does not
read a command with more than 10,000 characters. It asks the user.

The example reads the full line, the script after `-c`, and the text in `$(...)`
and in backticks. It does not see these commands:

- Quoted text that a different program runs: `eval "..."`, `ssh host "..."`, or
  `echo "..." | sh`
- A command in a heredoc, a variable, an alias, or a script file
- Words that `xargs` reads from stdin. The words after `xargs` are read
- A quoted `$(...)` with a parenthesis inside, such as
  `out="$(terraform destroy -var 'a=(1)')"`
- A program path with `\`, as on Windows and in PowerShell:
  `C:\tools\terraform.exe destroy`
- A program name from a substitution: `$(which terraform) destroy`

It also stops some commands that do nothing, such as `echo terraform destroy`
and `echo '$(terraform destroy)'`.

## Limits of a rule

The example finds a file in the path of a read or an edit, and in each word of a
shell command that has an extension, such as `app.py`, `*.py`, or the target of
a heredoc. It does not see:

- A file that a script or a program writes, if the command does not name it,
  such as with `make gen` or `git checkout main`
- A name with no extension, such as `Dockerfile` or a script with a `#!` line
- A name from a variable, or from a list such as `*.{py,pyi}`
- A name in the output of a command, such as from `git diff`
- A file of a tool that is not a shell or a file tool, such as an MCP tool
- A failed read or edit

No checker runs on a file that a shell command wrote. A command that only names
a file, such as `rm app.py`, also gives the rule.

For a hook that sees more, read `hooks/code-quality/` of the nikki-stack plugin,
which has this skill. `touched-files.mjs` also walks the directories, and
`written-files.mjs` asks Git for the changed lines and checks the files that a
shell command wrote.

## When something fails

| Case | Result |
|---|---|
| A checker is missing, fails, or is too slow | Work continues. The agent gets [a note](hook-checks.md#when-a-check-does-not-run) |
| A guidance folder is missing, or a file is broken | A notice on stderr. The other files still work |
| The same, for a guard | `stopThenAsk` asks immediately. `alwaysStop` stops, with the `effect` text from the logic |
| The state cannot be written | `stopThenAsk` asks. `stopOnce` lets the edit pass, with a notice. `giveOnce` gives no text, with a notice |
| There is no session ID | `stopThenAsk` asks. `stopOnce` lets the edit pass, with a notice |
| `run` of a guard throws | `askIfFails` asks |
| `run` of a different hook throws | A notice on stderr. The tool call continues |
| Node is missing, the logic file does not load, or the input cannot be read | The tool call continues, also past a guard |
| The hook uses more than 8 seconds | The same |

Thus a guard decreases the risk, but it is not a guarantee.

`giveOnce` sends 9,000 characters or less in one message. The other texts come
with the next call. Keep each text below 8,000 characters, because a text that
is too long never comes.

## Harness limits

The adapter does these conversions. Do not write them in the logic.

| | Claude Code | Codex | Copilot | Devin |
|---|---|---|---|---|
| `confirm` before a tool call | Asks the user | Stops | Asks the user | Stops |
| `deny` after a tool call | Block | Block | Context | Context |
| A correction with no `block` | Context | Context | Context | Context |
| A failed shell command | `PostToolUseFailure` | `PostToolUse`, with no sign of the failure | `postToolUseFailure`, or `postToolUse` | `PostToolUse`, with `success: false` |
| Reads with a file tool | Yes | No. A rule comes after a shell command or an edit | Yes | Yes |
| `agentId` | From the input | From the input | Always `null` | From the input |

- Where `confirm` stops, the adapter adds a text that tells the agent to ask the
  user to run the command. Use the same guidance text for all harnesses.
- When `agentId` is `null`, subagents with the same session ID share one record.
  A subagent can then miss a rule or a one-time stop.
- Give no `context` before a tool call. Copilot and Devin do not document it.
- Devin can continue when a plugin hook fails, so a guard is advice there.
- Devin Cloud starts hooks with a small system `PATH`, without `~/.local/bin` or
  the mise shims. A command must find its program itself, as the starter does.

## The IDs for a log

Each result of a function in `give-guidance.mjs` has `guidanceIds`, the list of
the IDs of the texts in that result. The list is empty when a guard only asks.
The adapter does not send this field to the harness. The starter has no log. If
your logic makes its own result from guidance files, add `guidanceIds` to it.
