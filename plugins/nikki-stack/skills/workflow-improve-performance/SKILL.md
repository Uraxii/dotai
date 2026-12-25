---
name: workflow-improve-performance
description: "Playbook of the improve-performance workflow. Use when principle-pick-a-workflow selects it: something is too slow or uses too much of a resource, and a number can show it."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Uraxii, Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/poteto-mode/playbooks/perf-issue.md
---

# Improve performance

Something is slow, and a number can show it. Measure before the change, connect the change to the measurement, and measure again in the same way.

**Minimum tier:** trivial. Trivial work uses the rules of the small tier.

**A different workflow is correct when:**

- The result is wrong, not only slow: `fix-defect`.
- The user wants only the reason and no change: `investigate`.

## Stages

Copy the stage names of the tier to the task list.

| Tier | Stages |
|---|---|
| trivial, small | Intake, Measure the baseline, Diagnose, Build, Measure again, Review, Commit |
| standard, large | Intake, Challenge, Clarify, Measure the baseline, Diagnose, Design, Build, Measure again, Review, Commit |

What is different from the shared pipeline:

- **Clarify:** the user agrees the metric, the direction, and the stop condition, for example "p95 of the search request, lower, stop below 200 ms". At the trivial and small tiers you select them, and the stage line of Measure the baseline states the metric and the target. Continue without a reply.
- **Measure the baseline** (`builder`): one command that gives the metric on a realistic case. The builder changes no product code, and keeps the command, its script, and its output in its stage directory. If the baseline already meets the target, tell the user. The run ends there, unless the user gives a new target.
- **Diagnose** (`builder`): profile the slow case and find what limits the number. The builder changes no product code.
- **Design:** the `architect` starts from the Diagnose output.
- **Build** (`builder`): make one change at a time, the cheapest one first, and measure after each. Keep a change only if it helps. Stop when the target is met. Then run all tests and report the coverage, because there is no Verify stage. If the change adds no new behavior, skip the failing test, and say so in the brief.
- **Measure again** (`builder`): run the baseline command again, not changed, on the same machine with the same data. Give the agent the path of the baseline directory.
- **Review:** give the `reviewer` the two measurements also.

## The measurement

Name `principle-explain-the-number` in the brief of each measurement, Diagnose, and Review. Also put these rules in the brief of each measurement:

- Measure at least 5 times. Report the median, the range, and the number of errors.
- Confirm that the work really ran, and that its output is correct.
- A difference that is smaller than the range is no improvement.

## Gates

Gate 1 at Design, at the standard and large tiers. Gate 2 at Commit, at each tier. At Gate 2, also show the result below.

## When it fails

These are failures of Build: the target is not met, the difference is smaller than the range, a test fails, or Review has a blocking finding. Give the new numbers to Build, then run Measure again and Review again. The metric, the command, and the target stay the same. Only the user changes the target.

## Result

The baseline, the number after the change, the difference, what limits the number now, and the change.
