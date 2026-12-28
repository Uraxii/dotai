# Fix a defect

Existing behavior is broken. Find the root cause with evidence before you correct it. This playbook adds to the shared pipeline of `principle-pick-a-workflow`.

**Minimum tier:** small.

**A different workflow is correct when:**

- The code works as intended, and the user wants different behavior: `change-feature`.
- The capability does not exist yet: `add-feature`.
- The user wants only the cause and no correction: `investigate`.

## Stages

Copy the stage names of the tier to the task list.

A stage with tiers after its name is in the list for those tiers. A stage with no tiers is in the list for each tier.

1. [Intake](stages/intake.md)
2. [Ground](stages/ground.md)
3. [Diagnose](stages/diagnose.md)
4. [Challenge](stages/challenge.md) (standard, large)
5. [Clarify](stages/clarify.md) (standard, large)
6. [Design](stages/design.md) (standard, large)
7. [Plan](stages/plan.md) (standard, large)
8. [Build](stages/build.md)
9. [Verify](stages/verify.md)
10. [Review](stages/review.md)
11. [Commit](stages/commit.md)

What is different:

- **Diagnose:** see below.
- **Challenge and Design:** also give the Diagnose output to the `critic` and the `architect`. The design starts from the known cause.
- **Build:** the first move is a regression test that fails because of the defect. Then correct the cause that Diagnose found.
- **Verify:** also run the reproduction from Diagnose again, in the same way. It must pass now.

## Diagnose

The `builder` does this stage at each tier. Put these steps in its brief, with the size of the change that you expect:

1. Reproduce the defect in the way that the user saw it. Get one command, or a short list of steps, that fails with the symptom of the user. Run it before you look for a cause.
2. Make the reproduction as small as possible.
3. If the reproduction does not already show the cause, write 3 to 5 possible causes. For each one, say what you will see if it is the cause. Test one at a time and rule it out with evidence.
4. Stop when one cause is left, and the running code confirms it. For a small defect, the reproduction and the lines that cause it are enough.

## The regression test

The test is mandatory. You cannot skip it as not relevant. It must go through the same path as the defect.

If the code has no correct place for the test, the `builder` reports that. The work to make the place becomes part of the correction:

1. Raise the tier to standard in `tasks.md`, and tell the user in the stage line.
2. In the task list, add Challenge, Clarify, Design, and Plan after the running stage. If the report came from Build, also add Build after Plan.
3. Mark the running stage as done, and continue with Challenge. Go through Gate 1 to Commit. This is not a failure of Build.

Ground and Diagnose do not run again. Their outputs stay valid. If the tier is already standard or large when Diagnose reports this, the design includes the work.

## Result

The root cause with its evidence, the correction, the regression test, and the output that shows the failure before and the pass after.
