---
id: gd.comment.no-body-comments
languages: gdscript
scope: global
severity: warn
enabled: true
detectors: gdscript_comments:body-comment
---
No comments inside function bodies. If a step needs an explanation, rename or split it. A transient `# TODO` stub is the only exception.
A line that starts with `#@` is code, not a comment.
