---
id: zsh.error.check
languages: zsh
scope: contextual
severity: warn
enabled: true
detectors:
---
Check every command that can fail: `cd "$dir" || exit 1`. Do not hide errors with `2>/dev/null` or `|| true`.
