---
id: bash.portability.macos
languages: bash
scope: contextual
severity: warn
enabled: true
detectors:
---
If the script runs on macOS too, use only Bash 3.2 forms and options that both systems have. No `declare -A`, no `mapfile`, and `sed -i.bak`, not `sed -i`.
