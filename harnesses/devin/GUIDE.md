# Devin CLI

Facts come from docs.devin.ai and its changelog, checked 2026-12-09, unless marked "live". Live means Devin CLI 3000.16.16 on linux-x64, signed out, on 2026-12-09. A session or plugin command needs a signed-in account, so every hook fact is doc-only.

## Summary

| Item | Value |
|---|---|
| Tier | `hooks` |
| CLI package | `http:devin` in this repo's `mise.toml`: the per-platform tarballs and sha256 values from `https://static.devin.ai/cli/<version>/manifest.json`, which the official installer reads. Not on npm. |
| Pinned version | `3000.16.16`. Live: `devin --version` prints `devin 3000.16.16 (37875ab7ce1e)`. |

Devin plugins can also ship custom subagents (`agents/<name>.md`). The plan lists Devin as `hooks`, so this profile keeps `hooks`.

## Install

    devin plugins install Uraxii/dotai#plugins/<plugin>

For a local checkout, `devin plugins install --local --yes ./plugins/<plugin>`. Live: every `devin plugins` command fails signed out with "You must be logged in to manage plugins. Run `devin auth login` first."

## Skills

| Item | Value |
|---|---|
| Plugin manifest | `.devin-plugin/plugin.json`. Fallback order: `.devin-plugin/plugin.json`, then `.claude-plugin/plugin.json`, then root `plugin.json`. |
| Plugin skills | `skills/<name>/SKILL.md`. The manifest `skills` field replaces the directory. `"skills": []` disables skills. |
| Project paths | Live: `devin skills list` found a skill in each of `.agents/skills/`, `.devin/skills/`, `.windsurf/skills/`, `.kiro/skills/`, and `.claude/skills/`. `devin skills paths` does not name `.claude/skills/`. The walk up through parent folders is not tested. |
| User paths | Live: `~/.agents/skills/` and `~/.config/devin/skills/`. Windows (docs): `%APPDATA%\devin\skills\`. |
| Frontmatter honored | `name`, `description`, `argument-hint`, `model`, `subagent`, `agent`, `allowed-tools`, `permissions`, `triggers`. |
| Frontmatter ignored | Unverified. |
| Rules | A plugin root `AGENTS.md` is an always-on rule. `rules/*.md` are triggered rules. |

## Hooks

Plugin hooks live in `hooks.json` at the plugin root. The file is the event map, with no `hooks` wrapper key. Plugin hooks are best effort and fail open. A hook can set `fail_closed: true` (changelog v3000.11.205).

| Event key | Devin event | Stdin fields (docs) |
|---|---|---|
| `session-start` | `SessionStart` | `source` (`startup` or `resume`) |
| `session-end` | `SessionEnd` | `reason`. Not fired in cloud sessions. |
| `user-prompt-submit` | `UserPromptSubmit` | `prompt` |
| `pre-tool-use` | `PreToolUse` | `tool_name`, `tool_input`, `tool_provenance` (changelog v3000.10.21) |
| `post-tool-use` | `PostToolUse` | `tool_name`, `tool_input`, `tool_response` (`success`, `output`, `error`) |
| `permission-request` | `PermissionRequest` | `tool_name`, `tool_input` |
| `stop` | `Stop` | `stop_hook_active`, `last_assistant_message` (changelog v3000.5.20) |
| `post-compaction` | `PostCompaction` | `summary` |
| `pre-compact`, `post-compact` | `PreCompact`, `PostCompact` | Unverified. |

Every payload has `hook_event_name` and `session_id`. It has `prompt_id` after the first user prompt. `DEVIN_PROJECT_DIR` is set to the project root. `cwd`, `transcript_path`, and `model` are not documented and are unverified.

Matcher: a regex on `tool_name`. An empty or missing matcher matches all. `"exec"` matches any name that contains `exec`, so anchor it as `^exec$`. A list of strings also works (changelog v3000.11.205).

| Tool kind | `tool_name` |
|---|---|
| file read | `read` |
| file edit | `edit`, `write`, `apply_patch` |
| shell | `exec` |

Root variables for plugin hooks: `PLUGIN_ROOT` (v3000.11.92), `DEVIN_PLUGIN_ROOT` and `CLAUDE_PLUGIN_ROOT` (v3000.5.20). `PLUGIN_DATA` is a writable per-plugin data folder (v3000.11.92).

Output envelopes, printed as JSON on stdout:

| Purpose | Envelope |
|---|---|
| Add context | `{"hookSpecificOutput": {"hookEventName": "<Event>", "additionalContext": "..."}}`. Docs name `UserPromptSubmit`, `SessionStart`, `PostToolUse`. |
| Deny a tool call | `{"decision": "block", "reason": "..."}`, or exit code 2. |
| Allow a permission | `{"decision": "approve"}` |
| Rewrite tool input | `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": {...}}}` |
| Replace tool output | `hookSpecificOutput.updatedToolOutput` on `PostToolUse` (v3000.11.205) |
| Keep the agent going at Stop | `{"decision": "block", "reason": "..."}` |
| End the turn from any event | `{"stop": "<reason>"}` (v3000.11.205) |

Exit codes: 0 is success. 2 blocks. Any other code, a timeout, or unreadable output is an error that is logged and does not block. Claude-format hooks that exit 2 take the reason from stderr (v3000.3.22).

Timeouts: `timeout` in seconds on each hook. The default is unverified.

The shell that runs hook commands on Linux is unverified. Live: a probe `SessionStart` hook did not fire, because the signed-out session stopped with "Login canceled".

## Windows

| Item | Value |
|---|---|
| Shell for hook commands | Unverified. Since v2026.5.26-0, Devin's default non-interactive shell on Windows is PowerShell, not Git Bash. The docs do not say if hook commands use it. |
| Manifest field | `"shell": "powershell"` on a hook. Changelog v3000.16.11 says Claude Code hooks with this field run in PowerShell, get event JSON on stdin, and keep their exit code. It does not say if plugin `hooks.json` honors it. |
| `ps-5.1` | Unverified. |
| `ps-7` | Unverified. `shell.exec_shell` accepts `pwsh` for the agent's `exec` tool (v3000.10.21). That is not the hook runner. |
| Paths | User config is `%APPDATA%\devin\config.json`. Credentials are in `%APPDATA%\devin\credentials.toml`. |
| `bash` | Resolves to Git Bash, not the WSL stub (v2026.8.18). |
| mise | `mise.toml` pins Linux and macOS tarballs only. The Windows builds are zips, and their layout is not checked. |

## Tools

The generated tool table is not built yet (plan section 5.5).

| Kind | Devin tool |
|---|---|
| ask user | `ask_user_question` |
| task list | `todo_write` |
| subagent | `run_subagent`, `read_subagent` |
| edit file | `edit` (also `write`, `apply_patch`) |
| read file | `read` |
| shell | `exec` |
| skill | `skill` |

## Testing

`mise install` puts `devin` on `PATH`. `mise run smoke:devin` runs `scripts/smoke/test_devin_native_plugins.py`. It skips unless `DEVIN_SMOKE_CREDENTIALS_FILE` points to a `credentials.toml` from `devin auth login`. Keep that file outside the repository. There is no offline model stub for Devin. Fixture capture steps are in `fixtures/README.md`.

## Quirks

- Plugin hooks fail open. A hook that fails to load or run does not stop the session. Source: plugins overview.
- An unanchored matcher is a substring match. `"exec"` also matches other names that contain `exec`. Source: lifecycle hooks.
- Devin also loads hooks from `.claude/settings.json` and `~/.claude/settings.json` when `read_config_from.claude` is on (the default). A Claude Code hook can then run under Devin too. Source: hooks overview.
- Cloud sessions run command hooks only, skip prompt hooks, run `SessionStart` in the background, and do not fire `SessionEnd`. Source: plugins overview, lifecycle hooks.
- `--print` mode fails in an untrusted folder. Pass `--respect-workspace-trust false`. Source: commands reference.

## Sources

Docs, all checked 2026-12-09:

- https://docs.devin.ai/cli/index.md
- https://docs.devin.ai/cli/extensibility/hooks/overview.md
- https://docs.devin.ai/cli/extensibility/hooks/lifecycle-hooks.md
- https://docs.devin.ai/cli/extensibility/plugins/overview.md
- https://docs.devin.ai/cli/extensibility/skills/overview.md
- https://docs.devin.ai/cli/extensibility/skills/creating-skills.md
- https://docs.devin.ai/cli/reference/configuration/config-file.md
- https://docs.devin.ai/cli/reference/commands.md
- https://docs.devin.ai/cli/enterprise/devin-auth.md
- https://docs.devin.ai/cli/changelog/stable.md (entries v2026.5.26-0, v2026.8.18, v3000.2.17, v3000.3.22, v3000.5.20, v3000.10.21, v3000.11.92, v3000.11.205, v3000.16.11, v3000.16.16)

Live runs, 2026-12-09, linux-x64, signed out: the commands in `fixtures/README.md`.
