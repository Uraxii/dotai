# Plan: harness-portable skills, and hooks in bash and PowerShell

## 7. Target structure

```text
harnesses/                         # section 5
.agents/skills/add-harness/        # section 6.2
scripts/
  hook-primitives/
    hook-io.sh  hook-json.awk  HookIO.psm1
    run-hook.cmd                   # only for bash-only hooks on Windows
  generate-plugin-manifests.py     # + hook manifests, lib copies, tool tables
  hook-contract-tests.py
  check-harness.py
  lint-hook-references.sh          # narrowed after D1
  lint-all-skills.sh
  skill-lint-baseline.json
  smoke/support.py                 # shared; tests move to harnesses/*/smoke/

plugins/<plugin>/plugin.spec.json  # edited
plugins/<plugin>/hooks/
  <name>.sh  <name>.ps1            # edited
  <name>-context.md                # optional asset
  tests/<name>.cases.json          # edited
  lib/                             # generated: primitives, harness-data.json
  claude-hooks.json  codex-hooks.json  copilot-hooks.json   # generated
plugins/<plugin>/hooks.json        # generated

plugins/skills/skills/skill-quality/
  references/harness-portability.md
  references/hook-authoring.md
  references/harness-tools-table.md   # generated
  templates/skill/...  templates/hook/...
  scripts/checks/harness-tools.sh
  scripts/checks/script-portability.sh
  scripts/checks/plugin-root-vars.sh
```

| Path class | Edited by | Checked by |
|---|---|---|
| `harnesses/<id>/*` | people, captured runs | `check-harness.py` |
| `plugin.spec.json`, `*.sh`, `*.ps1`, `*.cases.json` | people | schemas, contract tests, static checks |
| `hook-primitives/` | people | primitive tests, generator |
| Manifests, `hooks/lib/`, tool tables | generator | `--check` |
| Skill templates, references | people | `lint-skills.sh` |

Back to [index](README.md).
