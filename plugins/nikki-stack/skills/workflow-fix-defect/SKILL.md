---
name: workflow-fix-defect
description: "Playbook of the fix-defect workflow. Use when principle-pick-a-workflow selects it: existing behavior is broken, such as a wrong result, an error, a crash, or a regression."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Uraxii, Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/orch-fix-defect
---

# Fix a defect

Existing behavior is broken. Find the root cause with evidence before you correct it. This playbook adds to the shared pipeline of `principle-pick-a-workflow`.

**Minimum tier:** small.

**A different workflow is correct when:**

- The code works as intended, and the user wants different behavior: `change-feature`.
- The capability does not exist yet: `add-feature`.
- The user wants only the cause and no correction: `investigate`.

## Stages

Copy the stage names of the tier to the task list.

| Tier | Stages |
|---|---|
| small | Intake, Ground, Diagnose, Build, Verify, Review, Commit |
| standard, large | Intake, Ground, Diagnose, Challenge, Clarify, Design, Plan, Build, Verify, Review, Commit |

What is different:

- **Diagnose:** see below.
- **Challenge and Design:** also give the Diagnose output to the `critic` and the `designer`. The design starts from the known cause.
- **Build:** the first move is a regression test that fails because of the defect. Then correct the cause that Diagnose found.
- **Verify:** also run the reproduction from Diagnose again, in the same way. It must pass now.

## Diagnose

The `builder` does this stage at each tier. It changes no product code. Put these steps in its brief:

1. Reproduce the defect in the way that the user saw it. Get one command, or a short list of steps, that fails with the symptom of the user. Run it before you look for a cause.
2. Make the reproduction as small as possible.
3. If the reproduction does not already show the cause, write 3 to 5 possible causes. For each one, say what you will see if it is the cause. Test one at a time and rule it out with evidence.
4. Stop when one cause is left, and the running code confirms it.

The stage is done when the output says "cause found", with the evidence. "Cause not found" is a failure of Diagnose. Run it again with the causes that are already ruled out. Build does not start from a guess.

## The regression test

The test is mandatory. You cannot skip it as not relevant. It must go through the same path as the defect.

If the code has no correct place for the test, the `builder` reports that. The work to make the place becomes part of the correction:

1. Raise the tier to standard in `run.json`, and tell the user in the stage line.
2. Add the stages that the small tier did not have to `run.json` and the task list.
3. Continue at Challenge, and go through Gate 1 to Commit. If the report came from Build, go back to Challenge. This is not a failure of Build.

Ground and Diagnose do not run again. Their outputs stay valid. If the tier is already standard or large when Diagnose reports this, the design includes the work.

## Result

The root cause with its evidence, the correction, the regression test, and the output that shows the failure before and the pass after.
