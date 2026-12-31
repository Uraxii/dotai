---
id: fish.safety.temporary
languages: fish
scope: contextual
severity: warn
enabled: true
detectors:
---
Use `mktemp -d` for temporary files, and remove only that folder in a function with `--on-event fish_exit`.
