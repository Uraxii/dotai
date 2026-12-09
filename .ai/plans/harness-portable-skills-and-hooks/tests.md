# Plan: harness-portable skills, and hooks in bash and PowerShell

## 10. Tests

```mermaid
flowchart LR
  CASES[name.cases.json] --> R[hook-contract-tests.py]
  FIX[harnesses/*/fixtures] --> R
  R --> B1[bash name.sh]
  R --> P1[pwsh name.ps1]
  R --> P2[powershell.exe 5.1 name.ps1<br/>Windows host only, future CI]
  B1 --> CMP{Output through harness envelope<br/>and exit code as expected?}
  P1 --> CMP
  P2 --> CMP
  CMP -->|all yes| PASS[pass]
  CMP -->|any no| FAIL[fail with harness + shell + case]
```

| # | Test | Runs on | Checks | Fails when |
|---|---|---|---|---|
| 1 | Contract tests | Linux: `bash`, `ps-7` (pwsh). Windows dev host: all three. | Each case x each harness fixture x each declared shell | A declared shell fails or has no script |
| 2 | Primitive tests | Same | Each primitive on both shells | Wrong envelope; a path attack input is accepted |
| 3 | Schema validation | Linux | Every data file against its schema | Invalid file |
| 4 | Generator tests | Linux | `--check`; golden compare against current manifests | Hand edit, drifted `lib/` copy, unlisted manifest difference |
| 5 | Static checks | Linux | `shellcheck`, `bash -n`, ASCII-only `.ps1`, `PSScriptAnalyzer` with `PSUseCompatibleSyntax` and `PSUseCompatibleCommands` targeting 5.1 when `ps-5.1` is declared | Any finding |
| 6 | Skill lint (all skills) | Linux | `lint-skills.sh` on 112 skills vs baseline | New FAIL/WARN, or a fixed entry still in baseline |
| 7 | Harness checks | Linux | `check-harness.py` for every harness | Any FAIL |
| 8 | Smoke | Linux per harness; Windows in phase F | `harnesses/*/smoke/` | Harness does not behave as its profile says |

### 10.1 Shell coverage until Windows CI exists

| Shell | Linux CI | Windows dev host (`mise run test:hooks`) | Phase F Windows CI |
|---|---|---|---|
| `bash` | run | run (Git Bash) | run |
| `ps-7` | run (pwsh on Linux) | run | run |
| `ps-5.1` | static only (PSScriptAnalyzer 5.1 rules) | run | run |

### 10.2 Path attack cases for `hook_in_project_scratch`

| Input | Expected |
|---|---|
| `.ai/notes.md` | inside |
| `../../etc/passwd` | outside |
| `/etc/passwd` | outside |
| `.ai/..%2F..%2Fetc%2Fpasswd` | outside |
| `.ai/sub/../../README.md` | outside |
| `.ai/link.md` (symlink to outside) | outside |
| `.ai/naïve.md` | inside |

Back to [index](README.md).
