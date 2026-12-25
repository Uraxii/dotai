---
name: principle-acceptance-criteria
description: "Apply at the Clarify stage, when you define what done means. Write 3 to 7 observable criteria, each with a must-not and a check. Business rules come from the user, not from the code."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/intent-driven-development
---

# Acceptance criteria

Write 3 to 7 criteria. Each one describes behavior that a person or a test can observe. Design, Plan, Build, Verify, and Review all use this format:

```
AC-1: The export gives a file with the correct columns
- Start: a user with a login, at least one row visible
- Action: click "Export CSV"
- Expected: a file downloads with the columns id, name, created_at
- Must not: contain rows of a different user
- Check: integration test
```

- **Read before you ask.** Find technical facts in the repository.
- **Do not infer a business rule from code.** Compliance, pricing, data retention, priority, and target users come from the user or from a product document. Until then, write them as assumptions and ask.
- **Replace vague words.** "Correctly", "securely", "fast", and "robust" need an observable result or a number.
- **State the scope:** what is in, and the nearby work that is out.
- **Choose a check that fits:** an automated test where it is reliable, or a manual check where a test cannot show the result.
- **Use no real secrets or personal data** in an example.

If a criterion cannot be met during the work, do not drop it or work around it. Say which one, give the constraint, and ask the user.

At the trivial and small tiers, do not write criteria. The brief states what the task must achieve, from the request.
