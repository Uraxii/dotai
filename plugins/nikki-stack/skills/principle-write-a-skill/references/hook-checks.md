# Checks and guidance files for a hook

Use this file to select a check, to write its guidance file, and to test it.
Read [build-a-hook.md](build-a-hook.md) for the hook that uses them. Paths of
code are below `hooks/` of the plugin. The starter has the same paths below
`assets/hook-starter/hooks/`.

## Contents

- [Select a check](#select-a-check)
- [The guidance file](#the-guidance-file)
- [From a hit to its guidance](#from-a-hit-to-its-guidance)
- [Write and test a text pattern](#write-and-test-a-text-pattern)
- [Use a linter](#use-a-linter)
- [Write and test an Opengrep rule](#write-and-test-an-opengrep-rule)
- [When a check does not run](#when-a-check-does-not-run)

## Select a check

Take the first one that is sufficient. The examples are in `guidance/` of the
starter.

| Check | Use when | Example |
|---|---|---|
| File type or path, with no checker | The rule applies to each file of a type or a path | `example-file-rules/example-python-log-not-print.md`, `example-stop-edit/example-ci-workflow.md` |
| `command` | The hook must stop a command before it runs | `example-guard-command/example-terraform-destroy.md` |
| `text` | One line of the file shows the error | `example-file-rules/example-python-no-breakpoint.md` |
| `ruff`, `eslint`, `shellcheck` | A linter that the project uses already has a rule for the error | [Use a linter](#use-a-linter) |
| `opengrep` | The error is in the structure of the code, such as a call without an argument, or a call on more than one line | `example-file-rules/example-python-request-timeout.md` |

If a pattern gives false hits that you cannot remove, go to the next check. If
no check is correct, use the file type.

## The guidance file

Each type of guidance uses the same keys:

```
---
id: example.python.no-breakpoint
languages: python
severity: block
enabled: true
detectors: text:breakpoint
pattern: ^\s*breakpoint\(\)
---
Remove `breakpoint()`. To record a value, use `logging.debug`.
```

Write one `key: value` on each line. The file is not YAML: a value has no quotes
and no second line. The text after the frontmatter goes to the agent.

| Key | Necessary | Value |
|---|---|---|
| `id` | Yes | Unique in the plugin. The file name is the ID with `-` for each `.` |
| `severity` | Yes | `warn`: information. `block`: the agent gets it only after a hit |
| `enabled` | Yes | `true` or `false` |
| `detectors` | Yes. Empty only for `warn` | A list of `checker:code`, with commas |
| `languages` | No | A list of `python`, `javascript`, and `typescript`. With no `languages`, the file applies to all files. A `block` file with `ruff` or `eslint` needs this key |
| `paths`, `exclude` | No | Lists of globs from the root of the project. `*` also matches `/`. A glob can start at any directory. A file outside the project is matched by its full path |
| `pattern` | Only with `text:` | One JavaScript regular expression |

For a different file type, use `paths`, for example `paths: *.tf`. You can also
add a line to `EXTENSIONS_BY_LANGUAGE` in `guidance-files.mjs`.

`tests/guidance-files.test.mjs` finds a wrong key, a wrong file name, a pattern
in quotes, and a checker that does not exist.

## From a hit to its guidance

A check gives a code. The hit `checker:code` leads to each guidance file that
has the same text in `detectors`. The agent then gets the ID, the text, and the
place of the hit. For a command, it gets the `effect` text from the logic, and no
place.

| Checker | The code is | Where the rule is |
|---|---|---|
| `command` | A name that you select | A table in the logic file of the hook |
| `text` | A name that you select | `pattern` in the same guidance file |
| `ruff`, `eslint`, `shellcheck` | The code of the linter | In the linter |
| `opengrep` | The ID of the rule, with no dots | `opengrep/<code>.yaml` in the guidance folder |

- One guidance file can list several detectors, but only one `text:` detector.
- All checkers but `command` run only after an edit with a file tool, only for
  `block` files, and only on a file of the project that is not in
  `EXCLUDED_PATH`.
- After an edit, a hit counts only if the agent wrote one of its lines. After a
  write of the full file, each hit counts.
- `ruff` runs only on Python. `eslint` runs only on JavaScript and TypeScript.
  The other checkers run on each file that the guidance file applies to, so set
  `languages` or `paths`.

## Write and test a text pattern

The hook tests the pattern in Node, on each line, with no flags. Ripgrep or
grep only helps you to write it. The user needs neither.

1. In a new temporary folder, write `match.txt` with lines that must match. Use
   real lines, with different spaces and arguments.
2. Write `no-match.txt` with lines that look almost the same but must not match:
   a comment, a longer name, text in quotes, and the correct code.
3. Run `rg -n '<pattern>' match.txt no-match.txt`. Expect each line of
   `match.txt` and no line of `no-match.txt`. With no ripgrep, use `grep -nE`.
4. Try it on real files: `rg -n -uu -g '*.py' '<pattern>' <project>`, or
   `grep -rnE --include='*.py' '<pattern>' <project>`. If a hit is correct code,
   add its line to `no-match.txt` and repair the pattern.
5. Run the pattern in Node, because the hook uses Node. Expect the same lines as
   in step 3:

   ```bash
   node -e 'const [, pattern, file] = process.argv; require("node:fs").readFileSync(file, "utf8").split(/\r?\n/).forEach((line, i) => new RegExp(pattern).test(line) && console.log(i + 1, line))' '<pattern>' match.txt
   ```

6. Put one line of each file in the test of the hook: one that gives the
   correction, and one that passes.

Traps:

- **Plain text:** `.`, `(`, `[`, `$`, `*`, `+`, `?`, and `|` have a special
  meaning. Put `\` before them.
- **Full words:** `print` also matches `blueprint`. Use `\bprint\b`. `\b` also
  matches next to `-` and `.`, so `\brm\b` matches `rm-old`.
- **Ignored files:** `rg` does not search hidden files and files in
  `.gitignore`. Use `-uu`, because the hook does check them. The hook does not
  check only the files of `EXCLUDED_PATH` in `guidance-files.mjs`, for example
  `node_modules/`, and the files outside the project.
- **Look-ahead:** `(?!x)` works in Node. In ripgrep it needs `rg -P`, and
  `grep -E` does not have it.
- **`\d`:** `grep -E` does not have it. Write `[0-9]`.
- **Upper and lower case:** the hook has no flag for it. Write `[Tt]odo`.
- **Nested repeats:** a pattern such as `^(\w+\s?)*$` is fast in ripgrep, but in
  Node it can run for minutes on one long line. The hook cannot stop it. The
  harness then stops the hook, and all its guidance is lost. Do not put a repeat
  in a repeat. In step 5, also try a line of 40 letters with `!` at its end.

## Use a linter

1. Run the linter on a file with the error, and read the code in its output:
   `ruff check --output-format json <file>`, `eslint --format json <file>`, or
   `shellcheck --format json1 <file>`. ShellCheck prints only a number. Write
   `SC` before it.
2. Write the guidance file with this code in `detectors`:

   ```
   ---
   id: example.script.quote-variable
   paths: *.sh, *.bash
   severity: block
   enabled: true
   detectors: shellcheck:SC2086
   ---
   Quote each variable: `"$name"`. Without quotes, a space splits the value.
   ```

3. Make sure that the linter gives the code in the project:
   - **Ruff:** the hook adds the code to the selected codes. If the project
     ignores the code, there is no hit. The hook also needs `python3` 3.11 or
     later.
   - **ESLint:** the config of the project must have the rule at the level
     `error`. A warning is not a hit.
   - **ShellCheck:** it does not read zsh files. The agent then gets a note.
4. Test a file with the error and a correct file through the hook.

The hook looks for a program in `node_modules/.bin` and `.venv` of the project
first, then on `PATH`. ESLint also runs the config of the project. Thus the hook
runs code of the project.

For a different linter, write a runner in `checkers.mjs`:

- Add it to `RUNNERS`, and to `LINTERS_BY_LANGUAGE` or
  `CHECKERS_FOR_ALL_LANGUAGES`.
- Give a list of `{ line, endLine, code }`. `endLine` is optional.
- Start the program with `runProgram`, with its correct exit codes.
- Throw `notChecked` when it cannot read the file, so that a failure does not
  look like a clean file.
- Test it with recorded output, and with an empty `PATH`.

## Write and test an Opengrep rule

1. Copy `guidance/example-file-rules/opengrep/request-without-timeout.yaml` of
   the starter to the `opengrep/` folder in your guidance folder.
2. Give the file and the `id` in it the same name, with no dots. Use this name
   in `detectors`.
3. Change the patterns. `pattern` finds code, and `pattern-not` removes the
   correct code. `...` is any number of arguments, and `$T` is any one value. The
   agent does not see `message`. It gets the text of the guidance file. For code
   with two forms, use `pattern-either` in place of `pattern`:

   ```yaml
   patterns:
     - pattern-either:
         - pattern: requests.get(...)
         - pattern: requests.post(...)
     - pattern-not: requests.$F(..., timeout=$T, ...)
   ```

4. Write a trial file with code that must match and code that must not: the
   correct call, a call on more than one line, the same text in a comment, and
   the same method on a different object.
5. Run the command that the hook uses, from your guidance folder:

   ```bash
   opengrep scan --json --quiet --config opengrep/<code>.yaml <trial file>
   ```

   Expect the correct `start.line` for each entry in `results`, and an empty
   `errors`. A hit does not change the exit code, which is 0.
6. Run the same command on the real files of a project. If a hit is correct
   code, add it to the trial file and repair the rule.
7. Test the rule through the hook. If Opengrep is not installed, the test is
   skipped. Then report that the rule is not tested.

## When a check does not run

The hook does not install a tool and does not stop the work. The agent gets a
note, so that a missing check does not look like a clean file:

```
[check-failed.opengrep] opengrep did not check app.py (opengrep not installed). Not checked: example.python.request-timeout.
```

- **A missing program, or ESLint with no config:** one note for each session and
  agent. It names 10 files or less.
- **Each other failure:** one note for each file, and again when its reason
  changes. Examples are a bad exit code, output that cannot be read, and a file
  that was read only in part. All linter and Opengrep runs of one tool call
  share 5 seconds.
- **One wrong rule stops the other rules of its checker for that file.** Ruff
  with a code that it does not know, or Opengrep with a rule file that is not
  valid, checks nothing. The note names each guidance that was not checked.
  Repair the wrong rule first. The other checkers still run.
- **These do not stop the other rules:** a wrong `text` pattern, and an Opengrep
  rule file that is missing.
- The user decides if a missing tool is installed.
