---
id: gd.comment.no-body-comments
languages: gdscript
scope: global
severity: warn
enabled: true
detectors: gdscript_comments:body-comment
---
No comments inside function bodies, also no `# TODO`. If a step needs an explanation, rename or split it.
A line that starts with `#@` is code, not a comment.
