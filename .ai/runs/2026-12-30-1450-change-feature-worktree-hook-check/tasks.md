Main orchestrator: this session. Branch: claude/guard-guidance, from develop. Only plugins/nikki-stack.
A stage starts only after the user says so. The details are in plan.md.

- [x] Stage 1: A. Guidance method (item 1). Merged into claude/guard-guidance. Not tested: Opengrep, Codex, Copilot, Devin, Windows
- [x] Stage 1: B. Pipeline (items 3 and 7). Merged into claude/guard-guidance. Not tested in Codex, Copilot, and Devin
- [x] Stage 1: C. Shells (item 5). Merged with pull request #285. Not tested in a live session, on macOS, or in Windows PowerShell 5.1
- [ ] Stage 2: D. Guard (item 2), `skip: the user stopped it. Cleanup text in the pipeline brief replaces it (f99555c)`
- [ ] Stage 2: E. Log (item 4). Building since 2026-12-31 03:19 UTC, session_0168pULvL36WcN76FGgx2mws, branch claude/guard-guidance-log. It replaces the archived session_0168pULy8AoL5SccbLSQnxcn
- [ ] Stage 2: F, `skip: C builds item 5`
- [ ] Stage 3: Live test of all items, then the README. Blocked by: E. The README and the plugin descriptions come from scripts/generate-plugin-manifests.py, and the text about the log is work of the main orchestrator
