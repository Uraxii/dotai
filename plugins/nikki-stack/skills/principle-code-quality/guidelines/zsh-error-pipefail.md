---
id: zsh.error.pipefail
languages: zsh
scope: contextual
severity: warn
enabled: true
detectors:
---
Use `set -o pipefail`, so that a failure in a pipeline is not lost. Do not depend on `set -e` alone.
