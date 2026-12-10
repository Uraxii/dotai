# Copilot CLI hook fixtures

Each `*.json` file in `harnesses/copilot/fixtures/` is one real hook stdin payload from GitHub Copilot CLI 1.0.116 on linux-x64, captured on 2026-12-09.

## Capture

Run from the repository root:

```
mise exec npm:@github/copilot@1.0.116 -- python3 harnesses/copilot/fixtures/capture.py
```

The script starts the model stub in `scripts/smoke/support.py`, so it needs no GitHub login and no network. It installs a throwaway plugin whose hooks pipe stdin to a recorder, runs one Copilot turn per first tool call, then rewrites the fixtures. It prints the observed facts (hook shell, environment variables, tool list per model, which skill directories reached the model) as JSON on stdout.

Scrubbing:

- `<CWD>` is the workspace, `<HOME>` the isolated `HOME`, `<PLUGIN_ROOT>` and `<COPILOT_PLUGIN_DATA>` the plugin directories.
- Every UUID (session, agent, parent agent) becomes `<UUID>`.
- Numeric `timestamp` (Unix ms, camelCase format) becomes `1700000000000`. ISO `timestamp` (Claude format) becomes `<TIMESTAMP>`.

## Files

| File | Event | Format | First tool call |
|---|---|---|---|
| `session-start.json` | `sessionStart` | Copilot (camelCase) | none |
| `subagent-start.json` | `subagentStart` | Copilot | `task` |
| `pre-tool-use.shell.json` | `preToolUse` | Copilot | `bash` |
| `pre-tool-use.read.json` | `preToolUse` | Copilot | `view` |
| `pre-tool-use.file-edit.json` | `preToolUse` | Copilot | `edit` (Claude model slug) |
| `pre-tool-use.file-edit.apply-patch.json` | `preToolUse` | Copilot | `apply_patch` (`gpt-5.4` slug) |
| `pre-tool-use.subagent.json` | `preToolUse` | Copilot | `task` |
| `stop.json` | `agentStop` | Copilot | `bash` |
| `session-start.claude-format.json` | `SessionStart` | Claude (PascalCase) | none |
| `pre-tool-use.shell.claude-format.json` | `PreToolUse` | Claude | `bash`, reported as `Bash` |
| `pre-tool-use.read.claude-format.json` | `PreToolUse` | Claude | `view`, reported as `Read` |
| `pre-tool-use.subagent.claude-format.json` | `PreToolUse` | Claude | `task`, reported as `Agent` |

These are the events dotai hooks use on Copilot: `sessionStart`, `subagentStart`, `preToolUse`, and `agentStop` in the Copilot format (personal-instructions, shunt, steer, codebase-memory, skills), and `SessionStart` and `PreToolUse` in the Claude format (pstack).

## Envelopes

`envelopes.py` proves which hook outputs reach the model:

```
mise exec npm:@github/copilot@1.0.116 -- python3 harnesses/copilot/fixtures/envelopes.py
```

Result on 2026-12-09: `additionalContext` from `sessionStart` and `subagentStart` reached the model. A `permissionDecision: deny` reason from a `bash`-matched hook reached it, and a `view`-matched hook did not fire on `bash`. One `decision: block` from `agentStop` caused one extra model turn carrying `reason`.

## Capture friction

- The model stub in `support.py` only emits a `bash` tool call. `capture.py` and `envelopes.py` replace `Model.copilot` per run to emit `view`, `edit`, `task`, or the freeform `apply_patch` call.
- `support.offline_run` adds `--allow-tool shell(...)` only for shell commands. The scripts add `--allow-all-tools` so `view`, `edit`, and `task` run without a prompt.
- The tool set depends on the stub's model slug. Claude slugs get `edit` and `create`. `gpt-5.4` gets `apply_patch` (a freeform `custom` tool) and `rg` instead of `grep`.
- `agentStop` fires for a subagent too, with `agentId`, `agentType`, and `parentAgentId`. `capture.py` keeps the main agent's payload.
