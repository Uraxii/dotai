# Plan: harness-portable skills, and hooks in bash and PowerShell

## 6. Adding a harness (D9, D10)

### 6.1 Flow for "add support for harness Y"

```mermaid
flowchart TD
  R[User: add support for Y] --> SK[add-harness skill loads]
  SK --> S1[1 Copy harnesses/_template to harnesses/Y]
  S1 --> S2[2 Research docs; fill harness.json + GUIDE.md Sources]
  S2 --> S3[3 Install CLI; capture fixtures from a live run]
  S3 --> S4[4 Write GUIDE.md sections]
  S4 --> S5[5 Run generator: manifests, tool tables]
  S5 --> S6[6 Write smoke tests from template]
  S6 --> S7[7 Add Y to CI matrix + README install row]
  S7 --> CK{check-harness.py Y}
  CK -->|FAIL lines| FIX[Fix the named item] --> CK
  CK -->|exit 0| DONE[Done: open PR into develop]
```

### 6.2 `add-harness` skill

| Item | Value |
|---|---|
| Location | `.agents/skills/add-harness/SKILL.md` (Codex reads `.agents/skills/`). Claude Code and Copilot reach it through a pointer line in `CLAUDE.md` and `AGENTS.md`; the user edits those files. Confirm Copilot's repo skill path in phase 0. |
| Trigger | "add support for", "support harness", "new harness", "port dotai to". |
| Steps | Flow 6.1, each step with its check. |
| References | `harnesses/_template/GUIDE.md`, `harnesses/schemas/`, one full example (`harnesses/codex/`), `skill-quality/references/hook-authoring.md`. |
| Done | `mise run harness:check -- Y` exits 0. |
| Asks the user | Credentials for a live run; whether a missing capability is acceptable (lower tier). |

### 6.3 `check-harness.py <id>` checks

| # | Check | Tier | Fails when |
|---|---|---|---|
| H1 | `harness.json` matches schema | all | Missing or wrong field |
| H2 | `GUIDE.md` has every section in 5.3 | all | Section missing |
| H3 | Each `sources[]` entry has a URL or a recorded run (date also required if R-go, 12.4.4) | all | Source missing |
| H4 | Generated tool tables include the harness | all | Generator not rerun |
| H5 | Every dotai event used by any `plugin.spec.json` maps to a harness event, or the spec excludes this harness | `hooks`+ | Unmapped event |
| H6 | One fixture per mapped event; each matches `fixture.schema.json` | `hooks`+ | Missing fixture |
| H7 | Generated manifests exist for each hooked plugin; `--check` clean | `hooks`+ | Generator not rerun |
| H8 | Contract tests pass for this harness on bash and pwsh | `hooks`+ | Wrong envelope or behavior |
| H9 | Smoke tests exist: skills load; one hook per hooked plugin; agent file for tier `agents` | all | Missing test |
| H10 | Smoke tests pass, or skip with a named missing credential | all | Failure |
| H11 | `README.md` has an install row; CI smoke matrix lists the harness (or a recorded reason) | all | Missing row |

Output: one `PASS` or `FAIL` line per check, with a `fix:` line, as `lint-hook-references.sh` does now.

Back to [index](README.md).
