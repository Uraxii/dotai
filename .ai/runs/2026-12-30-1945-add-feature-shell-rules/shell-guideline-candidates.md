# Candidates for more shell guidelines

**31 candidates.** The user did not select them yet, and they are not in `shell-guideline-inventory.md`. All are recommended. In each table, the most valuable one is first.

**Where they come from**

- The references in `shell-references.md`.
- Instructions that other people give their agents. One researcher read about 25 published skill files. A second one opened 341 public projects: about 265 have an agent file, and about 25 have real rules for scripts.
- "Tested here" means that the failure was seen in a real shell on 2026-12-30. A guideline with "no" has only its sources.

**What was selected:** guidelines that prevent a wrong result or damage. Style is not in the list. Two small studies of agent instructions support short rules that are not obvious ([1](https://arxiv.org/abs/2602.11988), [2](https://arxiv.org/abs/2604.11088)). They did not test shell scripts.

## All shells (9)

| Guidance that the agent gets | What it prevents | Languages | ID | Source | Tested here |
|---|---|---|---|---|---|
| A check that examined nothing must fail. Count the items, and stop if the count is 0 | A green result from a check that never ran | all five | `shell.check.zero-items` | [Trail of Bits](https://github.com/trailofbits/skills/blob/HEAD/AGENTS.md), [laurigates](https://github.com/laurigates/claude-plugins/blob/HEAD/.claude/rules/shell-scripting.md), [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md) | Bash, sh |
| Never put a value from outside into `eval`, `sh -c`, `Invoke-Expression`, or the text of a CI step such as `${{ ... }}`. Give it as an environment variable or an argument, and use it in quotes | A value, such as a pull request title, that runs as a command | all five | `shell.input.no-code` | [melange](https://github.com/chainguard-dev/melange/blob/HEAD/AGENTS.md), [Microsoft dev-proxy](https://github.com/microsoft/dev-proxy/blob/HEAD/.github/instructions/scripts-workflows.instructions.md), [Google](https://google.github.io/styleguide/shellguide.html), [Microsoft](https://learn.microsoft.com/en-us/powershell/scripting/security/preventing-script-injection) | no |
| Do not put a password or a token in the arguments of a command, in the output, or in a script. Read it from the environment or stdin. Turn off `set -x` near it | Secrets in CI logs and in the list of processes | all five | `shell.secret.exposure` | [OpenShift](https://github.com/openshift/release/blob/HEAD/AGENTS.md), [Elasticsearch](https://github.com/elastic/elasticsearch/blob/HEAD/.buildkite/AGENTS.md) | no |
| Send messages and errors to stderr. Print only the result to stdout | `x=$(f)` that contains message text together with the result | all five | `shell.output.stdout-data` | [Google](https://google.github.io/styleguide/shellguide.html), [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md) | bash, zsh, fish |
| Find the files of a script from the folder of the script, not from the current folder. Bash: `cd "$(dirname "${BASH_SOURCE[0]}")" \|\| exit 1`. zsh: `${0:a:h}`. fish: `(status dirname)`. PowerShell: `$PSScriptRoot` | A script that works only when it starts in one folder | all five | `shell.path.script-folder` | [Sentry Unity](https://github.com/getsentry/sentry-unity/blob/HEAD/.agents/skills/unity-ci-review/references/powershell.md), [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md) | yes, all five |
| Check each tool that is not standard before you use it: `command -v jq >/dev/null \|\| { echo "jq is missing" >&2; exit 1; }` | A script that stops halfway, or continues with no data | bash, zsh, fish | `shell.command.check-installed` | [ECMWF](https://sites.ecmwf.int/docs/ifs-arpege-coding-standards/shell/guidelines/index.html), [laurigates](https://github.com/laurigates/claude-plugins/blob/HEAD/.claude/rules/shell-scripting.md) | bash, zsh, sh |
| Use `jq -er`, and check the status. `jq -r .id` prints `null` with status 0 if the field is missing. Do not use `// true` for a boolean: `false` becomes `true` | The text `null` that is used as an ID or a path | bash, zsh, fish | `shell.json.empty-value` | [Elasticsearch](https://github.com/elastic/elasticsearch/blob/HEAD/.buildkite/AGENTS.md) | bash, zsh, sh |
| If a script runs on macOS and Linux, do not use options that only GNU tools have, such as `grep -P`, `readlink -f`, and `date -d` | A script that works on Linux and fails on macOS | bash, zsh, fish | `shell.command.gnu-and-bsd` | [Microsoft dev-proxy](https://github.com/microsoft/dev-proxy/blob/HEAD/.github/instructions/scripts-workflows.instructions.md), [laurigates](https://github.com/laurigates/claude-plugins/blob/HEAD/.claude/rules/shell-scripting.md) | no, macOS is necessary |
| Write or download to a temporary name in the same folder, then move it to the final name | A file that is only half written, and that the next run accepts as complete | all five | `shell.file.complete-result` | [Sentry Unity](https://github.com/getsentry/sentry-unity/blob/HEAD/.agents/skills/unity-ci-review/references/powershell.md), [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md) | no |

## Bash and zsh (14)

| Guidance that the agent gets | What it prevents | Languages | ID | Source | Tested here |
|---|---|---|---|---|---|
| Do not trust `set -e` in a function that is called from `if`, `&&`, or `\|\|`. It is off there. Check each important command | A function that continues after a failure and reports success | bash, zsh | `bash.status.set-e-limits` | [nvm](https://github.com/nvm-sh/nvm/blob/HEAD/AGENTS.md), [melange](https://github.com/chainguard-dev/melange/blob/HEAD/AGENTS.md), [ShellCheck SC2310](https://www.shellcheck.net/wiki/SC2310) | bash, zsh |
| Save the status immediately: `rc=0; cmd \|\| rc=$?`. In `if ! cmd; then`, `$?` is 0 | A failure that exits with status 0 | bash, zsh | `bash.status.save-code` | [Elasticsearch](https://github.com/elastic/elasticsearch/blob/HEAD/.buildkite/AGENTS.md) | bash, zsh, sh |
| With `pipefail`, do not use `cmd \| grep -q x`. Save the output first: `out=$(cmd); grep -q x <<<"$out"` | A text that is found, but reported as not found | bash, zsh | `bash.status.grep-quiet` | [laurigates](https://github.com/laurigates/claude-plugins/blob/HEAD/.claude/rules/shell-scripting.md), [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md) | bash, zsh |
| Wait for each background job by its ID: `wait "$pid"`. `wait` with no ID gives 0 also after a failure | A failed job that looks successful | bash, zsh | `bash.status.background` | [NVIDIA Dynamo](https://github.com/ai-dynamo/dynamo/blob/HEAD/.ai/bash-launch-guidelines.md), [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md) | bash, zsh |
| In a file that other scripts load with `source`, use `return`, not `exit`. Do not change the options or the folder of the caller | A file that stops the script, or the shell of the user | bash, zsh | `bash.source.exit` | [acme.sh](https://github.com/acmesh-official/acme.sh/blob/HEAD/.github/copilot-instructions.md), [nvm](https://github.com/nvm-sh/nvm/blob/HEAD/AGENTS.md) | bash, zsh, sh |
| Put `--` or `./` before a path from outside: `cat -- "$file"` | A file with the name `-n` or `-rf` that is read as an option | bash, zsh | `bash.path.leading-dash` | [Wheeler](https://dwheeler.com/essays/filenames-in-shell.html), [Google](https://google.github.io/styleguide/shellguide.html) | bash, zsh |
| Compare numbers with `(( a > b ))` or `[ "$a" -gt "$b" ]`. In `[[ ]]`, `>` compares text | `[[ 10 > 9 ]]` is false | bash, zsh | `bash.number.compare` | [Lustre](https://wiki.lustre.org/Lustre_Script_Coding_Style), [ShellCheck SC2071](https://www.shellcheck.net/wiki/SC2071) | bash, zsh |
| Check that a value is a number before you calculate with it: `[[ $n =~ ^[0-9]+$ ]]`. For a number that can start with 0, use `10#$n` | A value that runs as a command in Bash, and `010` that is read as 8 | bash | `bash.number.validate` | [iliaal](https://github.com/iliaal/ai-skills/blob/HEAD/skills/linux-bash-scripting/SKILL.md), [porada](https://github.com/porada/domfiles/blob/HEAD/skills/posix-shell-scripting/SKILL.md) | bash |
| Declare the variables of a function with `local` | A function that changes a variable of the caller, such as `i` in a loop | bash, zsh | `bash.function.local-variable` | [Google](https://google.github.io/styleguide/shellguide.html) | bash, zsh |
| In a `while read` loop, give `</dev/null` to programs such as `ssh` and `ffmpeg` | A loop that stops after the first line | bash, zsh | `bash.loop.stdin` | [ShellCheck SC2095](https://www.shellcheck.net/wiki/SC2095) | bash, zsh, with `cat` |
| Read lines with `IFS= read -r line` | Backslashes and spaces that disappear. 12% of the scripts in the study have this | bash, zsh | `bash.input.read-raw` | [ShellCheck SC2162](https://www.shellcheck.net/wiki/SC2162), [Bash in the Wild](https://cs.uwaterloo.ca/~cnsun/public/publication/tosem22/tosem22.pdf) | bash, zsh |
| Print a value with `printf '%s\n' "$x"`, not with `echo`. Do not use a value as the format of `printf` | A value such as `-n` that prints nothing, and `\n` that is different in sh and Bash | bash, zsh | `bash.output.printf` | [ChromiumOS](https://www.chromium.org/chromium-os/developer-library/reference/style-guides/shell/), [ShellCheck SC2059](https://www.shellcheck.net/wiki/SC2059) | bash, zsh, sh |
| Write `cmd >log 2>&1`, not `cmd 2>&1 >log` | A log with no errors in it | bash, zsh | `bash.redirect.order` | [ShellCheck SC2069](https://www.shellcheck.net/wiki/SC2069) | bash, zsh |
| Use double quotes when a variable must have its value. Write `"$HOME/x"`, not `"~/x"` | `'$v'` and `"~/x"` stay as they are, so the script uses the wrong text or folder | bash, zsh | `bash.quote.no-expansion` | [ShellCheck SC2016](https://www.shellcheck.net/wiki/SC2016), [ShellCheck SC2088](https://www.shellcheck.net/wiki/SC2088) | bash, zsh |

## PowerShell (8)

| Guidance that the agent gets | What it prevents | Languages | ID | Source | Tested here |
|---|---|---|---|---|---|
| To stop a script after a failure, use `throw` or `exit 1`, not `Write-Error` | `Write-Error` that gives exit code 0, so CI passes | powershell | `ps.error.throw` | [Sentry Unity](https://github.com/getsentry/sentry-unity/blob/HEAD/.agents/skills/unity-ci-review/references/powershell.md) | yes |
| Do not assign to `$args`, `$input`, or `$matches`. Names ignore case: `$name` and `$Name` are the same variable | A parameter that is overwritten with no error | powershell | `ps.variable.name` | [PowerShell](https://github.com/PowerShell/PowerShell/blob/HEAD/.github/instructions/powershell-automatic-variables.instructions.md), [Microsoft testfx](https://github.com/microsoft/testfx/blob/HEAD/.github/agents/expert-reviewer.agent.md) | yes |
| Write `"$($obj.Prop)"`, not `"$obj.Prop"` | Text such as `@{Prop=5}.Prop` in a path or a message | powershell | `ps.string.property` | [Sentry Unity](https://github.com/getsentry/sentry-unity/blob/HEAD/.agents/skills/unity-ci-review/references/powershell.md) | yes |
| Put `@( )` around a command when you use its result as a list: `$files = @(Get-ChildItem)` | One result is not a list, and no result is `$null`. With strict mode, `.Count` then stops the script | powershell | `ps.array.always-array` | [Sentry Unity](https://github.com/getsentry/sentry-unity/blob/HEAD/.agents/skills/unity-ci-review/references/powershell.md) | yes |
| Each value that a function does not catch goes into its result. Use `$null = ...` for a call that you do not need | An unexpected value in the result of a function | powershell | `ps.function.extra-output` | [about_Return](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_return) | yes |
| Write `$null -eq $x`, not `$x -eq $null` | A list that is compared item by item, with a wrong result | powershell | `ps.comparison.null` | [PSScriptAnalyzer](https://learn.microsoft.com/powershell/utility-modules/psscriptanalyzer/rules/possibleincorrectcomparisonwithnull) | yes |
| Give a script that deletes or changes many things `[CmdletBinding(SupportsShouldProcess)]`, and check `$PSCmdlet.ShouldProcess(...)` before each change. The user can then try it with `-WhatIf` | A delete of the wrong files, with no way to try it first | powershell | `ps.delete.what-if` | [PSScriptAnalyzer](https://learn.microsoft.com/powershell/utility-modules/psscriptanalyzer/rules/useshouldprocessforstatechangingfunctions) | yes |
| In `ForEach-Object -Parallel` and `Start-Job`, use `$using:x` for a variable from outside | A variable that is empty in the parallel part, with no error | powershell | `ps.parallel.using` | [PSScriptAnalyzer](https://learn.microsoft.com/powershell/utility-modules/psscriptanalyzer/rules/useusingscopemodifierinnewrunspaces) | yes, `-Parallel` |

I found no more for fish and xonsh alone. They get the shared ones.

## Number of guidelines for each shell

| Shell | Accepted now | With all candidates and changes |
|---|---|---|
| Bash, sh | 15 | 44 |
| zsh | 9 | 43 |
| PowerShell | 10 | 31 |
| fish | 9 | 27 |
| xonsh | 5 | 18 |

For comparison: TypeScript and GDScript have 36, Python 30, C# 28, and JavaScript 19. One message to the agent holds 9,000 characters. The rest comes with the next read or edit.

## Changes to guidelines that are already accepted

| Guideline | Change | Reason |
|---|---|---|
| `bash.temporary.folder` | In sh, also use `trap 'exit 130' INT` and `trap 'exit 143' TERM` | In dash, the `EXIT` trap did not run when the script was stopped from outside. Tested by a researcher |
| `shell.download.http-status` | Add `--max-time`, and check the checksum of a program before the script runs it | A server that does not answer stops the script for a long time |
| `ps.status.native-command` | Save `$LASTEXITCODE` immediately | The next program replaces it. Tested |
| `bash.version.portable` | In Bash 3.2, an empty `"${a[@]}"` stops the script with `set -u`. Use `${a[@]+"${a[@]}"}` | Two projects had this defect. Not tested here |
| 6 of the 9 Bash guidelines | Also give them for zsh | The same failures occur in zsh. Tested. Not these three: `bash.variable.quote`, `bash.version.portable`, and `bash.loop.pipe-subshell`, because zsh works differently there |
| `bash.delete.empty-variable`, `bash.directory.cd-check`, `bash.file.read-and-write-same` | Also give them for fish, with fish examples | The same failures occur in fish. Tested |

## Guidelines that exist now for other languages

These `all.*` files are not for shells now. Add the shells to their `languages` line, with no new text:

- `all.comment.no-commented-out-code`, `all.function.max-lines`, `all.nesting.max-depth`, `all.naming.no-filler-words`, `all.literal.no-magic-numbers`, `all.string.second-language`: for all five shells.
- `all.error.no-broad-catch`: for PowerShell and xonsh.

## A decision about `set -euo pipefail`

It is the most common rule in agent instructions, and ECMWF recommends it. Debian Policy accepts `set -e` or a check of each command. BashFAQ 105 and the better skill collections advise against automatic use, because `set -e` has exceptions that are difficult to see.

**Recommendation:** do not require `set -e`. Keep `set -o pipefail` and clear checks, and add `bash.status.set-e-limits`, so that an agent that uses `set -e` knows its limits.

## Left out after the check

| Advice | Reason |
|---|---|
| Run ShellCheck on each script | The user decided on no linter |
| `exit` in a dot-sourced PowerShell file ends the caller | Not true in 7.7. Tested |
| `IFS=$'\n\t'` at the start | It hides missing quotes and does not correct them |
| `sed -i ''` | It fails on Linux |
| `Start-Process -ArgumentList` with spaces, JSON timestamps in PowerShell, version numbers sorted as text | Rare in scripts |
| Shorter functions, names, and format rules of the style guides | Style, or in the `all.*` files above |
