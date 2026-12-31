---
id: bash.safety.delete
languages: bash
scope: contextual
severity: warn
enabled: true
detectors:
---
Guard a variable in a delete: `rm -rf "${dir:?}/build"`. An empty one deletes from the root.
