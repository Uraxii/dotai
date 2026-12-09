# Plan: harness-portable skills, and hooks in bash and PowerShell

## 2. Current state (measured on `5f2d8ec`)

### 2.1 Hook inventory

| Plugin | Hook entry | Lines (sh + awk) | Windows path today | Manifests |
|---|---|---|---|---|
| pstack | `session-start.sh` | 47 | native `session-start.ps1` | Claude, Codex, Copilot |
| pstack | `guidelines.py` | 168 (py) | `guidelines.cmd` launches Python | Claude, Codex |
| pstack | `pre-tool-use.sh` | 152 awk | none (Copilot only) | Copilot |
| personal-instructions | `inject_instructions.sh` | 63 | `run-hook.cmd` (needs Git Bash) | Claude, Codex, Copilot, Devin |
| mpocock | `handoff-token-flag.sh` | 79 + 67 | `run-hook.cmd` | Claude, Codex |
| codebase-memory | `lifecycle_context.sh` | 99 + 44 | `run-hook.cmd` | Claude |
| shunt | `check-file-size`, `check-bash-read` | 101, 89 | `run-hook.cmd` | Claude, Codex, Copilot |
| steer | `block_markdown_edits.sh` | 149 + 122 | `run-hook.cmd` | Claude, Codex, Copilot, Devin |
| steer | `opus_5_reduce_output.sh` | 169 + 262 | `run-hook.cmd` | Claude, Codex, Copilot |
| skills | `skill-quality-guidance` | 200 | `run-hook.cmd` | Claude, Codex, Copilot |
| ox-vibesec | `ox` (node launcher) | small | none | Claude |

### 2.2 Where harness knowledge lives today

| Knowledge | Location | Problem |
|---|---|---|
| Root variables per manifest | `scripts/lint-hook-references.sh` (case block) | Hidden in lint code |
| Manifest paths per harness | `generate-plugin-manifests.py` (`HOOK_WIRING_PATHS`), `scripts/smoke/support.py` (`MANIFESTS`) | Two copies |
| Tool names per harness | `poteto-mode/references/{codex,copilot,pi}-tools.md` | pstack only; no Claude Code, Devin, opencode, Hermes file |
| Install steps | `README.md` | Prose only, no check |
| Smoke tests | `scripts/smoke/test_<harness>_*.py` | Good; no list of required cases per harness |
| Windows behavior | Comments in `run-hook.cmd`, `session-start.ps1` | Not recorded per harness |

### 2.3 Gaps

| # | Gap | Effect |
|---|---|---|
| G1 | `run-hook.cmd` exits 0 when no bash is found. | On Windows without Git Bash, 6 plugins' hooks do nothing. The user sees no notice. |
| G2 | Each hook is hand-written in up to 4 manifests. | Same hook, 4 copies, 4 chances to drift. |
| G3 | `lint-hook-references.sh` reads manifests but runs no hook. | A broken hook passes lint. |
| G4 | CI runs on `ubuntu-24.04` only. | No PowerShell or Windows run ever happens. |
| G5 | No CI task runs `lint-skills.sh` over all 112 skills. | Skill smells reach `main`. |
| G6 | 14 `SKILL.md` files name Claude-only tools. | These skills misdirect agents on other harnesses. |
| G7 | 24 skill scripts are `.sh`. | They need bash on Windows. |
| G8 | Harness knowledge is spread over 6 places (table 2.2). | An agent that adds a harness cannot find all it must change, and has no done check. |

Back to [index](README.md).
