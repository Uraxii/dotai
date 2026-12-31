---
id: ps.syntax.comparison
languages: powershell
scope: contextual
severity: warn
enabled: true
detectors:
---
Compare with `-eq`, `-gt`, and `-lt`. `>` writes a file. Put `$null` on the left: `$null -eq $x`.
