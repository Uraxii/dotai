# Plan: harness-portable skills, and hooks in bash and PowerShell

## 3. Architecture

### 3.1 Source to output

```mermaid
flowchart LR
  subgraph Sources["Edited by people"]
    HP[harnesses/ID/harness.json]
    HG[harnesses/ID/GUIDE.md]
    FX[harnesses/ID/fixtures/*.json]
    S[plugins/*/plugin.spec.json]
    P[scripts/hook-primitives/]
    H[plugins/*/hooks/name.sh + name.ps1]
    C[plugins/*/hooks/tests/name.cases.json]
  end
  G[generate-plugin-manifests.py]
  subgraph Generated["Generated, --check in CI"]
    CM[claude-hooks.json]
    XM[codex-hooks.json]
    PM[copilot hooks.json]
    DM[devin hooks.json]
    L[plugins/*/hooks/lib/ primitives]
    HD[plugins/*/hooks/lib/harness-data.json]
    T[tool tables in skill references]
  end
  HP --> G
  S --> G
  P --> G
  G --> CM & XM & PM & DM & L & HD & T
  H --> CT[hook-contract-tests.py]
  C --> CT
  FX --> CT
  HD --> CT
```

### 3.2 Runtime path of one hook

The generator writes each harness command from the hook's declared `shells`.

```mermaid
flowchart TD
  E[Harness event] --> OS{Host OS}
  OS -->|Linux / macOS| LX{Declared shells}
  LX -->|bash| SH[bash name.sh HARNESS]
  LX -->|ps-7 only| PW[pwsh -File name.ps1 HARNESS]
  OS -->|Windows| WN{Declared shells}
  WN -->|ps-5.1| P5[powershell.exe -File name.ps1 HARNESS]
  WN -->|ps-7, no ps-5.1| P7[pwsh -File name.ps1 HARNESS]
  WN -->|bash only| B{Git Bash found?}
  B -->|yes| SH
  B -->|no| N[Emit notice: hook needs bash, exit 0]
  PW --> NP{pwsh found?}
  P7 --> NP
  NP -->|no| N2[Emit notice: hook needs PowerShell 7, exit 0]
  SH --> LIB1[lib/hook-io.sh + hook-json.awk]
  P5 --> LIB2[lib/HookIO.psm1 + ConvertFrom-Json]
  NP -->|yes| LIB2
  LIB1 --> HD[lib/harness-data.json]
  LIB2 --> HD
  HD --> ENV[Envelope for this harness and event]
  ENV --> OUT[stdout JSON + exit code]
```

| Declared `shells` | Linux / macOS runs | Windows runs |
|---|---|---|
| `bash`, `ps-5.1`, `ps-7` | `name.sh` | `name.ps1` in `powershell.exe` |
| `bash`, `ps-7` | `name.sh` | `name.ps1` in `pwsh`; notice if no `pwsh` |
| `bash` | `name.sh` | `name.sh` in Git Bash; notice if no bash |
| `ps-5.1`, `ps-7` | `name.ps1` in `pwsh`; notice if no `pwsh` | `name.ps1` in `powershell.exe` |
| `ps-7` | `name.ps1` in `pwsh`; notice if no `pwsh` | `name.ps1` in `pwsh`; notice if no `pwsh` |

`ps-5.1` without `ps-7` is not allowed. Code that runs on 5.1 must also be tested on 7.

Back to [index](README.md).
