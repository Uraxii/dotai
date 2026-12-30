# Inventory of the shell smells and their guidance

The user selected these 16 rules on 2026-12-30. They are not built yet.

- They are for script files that an agent creates or changes.
- The agent gets the rules of a shell one time, when it first reads or edits a file of that shell. No rule blocks.
- The most valuable rule of each shell is first.

## All shells (1)

| Smell | Guidance that the agent gets | ID |
|---|---|---|
| A script hides an error, so a failure looks like success | Do not hide errors with `2>/dev/null` or `\|\| true`. Check for the one case that you expect, and let all other errors show: `if [ -e a ]; then cp a b; fi` | `shell.error.hidden` |

## Bash and sh (9)

| Smell | Bad | Good | Guidance that the agent gets | ID |
|---|---|---|---|---|
| A recursive delete with a variable that can be empty. `"$dir/"*` then becomes `/*` | `rm -rf "$dir/"*` | `rm -rf "${dir:?}/"*` | Write `"${dir:?}/..."` in each recursive delete. The script then stops if the variable is empty | `bash.delete.empty-variable` |
| A variable with no quotes. A path with a space becomes two arguments | `cat $file` | `cat "$file"` | Put double quotes around each variable and each `$(...)`. In Bash, keep a list of arguments in an array: `args=(-d ":" -f 1); cut "${args[@]}"`. In sh, use `set --` and `"$@"` in a function, because `set --` replaces the arguments of the script | `bash.variable.quote` |
| One command reads and writes the same file. The file becomes empty | `sort f > f` | `sort f > f.tmp && mv f.tmp f` | Do not read and write the same file in one command. Write a temporary file, then move it | `bash.file.read-and-write-same` |
| `cd` with no check. If it fails, the next lines run in the wrong folder | `cd build` | `cd build \|\| exit 1` | Stop if `cd` fails: `cd dir \|\| exit 1` | `bash.directory.cd-check` |
| A failure before a pipe is lost. The script can report success after failed tests | `npm test \| tee log` | `set -o pipefail`, then `npm test \| tee log \|\| exit 1` | In Bash, put `set -o pipefail` at the start, and also check the pipe: `cmd \| tee log \|\| exit 1`. `cmd \| head` can then give status 141 for a correct command. In sh, write the output to a file, check the status, then read the file | `bash.status.pipe` |
| Bash forms in an `sh` script, or new Bash forms on macOS, which has Bash 3.2 | `mapfile -t a < f` | In Bash 3.2: `while IFS= read -r l; do a+=("$l"); done < f` | With `#!/bin/sh`, use only POSIX forms: no `[[ ]]`, no arrays. A Bash script that must run on macOS must work in 3.2: use `while read`, `tr`, and `case`, not `mapfile`, `${x,,}`, or `declare -A` | `bash.version.portable` |
| `local x=$(cmd)`. The failure of `cmd` is lost | `local x=$(cmd)` | `local x; x=$(cmd)` | Do not use `$(...)` on the line of `local`, `export`, or `declare`. Declare first, then assign. For `readonly`, `local -r`, and `declare -r`, assign first, then add `readonly x` | `bash.status.local-assign` |
| A loop over the output of `ls` or `find`. A name with a space becomes two names | `for f in $(ls); do` | `for f in ./*; do` | Do not loop over the output of `ls` or `find`. Use `for f in ./*`, with `[ -e "$f" ] \|\| continue` for an empty folder. For subfolders, use `find ... -exec` | `bash.loop.file-list` |
| A loop after a pipe. The variables that it changes are lost | `cmd \| while read -r l; do n=$((n+1)); done` | `while IFS= read -r l; do n=$((n+1)); done < <(cmd)` | A loop after a pipe runs in a subshell. If you need its variables later, use `done < <(cmd)` in Bash, or write to a file and use `done < file` in sh. `< <(cmd)` does not show a failure of `cmd` | `bash.loop.pipe-subshell` |

## PowerShell (6)

| Smell | Bad | Good | Guidance that the agent gets | ID |
|---|---|---|---|---|
| A path with a variable that is not set. There is no error, and a delete can use the wrong folder | `Remove-Item "$dir\*"` | `if (-not $dir) { throw 'dir is empty' }` before the delete | After the `param()` block, put `Set-StrictMode -Version Latest` and `$ErrorActionPreference = 'Stop'`. Strict mode does not find an empty value or a missing `$env:` variable. Thus check the path before each recursive delete: `if (-not $dir) { throw 'dir is empty' }` | `ps.variable.undefined` |
| A path with `[` or `]`. PowerShell reads these as wildcards and can use a different file | `Get-Content -Path $file` | `Get-Content -LiteralPath $file` | Use `-LiteralPath` for a path in a variable, above all with `Remove-Item` | `ps.path.literal` |
| `try` around a native program, such as `npm`. It does not catch the failure | `try { npm test } catch { ... }` | `npm test; if ($LASTEXITCODE -ne 0) { throw 'tests failed' }` | Check `$LASTEXITCODE` after each native program. `try` does not catch its failure by default | `ps.status.native-command` |
| A cmdlet in `try` with no `-ErrorAction Stop`. `catch` does not run | `try { Get-Item x } catch { ... }` | `try { Get-Item x -ErrorAction Stop } catch { ... }` | Add `-ErrorAction Stop` to a cmdlet in `try` | `ps.error.action-stop` |
| Forms of PowerShell 7 in a script for Windows PowerShell 5.1 | `npm ci && npm test` | `npm ci; if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; npm test` | If the script must run in Windows PowerShell 5.1, do not use `&&`, `??`, or a ternary. In 5.1, `>` writes UTF-16 and `-Encoding utf8` adds a BOM. For UTF-8 with no BOM, use `[IO.File]::WriteAllText($fullPath, $text)`. Keep the script itself in ASCII | `ps.version.windows-powershell` |
| `>` as a comparison. It writes a file | `if ($n > 9)` | `if ($n -gt 9)` | Compare with `-gt`, `-lt`, and `-eq`. `>` writes to a file and can overwrite it | `ps.comparison.greater-than` |

The sources, the tests, and the smells that were left out are in `shell-guidance-recommendations.md`.
