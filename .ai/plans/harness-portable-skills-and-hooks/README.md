# Plan: harness-portable skills, and hooks in bash and PowerShell

Status: draft for review. Base: `main` at `5f2d8ec`. Work goes on a branch from `develop`.

## 1. Goal

| Target | Requirement |
|---|---|
| Skills | Work on every supported harness: Claude Code, Codex, Copilot CLI, Devin, Pi, skills.sh targets. opencode and Hermes are dropped (owner, 2026-12-09). |
| Hooks | Each hook declares the shells it supports: `bash`, `ps-5.1`, `ps-7`. Each declared shell is implemented and tested. |
| Plugin requirements | Each plugin carries `plugin.spec.json` with its runtime and shell requirements and its hooks. |
| Per-harness guidance | Each harness has its own guide, data profile, fixtures, and tests, in one folder. |
| New harness | A request "add support for harness Y" gives an agent everything it needs: a scaffold, a guide template, a step list, and one check command that says when it is done. |
| CI | Fails a change that breaks portability or a harness. |

## Files

Section numbers stay in the headings, so cross-references such as "table 2.2" or "(12.4.4)" resolve through this table.

| § | File | Contents |
|---|---|---|
| 2 | [current-state.md](current-state.md) | Hook inventory, where harness knowledge lives, gaps G1 to G8 |
| 3 | [architecture.md](architecture.md) | Source-to-output and runtime diagrams, shell selection table |
| 4 | [design-decisions.md](design-decisions.md) | Decisions D1 to D10, file formats, plugin spec, contract case, shell choice |
| 5 | [harness-folders.md](harness-folders.md) | Per-harness folder, tiers, GUIDE.md sections, harness.json |
| 6 | [adding-a-harness.md](adding-a-harness.md) | add-harness flow and skill, check-harness.py checks H1 to H11 |
| 7 | [target-structure.md](target-structure.md) | Target repository layout |
| 8 | [templates.md](templates.md) | Templates T1 to T8, skill script language |
| 9 | [hook-primitives.md](hook-primitives.md) | Bash and PowerShell hook primitives |
| 10 | [tests.md](tests.md) | Test layers, shell coverage, path attack cases |
| 11 | [enforcement.md](enforcement.md) | Enforcement mechanisms |
| 12 | [phases.md](phases.md) | Phases 0, P, R, 1 to 6, F; prototype scope and gate; port order |
| 12.4 | [break-detection-research.md](break-detection-research.md) | Research R: detect harness breaking changes |
| 13 | [risks.md](risks.md) | Risks |
| 14 | [owner-decisions.md](owner-decisions.md) | Owner decisions Q1 to Q6 |
