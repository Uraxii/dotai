# Refactor

The behavior stays the same, and the structure becomes better.

1. **Explore**, `explorer`: find how the code works now, the behavior that must stay the same, the tests that cover it, and all callers.
2. **Challenge**, `critic`: challenge the request.
3. **Criteria**, user: agree the behavior that stays the same, and what becomes simpler.
4. **Design**, `architect`: design the target structure, and name what is deleted. Delete before you add.
5. **Challenge the design**, `critic`.
6. **Approve the design**, user.
7. **Split**, main session: split the design into small tasks by `principle-sequence-verifiable-units`. All tests pass after each task. All callers move to the new form in this run, and the old form is deleted. No compatibility layer stays.
8. **Build**, `programmer`: do one task. First measure the coverage, run the existing tests, and confirm that they pass. If they do not cover the code, add tests that record the current behavior. Then change in small steps, and run the tests after each step. No failing test comes first, because there is no new behavior. A fresh `programmer` does each task.
9. **Verify**, `verifier`: show on the real product that the behavior is equal before and after. Tests that pass are one part of that proof. Also measure the coverage.
10. **Review**, `reviewer`: review the change. A change of behavior is a blocking finding. A step that does not make the code easier to read is a finding, and the correction is to revert it.
11. **Security review**, `security-reviewer`: review the change for security. Only with a security trigger.
12. **Approve the commit**, user.

If Verify, Review, or Security review fails, go back to Build.

A defect or a missing feature that a step finds stays out of the refactor. It becomes an open task, the user hears about it at the next decision, and it gets its own run.

**Result:** the same behavior with the new structure, and proof that the behavior did not change.
