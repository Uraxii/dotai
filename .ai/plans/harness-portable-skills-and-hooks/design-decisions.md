# Plan: harness-portable skills, and hooks in bash and PowerShell

## 4. Design decisions

| ID | Decision | Replaces | Why |
|---|---|---|---|
| D1 | Each plugin has one `plugin.spec.json`. It holds the plugin's requirements (runtimes, shells) and its hooks. The generator writes every harness manifest and the README Requirements section from it. | 4 hand-written manifests per hook; requirements only in prose. | Closes G2. Root-variable rules move from lint into the generator, so a wrong variable cannot be written. |
| D2 | Each hook has a thin `name.sh` and `name.ps1` over shared primitives. Long text goes in `.md` assets. | Bash-only hooks plus `run-hook.cmd`. | Closes G1. Thin scripts keep the two forms easy to compare. |
| D3 | One folder per harness, `harnesses/<id>/`, holds its profile, guide, fixtures, and smoke tests. | Knowledge in 6 places (table 2.2). | Closes G8. One folder to read, one folder to add. |
| D4 | Each hook declares `shells`, a subset of `bash`, `ps-5.1`, `ps-7`. A missing shell prints a notice, never fails silently. | Silent `exit /b 0`; Windows support implied by the manifest. | Closes G1. The spec says what is promised; tests check each promise. |
| D5 | Primitives have one source. The generator copies them into each plugin's `hooks/lib/`. | `cmp` loop in `run-hook-tests.sh`. | A plugin cannot read files of another plugin. |
| D6 | Skill authoring templates ship in `plugins/skills/skills/skill-quality/`. Harness-adding material stays in the repo. | None. | An installed agent reads plugin files only. Adding a harness is repo work. |
| D7 | All data files are JSON, each with a JSON Schema in `harnesses/schemas/`. | Ad hoc JSON shapes. | JSON has the widest support: harnesses, `jq`, PowerShell `ConvertFrom-Json`, Python stdlib, editor schema completion. |
| D8 | Hooks read harness facts from a generated `lib/harness-data.json`. | Facts coded in each hook. | A plugin cannot read `harnesses/` at run time. Bash reads it with the existing `hook-json.awk`. PowerShell reads it with `ConvertFrom-Json`. |
| D9 | `scripts/check-harness.py <id>` is the one done check for a harness. | No check. | An agent knows it is done when this exits 0. |
| D10 | A repo-local `add-harness` skill drives the work, with the steps and the check. | None. | The request "add support for Y" triggers it on any harness. |

### 4.1 File formats (D7)

| File | Edited by | Schema | Read by |
|---|---|---|---|
| `harnesses/<id>/harness.json` | people | `harness.schema.json` | generator, contract runner, checker |
| `harnesses/<id>/fixtures/<event>.json` | captured from a live run | `fixture.schema.json` | contract runner |
| `plugins/*/plugin.spec.json` | people | `plugin-spec.schema.json` | generator |
| `plugins/*/hooks/tests/*.cases.json` | people | `cases.schema.json` | contract runner |
| `scripts/skill-lint-baseline.json` | people (remove entries only) | `baseline.schema.json` | `lint-all-skills.sh` |
| `plugins/*/hooks/lib/harness-data.json` | generator | `harness.schema.json` subset | hooks |
| Harness manifests (`claude-hooks.json`, ...) | generator | harness's own format | harnesses |

Schema validation uses `check-jsonschema`, pinned in `mise.toml` (confirm the mise backend in phase 1). Each data file names its schema in `$schema`, so editors give completion.

### 4.2 Plugin spec (D1, D4)

```json
{
  "$schema": "../../harnesses/schemas/plugin-spec.schema.json",
  "requires": {
    "runtimes": {"python": ">=3.11"},
    "shells": ["bash", "ps-5.1", "ps-7"]
  },
  "hooks": [
    {
      "name": "inject-instructions",
      "event": "session-start",
      "source": ["startup", "resume", "clear", "compact"],
      "harnesses": ["claude", "codex", "copilot", "devin"],
      "timeout": 5,
      "shells": ["bash", "ps-5.1", "ps-7"]
    }
  ]
}
```

| Field | Meaning | Checked by |
|---|---|---|
| `requires.runtimes` | Tools a hook or skill script needs at run time, with versions. | Schema; README Requirements generated from it |
| `requires.shells` | Union of all hook `shells`. | Generator: must equal the union |
| `hooks[].event` | dotai event name. Each harness profile maps it. | H5 |
| `hooks[].harnesses` | Harnesses that get this hook. | Generator |
| `hooks[].shells` | Shells this hook supports. Each one needs its script and passing contract cases. | Generator, contract tests |

### 4.3 Contract case (T6)

```json
{
  "$schema": "../../../../harnesses/schemas/cases.schema.json",
  "cases": [
    {
      "name": "session start injects instructions",
      "harnesses": "all",
      "fixture": "session-start",
      "env": {"CONFIG_HOME": "{tmp}/home"},
      "expect": {"exit": 0, "context_contains": "instructions"}
    }
  ]
}
```

`"fixture"` loads `harnesses/<id>/fixtures/session-start.json` for each harness. `context_contains` reads the context through that harness's envelope. So one case tests every harness, and a new harness gets coverage when it adds its fixtures.

### 4.4 Choosing a hook's shells (D2, D4)

```mermaid
flowchart TD
  A[Hook logic] --> B{Under ~100 lines, no awk program?}
  B -->|yes| ALL[Write .sh and .ps1: bash, ps-5.1, ps-7]
  B -->|no| C{Logic is pure data processing?}
  C -->|yes| PY[Python core; thin .sh and .ps1 launchers: bash, ps-5.1, ps-7; runtime python]
  C -->|no| D{Needed on Windows by users now?}
  D -->|yes| E{Needs 7-only features?}
  E -->|yes| P7[bash, ps-7]
  E -->|no| ALL
  D -->|no| BO[bash only]
```

Back to [index](README.md).
