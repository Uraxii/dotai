---
name: workflow-change-feature
description: "Playbook of the change-feature workflow. Use when principle-pick-a-workflow selects it: a capability works, and the user wants different behavior."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Uraxii, Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/orch-change-feature
---

# Change a feature

A capability works, and the user wants it to behave differently. The existing tests describe the old behavior, so the tests change first. This playbook adds to the shared pipeline of `principle-pick-a-workflow`.

**Minimum tier:** trivial.

**A different workflow is correct when:**

- The current behavior is wrong or gives an error: `fix-defect`.
- The capability does not exist yet: `add-feature`.
- The behavior stays the same and only the structure changes: `refactor`.

## Stages

Copy the stage names of the tier to the task list.

| Tier | Stages |
|---|---|
| trivial | Intake, Build, Verify, Review, Commit |
| small | Intake, Ground, Build, Verify, Review, Commit |
| standard, large | Intake, Ground, Challenge, Clarify, Design, Plan, Build, Verify, Review, Commit |

What is different:

- **Ground:** find the tests that describe the old behavior, and the callers that depend on it.
- **Build:** the first move is to change the existing tests of the task to the new behavior and see them fail. Then change the code until they pass. If no test covers the behavior, write a new one. Do one task at a time, not all tests first.
- **Verify:** also show that the behavior around the change is the same as before. The tests that the request does not touch pass with no edit.
- **Review:** each changed test must follow from the request. A test that changed only to make the code pass is a finding.

## Result

The changed behavior, the changed tests, and proof for each acceptance criterion. At the trivial and small tiers, proof for what the task must achieve.
