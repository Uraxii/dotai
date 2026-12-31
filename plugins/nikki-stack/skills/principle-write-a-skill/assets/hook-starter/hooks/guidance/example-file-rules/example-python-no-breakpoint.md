---
id: example.python.no-breakpoint
languages: python
severity: block
enabled: true
detectors: text:breakpoint
pattern: ^\s*breakpoint\(\)
---
Remove `breakpoint()`. To record a value, use `logging.debug`.
