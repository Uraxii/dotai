# Add a feature

Build a capability that does not exist yet.

1. **Explore**, `explorer`: find how the area works now, and which code already does a part of the feature. If the work starts from a kept prototype, also read its `decisions.md` and the code in its `<number>-programmer/` directories.
2. **Challenge**, `critic`: challenge the request.
3. **Criteria**, user: agree what done means.
4. **Design**, `architect`: make one design that meets the criteria. If there is a prototype, it shows the decision, not the code to ship.
5. **Challenge the design**, `critic`.
6. **Approve the design**, user.
7. **Split**, main session: split the design into tasks by `principle-sequence-verifiable-units`.
8. **Build**, `programmer`: do one task. Measure the coverage before the first change. Write a new failing test first, then build until it passes. A fresh `programmer` does each task.
9. **Verify**, `verifier`: prove each criterion on the real product, and measure the coverage.
10. **Review**, `reviewer`: review the change against the criteria.
11. **Security review**, `security-reviewer`: review the change for security. Only with a security trigger.
12. **Approve the commit**, user.

If Verify, Review, or Security review fails, go back to Build.

**Result:** the feature, its tests, and proof for each criterion.
