# Refactor

The behavior stays the same, and the structure becomes better. This playbook adds to the shared pipeline of `principle-pick-a-workflow`.

**Minimum tier:** standard.

**A different workflow is correct when:**

- The behavior must change: `change-feature`.
- The behavior is broken: `fix-defect`.
- The purpose is speed: `improve-performance`.

## Stages

Copy the stage names to the task list.

1. [Intake](stages/intake.md)
2. [Ground](stages/ground.md)
3. [Challenge](stages/challenge.md)
4. [Clarify](stages/clarify.md)
5. [Design](stages/design.md)
6. [Plan](stages/plan.md)
7. [Build](stages/build.md)
8. [Verify](stages/verify.md)
9. [Review](stages/review.md)
10. [Commit](stages/commit.md)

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
