# Plan: harness-portable skills, and hooks in bash and PowerShell

## 8. Templates

| ID | File | Contents | Key rules |
|---|---|---|---|
| T1 | `templates/skill/SKILL.md` | Frontmatter, "When to use", numbered steps, "Verify", "Platform adaptation". | Generic verbs in steps ("ask the user", "start a subagent"). `compatibility` is required when a script needs a runtime. |
| T2 | `templates/skill/references/harness-tools.md` | Link to the generated tool table, plus skill-specific notes. | The only place a tool name appears. |
| T3 | `templates/skill/scripts/example.py` | Python 3 stdlib script skeleton. | `pathlib`, no `shell=True`, UTF-8 I/O, exit codes 0/1/2. |
| T4 | `templates/hook/hook.sh` | `set -eu`, source `lib/hook-io.sh`, read stdin once, emit. | Fail open on internal error, except guard hooks. |
| T5 | `templates/hook/hook.ps1` | `$ErrorActionPreference = 'Stop'`, import `lib/HookIO.psm1`, same flow. | ASCII only. UTF-8 output, no BOM. If `ps-5.1` is declared, 5.1 syntax only. |
| T6 | `templates/hook/hook.cases.json` | Sample case list (4.3). | Each hook needs one. |
| T7 | `templates/plugin.spec.json` | Sample spec (4.2). | Fields described in `hook-authoring.md`. |
| T8 | `harnesses/_template/` | `harness.json`, `GUIDE.md` with the 5.3 sections, smoke test skeleton. | Placeholders fail `check-harness.py` until filled. |

### 8.1 Skill script language choice (T3)

| Need | Use | `compatibility` |
|---|---|---|
| Default | Python 3 stdlib | `python3 >= 3.11` |
| Already a node/TS tool chain in the plugin | `.mjs` / `.ts` | `node >= 24` |
| POSIX-only work (process groups, podman) | `.sh` | `bash` |
| Windows-only work (Vortex, window focus) | `.ps1` | `powershell` |

Back to [index](README.md).
