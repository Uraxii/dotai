---
id: zsh.script.order
languages: zsh
scope: contextual
severity: warn
enabled: true
detectors:
---
Order a script: options, constants, functions, main code. If it has functions, put the main code in `main` and end with `main "$@"`.
