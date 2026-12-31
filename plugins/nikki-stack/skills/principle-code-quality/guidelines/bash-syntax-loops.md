---
id: bash.syntax.loops
languages: bash
scope: contextual
severity: warn
enabled: true
detectors:
---
Loop over files with `for file in ./*`, not over the output of `ls`. Read lines with `while IFS= read -r line`.
