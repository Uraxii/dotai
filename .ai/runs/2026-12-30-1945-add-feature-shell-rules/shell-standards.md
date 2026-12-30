# Shell standards

How to write a script in each shell. Each rule is text guidance in the form of the present guidelines: one or two sentences. Each shell has its own rules.

# Bash and sh (43)

## Bash and sh: Files and structure

- `bash.script.shebang`: Start with `#!/usr/bin/env bash`. Use `#!/bin/sh` only for scripts that use POSIX forms only.
- `bash.script.header`: Below that, write a comment that says what the script does, and what it changes or deletes.
- `bash.script.order`: Order a script: options, constants, functions, main code. If it has functions, put the main code in `main` and end with `main "$@"`.
- `bash.script.size`: Use Bash to run other programs. Past about 100 lines or with complex data, write it in the main language of the project.
- `bash.script.shared-functions`: Put functions that two scripts use in one `.sh` file that only defines functions, and load it at the top.
- `bash.script.own-folder`: Find files from the folder of the script, not from the current folder: `cd "$(dirname "${BASH_SOURCE[0]}")" || exit 1`.

## Bash and sh: Names

- `bash.naming.functions`: Name functions in `lower_case` with a verb: `build_site`, not `process`.
- `bash.naming.variables`: Name variables in `lower_case`, and say what they hold: `config_file`, not `f`.
- `bash.naming.constants`: Name constants and exported variables in `UPPER_CASE`, and make constants `readonly`. Give numbers a name with a unit: `TIMEOUT_SECONDS=30`.

## Bash and sh: Format

- `bash.format.indent`: Indent with 2 spaces, no tabs. Follow the project if it has a style.
- `bash.format.blocks`: Put `then` and `do` on the line of `if`, `for`, and `while`: `if [[ -f "$file" ]]; then`.
- `bash.format.one-statement`: Write one statement on each line. Leave a blank line between functions and between steps.
- `bash.format.long-lines`: Keep lines at 80 characters. Break a long pipeline before each `|`, one command on each line.
- `bash.format.long-options`: Use long options in scripts, so that a reader knows them: `--recursive`, not `-r`.

## Bash and sh: Functions

- `bash.function.syntax`: Write `name() {`, not `function name`.
- `bash.function.arguments`: Name the arguments on the first lines: `local source="$1" target="$2"`. Do not use `$1` deep in a function.
- `bash.function.local`: Declare every variable in a function with `local`. Put `local x` and `x=$(cmd)` on two lines, or the failure of `cmd` is lost.
- `bash.function.size`: Let a function do one thing, in 40 lines or fewer. Return early, not in deep `if` blocks.
- `bash.function.comment`: Comment a shared function: what it does, its arguments, and what it prints or returns.

## Bash and sh: Comments

- `bash.comment.why`: Comment why, not what. Delete code that is commented out.

## Bash and sh: Syntax

- `bash.syntax.substitution`: Use `$(cmd)`, not backticks.
- `bash.syntax.tests`: Use `[[ ... ]]` for text and files, and `(( ... ))` for numbers. In sh, use `[ ... ]`.
- `bash.syntax.quotes`: Quote every variable and substitution: `"$file"`, `"$(cmd)"`, `"${items[@]}"`. Use single quotes for fixed text.
- `bash.syntax.arrays`: Keep a list of arguments in an array, not in a string: `args=(--verbose --port 80); run "${args[@]}"`.
- `bash.syntax.loops`: Loop over files with `for file in ./*`, not over the output of `ls`. Read lines with `while IFS= read -r line`.
- `bash.syntax.printf`: Print values with `printf`. Use `echo` only for fixed text.

## Bash and sh: Options and output

- `bash.option.help`: Read options in one `case` loop. Support `--help`, and stop at an unknown option.
- `bash.option.dry-run`: Give a script that changes or deletes something a `--dry-run` option.
- `bash.output.streams`: Print results to stdout, and messages and errors to stderr.
- `bash.output.log`: Write log lines through one small `log` function with the time. Log each change before you make it.
- `bash.output.error-text`: Say in an error what failed, with which value, and what the user can do.

## Bash and sh: Errors

- `bash.error.check`: Check every command that can fail: `cd "$dir" || exit 1`. Do not hide errors with `2>/dev/null` or `|| true`.
- `bash.error.pipefail`: Use `set -o pipefail`, so that a failure in a pipeline is not lost. Do not depend on `set -e` alone.
- `bash.error.exit-codes`: Exit with 0 for success, 1 for a failure, and 2 for wrong usage.
- `bash.error.tools`: Check that a needed tool exists before the work starts: `command -v jq`.

## Bash and sh: Safety and security

- `bash.safety.delete`: Guard a variable in a delete: `rm -rf "${dir:?}/build"`. An empty one deletes from the root.
- `bash.safety.temporary`: Use `mktemp -d` for temporary files, and remove only that folder with a `trap` on `EXIT`.
- `bash.safety.write`: Write a file to a temporary name, then `mv` it into place.
- `bash.security.input`: No `eval` on input. Accept only known values for a target or an environment.
- `bash.security.secrets`: No secrets in the script, in arguments, or in logs. Create files with secrets under `umask 077`.
- `bash.security.download`: Download with `curl --fail`, check the file, then run it. No `curl ... | bash`.
- `bash.security.sudo`: Use `sudo` for the one command that needs it, not for the full script.

## Bash and sh: Portability

- `bash.portability.macos`: If the script runs on macOS too, use only Bash 3.2 forms and options that both systems have. No `declare -A`, no `mapfile`, and `sed -i.bak`, not `sed -i`.

# zsh (43)

## zsh: Files and structure

- `zsh.script.shebang`: Start with `#!/usr/bin/env zsh`, and name the file `.zsh`.
- `zsh.script.header`: Below that, write a comment that says what the script does, and what it changes or deletes.
- `zsh.script.order`: Order a script: options, constants, functions, main code. If it has functions, put the main code in `main` and end with `main "$@"`.
- `zsh.script.size`: Use zsh to run other programs. Past about 100 lines or with complex data, write it in the main language of the project.
- `zsh.script.shared-functions`: Put functions that two scripts use in one `.zsh` file that only defines functions, and load it at the top.
- `zsh.script.own-folder`: Find files from the folder of the script, not from the current folder: `script_dir=${0:a:h}` at the top.

## zsh: Names

- `zsh.naming.functions`: Name functions in `lower_case` with a verb: `build_site`, not `process`.
- `zsh.naming.variables`: Name variables in `lower_case`, and say what they hold: `config_file`, not `f`.
- `zsh.naming.constants`: Name constants and exported variables in `UPPER_CASE`, and make constants `readonly`. Give numbers a name with a unit: `TIMEOUT_SECONDS=30`.
- `zsh.naming.special`: Do not name a variable `path`, `status`, or `argv`. zsh uses these names itself.

## zsh: Format

- `zsh.format.indent`: Indent with 2 spaces, no tabs. Follow the project if it has a style.
- `zsh.format.blocks`: Put `then` and `do` on the line of `if`, `for`, and `while`: `if [[ -f "$file" ]]; then`.
- `zsh.format.one-statement`: Write one statement on each line. Leave a blank line between functions and between steps.
- `zsh.format.long-lines`: Keep lines at 80 characters. Break a long pipeline before each `|`, one command on each line.
- `zsh.format.long-options`: Use long options in scripts, so that a reader knows them: `--recursive`, not `-r`.

## zsh: Functions

- `zsh.function.syntax`: Write `name() {`, not `function name`.
- `zsh.function.arguments`: Name the arguments on the first lines: `local source="$1" target="$2"`. Do not use `$1` deep in a function.
- `zsh.function.local`: Declare every variable in a function with `local`. Put `local x` and `x=$(cmd)` on two lines, or the failure of `cmd` is lost.
- `zsh.function.size`: Let a function do one thing, in 40 lines or fewer. Return early, not in deep `if` blocks.
- `zsh.function.comment`: Comment a shared function: what it does, its arguments, and what it prints or returns.

## zsh: Comments

- `zsh.comment.why`: Comment why, not what. Delete code that is commented out.

## zsh: Syntax

- `zsh.syntax.substitution`: Use `$(cmd)`, not backticks.
- `zsh.syntax.tests`: Use `[[ ... ]]` for text and files, and `(( ... ))` for numbers.
- `zsh.syntax.quotes`: Quote variables in arguments: `"$file"`. An empty one without quotes disappears. Use single quotes for fixed text and URLs.
- `zsh.syntax.arrays`: Keep a list of arguments in an array: `args=(--verbose --port 80); run $args`. zsh does not split a string into words. Arrays start at 1.
- `zsh.syntax.loops`: Loop over files with `for file in *.log(N)`. Without `(N)`, a glob with no match stops the script. Read lines with `while IFS= read -r line`.
- `zsh.syntax.printf`: Print values with `printf`. Use `echo` only for fixed text.

## zsh: Options and output

- `zsh.option.help`: Read options in one `case` loop. Support `--help`, and stop at an unknown option.
- `zsh.option.dry-run`: Give a script that changes or deletes something a `--dry-run` option.
- `zsh.output.streams`: Print results to stdout, and messages and errors to stderr.
- `zsh.output.log`: Write log lines through one small `log` function with the time. Log each change before you make it.
- `zsh.output.error-text`: Say in an error what failed, with which value, and what the user can do.

## zsh: Errors

- `zsh.error.check`: Check every command that can fail: `cd "$dir" || exit 1`. Do not hide errors with `2>/dev/null` or `|| true`.
- `zsh.error.pipefail`: Use `set -o pipefail`, so that a failure in a pipeline is not lost. Do not depend on `set -e` alone.
- `zsh.error.exit-codes`: Exit with 0 for success, 1 for a failure, and 2 for wrong usage.
- `zsh.error.tools`: Check that a needed tool exists before the work starts: `command -v jq`.

## zsh: Safety and security

- `zsh.safety.delete`: Guard a variable in a delete: `rm -rf "${dir:?}/build"`. An empty one deletes from the root.
- `zsh.safety.temporary`: Use `mktemp -d` for temporary files, and remove only that folder with a `trap` on `EXIT`.
- `zsh.safety.write`: Write a file to a temporary name, then `mv` it into place.
- `zsh.security.input`: No `eval` on input. Accept only known values for a target or an environment.
- `zsh.security.secrets`: No secrets in the script, in arguments, or in logs. Create files with secrets under `umask 077`.
- `zsh.security.download`: Download with `curl --fail`, check the file, then run it. No `curl ... | zsh`.
- `zsh.security.sudo`: Use `sudo` for the one command that needs it, not for the full script.

# PowerShell (44)

## PowerShell: Files and structure

- `ps.script.help`: Start a script with comment-based help: `.SYNOPSIS`, `.DESCRIPTION`, and one `.EXAMPLE`.
- `ps.script.order`: Order a script: help, `#Requires`, `param()`, settings, functions, main code.
- `ps.script.settings`: Set `Set-StrictMode -Version Latest` and `$ErrorActionPreference = 'Stop'` after `param()`.
- `ps.script.module`: Put functions that scripts share in a `.psm1` module, and export only the public ones.
- `ps.script.own-folder`: Find files with `$PSScriptRoot`, not from the current folder: `Join-Path $PSScriptRoot 'config.json'`.

## PowerShell: Names

- `ps.naming.functions`: Name functions `Verb-Noun`, with a verb from `Get-Verb` and a singular noun: `Remove-OldLog`.
- `ps.naming.case`: Use PascalCase for functions and parameters, and camelCase for local variables.
- `ps.naming.meaning`: Say what a variable holds: `$configPath`, not `$p`. No type prefix such as `$strName`.
- `ps.naming.reserved`: Do not assign to `$args`, `$input`, or `$matches`. PowerShell uses them itself.
- `ps.naming.constants`: Give numbers a name with a unit: `$timeoutSeconds = 30`.

## PowerShell: Format

- `ps.format.indent`: Indent with 4 spaces, no tabs. Follow the project if it has a style.
- `ps.format.braces`: Put the opening brace on the same line, and `else` and `catch` on the line of the closing brace.
- `ps.format.one-statement`: Write one statement on each line, with no semicolons. Leave a blank line between functions and between steps.
- `ps.format.long-lines`: Keep lines at 115 characters. Break after a pipe, or splat the parameters. No backtick at the end of a line.
- `ps.format.spaces`: Put spaces around operators and after commas: `$a -eq $b`, `@(1, 2)`.

## PowerShell: Commands

- `ps.command.full-names`: Write full cmdlet and parameter names, no aliases: `Get-ChildItem -Recurse`, not `gci -r`.
- `ps.command.named-parameters`: Name the parameters in a call: `Copy-Item -Path $source -Destination $target`.
- `ps.command.splatting`: Put more than three or four parameters in a hashtable and splat it: `Copy-Item @copyParameters`.
- `ps.command.cmdlet-first`: Use a cmdlet if one exists, not a native program or a .NET call.

## PowerShell: Functions

- `ps.function.param`: Start with `[CmdletBinding()]` and a `param()` block with types. Use `[switch]` for flags.
- `ps.function.validate`: Validate parameters in the declaration: `[Parameter(Mandatory)]`, `[ValidateSet('dev', 'prod')]`.
- `ps.function.output`: Return objects, not formatted text. Use `Format-Table` only at the very end, for a person.
- `ps.function.clean-output`: Send output that you do not need to `$null`. Everything that a function does not catch goes into its result.
- `ps.function.no-global`: Pass values as parameters. Do not use `$global:`.
- `ps.function.size`: Let a function do one thing, in 40 lines or fewer. Return early, not in deep `if` blocks.

## PowerShell: Comments

- `ps.comment.why`: Comment why, not what. Delete code that is commented out.

## PowerShell: Syntax

- `ps.syntax.quotes`: Use single quotes for fixed text, and double quotes only to insert values.
- `ps.syntax.properties`: Put a property in `$( )` inside text: `"Name: $($user.Name)"`.
- `ps.syntax.comparison`: Compare with `-eq`, `-gt`, and `-lt`. `>` writes a file. Put `$null` on the left: `$null -eq $x`.
- `ps.syntax.arrays`: Put `@( )` around a result that you use as a list. One item is not a list.
- `ps.syntax.literal-path`: Use `-LiteralPath` for a path in a variable. `[` and `]` are wildcards.

## PowerShell: Output

- `ps.output.streams`: Use `Write-Verbose` for progress, `Write-Warning` for problems, and `Write-Host` only for text that a person reads.
- `ps.output.log`: Log each change before you make it, and each error with its cause.
- `ps.output.error-text`: Say in an error what failed, with which value, and what the user can do.

## PowerShell: Errors

- `ps.error.catch`: Catch only errors that you can handle. No empty `catch`: handle the error or `throw` it again.
- `ps.error.native`: Check `$LASTEXITCODE` after a native program. `try` does not catch its failure.
- `ps.error.stop-with-throw`: Stop with `throw`, not `Write-Error`, so that the exit code shows the failure.

## PowerShell: Safety and security

- `ps.safety.what-if`: Support `-WhatIf` with `SupportsShouldProcess` in a script that changes or deletes something.
- `ps.safety.delete`: Check that a path is not empty and is the correct folder before `Remove-Item -Recurse`.
- `ps.safety.temporary`: Make a new temporary folder, and remove only that folder in `finally`.
- `ps.security.input`: No `Invoke-Expression`. Use `&` with a list of arguments.
- `ps.security.secrets`: Take passwords as `[PSCredential]`. No secrets in the script or in logs.
- `ps.security.download`: Download a file, check it with `Get-FileHash`, then run it. No `iwr ... | iex`.

## PowerShell: Portability

- `ps.portability.versions`: Say the version with `#Requires -Version`. If the script runs in Windows PowerShell 5.1, do not use `&&`, `??`, or a ternary, and give `-Encoding` when you write a file.

# fish (27)

## fish: Files and structure

- `fish.script.shebang`: Start with `#!/usr/bin/env fish`, and name the file `.fish`.
- `fish.script.header`: Below that, write a comment that says what the script does, and what it changes or deletes.
- `fish.script.order`: Order a script: options, constants, functions, main code.
- `fish.script.size`: Use fish to run other programs. Past about 100 lines or with complex data, write it in the main language of the project.
- `fish.script.own-folder`: Find files from the folder of the script: `cd (status dirname); or exit 1`.

## fish: Names

- `fish.naming.functions`: Name functions in `lower_case` with a verb. Start a private one with `_`, and add `--description`.
- `fish.naming.variables`: Name variables in `lower_case`, and say what they hold. Use `UPPER_CASE` only for exported variables.

## fish: Format

- `fish.format.fish-indent`: Format as `fish_indent` does: 4 spaces, and one statement on each line. Leave a blank line between functions.
- `fish.format.long-lines`: Break a long pipeline after each `|`, one command on each line.
- `fish.format.long-options`: Use long options in scripts: `set --local`, not `set -l`.

## fish: Functions and variables

- `fish.variable.set`: Set a variable with `set name value`. There is no `=`.
- `fish.variable.scope`: Give a variable in a function a scope: `set --local`, or `set --function` if you need it after a block.
- `fish.variable.quotes`: Quote a value that can be empty: `--name="$name"`. Without quotes, the full word disappears. Do not quote a list.
- `fish.function.argparse`: Read options with `argparse`, and name the arguments with `--argument-names`.
- `fish.function.size`: Let a function do one thing, in 40 lines or fewer. Return early, not in deep `if` blocks.
- `fish.condition.if`: Use an `if` block for more than one step. Keep `and` and `or` for one short step.

## fish: Comments

- `fish.comment.why`: Comment why, not what. Delete code that is commented out.

## fish: Output and errors

- `fish.output.streams`: Print results to stdout, and messages and errors to stderr with `>&2`.
- `fish.output.log`: Log each change before you make it, and each error with its cause.
- `fish.error.check`: Check every command that can fail: `cd ./build; or exit 1`. Do not hide errors with `2>/dev/null`.
- `fish.error.pipe`: Check `$pipestatus` after a pipeline. `$status` has only the last command.

## fish: Safety and security

- `fish.safety.dry-run`: Give a script that changes or deletes something a `--dry-run` option.
- `fish.safety.delete`: Check that a variable is not empty before you use it in a delete: `test -n "$dir"; or exit 1`.
- `fish.safety.temporary`: Use `mktemp -d` for temporary files, and remove only that folder in a function with `--on-event fish_exit`.
- `fish.security.input`: No `eval` on input. Accept only known values for a target or an environment.
- `fish.security.secrets`: No secrets in the script, in arguments, or in logs.
- `fish.security.download`: Download with `curl --fail`, check the file, then run it. No `curl ... | fish`.

# xonsh (20)

## xonsh: Files and structure

- `xonsh.script.shebang`: Start with `#!/usr/bin/env xonsh`, and name the file `.xsh`.
- `xonsh.script.header`: Start with a docstring that says what the script does, and what it changes or deletes.
- `xonsh.script.order`: Order a script as in Python: imports, constants, functions, main code.
- `xonsh.script.python-first`: Use Python for logic, paths, text, and data. Use commands only to start programs.
- `xonsh.script.own-folder`: Find files from the folder of the script: `Path(__file__).parent`.

## xonsh: Names and format

- `xonsh.format.pep8`: Follow PEP 8: 4 spaces, `snake_case`, `UPPER_CASE` constants, and type hints on functions.
- `xonsh.naming.environment`: Use `$NAME` only for environment variables that a program needs. Use Python variables for the rest.

## xonsh: Commands

- `xonsh.command.explicit`: Write a command with brackets: `$[cmd]` to run it, `$(cmd)` for its output, `!(cmd)` for its result.
- `xonsh.command.values`: Pass a Python value with `@(name)`. Without it, the command gets the word `name`.
- `xonsh.command.arguments`: Read options with `argparse`, not from `$ARGS` by hand.

## xonsh: Functions and comments

- `xonsh.function.size`: Let a function do one thing, in 40 lines or fewer. Return early, not in deep `if` blocks.
- `xonsh.comment.why`: Comment why, not what. Delete code that is commented out.

## xonsh: Output and errors

- `xonsh.output.logging`: Use the `logging` module for messages, and `print` for results. Log each change before you make it.
- `xonsh.error.captured`: Check the result of `!(cmd)`: `if not result:`. Its failure does not stop the script.
- `xonsh.error.except`: Catch only errors that you can handle. No bare `except:`.

## xonsh: Safety and security

- `xonsh.safety.dry-run`: Give a script that changes or deletes something a `--dry-run` option.
- `xonsh.safety.delete`: Resolve a path with `Path.resolve()`, and check that it is in the correct folder before you delete it.
- `xonsh.safety.temporary`: Use `with tempfile.TemporaryDirectory() as folder:` for temporary files.
- `xonsh.security.input`: No `eval` or `exec` on input. Accept only known values for a target or an environment.
- `xonsh.security.secrets`: No secrets in the script, in arguments, or in logs.
