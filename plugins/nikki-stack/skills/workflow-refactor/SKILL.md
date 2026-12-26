---
name: workflow-refactor
description: "Playbook of the refactor workflow. Use when principle-pick-a-workflow selects it: the behavior stays the same, and the structure of the code improves."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Uraxii, Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/orch-refine-code
---

# Refactor

The behavior stays the same, and the structure becomes better. This playbook adds to the shared pipeline of `principle-pick-a-workflow`.

**Minimum tier:** standard.

**A different workflow is correct when:**

- The behavior must change: `change-feature`.
- The behavior is broken: `fix-defect`.
- The purpose is speed: `improve-performance`.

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

- **Ground:** also find the behavior that must stay the same, the tests that cover it, and all callers.
- **Clarify:** the criteria name the behavior that stays the same, and what becomes simpler.
- **Design:** the target structure, and what is deleted. Delete before you add.
- **Plan:** each task is a small step, and all tests pass after it. All callers move to the new form in this run, and the old form is deleted. No compatibility layer stays.
- **Build:** the first move is to run the existing tests and confirm that they pass. If they do not cover the code, first add tests that record the current behavior. Then change in small steps, and run the tests after each step. No failing test comes first, because there is no new behavior.
- **Verify:** show that the behavior is equal before and after, on the real product. Tests that pass are one part of that proof.
- **Review:** a change of behavior is a blocking finding. A step that does not make the code easier to read is a finding, and the correction is to revert it.

## A defect or a missing feature

If a stage finds one, keep it out of the refactor. Add it to the task list as an open task, and tell the user at the next gate. It gets its own run.

## Result

The same behavior with the new structure, and proof that the behavior did not change.
