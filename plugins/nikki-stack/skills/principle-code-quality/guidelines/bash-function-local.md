---
id: bash.function.local
languages: bash
scope: contextual
severity: warn
enabled: true
detectors:
---
Declare every variable in a function with `local`. Put `local x` and `x=$(cmd)` on two lines, or the failure of `cmd` is lost.
