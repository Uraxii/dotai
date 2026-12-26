---
name: workflow-build-from-spec
description: "Playbook of the build-from-spec workflow. Use when principle-pick-a-workflow selects it: the user gives a specification or design document to build from, and the work fits one session."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Uraxii, Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/orch-build-mvp
---

# Build from a specification

The user gives a specification or a design document. Build it as slices, one at a time. This playbook adds to the shared pipeline of `principle-pick-a-workflow`.

A **slice** is a thin, complete path from end to end. It has its own check, and one `builder` can do it in one brief. One layer of the product is not a slice.

The **scaffold slice** is the first one: the thinnest path that runs.

**Minimum tier:** large.

**A different workflow is correct when:**

- The slices do not fit one session: `plan-project` first. Each group of its tasks then gets its own run.
- The request describes one feature: `add-feature`.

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

- **Intake:** read the document. List the scope, the decisions that are fixed, and the features. From the size of the document and the number of features, estimate if the slices fit one session. If they do not, select `plan-project`. Give the estimate in the plan of the run.
- **Challenge:** the idea is the document. Give its path to the `critic`.
- **Clarify:** the document answers most questions. Ask only about what it leaves open or contradicts. Take the criteria from it.
- **Design:** the `architect` also orders the slices, with the scaffold slice first. Tell it to group "Changes" by slice, in that order. At Gate 1, the user also approves the slice order.
- **Plan:** each slice is one task. The scaffold slice blocks all others.
- **Build:** the first move is the scaffold slice. Then build one slice at a time, with a fresh `builder` for each. Give it the path of the document and the part that applies. The check of a slice must pass before the next slice starts.
- **Verify and Review:** one time, after the last slice, for the full product.

## When the slices do not fit one session

If Design shows this, say so at Gate 1 and propose a change to `plan-project`. If the user accepts:

1. Change the workflow in `run.json`. Read the playbook of `plan-project`.
2. Mark the stages from Plan to Commit as skipped, with the reason. Add the stages of `plan-project` from Split.
3. Close Design with `next`. It opens Split. Continue the same run there. The outputs of Intake to Design stay valid, so those stages do not run again.

## Result

A product that runs, with proof for each slice and for each acceptance criterion.
