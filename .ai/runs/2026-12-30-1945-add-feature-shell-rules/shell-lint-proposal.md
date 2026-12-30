# Lints for the shell guidelines: proposal

The user said that lints "might be worth" it. **The user did not decide yet.** A finding only sends the guidance text of that guideline to the agent. It is not a gate.

One agent tested this on 2026-12-30 on 2,510 Bash and sh files, 378 PowerShell files, and 381 fish, 251 zsh, and 19 xonsh files. It read the hits alone. The IDs are from the shared inventory: after the split, `shell.*` has a new prefix for each shell.

## Recommended first set

**Bash and sh: ShellCheck, with only these codes**

| Guideline | Code | Hits read / wrong |
|---|---|---|
| `bash.delete.empty-variable` | SC2115 | 3 / 0 |
| `bash.directory.cd-check` | SC2164 | about 30 / 0 |
| `bash.status.local-assign` | SC2155 | about 30 / 0 |
| `bash.status.grep-quiet` | SC2337, only if the left side is not `echo` or `printf` | 25 / 0 |
| `bash.variable.quote` | SC2086, SC2046, SC2068 | 35 / 5, all five intended |
| `bash.input.read-raw` | SC2162 | 15 / 0 |
| `bash.loop.file-list` | SC2044, SC2045, SC2038 | 2 / 0 |
| `bash.loop.stdin`, `bash.redirect.order`, `bash.number.compare` | SC2095, SC2069, SC2071 | no hit in real scripts, correct on the samples |

**Text checks, for all shells other than PowerShell**

| Guideline | What it finds | Hits read / wrong |
|---|---|---|
| `delete.empty-variable` | A recursive delete of `"$dir/sub"` | 25 / 0 |
| `download.verify` | A download that goes into a shell | 9 / 1 |
| `secret.exposure` | A token in the arguments of `curl` | 13 / 0 |
| `download.http-status` | `curl` that saves a file with no `--fail` | 10 / 0 |
| `error.hidden` | `cp`, `mv`, `npm`, `git push` and similar, then `\|\| true` | 28 / about 2 |
| `output.stdout-data` | "error" or "usage" on stdout, then an exit that is not 0 | 30 / 0 |

**PowerShell, as a second step: PSScriptAnalyzer**

| Guideline | Rule | Hits read / wrong |
|---|---|---|
| `ps.error.empty-catch` | PSAvoidUsingEmptyCatchBlock | about 35 / 0 |
| `ps.variable.name` | PSAvoidAssignmentToAutomaticVariable | 15 / 0 |
| `ps.comparison.null` | PSPossibleIncorrectComparisonWithNull | 10 / 0 |
| `ps.comparison.greater-than` | PSPossibleIncorrectUsageOfRedirectionOperator | no hit in real scripts, correct on the samples |
| `ps.status.native-command`, `ps.path.literal`, `ps.error.action-stop` | A small check of our own | 25 / about 2, 25 / 0, 25 / 1 |

**Send a finding only for a line that the agent changed.** Old files give many hits.

## Cost

| Tool | Size | Time for one file |
|---|---|---|
| ShellCheck 0.12.0 | 8 MB | 0.02 to 0.43 s |
| Text checks | none | about 0.03 s |
| PSScriptAnalyzer | 286 MB, of which 279 MB is compatibility data. It also needs PowerShell | about 0.4 s |

If a tool is missing, the hook skips that lint with no message. The guidance by file type still comes.

## Do not use

- ShellCheck: SC2016, SC2030, SC2031, SC2088, SC2094, SC2249, SC2012, SC2059, SC2310 to SC2312, SC2292, SC2250, SC3043. Most hits were wrong, or there were too many.
- PSScriptAnalyzer: PSUseShouldProcessForStateChangingFunctions, PSUseUsingScopeModifierInNewRunspaces, PSAvoidUsingWriteHost, PSAvoidUsingPositionalParameters.
- Text checks for `eval`, a missing dry run, dead code, GNU options, zsh globs, fish `and`/`or`, and xonsh `$NAME =`.

## What no lint can find

A delete inside the expected folder, the dry run, input that becomes code, known values, a check of zero items, the limits of `set -e`, settings files, temporary folders in Bash, a log line before a change, and all names and structure. Only the guidance by file type gives these.

## Not checked

PSScriptAnalyzer without its compatibility data, Windows, macOS, PowerShell 5.1, other versions of ShellCheck, and bad forms that a lint missed in real scripts.
