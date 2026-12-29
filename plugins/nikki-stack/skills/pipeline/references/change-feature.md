# Change a feature

A capability works, and the user wants it to behave differently. The existing tests describe the old behavior, so the tests change first.

1. **Explore**, `explorer`: find how the capability works, the tests that describe the old behavior, and the callers that depend on it. At the small tier, keep it short. *Small, standard, large.*
2. **Challenge**, `critic`: challenge the request. *Standard, large.*
3. **Criteria**, user: agree what done means. *Standard, large.*
4. **Design**, `architect`: make one design that meets the criteria. *Standard, large.*
5. **Challenge the design**, `critic`. *Standard, large.*
6. **Approve the design**, user. *Standard, large.*
7. **Split**, main session: split the design into tasks by `principle-sequence-verifiable-units`. *Standard, large.*
8. **Build**, `programmer`: do one task. Measure the coverage before the first change. Change the existing tests of the task to the new behavior and see them fail. Then change the code until they pass. If no test covers the behavior, write a new one. A fresh `programmer` does each task.
9. **Verify**, `verifier`: prove the new behavior on the real product, and measure the coverage. Also show that the behavior around the change is the same: the tests that the request does not touch pass with no edit.
10. **Review**, `reviewer`: review the change. Each changed test must follow from the request. A test that changed only to make the code pass is a finding.
11. **Security review**, `security-reviewer`: review the change for security. Only with a security trigger.
12. **Approve the commit**, user.

If Verify, Review, or Security review fails, go back to Build.

**Result:** the changed behavior, the changed tests, and proof for each criterion. At the trivial and small tiers, proof for what the task must achieve.
