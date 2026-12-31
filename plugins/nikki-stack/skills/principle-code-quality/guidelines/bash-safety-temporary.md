---
id: bash.safety.temporary
languages: bash
scope: contextual
severity: warn
enabled: true
detectors:
---
Use `mktemp -d` for temporary files, and remove only that folder with a `trap` on `EXIT`.
