---
id: bash.syntax.arrays
languages: bash
scope: contextual
severity: warn
enabled: true
detectors:
---
Keep a list of arguments in an array, not in a string: `args=(--verbose --port 80); run "${args[@]}"`.
