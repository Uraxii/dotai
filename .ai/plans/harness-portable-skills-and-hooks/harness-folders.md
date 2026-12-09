# Plan: harness-portable skills, and hooks in bash and PowerShell

## 5. Per-harness folder (D3)

### 5.1 Contents

```text
harnesses/
  schemas/
    harness.schema.json  fixture.schema.json  plugin-spec.schema.json
    cases.schema.json    baseline.schema.json
  _template/                       # copied by the add-harness skill
    harness.json  GUIDE.md  fixtures/README.md  smoke/test_ID_skills_load.py
  claude/
    harness.json                   # profile: data the tools read
    GUIDE.md                       # guidance: prose for people and agents
    fixtures/                      # real stdin payloads, one per event
      session-start.json  pre-tool-use.file-edit.json  stop.json ...
    smoke/                         # live CLI tests (moved from scripts/smoke)
      test_claude_personal_instructions.py ...
  codex/  copilot/  devin/  pi/  opencode/  hermes/  skills-sh/
```

| File | Required for tier | Purpose |
|---|---|---|
| `harness.json` | all | Data: tier, install, skill paths, events, matchers, root variables, config home, envelopes, Windows field, tool names, sources. |
| `GUIDE.md` | all | Prose: how this harness loads skills and hooks, quirks, Windows behavior, how to test locally, sources with dates. Fixed section list (5.3). |
| `fixtures/*.json` | `hooks` and up | One real payload per supported event, captured from a live run. |
| `smoke/test_<id>_*.py` | all | Live CLI tests with the model stub in `scripts/smoke/support.py`. |

### 5.2 Capability tiers

| Tier | Means | Checker requires | Harnesses now |
|---|---|---|---|
| `skills` | Reads `SKILL.md` only | profile, guide, tool table, smoke: skills load | opencode, Hermes, skills.sh targets |
| `hooks` | Skills + plugin hooks | above + fixtures, events map, generated manifests, contract pass, smoke: one hook per hooked plugin | Codex, Devin |
| `agents` | Hooks + agent files | above + agent file format, smoke: agent file loads | Claude Code, Copilot CLI |
| `extension` | Own extension API | above `skills` + extension build and test | Pi |

### 5.3 `GUIDE.md` sections (checked by the checker)

| Section | Contents |
|---|---|
| Summary | Tier, CLI package, pinned version. |
| Install | Marketplace or install command for one dotai plugin. |
| Skills | Where it reads skills, frontmatter fields it honors, fields it ignores. |
| Hooks | Event list, matcher syntax, stdin shape, output envelope, exit-code meaning, timeouts. "Not supported" for tier `skills`. |
| Windows | Shell it runs hook commands in, the manifest field for Windows, which of `ps-5.1` / `ps-7` it can start. |
| Tools | Link to the generated tool table; any tool with no equivalent. |
| Testing | How to run its smoke tests; credentials needed (outside the repo). |
| Quirks | Known differences and workarounds, each with a source. |
| Sources | Doc URLs and recorded live runs, with dates. |

### 5.4 `harness.json` sketch

```json
{
  "$schema": "../schemas/harness.schema.json",
  "id": "codex",
  "name": "Codex CLI",
  "tier": "hooks",
  "cli": {"package": "npm:@openai/codex", "version": "0.172.0"},
  "install": {"marketplace": "codex plugin marketplace add Uraxii/dotai --ref main"},
  "skills": {"plugin_manifest": ".codex-plugin/plugin.json"},
  "hooks": {
    "manifest": "hooks/codex-hooks.json",
    "root_vars": {"bash": ["PLUGIN_ROOT", "CLAUDE_PLUGIN_ROOT"], "powershell": "$env:PLUGIN_ROOT"},
    "windows_field": "commandWindows",
    "config_home": {"var": "CODEX_HOME", "default": "~/.codex"},
    "events": {"session-start": "SessionStart", "pre-tool-use": "PreToolUse"},
    "tool_matchers": {"file-edit": "apply_patch"},
    "envelopes": {"context": {"path": "hookSpecificOutput.additionalContext"}}
  },
  "tools": {"ask-user": null, "task-list": "update_plan", "subagent": "spawn_agent", "edit-file": "apply_patch"},
  "sources": [{"url": "...", "checked": "2026-12-09"}]
}
```

A `null` tool means "no equivalent". The guide must say what to do instead.

### 5.5 Generated tool tables

The `tools` maps of all profiles generate:

| Output | Used by |
|---|---|
| `plugins/skills/skills/skill-quality/references/harness-tools-table.md` | Skill authors (T2) |
| Marked table sections in `poteto-mode/references/*-tools.md` (same marker pattern as the README plugin table) | pstack skills |

Back to [index](README.md).
