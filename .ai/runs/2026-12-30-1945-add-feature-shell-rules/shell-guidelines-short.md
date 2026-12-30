# Shell guidelines, short list

Text guidance in the same form as the other languages: one or two sentences each. The hook gives them when an agent works on a file of that shell. Each shell has its own.

## Bash and sh (18)

| Style | |
|---|---|
| `bash.script.header` | Start with `#!/usr/bin/env bash` and a comment that says what the script does. |
| `bash.script.structure` | Order a script: constants, functions, then `main "$@"` on the last line. |
| `bash.script.size` | Past about 100 lines or with complex data, use a real programming language. |
| `bash.naming.case` | Use `lower_case` for functions and variables. Keep `UPPER_CASE` for constants and exported variables. |
| `bash.function.local` | Declare function variables with `local`, and name the arguments first: `local source="$1"`. |
| `bash.command.long-options` | Use long options in scripts: `--recursive`, not `-r`. |
| `bash.line.pipelines` | Put each command of a long pipeline on its own line, with the pipe first. |
| `bash.syntax.modern` | Use `$(...)`, not backticks, and `[[ ... ]]`, not `[ ... ]`. In `#!/bin/sh` scripts, use only POSIX forms. |

| Correct and safe | |
|---|---|
| `bash.variable.quote` | Quote every variable and command substitution: `"$file"`, `"$(cmd)"`. |
| `bash.error.no-hiding` | Do not hide errors with `2>/dev/null` or `\|\| true`. Check failures: `cd "$dir" \|\| exit 1`. |
| `bash.status.pipefail` | Use `set -o pipefail`, so that a failure in a pipeline is not lost. |
| `bash.loop.files` | Loop over `./*` or use `find -exec`. Do not parse the output of `ls`. |
| `bash.temp.mktemp` | Use `mktemp -d` for temporary files, and remove them with a `trap` on `EXIT`. |
| `bash.delete.guard` | Guard a variable in a delete: `rm -rf "${dir:?}/build"`. An empty one deletes from the root. |
| `bash.change.dry-run` | Give a script that changes or deletes something a `--dry-run` option. |
| `bash.logging.stderr` | Log to stderr, and keep stdout for results. Log each change before you make it. |
| `bash.security.no-eval` | No `eval` on input, and no `curl ... \| bash`. |
| `bash.security.secrets` | No secrets in the script, in command arguments, or in logs. Read them from the environment. |

## zsh (14)

| Style | |
|---|---|
| `zsh.script.header` | Start with `#!/usr/bin/env zsh` and a comment that says what the script does. |
| `zsh.script.structure` | Order a script: constants, functions, then `main "$@"` on the last line. |
| `zsh.naming.case` | Use `lower_case` for functions and variables. Keep `UPPER_CASE` for constants and exported variables. |
| `zsh.function.local` | Declare function variables with `local`, and name the arguments first: `local source="$1"`. |
| `zsh.command.long-options` | Use long options in scripts: `--recursive`, not `-r`. |

| Correct and safe | |
|---|---|
| `zsh.variable.special-names` | Do not name a variable `path` or `status`. zsh uses these names itself. |
| `zsh.array.options` | Keep command options in an array: `opts=(-l -a); ls $opts`. zsh does not split a string into words. |
| `zsh.glob.no-match` | Add `(N)` to a glob that can match nothing: `for f in *.log(N)`. |
| `zsh.error.no-hiding` | Do not hide errors with `2>/dev/null` or `\|\| true`. Check failures: `cd "$dir" \|\| exit 1`. |
| `zsh.temp.mktemp` | Use `mktemp -d` for temporary files, and remove them with a `trap` on `EXIT`. |
| `zsh.delete.guard` | Guard a variable in a delete: `rm -rf "${dir:?}/build"`. |
| `zsh.change.dry-run` | Give a script that changes or deletes something a `--dry-run` option. |
| `zsh.logging.stderr` | Log to stderr, and keep stdout for results. Log each change before you make it. |
| `zsh.security.basics` | No `eval` on input, no `curl ... \| zsh`, and no secrets in the script, in arguments, or in logs. |

## PowerShell (16)

| Style | |
|---|---|
| `ps.naming.verb-noun` | Name functions `Verb-Noun` with an approved verb and a singular noun, in PascalCase. |
| `ps.command.full-names` | Use full cmdlet and parameter names, not aliases: `Get-ChildItem -Recurse`, not `gci -r`. |
| `ps.parameter.declare` | Start with `[CmdletBinding()]` and a typed `param()` block. Use `[switch]` for flags. |
| `ps.doc.comment-help` | Give scripts and exported functions comment-based help with `.SYNOPSIS` and one `.EXAMPLE`. |
| `ps.call.splatting` | Splat long parameter lists. No backtick line continuation. |
| `ps.output.objects` | Return objects, not formatted text. No `Write-Host` for results. |
| `ps.module.shared` | Put functions that scripts share in a `.psm1` module. |

| Correct and safe | |
|---|---|
| `ps.error.stop` | Set `$ErrorActionPreference = 'Stop'`, so that errors stop the script and `catch` works. |
| `ps.error.native` | Check `$LASTEXITCODE` after a native program. `try` does not catch its failure. |
| `ps.error.no-empty-catch` | No empty `catch` block. Handle the error or `throw` it again. |
| `ps.path.literal` | Use `-LiteralPath` for a path in a variable. `[` and `]` are wildcards. |
| `ps.compare.operators` | Compare with `-gt` and `-lt`, not `>` and `<`. Put `$null` on the left side. |
| `ps.change.what-if` | Support `-WhatIf` with `SupportsShouldProcess` in a script that changes or deletes something. |
| `ps.logging.verbose` | Use `Write-Verbose` for progress and `Write-Warning` for problems. Log each change before you make it. |
| `ps.security.no-iex` | No `Invoke-Expression` on input or downloads. |
| `ps.security.secrets` | Take passwords as `[PSCredential]`. No secrets in the script or in logs. |

## fish (11)

| Style | |
|---|---|
| `fish.script.header` | Start with `#!/usr/bin/env fish` and a comment that says what the script does. |
| `fish.naming.functions` | Name functions in `lower_case`, and add `--description`. |
| `fish.variable.scope` | Set variables as `set --local name value`. There is no `=`. |
| `fish.function.argparse` | Read options with `argparse`, not by hand. |
| `fish.condition.if` | Use an `if` block for more than one step, not a chain of `and` and `or`. |

| Correct and safe | |
|---|---|
| `fish.variable.quote-empty` | Quote a variable that can be empty: `--name="$name"`. Without quotes, the full word disappears. |
| `fish.status.pipe` | Check `$pipestatus` after a pipeline. `$status` has only the last command. |
| `fish.delete.guard` | Check that a variable is not empty before you use it in a delete: `test -n "$dir"; or exit 1`. |
| `fish.change.dry-run` | Give a script that changes or deletes something a `--dry-run` option. |
| `fish.logging.stderr` | Log to stderr, and keep stdout for results. Log each change before you make it. |
| `fish.security.basics` | No `eval` on input, no `curl ... \| fish`, and no secrets in the script, in arguments, or in logs. |

## xonsh (8)

| Style | |
|---|---|
| `xonsh.style.python-first` | Use Python for logic, paths, and data. Use commands only to start programs. |
| `xonsh.naming.pep8` | Follow PEP 8. Use `$NAME` only for environment variables that programs need. |
| `xonsh.command.explicit` | Write commands explicitly: `$[cmd]`, `$(cmd)`, or `!(cmd)`. |

| Correct and safe | |
|---|---|
| `xonsh.variable.python-value` | Pass a Python value to a command with `@(name)`. |
| `xonsh.status.captured` | Check the result of `!(cmd)`. Its failure does not stop the script. |
| `xonsh.change.dry-run` | Give a script that changes or deletes something a `--dry-run` option. |
| `xonsh.logging.module` | Use the Python `logging` module, not `print`. Log each change before you make it. |
| `xonsh.security.basics` | No `eval` on input, no downloads that go into a shell, and no secrets in the script, in arguments, or in logs. |
