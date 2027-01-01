Workflow: fix-defect
Tier: small
Branch: claude/devin-hook-path (from develop)

- [ ] Explore, `skip: done in the main session before the plan`
- [ ] Diagnose, `skip: done in the main session before the plan, see diagnosis.md`
- [x] Build
- [x] Verify
- [x] Review
- [x] Approve the commit
- [ ] Live test in Devin Cloud, before the release to main
- [x] Correct the two findings in the guide
- [x] Review the correction
- [x] Open finding (low): step 2 of build-a-hook.md does not say to change tests that read the old Copilot path
- [x] Live test 1 in Devin Cloud: failed. The 12 hooks load now, but `node` is not on the PATH of the hook runner
- [x] Build: find Node in the Devin hook commands
- [x] Verify the Node correction
- [x] Review the Node correction
- [x] Approve the commit of the Node correction
- [ ] Live test 2 in Devin Cloud, `waiting: the user runs it in Devin`
- [x] Verify the Node correction, first time: criteria pass, but a broken Node in the home folder wins over a good system Node
- [x] Build again: put the two folders after PATH
