---
id: ps.script.own-folder
languages: powershell
scope: contextual
severity: warn
enabled: true
detectors:
---
Find files with `$PSScriptRoot`, not from the current folder: `Join-Path $PSScriptRoot 'config.json'`.
