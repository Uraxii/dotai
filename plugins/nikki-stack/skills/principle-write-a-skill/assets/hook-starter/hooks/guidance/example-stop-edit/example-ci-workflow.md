---
id: example.ci-workflow
severity: warn
enabled: true
detectors:
paths: .github/workflows/*
---
This edit of a CI workflow is stopped one time. A workflow can read the secrets of the project. Check these points.
1. Is each action pinned to a full commit SHA?
2. Does each job have only the permissions that it needs?
3. Can text from a pull request run as a command?

If the edit is correct, do it again and it will pass.
