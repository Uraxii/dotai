# Shell smells in script files: which guidance to build

The user selects the guidance from this file. Nothing is built.

- **Scope:** script files that an agent creates or changes. Not the commands that an agent runs in its shell tool.
- **Recommended: 16 rules**, for Bash and sh, and for PowerShell. **Only if you use the shell: 8 rules**, for zsh, fish, and xonsh. **Leave out: 10.**
- All rules are guidance. No rule blocks.
- In each table, the most valuable rule is first.

**How to read the tables**

- **Tested:** the bad and the good example ran in the real shell on 2026-12-30, and the bad example gave the wrong result.
- **ShellCheck:** the codes that find the smell, tested with 0.12. The user selected ShellCheck for Bash and sh, and Opengrep is not used for these checks.
- **PSScriptAnalyzer:** tested with 1.25. "Custom" means a small rule of our own, tested as a prototype.
- **Versions:** Bash 5.2, dash (the `sh` of Ubuntu 24.04), PowerShell 7.7.1, zsh 5.9.3, fish 4.10, xonsh 0.25, Opengrep 2.2.0. **Not available here:** Bash 3.2 (macOS) and Windows PowerShell 5.1.
- A fresh agent examined the sources and ran the examples two times. Its corrections are in this version, and I tested each corrected form. The agent did not examine the last corrections or the linter columns.

## Do agents write script files in each shell?

| Shell | Value | Reason |
|---|---|---|
| Bash and sh | **High** | 67 `.sh` files in `dotai` and `Claude-Cloud`. Also hooks, CI, and setup scripts |
| PowerShell | **Medium** | 3 `.ps1` files in the two repositories. Used for scripts on Windows |
| zsh | **Low** | No file in the two repositories. An agent on macOS usually writes a Bash script |
| fish | **Low** | No file. Mainly for the settings of a person |
| xonsh | **Low** | No file |

The count is a fact for these two repositories only. The reasons for other projects are a judgment. No study was found about the smells that agents write most.

## How I selected

1. The smell can destroy data, or gives a wrong result with no error.
2. A smell that the shell reports with a clear error has less value: the agent sees it and corrects it.
3. A smell about style only is not in the list.

The most common smells in Bash scripts on GitHub are about quotes, word splitting, error handling, arrays, and return values: [Bash in the Wild](https://research.monash.edu/en/publications/bash-in-the-wild-language-usage-code-smells-and-bugs/), more than 1 million scripts. Only the summary was read. In the 248 real scripts here, missing quotes (ShellCheck SC2086) are the most frequent finding, in 89 files.

## All shells: build 1

| ID | What goes wrong | Guidance text | Source | ShellCheck |
|---|---|---|---|---|
| `shell.error.hidden` | `cp a b 2>/dev/null \|\| true` gives status 0 when the copy failed. Tested | Do not hide errors with `2>/dev/null` or `\|\| true`. Check for the one case that you expect, and let all other errors show: `if [ -e a ]; then cp a b; fi` | [Google Shell Style Guide](https://google.github.io/styleguide/shellguide.html), "Checking Return Values": always check return values | no |

## Bash and sh: build 9

Many `sh` systems have no arrays, no `< <(cmd)`, and possibly no `pipefail`. Thus the text gives a form for `sh` where it is different.

| ID | What goes wrong | Bad | Good | Guidance text | Source | ShellCheck |
|---|---|---|---|---|---|---|
| `bash.delete.empty-variable` | If `dir` is empty, `"$dir/"*` becomes `/*`, and the script deletes from the root. Tested with `echo` only. The guard does not see it, because it reads commands and not the contents of scripts | `rm -rf "$dir/"*` | `rm -rf "${dir:?}/"*` | Write `"${dir:?}/..."` in each recursive delete. The script then stops if the variable is empty | [SC2115](https://www.shellcheck.net/wiki/SC2115) | SC2115. Only for `"$dir/"*`, not for `"$dir/cache"` |
| `bash.variable.quote` | A path with a space becomes two arguments. Tested | `cat $file` | `cat "$file"` | Put double quotes around each variable and each `$(...)`. In Bash, keep a list of arguments in an array: `args=(-d ":" -f 1); cut "${args[@]}"`. In sh, use `set --` and `"$@"` in a function, because `set --` replaces the arguments of the script | [SC2086](https://www.shellcheck.net/wiki/SC2086), [SC2046](https://www.shellcheck.net/wiki/SC2046). [BashPitfalls](https://mywiki.wooledge.org/BashPitfalls) 2 | SC2086, SC2046, SC2068 |
| `bash.file.read-and-write-same` | The file becomes empty, and its data is lost. Tested: 0 bytes | `sort f > f` | `sort f > f.tmp && mv f.tmp f` | Do not read and write the same file in one command. Write a temporary file, then move it | [SC2094](https://www.shellcheck.net/wiki/SC2094). BashPitfalls 13 | SC2094. Wrong hit: `grep version setup.py > version` |
| `bash.directory.cd-check` | If `cd` fails, the next lines run in the wrong folder. Tested | `cd build` | `cd build \|\| exit 1` | Stop if `cd` fails: `cd dir \|\| exit 1` | [SC2164](https://www.shellcheck.net/wiki/SC2164). BashPitfalls 19 | SC2164 |
| `bash.status.pipe` | A failure before a pipe is lost, so a script reports success after failed tests. Tested | `npm test \| tee log` | `set -o pipefail`, then `npm test \| tee log \|\| exit 1` | In Bash, put `set -o pipefail` at the start, and also check the pipe: `cmd \| tee log \|\| exit 1`. `cmd \| head` can then give status 141 for a correct command. In sh, write the output to a file, check the status, then read the file | BashPitfalls 60 | no |
| `bash.version.portable` | `#!/bin/sh` has no `[[ ]]`, arrays, or `< <(cmd)`. Tested with dash. macOS has Bash 3.2, with no `declare -A`, `mapfile`, or `${x,,}`. **3.2 was not tested here.** An earlier session ran it | `mapfile -t a < f` | In Bash 3.2: `while IFS= read -r l; do a+=("$l"); done < f` | With `#!/bin/sh`, use only POSIX forms: no `[[ ]]`, no arrays. A Bash script that must run on macOS must work in 3.2: use `while read`, `tr`, and `case`, not `mapfile`, `${x,,}`, or `declare -A` | [SC3010](https://www.shellcheck.net/wiki/SC3010), [SC3043](https://www.shellcheck.net/wiki/SC3043). `shell-research.md` for 3.2 | SC3010, SC3030, SC3043 for sh. Nothing for Bash 3.2 |
| `bash.status.local-assign` | `local` gives status 0, so the failure is lost, also with `set -e`. Tested | `local x=$(cmd)` | `local x; x=$(cmd)` | Do not use `$(...)` on the line of `local`, `export`, or `declare`. Declare first, then assign. For `readonly`, `local -r`, and `declare -r`, assign first, then add `readonly x` | [SC2155](https://www.shellcheck.net/wiki/SC2155). BashPitfalls 27 | SC2155 |
| `bash.loop.file-list` | `my file` becomes `my` and `file`. Tested | `for f in $(ls); do` | `for f in ./*; do` | Do not loop over the output of `ls` or `find`. Use `for f in ./*`, with `[ -e "$f" ] \|\| continue` for an empty folder. For subfolders, use `find ... -exec` | [SC2045](https://www.shellcheck.net/wiki/SC2045), [SC2044](https://www.shellcheck.net/wiki/SC2044). BashPitfalls 1 | SC2045, SC2044 |
| `bash.loop.pipe-subshell` | Variables that the loop changes are lost. Tested: 0, not 2 | `cmd \| while read -r l; do n=$((n+1)); done` | `while IFS= read -r l; do n=$((n+1)); done < <(cmd)` | A loop after a pipe runs in a subshell. If you need its variables later, use `done < <(cmd)` in Bash, or write to a file and use `done < file` in sh. `< <(cmd)` does not show a failure of `cmd` | [SC2031](https://www.shellcheck.net/wiki/SC2031). BashPitfalls 8. Google, "Pipes to While" | SC2030, SC2031 |

## PowerShell: build 6

Tested with 7.7.1. The facts about 5.1 come from the documentation.

| ID | What goes wrong | Bad | Good | Guidance text | Source | PSScriptAnalyzer |
|---|---|---|---|---|---|---|
| `ps.variable.undefined` | A variable that is not set is empty, with no error. `"$dir\cache"` becomes `\cache`. Tested as text, with no delete | `Remove-Item "$dir\*"` | `if (-not $dir) { throw 'dir is empty' }` before the delete | After the `param()` block, put `Set-StrictMode -Version Latest` and `$ErrorActionPreference = 'Stop'`. Strict mode does not find an empty value or a missing `$env:` variable. Thus check the path before each recursive delete: `if (-not $dir) { throw 'dir is empty' }` | [Set-StrictMode](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/set-strictmode) | Custom |
| `ps.path.literal` | `[` and `]` are wildcards, so the script uses a different file. Tested: `[ab].txt` read `a.txt` | `Get-Content -Path $file` | `Get-Content -LiteralPath $file` | Use `-LiteralPath` for a path in a variable, above all with `Remove-Item` | [about_Wildcards](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_wildcards) | Custom |
| `ps.status.native-command` | `try` does not catch the failure of a program, also with `$ErrorActionPreference = 'Stop'`. Tested | `try { npm test } catch { ... }` | `npm test; if ($LASTEXITCODE -ne 0) { throw 'tests failed' }` | Check `$LASTEXITCODE` after each native program. `try` does not catch its failure by default | [about_Preference_Variables](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_preference_variables): `$PSNativeCommandUseErrorActionPreference` is `$false` | no |
| `ps.error.action-stop` | `catch` does not run for a normal cmdlet error. Tested | `try { Get-Item x } catch { ... }` | `try { Get-Item x -ErrorAction Stop } catch { ... }` | Add `-ErrorAction Stop` to a cmdlet in `try` | [about_Try_Catch_Finally](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_try_catch_finally) | Custom |
| `ps.version.windows-powershell` | 5.1 has no `&&`, `??`, or ternary, and other encodings. **Not tested here** | `npm ci && npm test` | `npm ci; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; npm test` | If the script must run in Windows PowerShell 5.1, do not use `&&`, `??`, or a ternary. In 5.1, `>` writes UTF-16 and `-Encoding utf8` adds a BOM. For UTF-8 with no BOM, use `[IO.File]::WriteAllText($fullPath, $text)`. Keep the script itself in ASCII | [about_Pipeline_Chain_Operators](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_pipeline_chain_operators), [about_Character_Encoding](https://learn.microsoft.com/powershell/module/microsoft.powershell.core/about/about_character_encoding) | PSUseCompatibleSyntax, off by default. Only the syntax |
| `ps.comparison.greater-than` | `>` writes a file. Tested: the file `9` was made | `if ($n > 9)` | `if ($n -gt 9)` | Compare with `-gt`, `-lt`, and `-eq`. `>` writes to a file and can overwrite it | PSScriptAnalyzer [PossibleIncorrectUsageOfRedirectionOperator](https://github.com/PowerShell/PSScriptAnalyzer/blob/main/docs/Rules/PossibleIncorrectUsageOfRedirectionOperator.md) | PSPossibleIncorrectUsageOfRedirectionOperator |

## zsh, fish, and xonsh: only if you use them

Recommendation: do not build these now. The smells are real, and all were tested, but scripts in these shells are rare. A rule costs nothing for an agent that does not open such a file, so they are cheap to add if you want them.

| ID | What goes wrong | Bad | Good | Guidance text | Source |
|---|---|---|---|---|---|
| `zsh.variable.special-name` | `path` is connected to `PATH`, so programs are not found. `status` is read-only | `path=/tmp` | `dir=/tmp` | Do not name a variable `path` or `status` | [zsh parameters](https://github.com/zsh-users/zsh/blob/master/Doc/Zsh/params.yo) |
| `zsh.variable.no-split` | Several options in one string stay one argument | `o="-l -d"; ls $o` | `o=(-l -d); ls $o` | zsh does not split a variable. Keep options in an array | [zsh FAQ](https://github.com/zsh-users/zsh/blob/master/Etc/FAQ.yo) 3.1 |
| `zsh.glob.no-match` | A glob with no match stops the script | `for f in *.log` | `for f in *.log(N)` | Use `(N)` in a loop or an array: `files=(*.log(N))`. Check `(( $#files ))` before you use the array. With no match, `ls $files` lists all files | zsh FAQ, option `NO_NOMATCH` |
| `fish.variable.set` | `set x = 1` stores two values, with no error | `set x = 1` | `set x 1` | Use `set x 1`. There is no `=` | [Fish for bash users](https://fishshell.com/docs/current/fish_for_bash_users.html) |
| `fish.variable.empty` | A word with an empty variable disappears | `cmd --name=$x` | `cmd --name="$x"` | Put double quotes around a single value that can be empty. Do not put them around a list | [fish language](https://fishshell.com/docs/current/language.html), "Combining Lists" |
| `fish.status.pipe` | `$status` has only the last command | `cmd \| tee log; echo $status` | `cmd \| tee log; echo $pipestatus` | After a pipe, examine `$pipestatus` | fish language, "The status variable" |
| `xonsh.variable.python-value` | The word goes to the command, not the value | `echo n` | `echo @(n)` | Use `@(name)` to give a Python value to a command | [xonsh tutorial](https://xon.sh/tutorial.html) |
| `xonsh.status.captured` | A failure in `!(cmd)`, or before a pipe, does not stop the script | `r = !(make)` | `r = !(make)`, then `if not r: ...` | Examine the result of `!(cmd)`: `if not r:`. Before a pipe, a failure is lost | xonsh tutorial, "Error Handling". The pipe is tested only |

## Leave out: 10

| Smell | Reason |
|---|---|
| Six rules for commands that a user can read and approve | Only for commands, which are out of scope |
| A long program inside a command | Out of scope |
| `a && b \|\| c` (SC2015) | Usually harmless. 35 hits in the real scripts |
| `eval` | Sometimes necessary. 224 hits in the real scripts |
| `$x -eq $null` in PowerShell | Wrong only for a list |
| `ArrayList.Add()` output in a PowerShell function | Rare |
| Aliases in PowerShell | Style |
| `${a[0]}` in zsh | Rare |
| `set -l` in a block in fish | Rare |
| `${"B"}` with a list in xonsh | Rare |

## Reference files (item 6)

**Recommendation: two files, `shell-bash.md` and `shell-powershell.md`.** Do not build files for zsh, fish, and xonsh now, for the reason above.

Each file has one short example for each type of work in a script: start of a script (first line, `set` options, header comment), find files, repeat a step for many files, change text, use JSON, handle errors, download a file, use a temporary folder and remove it at the end. "Run checks" and "run a longer program" are left out, because they are about commands. A test must run each example.

This changes the main plan, which has one file for each shell.

## Decisions for the user

1. Build the 16 recommended rules? Remove or add some?
2. Build the 8 rules for zsh, fish, and xonsh too? Recommended: not now.
3. Reference files: Bash and PowerShell only (recommended), or all five?
4. Use PSScriptAnalyzer for PowerShell, with a small file of our own rules? Recommended: yes.

**Decided:** ShellCheck for Bash and sh.
