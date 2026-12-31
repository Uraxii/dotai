Main orchestrator: this session. Branch: claude/guard-guidance, from develop. Only plugins/nikki-stack.
A stage starts only after the user says so. The details are in plan.md.

- [x] Stage 1: A. Guidance method (item 1). Merged into claude/guard-guidance. Not tested: Opengrep, Codex, Copilot, Devin, Windows
- [x] Stage 1: B. Pipeline (items 3 and 7). Merged into claude/guard-guidance. Not tested in Codex, Copilot, and Devin
- [x] Stage 1: C. Shells (item 5). Merged with pull request #285. Not tested in a live session, on macOS, or in Windows PowerShell 5.1
- [ ] Stage 2: D. Guard (item 2), `skip: the user stopped it. Cleanup text in the pipeline brief replaces it (f99555c)`
- [x] Stage 2: E. Log (item 4). Merged into claude/guard-guidance (60490a1). Not tested live in Codex, Copilot, and Devin
- [ ] Stage 2: F, `skip: C builds item 5`
- [x] Stage 3: Live test. Claude Code, Codex, and Copilot pass, after one correction for Copilot (7170439). Not tested: Devin live, the pipeline with a real model in Codex and Copilot, Windows, macOS
- [x] Stage 3: README and version 0.4.0. Merged into develop (#286) and released to main (#287)
- [ ] Review findings of #286, `skip: the user said to release without them`. Three small gaps are real: a second run with the same name in the same minute uses the same folder, `handoff` has no commit place for a run with no worktree, and the log misses calls from a worktree in a different folder
