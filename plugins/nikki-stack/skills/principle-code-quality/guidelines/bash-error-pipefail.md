---
id: bash.error.pipefail
languages: bash
scope: contextual
severity: warn
enabled: true
detectors:
---
In Bash, use `set -o pipefail`, so that a failure in a pipeline is not lost. Leave it out of `sh` scripts. Do not depend on `set -e` alone.
