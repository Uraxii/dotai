# Add a feature

Build a capability that does not exist yet. This playbook adds to the shared pipeline of `principle-pick-a-workflow`.

**Minimum tier:** standard.

**A different workflow is correct when:**

- The capability exists and must behave differently: `change-feature`.
- The capability exists and is broken: `fix-defect`.
- The user gives a specification document to build from: `build-from-spec`.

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

- **Ground:** the main question is which code already does a part of the feature. If the run starts from a kept prototype, also give the `explorer` the path of `prototype/` in the earlier run.
- **Build:** the first move is a new failing test for the first task. Build until it passes, then write the test of the next task.

A prototype shows the decision, not the code to ship. The `builder` writes the feature again, with tests.

## Result

The feature, its tests, and proof for each acceptance criterion.
