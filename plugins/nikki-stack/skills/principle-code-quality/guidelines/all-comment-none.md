---
id: all.comment.none
languages: python, typescript, javascript, csharp, gdscript, bash, zsh, fish, powershell, xonsh
scope: global
severity: warn
enabled: true
detectors:
---
Write no comments. Only a `#!` line, a required license header, a line that a tool reads, and a docstring may stay. Help text that the program prints (`--help`, PowerShell `Get-Help`) is output, not a comment. A docstring is only for a function, class, or module that a different file uses, and only for a fact that its name and types do not show: a unit or format, an error, a side effect, a duty of the caller, or a special return value. Bash, zsh, and fish have no docstrings.
