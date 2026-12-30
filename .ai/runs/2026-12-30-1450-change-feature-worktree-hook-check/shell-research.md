# Research for items 4 to 7

"Tested" means that an agent ran it. All other facts come from documentation or source code, from 2026-12-30.

## Six rules for commands that a user can read and approve (accepted by the user)

1. Give a short description of what the command does and changes.
2. One job for each command.
3. Each step on its own line, with short lines.
4. Long options where the tool has them. `rm`, `sed`, and `date` on macOS accept only short options. `grep` accepts long ones.
5. Keep changes separate from reads.
6. A program of more than a few lines goes in a named script file. Its header comment says what it reads, changes, and deletes.

Block only a long program inside a command (`python -c`, a heredoc). Never block long lines or joined commands: of 103 recorded commands, 80% have a line of more than 120 characters and 84% join 4 or more commands. Send the rules one time, with the first command or file for that shell.

## Bash and sh

Versions: macOS has 3.2. Ubuntu 22.04 5.1, 24.04 5.2, 26.04 5.3. Debian 13 5.2.37. RHEL 9 5.1.8, RHEL 10 5.2.

Not in 3.2 (tested on a 3.2.57 build):

| Do not use | Use |
|---|---|
| `declare -A` | `case`, or two arrays |
| `mapfile` | `while IFS= read -r line; do a+=("$line"); done < <(cmd)` |
| `${x,,}` | `tr` |
| `\|&` | `2>&1 \|` |
| `&>>f` | `>>f 2>&1` |
| `globstar` | `find` |
| `wait -n` | `wait "$pid"` |
| empty array with `set -u` | `${a[@]+"${a[@]}"}` |
| `${x@Q}` | `printf '%q'` |

`sed -i.bak` works on macOS and Linux.

Smells, with ShellCheck codes: SC2086 and SC2046 not quoted; SC2089 and SC2090 arguments in a string; SC2045 `for f in $(ls)`; SC2164 `cd` not checked; SC2155 `local x=$(cmd)`; SC2015 `a && b || c`; SC2030, SC2031, SC2162 `cmd | while read`; SC3010, SC3043, SC3040 Bash forms in sh. ShellCheck reads stdin with `-`, has `-f json1`, and refuses zsh and fish.

## All shells

Smells: cryptic short flags and aliases, a long one-liner, `eval` or `Invoke-Expression`, hidden errors, error text on stdout. More than 100 lines or complex flow: use a structured language.

## PowerShell

Versions: 5.1 is in Windows (`powershell.exe`). 7.6 LTS and 7.7 are supported (`pwsh`). 7.4 and 7.5 ended on 2026-11-10.

- Not in 5.1: `&&` and `||` (use `if ($?)`), ternary, `??`, `?.`, `ForEach-Object -Parallel`.
- In 5.1, give `-Encoding` always (`utf8` adds a BOM). Embedded quotes to native programs break. `curl` and `wget` are aliases.
- Delete: `Remove-Item -LiteralPath ... -Recurse -Force`. `-WhatIf` can really delete symlinks and junctions (PowerShell issue 16664, open).
- PSScriptAnalyzer: PSAvoidUsingCmdletAliases, PSAvoidUsingPositionalParameters, PSPossibleIncorrectComparisonWithNull, PSAvoidUsingEmptyCatchBlock, PSAvoidUsingWriteHost, PSMisleadingBacktick, PSPossibleIncorrectUsageOfRedirectionOperator, PSUseUsingScopeModifierInNewRunspaces, PSAvoidUsingInvokeExpression.

## fish (3.6 to 4.10)

- `set x 1`, not `x=1`. `set x = 1` stores two values. `set -q x; or set x d` gives a default.
- `for ... end`, `if ... end`, `function f ... end`. `$status`, `$argv`, `count $argv`, `string replace`, `math`, `test a = b`.
- No heredoc and no `<(...)`: use `psub`.
- Since: `&&` 3.0, `VAR=x cmd` 3.1, `$()` 3.4, `{ }` grouping 4.1.
- Checks: `fish --no-execute`, `fish_indent --check`.

## zsh

No word splitting. A glob with no match stops the command. Arrays start at 1. `zsh -n` checks only the syntax.

## xonsh (the user said "conch shell")

- File type `.xsh`, not yet in `languages.json`. Shebang `#!/usr/bin/env xonsh`.
- `$NAME = 'Peter'`, `del $NAME`, `if !(test -f $FILE):`, `!(cmd).rtn`, `$[ls -l]` forces a subprocess, `@$(cmd args)`. Backticks are regex globs.
- 0.25.0 (2026-10-22): `${'B'}` with a list gives one argument. Use `@($B)`.
- No linter found. Not supported by the plan: nushell and cmd.

## Opengrep

- Fork of Semgrep, LGPL-2.1, version 2.2.0. Supports Bash (upstream calls it experimental), Python, JavaScript, TypeScript, C#, Go, Rust. Not PowerShell, fish, zsh, xonsh, or GDScript.
- `--json`, and `--config <local file>`. The default `auto` downloads rules, so always give a local file.
- Install commands from its README: `curl -fsSL https://raw.githubusercontent.com/opengrep/opengrep/main/install.sh | bash`, and `irm https://raw.githubusercontent.com/opengrep/opengrep/main/install.ps1 | iex` on Windows. They run a downloaded script, so the agent asks the user first.
- Not tested: one download here failed (404, wrong URL).
- Planned metadata: `detectors: opengrep:<rule>`.

## Logs

- An agent that runs a script saves the output and the errors in a log and says where it is. Not for short commands. A subagent puts the important lines in its report.
- A script that an agent writes logs each important step with the time, what it changes or deletes before it does it, and errors with detail. This applies to Python too.
- Location: `.ai/logs/<script>-<time>.log`. Check that Git ignores it. No secrets.
- The exit code stays correct: `set -o pipefail` with `tee` (tested, exit code 3 was kept).

## Reference files: the types of work

Find and search. The same step for many files. Change text in many files. JSON. Run checks and stop at the first failure. Errors and retry. Download and check. Temporary folder. Long program in a script file.

## Metadata

Same format as `skills/principle-code-quality/guidelines/*.md` (`id`, `languages`, `scope`, `severity`, `enabled`, `detectors`). Planned new fields: `versions`, for example `bash <4.0`, and `task` for the reference examples.
