# Devin fixtures

No fixtures are recorded yet. This folder holds no JSON payloads on purpose: a fixture must come from a live run of a session, and a Devin session needs a signed-in account.

## What ran without an account (2026-12-09, linux-x64)

The CLI comes from this repo's mise setup (`http:devin`, version 3000.16.16). Each run used an isolated, signed-out `HOME`.

| Command | Result |
|---|---|
| `devin --version` | `devin 3000.16.16 (37875ab7ce1e)` |
| `devin skills list` with one skill in each of `.agents/skills`, `.devin/skills`, `.windsurf/skills`, `.kiro/skills`, `.claude/skills`, `~/.agents/skills`, `~/.config/devin/skills` | All seven listed |
| `devin plugins install --local --yes --process-model in-process <plugin>`, `devin plugins list`, `devin plugins info steer` | `Error: You must be logged in to manage plugins. Run `devin auth login` first.` |
| `devin --process-model in-process --respect-workspace-trust false -p hi` with a probe `SessionStart` hook in `.devin/hooks.v1.json` | `Error: Login canceled`. The hook did not fire. |

Devin has no documented offline model stub. The other harnesses' smoke tests use the local model in `scripts/smoke/support.py`; Devin's smoke test uses a real account.

## How to capture

1. Run `mise install`, then `devin auth login`.
2. Write a plugin with a root `hooks.json` that registers one command hook per event with `"matcher": ""`. Each hook writes its stdin to a file, for example `cat > "$PLUGIN_DATA/<event>.json"`.
3. Install it with `devin plugins install --local --yes <path>`.
4. Run one turn that reads a file, edits a file, and runs a shell command: `devin --respect-workspace-trust false -p "<prompt>"`.
5. Copy each payload here as `<event>[.<tool-kind>].json`, for example `pre-tool-use.file-edit.json`. Replace `session_id`, `prompt_id`, user names, and paths with neutral values.

Events to capture: `session-start`, `user-prompt-submit`, `pre-tool-use.file-read`, `pre-tool-use.file-edit`, `pre-tool-use.shell`, `post-tool-use.file-edit`, `post-tool-use.shell`, `stop`, `session-end`.

## Fields to confirm in the capture

- The `tool_input` field names for `read` and `edit` (`file_path` or `path`, `offset`, `limit`). The docs do not list them.
- Whether `Stop` carries `model` and `last_assistant_message`, and whether any event carries `cwd` or `transcript_path`.
- Whether `PreToolUse` carries `tool_provenance`.
- The shell that runs hook commands on Linux.
