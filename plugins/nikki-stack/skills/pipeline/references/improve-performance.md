# Improve performance

Something is slow, and a number can show it. The number is measured before the change and again after it, in the same way.

1. **Challenge**, `critic`: challenge the request. *Standard, large.*
2. **Criteria**, user: agree the metric, the direction, and the stop condition, for example "p95 of the search request, lower, stop below 200 ms". *Standard, large.* At the trivial and small tiers, the main session selects them, states them in the line of the next step, and continues.
3. **Measure the baseline**, `verifier`: make one command that gives the metric on a realistic case, and run it. Keep the command, its script, and its output in the working directory. Obey the rules for each measurement below. Add `principle-explain-the-number`, and `principle-code-quality` if the command needs a script. If the baseline already meets the target, the run ends, unless the user gives a new target.
4. **Diagnose**, `diagnoser`: profile the slow case, and find what limits the number. Add `principle-explain-the-number`.
5. **Design**, `architect`: design the change from the known limit. *Standard, large.*
6. **Challenge the design**, `critic`. *Standard, large.*
7. **Approve the design**, user. *Standard, large.*
8. **Build**, `programmer`: measure the coverage, then make one change at a time, the cheapest one first, and measure the metric after each. Keep a change only if it helps. Stop when the target is met. Write a failing test first only for new behavior. Obey the rules for each measurement below. Add `principle-explain-the-number`.
9. **Measure again**, `verifier`: run the baseline command again, not changed, on the same machine with the same data. Then run all tests and measure the coverage. Obey the rules for each measurement below. Add `principle-explain-the-number`.
10. **Review**, `reviewer`: review the change and the two measurements. Add `principle-explain-the-number`.
11. **Security review**, `security-reviewer`: review the change for security. Only with a security trigger.
12. **Approve the commit**, user. Also show the result below.

If Measure again, Review, or Security review fails, go back to Build with the new numbers. Measure again fails when the target is not met, when the difference is smaller than the range, or when a test fails. The metric, the command, and the target stay the same. Only the user changes the target.

## Rules for each measurement

- Measure at least 5 times. Report the median, the range, and the number of errors.
- Confirm that the work really ran, and that its output is correct.
- A difference that is smaller than the range is no improvement.

**Result:** the baseline, the number after the change, the difference, what limits the number now, and the change.
