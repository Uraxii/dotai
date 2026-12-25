---
name: principle-sequence-verifiable-units
description: "Apply when you split work into tasks, do multi-step work (sweeps, migrations, runs of similar edits), or order commits. Break work into small units that each end in a verifiable state, and check each before the next."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-sequence-verifiable-units
---

# Sequence work into verifiable units

Order work as small units, each ending in a state you can check. Do not advance until the current one is green.

**Why:** A break is cheap to find at the unit that caused it. After a batch it is buried, and more work already stands on it.

**Execution.** Each unit is a bracket: known-good state, one change, run the check. Start from a clean base branch, so that every check measures against the real baseline. When a script does the edits, still run the check for each unit.

**Tasks.** Each task gets its text, its check, a way back, and the tasks that block it. A feature task is a thin complete path, not one layer.

**Delivery.** Order commits so that the sequence proves the work: the failing test and then the fix, the subtraction and then the reshape, the baseline and then the treatment, the scaffold and then the feature. Each commit stands on its own. No commit occurs before the user confirms at Gate 2.

`principle-prove-it-works` keeps each check real.
