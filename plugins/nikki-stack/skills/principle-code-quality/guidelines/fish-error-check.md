---
id: fish.error.check
languages: fish
scope: contextual
severity: warn
enabled: true
detectors:
---
Check every command that can fail: `cd ./build; or exit 1`. Do not hide errors with `2>/dev/null`.
