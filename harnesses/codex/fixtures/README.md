# Codex hook fixtures

Each `*.json` file here is the stdin payload that Codex CLI 0.172.0 sent to a plugin hook in a live run. It covers each event that dotai hooks use on Codex. Tool events have one file per tool kind: `shell` (matcher `Bash`) and `file-edit` (matcher `apply_patch`).

## Capture command

Run from the repository root on Linux or macOS:

```sh
mise install
mise exec npm:@openai/codex@0.172.0 -- python3 harnesses/codex/fixtures/capture.py
```

The run needs no credentials or network access to a model. It uses the local model stub in `scripts/smoke/support.py`.

`capture.py` does the steps that follow:

1. It makes a throwaway plugin, `dotai-capture`. The plugin has one recording hook for each event, with no matcher, and one plugin skill.
2. It installs the plugin into a temporary `CODEX_HOME` through a local marketplace, as the smoke tests do.
3. It runs `codex exec` three times. The stub's first reply calls one tool each time: `exec_command`, `apply_patch`, then `spawn_agent`. The model slug selects the tools that Codex offers. `gpt-5.5` gets `apply_patch`, and `gpt-5.1-codex` gets `spawn_agent`.
4. Each hook saves its stdin, the shell that ran it, and the plugin variables.
5. It replaces machine values with placeholders and writes one file per event and tool kind. It prints the facts it saw as JSON. The `spawn_agent` tool payloads are not written, because no dotai hook matches that tool.

The run is deterministic. Two runs in a row give the same files.

## Placeholders

| Placeholder | Replaces |
|---|---|
| `<CWD>` | The session working directory |
| `<CODEX_HOME>` | The temporary Codex home |
| `<SESSION_ID>`, `<TURN_ID>`, `<AGENT_ID>`, `<TOOL_USE_ID>` | Per-run ids |
| `<YYYY>/<MM>/<DD>`, `<TIMESTAMP>` | Dates in the transcript path |
| `<UUID>` | Any other UUID |

The values in `model`, `permission_mode`, `prompt`, `tool_input`, and `tool_response` come from the stub run. `permission_mode` is `bypassPermissions` because the smoke runner passes `--dangerously-bypass-hook-trust`.
