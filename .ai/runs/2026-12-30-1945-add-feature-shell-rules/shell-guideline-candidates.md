# Candidates for more shell guidelines

**43 candidates: 31 in part A, and 12 for hardening in part B.** The user did not select them yet, and they are not in `shell-guideline-inventory.md`. All are recommended. In each table, the most valuable one is first. Part C has the changes to accepted guidelines, and the decisions.

# Part A: general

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

# Part B: hardening (12)

The user asked for this. One agent researched and tested the first table, and a second one the PowerShell table. Each guideline says when it applies, so that small scripts do not get unnecessary code.

## Bash, sh, zsh, fish, xonsh (7)

| Guidance that the agent gets | Good | What it prevents | When it applies | Languages | ID | Source | Tested |
|---|---|---|---|---|---|---|---|
| Before a recursive delete, move, or `chmod` of a path that is not fixed, resolve the real path. Continue only if it is inside the expected folder, and use the resolved path | `target=$(CDPATH= cd -- "$1" && pwd -P) \|\| exit 1`, then `case $target in "$root"/?*) ... ;; *) exit 1 ;; esac` | A delete of the wrong folder through `..`, a link, or a wrong argument | The path comes from an argument, a file, or the environment. Not for a fixed path | bash, sh, zsh, fish, xonsh | `shell.delete.prove-scope` | [CWE-22](https://cwe.mitre.org/data/definitions/22.html) | yes, all five |
| Do not load a settings file with `source` or `.` if others can write it. Read it line by line, and accept only known names | `while IFS='=' read -r key value; do case $key in NAME) name=$value ;; esac; done < app.env` | A setting that runs a command, or that changes `PATH` | The file is not in the same trusted repository | bash, sh, zsh, fish, xonsh | `shell.config.no-source` | [Bash Hackers Wiki](https://flokoe.github.io/bash-hackers-wiki/howto/conffile/), community | yes, not xonsh |
| Do not use `curl --insecure`, and do not pipe a download into a shell. Save it, compare it with a checksum in the script, then run it | `echo "$sum  i.sh" \| sha256sum -c - && sh i.sh` | Changed or incomplete code that runs | The script runs or installs the download. Not for data | bash, sh, zsh, fish, xonsh | `shell.download.verify` | [CWE-494](https://cwe.mitre.org/data/definitions/494.html), [curl](https://curl.se/docs/manpage.html) | yes |
| Stop only the processes that the script started. Save the ID with `$!`, then use `kill "$pid"`. Do not use `pkill -f` or `killall` | `node server.js & pid=$!` | A command that stops a different project, or the script itself | The script stops a process | bash, sh, zsh, fish, xonsh | `shell.process.kill-own` | [pgrep manual](https://man7.org/linux/man-pages/man1/pgrep.1.html) | bash |
| If an argument selects an environment, a mode, or a target, accept only the known values, and stop at others. The dangerous value is never the default | `case ${1:-} in dev\|prod) ;; *) echo "usage: x dev\|prod" >&2; exit 2 ;; esac` | `dve` that selects production | The possible values are a short list | bash, sh, zsh, fish, xonsh | `shell.input.allowed-values` | [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html) | yes, all five |
| Create a file with private data under `umask 077`, not with `chmod` after it. Never use `chmod 777` | `(umask 077; printf '%s\n' "$key" > key)` | Other users who read the file before `chmod` | Keys, tokens, and private data | bash, sh, zsh, fish, xonsh | `shell.file.private-mode` | [CWE-732](https://cwe.mitre.org/data/definitions/732.html), [Apple](https://developer.apple.com/library/archive/documentation/OpenSource/Conceptual/ShellScripting/ShellScriptSecurity/ShellScriptSecurity.html) | yes, all five |
| For a script that runs as root, on a schedule, or for a long time: use `sudo` for one command only, set a fixed `PATH`, take a lock if two runs change the same state, and replace the script with `mv`, not with `cp` | `flock -n 9 \|\| exit 1`. `main "$@"; exit` on the last line | A small defect with root rights, a false program, lost changes, and a run that mixes two versions of the script | Only these scripts. Not for a normal script | bash, sh, zsh, fish, xonsh | `shell.operation.root-or-scheduled` | [Apple](https://developer.apple.com/library/archive/documentation/OpenSource/Conceptual/ShellScripting/ShellScriptSecurity/ShellScriptSecurity.html), [flock](https://man7.org/linux/man-pages/man1/flock.1.html), [Kyoto University incident](https://thestack.technology/supercomputer-files-deleted-kyoto-university-hpe/) | yes, `sudo` only in part |

## PowerShell (5)

| Guidance that the agent gets | Good | What it prevents | When it applies | Languages | ID | Source | Tested |
|---|---|---|---|---|---|---|---|
| Before a recursive delete of a path from outside, resolve it with `Resolve-Path`, and require that it starts with the allowed folder and a separator. Refuse links: examine `.LinkType` of the item and its parents | `if (-not $full.StartsWith($root, 'Ordinal')) { throw "outside: $full" }`, with a separator at the end of `$root` | A delete of `dist2`, of the root folder, or of a folder behind a link | The path comes from a parameter, a file, or the environment | powershell | `ps.delete.inside-root` | [CWE-22](https://cwe.mitre.org/data/definitions/22.html), [CWE-59](https://cwe.mitre.org/data/definitions/59.html) | yes, with `-WhatIf` |
| Send a token with `-Authentication Bearer -Token $secure`, not with `-Headers`. For a key in its own header, use `https://` and `-MaximumRedirection 0` | `irm $url -Authentication Bearer -Token $secure` | A key that goes to a different server after a redirect, or without encryption | A request with a secret. Not in 5.1 | powershell | `ps.secret.web-request` | [Invoke-WebRequest](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/invoke-webrequest). The redirect: only our test | yes |
| Give `[Parameter(Mandatory)]` and `[ValidateSet()]` to a parameter that selects a target. Do not use `$env:` as its default, because defaults are not validated | `[Parameter(Mandatory)][ValidateSet('dev','prod')][string]$Target` | An empty or unexpected target | The value selects an environment, a host, or something to delete | powershell | `ps.parameter.validate` | [about_Functions_Advanced_Parameters](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_functions_advanced_parameters) | yes |
| Accept a password as `[PSCredential]`, not as `[string]`. Do not save a secret with `Export-Clixml` or `ConvertFrom-SecureString` on Linux or macOS: they do not encrypt there | `param([Parameter(Mandatory)][PSCredential]$Credential)` | A readable password in a file that looks encrypted | The script takes or saves a password | powershell | `ps.secret.credential` | [ConvertFrom-SecureString](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/convertfrom-securestring) | yes |
| Do not pipe a download into `Invoke-Expression`, and do not use `-SkipCertificateCheck`. Save the file, compare `Get-FileHash` with a checksum in the script, then run it | `if ((Get-FileHash -LiteralPath $file).Hash -ne $sha256) { throw 'wrong checksum' }` | Changed or false code that runs | The script runs or installs the download | powershell | `ps.download.verify` | [CWE-494](https://cwe.mitre.org/data/definitions/494.html), [Get-FileHash](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/get-filehash) | yes |

# Part C: changes and decisions

## Number of guidelines for each shell

| Shell | Accepted now | With all candidates and changes |
|---|---|---|
| Bash, sh | 15 | 51 |
| zsh | 9 | 50 |
| PowerShell | 10 | 36 |
| fish | 9 | 34 |
| xonsh | 5 | 25 |

For comparison: TypeScript and GDScript have 36, Python 30, C# 28, and JavaScript 19. One message to the agent holds 9,000 characters. The rest comes with the next read or edit.

## Changes to guidelines that are already accepted

| Guideline | Change | Reason |
|---|---|---|
| `bash.temporary.folder` | In sh, also use `trap 'exit 130' INT` and `trap 'exit 143' TERM` | In dash, the `EXIT` trap did not run when the script was stopped from outside. Tested by a researcher |
| `shell.download.http-status` | Add `--max-time` | A server that does not answer stops the script for a long time |
| `bash.file.read-and-write-same` | Copy the file first: `cp -p f f.tmp`, then write to `f.tmp`, then move it. **Important** | The present text can make a private file readable for others, and removes the execute permission of a script. Tested |
| `ps.temporary.folder` | In PowerShell 7, use `[IO.Directory]::CreateTempSubdirectory()` | Other users can read the folder of the present text. Tested |
| `bash.loop.file-list` | Add `find ... -print0 \| xargs -0` | With no `-0`, a name with a space becomes two names. Tested |
| `ps.status.native-command` | Save `$LASTEXITCODE` immediately | The next program replaces it. Tested |
| `bash.version.portable` | In Bash 3.2, an empty `"${a[@]}"` stops the script with `set -u`. Use `${a[@]+"${a[@]}"}` | Two projects had this defect. Not tested here |
| 6 of the 9 Bash guidelines | Also give them for zsh | The same failures occur in zsh. Tested. Not these three: `bash.variable.quote`, `bash.version.portable`, and `bash.loop.pipe-subshell`, because zsh works differently there |
| `bash.delete.empty-variable`, `bash.directory.cd-check`, `bash.file.read-and-write-same` | Also give them for fish, with fish examples | The same failures occur in fish. Tested |

## Guidelines that exist now for other languages

These `all.*` files are not for shells now. Add the shells to their `languages` line, with no new text:

- `all.comment.no-commented-out-code`, `all.function.max-lines`, `all.nesting.max-depth`, `all.naming.no-filler-words`, `all.literal.no-magic-numbers`, `all.string.second-language`: for all five shells.
- `all.error.no-broad-catch`: for PowerShell and xonsh.

## Changes to the candidates of part A

- `shell.input.no-code`: also for `ssh host "cmd '$x'"`, `[scriptblock]::Create`, `ExpandString`, and `pwsh -Command`. Quotes around the value are not sufficient. Tested, with a simulation for `ssh`.
- `shell.secret.exposure`: `curl -H "Authorization: ..."` shows the token in the list of processes. Give the header on stdin: `curl -H @-`. In PowerShell, `Start-Transcript` and `-Debug` can record a secret. Tested.
- `shell.file.complete-result`: keep the permissions of the old file, as in `bash.file.read-and-write-same`.
- `ps.delete.what-if`: native programs and .NET methods ignore `-WhatIf`. Put them inside `if ($PSCmdlet.ShouldProcess(...))`. Tested.
- `bash.path.leading-dash`: also for native programs in PowerShell. Tested.
- `bash.number.compare`: check a value from outside with `bash.number.validate` first.

## A decision about the delete of temporary folders

`bash.temporary.folder`, `fish.temporary.folder`, and `ps.temporary.folder` delete the folder at the end of the script.

- **Recommendation of this session: keep it,** only for the folder that the script made with a new, unique name. No file of the user can be in it before the script starts. Without the delete, folders with private data stay on the disk.
- **Recommendation of the main orchestrator: remove it,** because the goal of the user is that an agent does not delete necessary files by accident.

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
| A lock, a dry run, a retry, or logs in each script | Over-engineering. Two sources also say this |
| `#Requires` in each PowerShell script | Weak. It helps only with a real dependency |
| Shorter functions, names, and format rules of the style guides | Style, or in the `all.*` files above |
