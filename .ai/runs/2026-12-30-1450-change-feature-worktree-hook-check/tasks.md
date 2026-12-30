Main orchestrator: this session. Branch: claude/guard-guidance, from develop. Only plugins/nikki-stack.
A stage starts only after the user says so. The details are in plan.md.

- [ ] Stage 1: A. Guidance method (item 1)
- [x] Stage 1: B. Pipeline (items 3 and 7). Merged into claude/guard-guidance. Not tested in Codex, Copilot, and Devin
- [x] Stage 1: C. Shell research (recommendations for items 5 and 6, no build)
- [ ] Stage 2: D. Guard (item 2). Blocked by: A
- [ ] Stage 2: E. Log (item 4). Blocked by: A, B
- [ ] Stage 2: F. Code quality (builds items 5 and 6). Waits for the user to start it
- [ ] Stage 3: Live test of all items, then the README. Blocked by: all
