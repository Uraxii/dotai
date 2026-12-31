---
id: example.python.request-timeout
languages: python
severity: block
enabled: true
detectors: opengrep:request-without-timeout
---
Give each request a `timeout`. Without it, the program can wait forever.
