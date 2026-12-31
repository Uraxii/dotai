---
id: zsh.syntax.arrays
languages: zsh
scope: contextual
severity: warn
enabled: true
detectors:
---
Keep a list of arguments in an array: `args=(--verbose --port 80); run $args`. zsh does not split a string into words. Arrays start at 1.
