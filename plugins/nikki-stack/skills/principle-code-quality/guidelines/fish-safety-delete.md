---
id: fish.safety.delete
languages: fish
scope: contextual
severity: warn
enabled: true
detectors:
---
Check that a variable is not empty before you use it in a delete: `test -n "$dir"; or exit 1`.
