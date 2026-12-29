# Fix a defect

Existing behavior is broken. The root cause is found with evidence before the correction starts.

1. **Explore**, `explorer`: find how the broken code works now. At the small tier, keep it short.
2. **Diagnose**, `diagnoser`: reproduce the defect in the way that the user saw it, and find the cause. For a small defect, one reproduction and the evidence for one cause are enough. Also say where the regression test goes.
3. **Challenge**, `critic`: challenge the request, with the known cause. *Standard, large.*
4. **Criteria**, user: agree what done means. *Standard, large.*
5. **Design**, `architect`: design the correction from the known cause. *Standard, large.*
6. **Challenge the design**, `critic`. *Standard, large.*
7. **Approve the design**, user. *Standard, large.*
8. **Split**, main session: split the design into tasks by `principle-sequence-verifiable-units`. *Standard, large.*
9. **Build**, `programmer`: do one task. Measure the coverage before the first change. Write a regression test that fails because of the defect and goes through the same path as the defect. If the code has no correct place for that test, stop and report it. Then correct the cause that Diagnose found. A fresh `programmer` does each task.
10. **Verify**, `verifier`: run the reproduction from Diagnose again, in the same way. It must pass now. Also prove each criterion, and measure the coverage.
11. **Review**, `reviewer`: review the change.
12. **Security review**, `security-reviewer`: review the change for security. Only with a security trigger.
13. **Approve the commit**, user.

If Verify, Review, or Security review fails, go back to Build.

**The code has no correct place for the regression test.** Diagnose or Build reports this, and it is not a failure. The work to make the place becomes part of the correction. If the tier is small, raise it to standard and tell the user. Then, at each tier, continue at Challenge and do the steps to Split. The design includes that work. After a report from Build, those steps run again, and Build comes after them. Explore and Diagnose do not run again.

**Result:** the root cause with its evidence, the correction, the regression test, and the output that shows the failure before and the pass after.
