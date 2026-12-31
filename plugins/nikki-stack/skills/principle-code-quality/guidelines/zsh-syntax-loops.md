---
id: zsh.syntax.loops
languages: zsh
scope: contextual
severity: warn
enabled: true
detectors:
---
Loop over files with `for file in *.log(N)`. Without `(N)`, a glob with no match stops the script. Read lines with `while IFS= read -r line`.
