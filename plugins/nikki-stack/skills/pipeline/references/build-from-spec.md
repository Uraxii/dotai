# Build from a specification

The user gives a specification or a design document. The product is built as slices, one at a time.

A **slice** is a thin, complete path from end to end. It has its own check, and one `programmer` can do it in one brief. One layer of the product is not a slice. The **scaffold slice** is the first one: the thinnest path that runs.

**Before the plan,** read the document. List the scope, the fixed decisions, and the features. Estimate from them if the slices fit one session, and give the estimate in the plan. If they do not fit, use `plan-project`.

1. **Explore**, `explorer`: find how the code works now, and which code to reuse.
2. **Challenge**, `critic`: challenge the document.
3. **Criteria**, user: agree what done means. Take the criteria from the document. Ask only about what it leaves open or contradicts.
4. **Design**, `architect`: make one design, and order the slices with the scaffold slice first. Group "Changes" by slice, in that order.
5. **Challenge the design**, `critic`.
6. **Approve the design**, user: also approve the order of the slices.
7. **Split**, main session: make each slice one task. The scaffold slice blocks all others.
8. **Build**, `programmer`: build one slice, from the part of the document that applies to it. Measure the coverage before the first change. Write a new failing test first. A fresh `programmer` does each slice, and the check of a slice passes before the next one starts.
9. **Verify**, `verifier`: one time, after the last slice, prove each criterion on the full product, and measure the coverage.
10. **Review**, `reviewer`: one time, after the last slice, review the full change.
11. **Security review**, `security-reviewer`: one time, after the last slice. Only with a security trigger.
12. **Approve the commit**, user.

If Verify, Review, or Security review fails, go back to Build.

**The design shows that the slices do not fit one session.** Say so at Approve the design, and propose a change to `plan-project`. If the user accepts, change the workflow in `tasks.md`, mark the steps from Split as skipped with the reason, and continue the same run at Split of `plan-project`. The earlier steps do not run again.

**Result:** a product that runs, with proof for each slice and for each criterion.
