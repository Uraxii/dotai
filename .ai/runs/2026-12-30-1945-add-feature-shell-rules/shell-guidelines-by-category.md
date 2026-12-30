# Shell guidelines by category, for the user to select

**83 guidelines in 9 categories.** One row is one decision, for all the shells that it names. Behind the 83 rows are 255 files, because each shell has its own text and examples.

**How to answer:** name the numbers or the categories to remove, for example "remove 36, 67, and category I". All others stay.

**My rating:** High = it prevents lost data, a leak, or a failure that nobody sees. Medium = it prevents a normal error, or helps the reader much. Low = a rare case or mainly taste. High: 28, Medium: 42, Low: 13.

| Category | Numbers |
|---|---|
| A. Safe deletes and changes | 1 to 7 |
| B. Errors and status | 8 to 18 |
| C. Input, security, and secrets | 19 to 28 |
| D. Shell traps | 29 to 47 |
| E. Files, paths, and formats | 48 to 53 |
| F. Structure and maintenance | 54 to 65 |
| G. Names and layout | 66 to 74 |
| H. Logging | 75 to 80 |
| I. Different systems and versions | 81 to 83 |

## A. Safe deletes and changes

| No. | Guideline | Shells | My rating |
|---|---|---|---|
| 1 | Delete, move, or change only inside the expected folder. Resolve the real path first | all | High |
| 2 | Stop before a delete if the folder variable is empty or not set | Bash, sh, zsh, PowerShell, fish | High |
| 3 | Stop if `cd` fails, so that the next commands do not run in the wrong folder | Bash, sh, zsh, fish | High |
| 4 | A script deletes only the temporary folder that it made itself | all | High |
| 5 | Give a dry run to each script that changes or deletes something | all | High |
| 6 | Write to a temporary name, then move it, so that a file is never half written or empty | all | High |
| 7 | Stop only the processes that the script started | Bash, sh, zsh, fish, xonsh | Medium |

## B. Errors and status

| No. | Guideline | Shells | My rating |
|---|---|---|---|
| 8 | Do not hide errors with `2>/dev/null` or `\|\| true` | all | High |
| 9 | After a failure is logged, keep the status and stop | Bash, sh, zsh, PowerShell, fish | High |
| 10 | Do not lose a failure before a pipe | Bash, sh, zsh, fish, xonsh | High |
| 11 | Do not lose the failure of a command in `$(...)`, `!(...)`, or a native program | Bash, sh, zsh, PowerShell, xonsh | High |
| 12 | Make cmdlet errors stop the script, so that `catch` runs | PowerShell | High |
| 13 | Know when `set -e` does not work | Bash, sh, zsh | Medium |
| 14 | Wait for each background job, and check its result | Bash, sh, zsh | Medium |
| 15 | With `pipefail`, do not pipe into `grep -q` | Bash, sh, zsh | Medium |
| 16 | A check that examined nothing must fail | all | High |
| 17 | Check that a tool is installed before the script uses it | Bash, sh, zsh, fish | Medium |
| 18 | Stop if a value from JSON is missing or `null` | Bash, sh, zsh, fish | Medium |

## C. Input, security, and secrets

| No. | Guideline | Shells | My rating |
|---|---|---|---|
| 19 | Never let a value from outside become code (`eval`, `sh -c`, `Invoke-Expression`, CI text) | all | High |
| 20 | Accept only known values for a target or an environment | all | High |
| 21 | Keep secrets out of arguments, output, and logs | all | High |
| 22 | Send a token safely in a web request | PowerShell | Medium |
| 23 | Accept a password as a credential, not as text | PowerShell | Medium |
| 24 | Create private files so that only the owner can read them | Bash, sh, zsh, fish, xonsh | High |
| 25 | Do not load a settings file as code | Bash, sh, zsh, fish, xonsh | Medium |
| 26 | Check a download before it runs. Never pipe it into a shell | all | High |
| 27 | Use `sudo` for one command, not for the full script | Bash, sh, zsh, fish, xonsh | Medium |
| 28 | Let only one run at a time change the same state (a lock) | Bash, sh, zsh, fish, xonsh | Low |

## D. Shell traps

| No. | Guideline | Shells | My rating |
|---|---|---|---|
| 29 | Put quotes around variables | Bash, sh, zsh, fish | High |
| 30 | Put `--` before a file name from outside | Bash, sh, zsh, PowerShell | Medium |
| 31 | Use the literal path, because `[` and `]` are wildcards | PowerShell | High |
| 32 | Compare numbers as numbers, and check them first | Bash, sh, zsh, PowerShell | Medium |
| 33 | Do not loop over the output of `ls` or `find` | Bash, sh, zsh | Medium |
| 34 | Do not lose variables in a loop after a pipe | Bash, sh | Medium |
| 35 | Do not let a program in a loop read the input of the loop | Bash, sh, zsh | Medium |
| 36 | Read lines with no loss of spaces or backslashes | Bash, sh, zsh | Medium |
| 37 | Print values with `printf`, not `echo` | Bash, sh, zsh | Low |
| 38 | Redirect output and errors in the correct order | Bash, sh, zsh | Medium |
| 39 | Keep options in an array, because zsh does not split a variable | zsh | Medium |
| 40 | Do not use special names, such as `path` in zsh or `$args` in PowerShell | zsh, PowerShell | High |
| 41 | Handle a wildcard with no match | zsh | Medium |
| 42 | Compare with `$null` on the left side | PowerShell | Low |
| 43 | Put `@( )` around a result that you use as a list | PowerShell | Medium |
| 44 | Write `$($obj.Prop)` inside text | PowerShell | Medium |
| 45 | Give outside variables to parallel code with `$using:` | PowerShell | Low |
| 46 | Give a Python value to a command with `@( )` | xonsh | High |
| 47 | Write commands with clear brackets in xonsh | xonsh | Medium |

## E. Files, paths, and formats

| No. | Guideline | Shells | My rating |
|---|---|---|---|
| 48 | Find files from the folder of the script, not from the current folder | all | High |
| 49 | Do not save an error page as the downloaded file | Bash, sh, zsh, fish, xonsh | High |
| 50 | Write JSON with a tool, not from text | Bash, sh, zsh, fish | Medium |
| 51 | Give `-Depth` to `ConvertTo-Json` | PowerShell | Medium |
| 52 | Change text in a file with no risk from special characters | Bash, sh, zsh, fish | Medium |
| 53 | Use `return`, not `exit`, in a file that other scripts load | Bash, sh, zsh | Medium |

## F. Structure and maintenance

| No. | Guideline | Shells | My rating |
|---|---|---|---|
| 54 | Start with a comment or help text: what the script reads, changes, and deletes | all | Medium |
| 55 | Use one order: options, constants, functions, then the main code | Bash, sh, zsh | Medium |
| 56 | Do not use shell for long or complex work | Bash, sh, zsh, fish, xonsh | Medium |
| 57 | Keep functions short and nesting low | all | Medium |
| 58 | Give variables a local scope, and name the arguments of a function | all | High |
| 59 | Declare parameters with types and `[CmdletBinding()]` | PowerShell | High |
| 60 | Put shared functions in one file or module | Bash, sh, zsh, PowerShell | Medium |
| 61 | Say above a shared function what it does and returns | zsh | Low |
| 62 | Give a script `--help`, and refuse unknown options | Bash, sh, zsh | Medium |
| 63 | Return objects, not formatted text | PowerShell | Medium |
| 64 | Do not put a program in a different language inside a string | all | Low |
| 65 | Delete dead code | all | Low |

## G. Names and layout

| No. | Guideline | Shells | My rating |
|---|---|---|---|
| 66 | Name things by what they do | all | Medium |
| 67 | Use the normal case and form of names in the shell | Bash, sh, zsh, PowerShell, fish | Medium |
| 68 | Give fixed values a name | all | Low |
| 69 | Use long options and full command names | Bash, sh, zsh, PowerShell, fish | Medium |
| 70 | Put long commands on more than one line | all | Low |
| 71 | Do not use a backtick to continue a line in PowerShell | PowerShell | High |
| 72 | Use one form for each syntax | Bash, sh, zsh | Low |
| 73 | Follow the indentation of the project | Bash, sh, zsh | Low |
| 74 | Use `if` for more than one step, not `and`/`or` | fish | Medium |

## H. Logging

| No. | Guideline | Shells | My rating |
|---|---|---|---|
| 75 | Send messages to stderr, and only results to stdout | all | High |
| 76 | Log a change before the script makes it | all | High |
| 77 | Use one small log function | all | Medium |
| 78 | Write a log file only if somebody asks for one, and keep the exit code | Bash, sh, zsh, fish, xonsh | Low |
| 79 | Log the start, the end, and the result of long or scheduled scripts | all | Medium |
| 80 | Show details only with a debug option | Bash, sh, zsh | Low |

## I. Different systems and versions

| No. | Guideline | Shells | My rating |
|---|---|---|---|
| 81 | Do not use options that exist only on Linux, if the script also runs on macOS | Bash, sh, zsh, fish | Medium |
| 82 | Do not use Bash forms in `sh`, or new Bash forms on macOS | Bash, sh | Medium |
| 83 | Do not use PowerShell 7 forms in Windows PowerShell 5.1 | PowerShell | Medium |

The full text and the examples are in `shell-guidelines-bash.md`, `-zsh.md`, `-powershell.md`, `-fish.md`, and `-xonsh.md`.
