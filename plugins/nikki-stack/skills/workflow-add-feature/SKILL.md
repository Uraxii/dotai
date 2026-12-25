---
name: workflow-add-feature
description: "Playbook of the add-feature workflow. Use when principle-pick-a-workflow selects it: the user wants a capability that does not exist yet."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Uraxii, Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/orch-add-feature
---

# Add a feature

Build a capability that does not exist yet. This playbook adds to the shared pipeline of `principle-pick-a-workflow`.

**Minimum tier:** standard.

**A different workflow is correct when:**

- The capability exists and must behave differently: `change-feature`.
- The capability exists and is broken: `fix-defect`.
- The user gives a specification document to build from: `build-from-spec`.

## Stages

Copy the stage names to the task list.

1. Intake
2. Ground
3. Challenge
4. Clarify
5. Design
6. Plan
7. Build
8. Verify
9. Review
10. Commit

What is different:

- **Ground:** the main question is which code already does a part of the feature. If the run starts from a kept prototype, also give the `explorer` the path of `prototype/` in the earlier run. Restore that run first if it is not in `.ai/runs/`.
- **Build:** the first move is a new failing test for the first task. Build until it passes, then write the test of the next task.

A prototype shows the decision, not the code to ship. The `builder` writes the feature again, with tests.

## Result

The feature, its tests, and proof for each acceptance criterion.
