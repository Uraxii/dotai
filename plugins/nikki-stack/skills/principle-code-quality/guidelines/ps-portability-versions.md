---
id: ps.portability.versions
languages: powershell
scope: contextual
severity: warn
enabled: true
detectors:
---
Say the version with `#Requires -Version`. If the script runs in Windows PowerShell 5.1, do not use `&&`, `??`, or a ternary, and give `-Encoding` when you write a file.
