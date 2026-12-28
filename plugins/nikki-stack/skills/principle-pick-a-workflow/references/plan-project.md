# Plan a project

The work is too large for one session. Make a design, and split it into tasks that later runs build. Write no code.

**A different workflow is correct when:**

- The work fits one session: `add-feature`, or `build-from-spec` for a specification.
- One open question blocks the design, and only a test can answer it: propose a `prototype` run first.

## Stages

Copy the stage names of the tier to the task list.

A stage with tiers after its name is in the list for those tiers. A stage with no tiers is in the list for each tier.

1. [Intake](stages/intake.md)
2. [Ground](stages/ground.md)
3. [Challenge](stages/challenge.md) (standard, large)
4. [Clarify](stages/clarify.md) (standard, large)
5. [Design](stages/design.md) (standard, large)
6. [Split](stages/split.md)
7. [Publish](stages/publish.md)

At the trivial and small tiers, add Clarify or Design when it is relevant: a decision of the user is open, or the tasks depend on a structure that does not exist yet.

What is different from the shared pipeline:

- **Clarify:** also agree what is out of scope, and who must see the tasks.

A `build-from-spec` run can continue here at Split. Its earlier outputs stay valid, so do not run its stages again.

## Result

The approved design, if Design ran, and the tasks in `tasks.md` or GitHub Issues. The last stage line names this run and the first group that can start. Each later run reads the design and its group of tasks from the directory of this run.
