# References for the shell guidelines

Three researchers found and judged these references on 2026-12-30. They opened each page in the first two tables. The user did not select the references yet.

"Link only" means that no open license was found: write the guideline in our own words, and link to the page.

## Recommended: use as a base

| Shell | Reference | Who writes it | Why it is good | Limit | Text |
|---|---|---|---|---|---|
| Bash, sh | [Google Shell Style Guide](https://google.github.io/styleguide/shellguide.html) | Google | Last change in November 2026. ECMWF, ChromiumOS, and GitLab refer to it. Many rules show the failure | A part is only style. Bash only | CC BY 3.0 |
| Bash, sh | [ECMWF shell standard](https://sites.ecmwf.int/docs/ifs-arpege-coding-standards/shell/guidelines/index.html) | European weather and supercomputing center | A standard for operational scripts, with reasons | Few examples of a failure | Link only |
| Bash, sh | [ShellCheck wiki](https://www.shellcheck.net/wiki/) | Vidar Holen and contributors | Wrong code, correct code, and the reason. Kubernetes uses the tool | One person does most of the work | Link only |
| PowerShell | [PSScriptAnalyzer rules](https://learn.microsoft.com/en-us/powershell/utility-modules/psscriptanalyzer/rules/readme) | PowerShell team at Microsoft | The official linter, maintained | Some rules are only for modules | MIT |
| PowerShell | [.NET PowerShell policy](https://raw.githubusercontent.com/dotnet/arcade/main/Documentation/Policy/PowershellBestPractices.md) | .NET engineering at Microsoft | A policy for all scripts of a large organization. Last change in May 2026 | 9 guidelines, and one wrong statement about strict mode | MIT |
| PowerShell | Microsoft Learn: [injection](https://learn.microsoft.com/en-us/powershell/scripting/security/preventing-script-injection), [error handling](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_error_handling), [performance](https://learn.microsoft.com/en-us/powershell/scripting/dev-cross-plat/performance/script-authoring-considerations), [5.1 and 7](https://learn.microsoft.com/en-us/powershell/scripting/whats-new/differences-from-windows-powershell) | Microsoft | Official and maintained, for scripts | More facts than advice | Creative Commons, exact type not confirmed |
| fish | [Fish for bash users](https://fishshell.com/docs/current/fish_for_bash_users.html), [fish language](https://fishshell.com/docs/current/language.html) | fish project | Official. Best source for errors that come from Bash habits | No general style guide exists | GPLv2 |
| xonsh | [Error handling](https://xon.sh/error_handling.html), [Bash to xonsh](https://xon.sh/bash_to_xsh.html) | xonsh project | Official, with examples of a failure | Facts, no style guide | BSD style |
| zsh | [zsh FAQ](https://github.com/zsh-users/zsh/blob/master/Etc/FAQ.yo) | zsh project | Official | Small, and mainly for interactive use | zsh license |

## Recommended: use for a special subject

| Subject | Reference | Limit | Text |
|---|---|---|---|
| Difficult file names | [David Wheeler, Filenames and Pathnames in Shell](https://dwheeler.com/essays/filenames-in-shell.html) | One expert. Some advice is debatable | Open license |
| Security | [Apple, Shell Script Security](https://developer.apple.com/library/archive/documentation/OpenSource/Conceptual/ShellScripting/ShellScriptSecurity/ShellScriptSecurity.html) | From 2014, not maintained | Link only |
| Short formal rules for scripts | [Debian Policy 10.4](https://www.debian.org/doc/debian-policy/ch-files.html) | About 10 rules | Not checked |
| Explanation of an error | [BashPitfalls](https://mywiki.wooledge.org/BashPitfalls) | Community wiki with little control | Link only |
| PowerShell practice | [PowerShell Practice and Style](https://github.com/PoshCode/PowerShellPracticeAndStyle) | Last change in 2023 | CC BY-SA 4.0 |
| Order of importance | [Bash in the Wild](https://cs.uwaterloo.ca/~cnsun/public/publication/tosem22/tosem22.pdf), [SaSh](https://atlas-group.cs.brown.edu/pdf/sash:sosp:2026.pdf) | Studies of real bugs, not guidelines. The authors of SaSh also present their own tool | Link only |

## What goes wrong in practice

- **The largest losses:** an empty or wrong target goes to a delete command. Example: [Steam for Linux](https://github.com/ValveSoftware/steam-for-linux/issues/3671).
- **The most common smells in "Bash in the Wild":** `cd` with no check (21.5% of the files), `$(...)` with no quotes (20.9%), `read` with no `-r` (12%), and declare and assign on one line (8.7%).
- **Bugs that people really corrected in that study (57):** quotes (9), missing files and wrong paths (8), command options (6), permissions (6), and error handling (6).
- **A gap:** ShellCheck, Google, and BashPitfalls say little about missing files, permissions, command options, and a wrong delete target. The inventory is also weak there, with the exception of the delete.

## Conflicts between the references

- `set -e`: ECMWF and Debian Policy recommend it, and BashFAQ 105 advises against it.
- Encoding of PowerShell files: PSScriptAnalyzer wants a BOM for files that are not ASCII, and the DSC community wants none.

## No guidance found

Google SRE (the chapters that were read), POSIX (it defines the language only), OWASP (its cheat sheets), and searches for NIST, NSA, CIS, DISA, and the UK government. This does not prove that none exists.

**Not opened, because the site did not permit it or did not answer:** Fedora Defensive Coding Guide, MIT SIPB "Writing Safe Shell Scripts", SEI CERT, GNU Coding Standards, NASA ocean data shell guide. The Fedora guide is the most promising one.
