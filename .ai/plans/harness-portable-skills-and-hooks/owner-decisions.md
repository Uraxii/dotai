# Plan: harness-portable skills, and hooks in bash and PowerShell

## 14. Owner decisions (2026-12-09)

| # | Question | Decision | Effect on plan |
|---|---|---|---|
| Q1 | Must every hook support every shell? | Each hook declares `shells` (`bash`, `ps-5.1`, `ps-7`) in the plugin's `plugin.spec.json`, with the plugin's requirements. | D1, D4, 3.2, 4.2, 4.4 |
| Q2 | Which PowerShell? | Per hook, through Q1. | `ps-5.1` and `ps-7` are separate declarations |
| Q3 | Windows CI job? | Not yet; future phase. | Phase F; `ps-5.1` is static-only in CI (10.1) |
| Q4 | Done state? | All phases, after a prototype on several plugins. | Phase P and gate 12.2 |
| Q5 | Where does `add-harness` live? | `.agents/skills/add-harness/`. You add pointer lines to `CLAUDE.md` and `AGENTS.md`. | 6.2 |
| Q6 | Detect stale harness guidance? | Research first (phase R). If no reliable, easy-to-extend signal exists, drop all staleness checks. | Phase R, 12.4, gate X7 |
| Q7 | opencode and Hermes now have hooks or a plugin API (phase 0 finding). Which tier? | Drop both harnesses. | Six harnesses remain. Profiles, README lines, and setup-pstack rows removed. |
| Q8 | Devin live runs? | Install the Devin CLI through this repo's mise setup. | Phase 0 Devin facts move from docs to live where no account is needed. |

Back to [index](README.md).
