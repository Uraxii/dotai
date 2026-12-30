# Inventory of the shell smells and their guidance

The user selected these 24 rules on 2026-12-30. They are not built yet.

- They are for script files that an agent creates or changes.
- The agent gets the rules of a shell one time, when it first reads or edits a file of that shell. No rule blocks.
- The most valuable rule of each shell is first.

## All shells (1)

| Smell | Guidance that the agent gets | ID | Source |
|---|---|---|---|
| A script hides an error, so a failure looks like success | Do not hide errors with `2>/dev/null` or `\|\| true`. Check for the one case that you expect, and let all other errors show: `if [ -e a ]; then cp a b; fi` | `shell.error.hidden` | [Google Shell Style Guide, "Checking Return Values"](https://google.github.io/styleguide/shellguide.html#s8.1-checking-return-values) |

## Bash and sh (9)

| Smell | Bad | Good | Guidance that the agent gets | ID | Source |
|---|---|---|---|---|---|
| A recursive delete with a variable that can be empty. `"$dir/"*` then becomes `/*` | `rm -rf "$dir/"*` | `rm -rf "${dir:?}/"*` | Write `"${dir:?}/..."` in each recursive delete. The script then stops if the variable is empty | `bash.delete.empty-variable` | [ShellCheck SC2115](https://www.shellcheck.net/wiki/SC2115) |
| A variable with no quotes. A path with a space becomes two arguments | `cat $file` | `cat "$file"` | Put double quotes around each variable and each `$(...)`. In Bash, keep a list of arguments in an array: `args=(-d ":" -f 1); cut "${args[@]}"`. In sh, use `set --` and `"$@"` in a function, because `set --` replaces the arguments of the script | `bash.variable.quote` | [ShellCheck SC2086](https://www.shellcheck.net/wiki/SC2086), [ShellCheck SC2046](https://www.shellcheck.net/wiki/SC2046), [BashPitfalls 2](https://mywiki.wooledge.org/BashPitfalls#pf2) |
| One command reads and writes the same file. The file becomes empty | `sort f > f` | `sort f > f.tmp && mv f.tmp f` | Do not read and write the same file in one command. Write a temporary file, then move it | `bash.file.read-and-write-same` | [ShellCheck SC2094](https://www.shellcheck.net/wiki/SC2094), [BashPitfalls 13](https://mywiki.wooledge.org/BashPitfalls#pf13) |
| `cd` with no check. If it fails, the next lines run in the wrong folder | `cd build` | `cd build \|\| exit 1` | Stop if `cd` fails: `cd dir \|\| exit 1` | `bash.directory.cd-check` | [ShellCheck SC2164](https://www.shellcheck.net/wiki/SC2164), [BashPitfalls 19](https://mywiki.wooledge.org/BashPitfalls#pf19) |
| A failure before a pipe is lost. The script can report success after failed tests | `npm test \| tee log` | `set -o pipefail`, then `npm test \| tee log \|\| exit 1` | In Bash, put `set -o pipefail` at the start, and also check the pipe: `cmd \| tee log \|\| exit 1`. `cmd \| head` can then give status 141 for a correct command. In sh, write the output to a file, check the status, then read the file | `bash.status.pipe` | [BashPitfalls 60](https://mywiki.wooledge.org/BashPitfalls#pf60) |
| Bash forms in an `sh` script, or new Bash forms on macOS, which has Bash 3.2 | `mapfile -t a < f` | In Bash 3.2: `while IFS= read -r l; do a+=("$l"); done < f` | With `#!/bin/sh`, use only POSIX forms: no `[[ ]]`, no arrays. A Bash script that must run on macOS must work in 3.2: use `while read`, `tr`, and `case`, not `mapfile`, `${x,,}`, or `declare -A` | `bash.version.portable` | [ShellCheck SC3010](https://www.shellcheck.net/wiki/SC3010), [ShellCheck SC3030](https://www.shellcheck.net/wiki/SC3030) for sh. [Bash NEWS](https://tiswww.case.edu/php/chet/bash/NEWS) for the forms that came in Bash 4.0 |
| `local x=$(cmd)`. The failure of `cmd` is lost | `local x=$(cmd)` | `local x; x=$(cmd)` | Do not use `$(...)` on the line of `local`, `export`, or `declare`. Declare first, then assign. For `readonly`, `local -r`, and `declare -r`, assign first, then add `readonly x` | `bash.status.local-assign` | [ShellCheck SC2155](https://www.shellcheck.net/wiki/SC2155), [BashPitfalls 27](https://mywiki.wooledge.org/BashPitfalls#pf27) |
| A loop over the output of `ls` or `find`. A name with a space becomes two names | `for f in $(ls); do` | `for f in ./*; do` | Do not loop over the output of `ls` or `find`. Use `for f in ./*`, with `[ -e "$f" ] \|\| continue` for an empty folder. For subfolders, use `find ... -exec` | `bash.loop.file-list` | [ShellCheck SC2045](https://www.shellcheck.net/wiki/SC2045), [ShellCheck SC2044](https://www.shellcheck.net/wiki/SC2044), [BashPitfalls 1](https://mywiki.wooledge.org/BashPitfalls#pf1) |
| A loop after a pipe. The variables that it changes are lost | `cmd \| while read -r l; do n=$((n+1)); done` | `while IFS= read -r l; do n=$((n+1)); done < <(cmd)` | A loop after a pipe runs in a subshell. If you need its variables later, use `done < <(cmd)` in Bash, or write to a file and use `done < file` in sh. `< <(cmd)` does not show a failure of `cmd` | `bash.loop.pipe-subshell` | [ShellCheck SC2031](https://www.shellcheck.net/wiki/SC2031), [BashPitfalls 8](https://mywiki.wooledge.org/BashPitfalls#pf8), [Google Shell Style Guide, "Pipes to While"](https://google.github.io/styleguide/shellguide.html#s6.8-pipes-to-while) |

## PowerShell (6)

| Smell | Bad | Good | Guidance that the agent gets | ID | Source |
|---|---|---|---|---|---|
| A path with a variable that is not set. There is no error, and a delete can use the wrong folder | `Remove-Item "$dir\*"` | `if (-not $dir) { throw 'dir is empty' }` before the delete | After the `param()` block, put `Set-StrictMode -Version Latest` and `$ErrorActionPreference = 'Stop'`. Strict mode does not find an empty value or a missing `$env:` variable. Thus check the path before each recursive delete: `if (-not $dir) { throw 'dir is empty' }` | `ps.variable.undefined` | [Set-StrictMode](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/set-strictmode) |
| A path with `[` or `]`. PowerShell reads these as wildcards and can use a different file | `Get-Content -Path $file` | `Get-Content -LiteralPath $file` | Use `-LiteralPath` for a path in a variable, above all with `Remove-Item` | `ps.path.literal` | [about_Wildcards](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_wildcards) |
| `try` around a native program, such as `npm`. It does not catch the failure | `try { npm test } catch { ... }` | `npm test; if ($LASTEXITCODE -ne 0) { throw 'tests failed' }` | Check `$LASTEXITCODE` after each native program. `try` does not catch its failure by default | `ps.status.native-command` | [about_Preference_Variables](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_preference_variables), `$PSNativeCommandUseErrorActionPreference` |
| A cmdlet in `try` with no `-ErrorAction Stop`. `catch` does not run | `try { Get-Item x } catch { ... }` | `try { Get-Item x -ErrorAction Stop } catch { ... }` | Add `-ErrorAction Stop` to a cmdlet in `try` | `ps.error.action-stop` | [about_Try_Catch_Finally](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_try_catch_finally) |
| Forms of PowerShell 7 in a script for Windows PowerShell 5.1 | `npm ci && npm test` | `npm ci; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; npm test` | If the script must run in Windows PowerShell 5.1, do not use `&&`, `??`, or a ternary. In 5.1, `>` writes UTF-16 and `-Encoding utf8` adds a BOM. For UTF-8 with no BOM, use `[IO.File]::WriteAllText($fullPath, $text)`. Keep the script itself in ASCII | `ps.version.windows-powershell` | [about_Pipeline_Chain_Operators](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_pipeline_chain_operators), [about_Character_Encoding](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_character_encoding) |
| `>` as a comparison. It writes a file | `if ($n > 9)` | `if ($n -gt 9)` | Compare with `-gt`, `-lt`, and `-eq`. `>` writes to a file and can overwrite it | `ps.comparison.greater-than` | [PSScriptAnalyzer rule](https://learn.microsoft.com/powershell/utility-modules/psscriptanalyzer/rules/possibleincorrectusageofredirectionoperator) |

## zsh (3)

| Smell | Bad | Good | Guidance that the agent gets | ID | Source |
|---|---|---|---|---|---|
| A variable with the name `path` or `status`. `path` is connected to `PATH`, so programs are not found | `path=/tmp` | `dir=/tmp` | Do not name a variable `path` or `status` | `zsh.variable.special-name` | [zsh parameters](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/params.yo), `path` and `status` |
| Several options in one string. zsh gives them to the command as one argument | `o="-l -d"; ls $o` | `o=(-l -d); ls $o` | zsh does not split a variable. Keep options in an array | `zsh.variable.no-split` | [zsh FAQ 3.1](https://github.com/zsh-users/zsh/blob/master/Etc/FAQ.yo) |
| A glob with no match. zsh stops the script | `for f in *.log` | `for f in *.log(N)` | Use `(N)` in a loop or an array: `files=(*.log(N))`. Check `(( $#files ))` before you use the array. With no match, `ls $files` lists all files | `zsh.glob.no-match` | [zsh expansion](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/expn.yo), `NOMATCH` and `NULL_GLOB` |

## fish (3)

| Smell | Bad | Good | Guidance that the agent gets | ID | Source |
|---|---|---|---|---|---|
| `set x = 1`. fish stores two values, with no error | `set x = 1` | `set x 1` | Use `set x 1`. There is no `=` | `fish.variable.set` | [Fish for bash users](https://fishshell.com/docs/current/fish_for_bash_users.html#variables) |
| A word with an empty variable and no quotes. The full word disappears | `cmd --name=$x` | `cmd --name="$x"` | Put double quotes around a single value that can be empty. Do not put them around a list | `fish.variable.empty` | [fish language, "Combining Lists"](https://fishshell.com/docs/current/language.html#combining-lists) |
| `$status` after a pipe. It has only the result of the last command | `cmd \| tee log; echo $status` | `cmd \| tee log; echo $pipestatus` | After a pipe, examine `$pipestatus` | `fish.status.pipe` | [fish language, "The status variable"](https://fishshell.com/docs/current/language.html#the-status-variable) |

## xonsh (2)

| Smell | Bad | Good | Guidance that the agent gets | ID | Source |
|---|---|---|---|---|---|
| A Python variable name in a command. The command gets the name, not the value | `echo n` | `echo @(n)` | Use `@(name)` to give a Python value to a command | `xonsh.variable.python-value` | [xonsh tutorial, "Python Evaluation"](https://xon.sh/tutorial.html#python-evaluation-with) |
| A failure in `!(cmd)`, or before a pipe. The script continues | `r = !(make)` | `r = !(make)`, then `if not r: ...` | Examine the result of `!(cmd)`: `if not r:`. Before a pipe, a failure is lost | `xonsh.status.captured` | [xonsh tutorial, "Error Handling"](https://xon.sh/tutorial.html#error-handling). The pipe: only our test |

The tests and the smells that were left out are in `shell-guidance-recommendations.md`.
