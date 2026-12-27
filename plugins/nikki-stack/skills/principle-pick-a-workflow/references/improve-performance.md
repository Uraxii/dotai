# Improve performance

Something is slow, and a number can show it. Measure before the change, connect the change to the measurement, and measure again in the same way.

**Minimum tier:** trivial. Trivial work uses the rules of the small tier.

**A different workflow is correct when:**

- The result is wrong, not only slow: `fix-defect`.
- The user wants only the reason and no change: `investigate`.

## Stages

Copy the stage names of the tier to the task list.

A stage with tiers after its name is in the list for those tiers. A stage with no tiers is in the list for each tier.

1. [Intake](stages/intake.md)
2. [Challenge](stages/challenge.md) (standard, large)
3. [Clarify](stages/clarify.md) (standard, large)
4. [Measure the baseline](stages/measure-the-baseline.md)
5. [Diagnose](stages/diagnose.md)
6. [Design](stages/design.md) (standard, large)
7. [Build](stages/build.md)
8. [Measure again](stages/measure-again.md)
9. [Review](stages/review.md)
10. [Commit](stages/commit.md)

What is different from the shared pipeline:

- **Clarify:** the user agrees the metric, the direction, and the stop condition, for example "p95 of the search request, lower, stop below 200 ms". At the trivial and small tiers you select them, and the stage line of Measure the baseline states the metric and the target. Continue without a reply.
- **Diagnose:** profile the slow case and find what limits the number.
- **Design:** the `architect` starts from the Diagnose output.
- **Build:** make one change at a time, the cheapest one first, and measure after each. Keep a change only if it helps. Stop when the target is met. Then run all tests and report the coverage, because there is no Verify stage. If the change adds no new behavior, skip the failing test, and say so in the brief.
- **Review:** give the `reviewer` the two measurements also.
- **Commit:** at Gate 2, also show the result below.

## The measurement

Name `principle-explain-the-number` in the brief of each measurement, Diagnose, and Review. Also put these rules in the brief of each measurement:

- Measure at least 5 times. Report the median, the range, and the number of errors.
- Confirm that the work really ran, and that its output is correct.
- A difference that is smaller than the range is no improvement.

## When it fails

These are failures of Build: the target is not met, the difference is smaller than the range, a test fails, or Review has a blocking finding. Give the new numbers to Build, then run Measure again and Review again. The metric, the command, and the target stay the same. Only the user changes the target.

## Result

The baseline, the number after the change, the difference, what limits the number now, and the change.
