---
id: ps.security.download
languages: powershell
scope: contextual
severity: warn
enabled: true
detectors:
---
Download a file, check it with `Get-FileHash`, then run it. No `iwr ... | iex`.
