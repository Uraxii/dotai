---
id: zsh.script.own-folder
languages: zsh
scope: contextual
severity: warn
enabled: true
detectors:
---
Find files from the folder of the script, not from the current folder: `script_dir=${0:a:h}` at the top.
