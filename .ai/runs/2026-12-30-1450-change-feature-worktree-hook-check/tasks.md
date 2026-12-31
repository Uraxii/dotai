Main orchestrator: this session. Branch: claude/guard-guidance, from develop. Only plugins/nikki-stack.
A stage starts only after the user says so. The details are in plan.md.

- [x] Stage 1: A. Guidance method (item 1). Merged into claude/guard-guidance. Not tested: Opengrep, Codex, Copilot, Devin, Windows
- [x] Stage 1: B. Pipeline (items 3 and 7). Merged into claude/guard-guidance. Not tested in Codex, Copilot, and Devin
- [x] Stage 1: C. Shells (item 5). Merged with pull request #285. Not tested in a live session, on macOS, or in Windows PowerShell 5.1
- [ ] Stage 2: D. Guard (item 2). Waits for the user to start it
- [ ] Stage 2: E. Log (item 4). Waits for the user to start it
- [ ] Stage 2: F, `skip: C builds item 5`
- [ ] Stage 3: Live test of all items, then the README. Blocked by: all
