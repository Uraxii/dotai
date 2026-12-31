---
id: bash.script.own-folder
languages: bash
scope: contextual
severity: warn
enabled: true
detectors:
---
In Bash, find files from the folder of the script, not from the current folder: `script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"`.
