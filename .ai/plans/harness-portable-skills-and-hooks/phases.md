# Plan: harness-portable skills, and hooks in bash and PowerShell

## 12. Phases

```mermaid
flowchart LR
  P0[0 Facts:<br/>profiles + fixtures] --> PP[P Prototype on<br/>several plugins]
  P0 --> RR[R Research:<br/>break detection]
  PP --> GATE{Gate 12.2}
  RR --> GATE
  GATE -->|change| REV[Revise plan] --> PP
  GATE -->|go| P1[1 Schemas, primitives,<br/>contract runner]
  P1 --> P2[2 Spec +<br/>generator]
  P2 --> P3[3 Port remaining hooks]
  GATE -->|go| P4[4 Harness folders,<br/>guides, checker,<br/>add-harness skill]
  GATE -->|go| P5[5 Skill templates<br/>+ checks]
  P3 --> P6[6 Cleanup + docs]
  P4 --> P6
  P5 --> P6
  P6 -.future.-> F[F Windows CI<br/>+ Windows smoke]
```

Phases 4 and 5 do not depend on phases 1 to 3. They can run in parallel after the gate.

| Phase | Scope | Pilot | Done when | PRs into `develop` |
|---|---|---|---|---|
| 0 | `harness.json` and fixtures for the 6 current harnesses. Confirm Windows hook behavior and `ps-5.1` / `ps-7` support per harness. | Codex | Each profile field has a source or a recorded live run. | 1 |
| P | Prototype (table 12.1) on a throwaway branch. | 4 plugins + stub harness | Each gate criterion in table 12.2 has a measured result. | 0 (report only) |
| R | Research: can CI detect a harness breaking change and print guidance ([12.4](break-detection-research.md))? Runs in parallel with P. | Claude, Codex, Copilot | Decision R-go or R-no-go recorded with evidence. | 0 (report only); R-go work lands in phase 4 |
| 1 | Production `harnesses/schemas/`, `hook-primitives/`, `hook-contract-tests.py`, pwsh and `check-jsonschema` in `mise.toml`. | from prototype | Contract tests pass for the prototype plugins on `bash` and `ps-7`. | 1 |
| 2 | `plugin.spec.json` for every plugin, manifest and README Requirements generation, tool tables. | `personal-instructions` | Generated manifests equal old ones, or each difference is listed. | 1 |
| 3 | Port remaining hooks (table 12.3). | per hook | Each hook: spec entry with `shells`, a script per shell, cases, contract pass. | 1 per plugin |
| 4 | `GUIDE.md` per harness, `_template/`, move smoke tests, `check-harness.py`, `add-harness` skill in `.agents/skills/`. | Codex | `check-harness.py --all` exits 0. Dry run: a fresh agent adds a stub harness from the skill alone. | 1 to 2 |
| 5 | T1 to T7, three new skill checks, `lint-all-skills.sh`, baseline. Fix the 14 skills or baseline them with an issue. | `skill-quality` | `lint:skills` green in CI. | 1 to 2 |
| 6 | Remove unused `run-hook.cmd` copies and the `cmp` loop. Update README. | none | `mise run ci` green; no hand-written manifest left. | 1 |
| F | Future: `windows-latest` job for contract tests on all 3 shells, plus Codex and Copilot smoke. | Codex | Owner starts it. | 1 |

### 12.1 Prototype scope (phase P)

| Plugin | Why it is in the prototype | What it proves |
|---|---|---|
| `personal-instructions` | Small; 4 harnesses incl. Devin event map | Spec covers every manifest shape; golden diff of generated vs current manifests |
| `shunt` | Guard hooks that deny; Copilot `bash` + `powershell` pair | Deny envelope per harness; all 3 shells on a guard |
| `steer` | Largest hooks; path logic; transcript parsing | Python core vs `.ps1` port; `hook_in_project_scratch` against attack cases; 5.1 parity on heavy logic |
| `pstack` `session-start` | Already has `.sh` and `.ps1` | Contract runner and fixtures on a known-good pair |
| Stub harness | Fake tier-`skills` harness | `_template/`, checker, and draft `add-harness` skill: a fresh agent reaches exit 0 alone |

### 12.2 Prototype gate

| # | Criterion | Go if |
|---|---|---|
| X1 | Generated manifests for the 3 hooked plugins | Equal to current files, or each difference is a listed fix |
| X2 | Contract cases | Same results on `bash` and `ps-7` on Linux, and on `ps-5.1` on a Windows host |
| X3 | PowerShell start time per hook call (measured) | Median under 50% of the smallest hook timeout |
| X4 | `steer` approach | Python core or `.ps1` chosen with measured evidence |
| X5 | Stub harness dry run | A fresh agent with only the skill reaches `check-harness.py` exit 0 |
| X6 | Spec schema | Expresses every hook field in use, with no plugin-specific escape hatch |
| X7 | Research R | Decision R-go or R-no-go recorded; plan updated to match (12.4.4) |

### 12.3 Port order (phase 3)

| Order | Hook | Expected `shells` (4.4) | Reason |
|---|---|---|---|
| 1 | mpocock `handoff-token-flag` | bash, ps-5.1, ps-7 | Small |
| 2 | personal-instructions `inject_instructions` | bash, ps-5.1, ps-7 (prototype) | Small; 4 harnesses |
| 3 | codebase-memory `lifecycle_context` | bash, ps-5.1, ps-7 | Small |
| 4 | shunt `check-file-size`, `check-bash-read` | bash, ps-5.1, ps-7 (prototype) | Small; guards |
| 5 | ox-vibesec `ox` | bash, ps-5.1, ps-7 | Node launcher only |
| 6 | steer `block_markdown_edits` | decided in prototype | 271 lines; path logic uses primitive |
| 7 | steer `opus_5_reduce_output` | decided in prototype | 431 lines; transcript parsing |
| 8 | skills `skill-quality-guidance` | bash | Calls bash lint scripts |
| 9 | pstack `pre-tool-use` | decide in phase 0 | Copilot only; 152-line awk |

Back to [index](README.md).
