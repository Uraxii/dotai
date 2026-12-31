---
id: zsh.security.download
languages: zsh
scope: contextual
severity: warn
enabled: true
detectors:
---
Download with `curl --fail`, check the file, then run it. No `curl ... | zsh`.
