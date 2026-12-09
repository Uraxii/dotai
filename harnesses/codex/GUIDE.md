# Codex CLI

Each fact in this guide has a source in [Sources](#sources). "Live" means a run of Codex CLI 0.172.0 on linux-x64 on 2026-12-09. "Source" means the Codex code at tag `rust-v0.172.0`. A fact marked "unverified" has no live run.

## Summary

| Item | Value |
|---|---|
| Tier | `hooks` |
| CLI package | `npm:@openai/codex` |
| Pinned version | `0.172.0` (in `mise.toml`) |

## Install

```sh
codex plugin marketplace add Uraxii/dotai --ref main
codex plugin add <plugin>@uraxii
```

In the Codex app or TUI, `/plugins` opens the plugin browser. Start a new session after you install a plugin (doc).

## Skills

| Location | Path | Evidence |
|---|---|---|
| Plugin | `skills/` in the plugin root | doc, live |
| Repository | `.agents/skills` in the cwd and each parent up to the repo root | doc, live (cwd only) |
| User | `~/.agents/skills` | doc |
| Admin | `/etc/codex/skills` | doc |

- `SKILL.md` must have `name` and `description` (doc). The doc lists no other frontmatter field and no ignored fields. Other fields: unverified.
- `agents/openai.yaml` next to `SKILL.md` is optional UI and invocation metadata (doc).
- dotai plugins use `.codex-plugin/plugin.json`. The plugins doc calls this a legacy fallback. The new form is a root `plugin.json` with Codex keys under `extensions.com.openai` (doc). Codex 0.172.0 still loads the legacy form (live).

## Hooks

**Events that dotai uses.** `SessionStart`, `SubagentStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, `Stop` (doc, live). Codex also has `SessionEnd`, `PermissionRequest`, `PreCompact`, `PostCompact`, `SubagentStop`, `Interrupt`, `PreModelRequest`, and `PostModelRequest` (doc).

**Manifest.** The `hooks` key in the plugin manifest names the hook file. dotai uses `./hooks/codex-hooks.json`. Without the key, Codex reads `hooks/hooks.json` (doc, live).

**Matchers.** `matcher` is a regex. `"*"`, `""`, or no matcher matches all (doc).

| Tool kind | Matcher | `tool_name` in stdin | `tool_input` | Evidence |
|---|---|---|---|---|
| Shell | `Bash` | `Bash` (the model tool is `exec_command`) | `{"command": "..."}` | doc, live |
| File edit | `apply_patch` (doc: also `Edit`, `Write`) | `apply_patch` | `{"command": "<patch text>"}` | doc, live |
| Read | none | Codex has no read tool. Reads are shell commands. | | live |
| Subagent | `spawn_agent` (doc: also `Agent`) | `spawn_agent` | `{"message": "..."}` | doc, live |

`UserPromptSubmit` and `Stop` ignore `matcher`. `SessionStart` matches `source`: `startup`, `resume`, `clear`, `compact`, `fork`. `SubagentStart` matches `agent_type` (doc).

**Stdin.** See [fixtures/](fixtures/). Every payload has `session_id`, `transcript_path`, `cwd`, `hook_event_name`, `model`, and `permission_mode`. All except `SessionStart` have `turn_id` (live).

**Output envelopes.**

| Purpose | JSON on stdout | Evidence |
|---|---|---|
| Add context | `{"hookSpecificOutput": {"hookEventName": "<event>", "additionalContext": "..."}}` | doc, live (`personal-instructions` smoke) |
| Deny a tool call | `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "..."}}` | doc, live (`shunt` smoke) |
| Continue at stop | `{"decision": "block", "reason": "..."}`. Codex sends `reason` as a new user prompt. | doc, live (`steer` smoke) |
| User notice | `{"systemMessage": "..."}` | doc |

`Stop` needs JSON on stdout when it exits 0. Plain text is invalid (doc).

**Exit codes.** 0 is success. 2 blocks, with the reason on stderr, for `PreToolUse`, `PostToolUse`, `UserPromptSubmit`, `SubagentStop`, and `Stop` (doc).

**Timeouts.** `timeout` is in seconds. The default is 600 (doc).

**Plugin variables.** Codex sets `PLUGIN_ROOT`, `CLAUDE_PLUGIN_ROOT`, `PLUGIN_DATA`, and `CLAUDE_PLUGIN_DATA` in the hook environment (doc, live). Codex also replaces the text `${NAME}` for these four names in the command string before a shell sees it (source, live). Thus `${PLUGIN_ROOT}` works in `commandWindows` too.

**Shell on Linux and macOS.** Codex runs the command as `<session shell> -c "<command>"`, without a login shell. The session shell comes from `$SHELL` (source, live: `/bin/bash`, not a login shell).

**Trust.** Codex runs a plugin hook only after the user trusts it in `/hooks`. A changed hook needs trust again. `--dangerously-bypass-hook-trust` skips this for one run (doc). The smoke tests use that flag.

**Config home.** `CODEX_HOME`, default `~/.codex` (doc, live).

## Windows

Unverified: no Windows host was available. These facts come from the doc and from the Codex source.

- `commandWindows` replaces `command` on Windows (doc, source).
- Codex runs the command in the session shell with `-NoProfile -Command "<command>"`. The session shell is `pwsh` (PowerShell 7) if it is on `PATH` or at `C:\Program Files\PowerShell\7\pwsh.exe`. Otherwise it is `powershell` (Windows PowerShell 5.1). If no session shell is set, Codex uses `%COMSPEC% /C` (source).
- So a hook can start `ps-5.1` with `powershell.exe -NoProfile -File <script>`, which every Windows host has. It can start `ps-7` with `pwsh -NoProfile -File <script>` only where PowerShell 7 is installed (source).
- Because the runner is usually PowerShell, a command must be valid PowerShell. A quoted path followed by arguments needs the call operator: `& "${PLUGIN_ROOT}/hooks/run-hook.cmd" arg`. Without `&`, PowerShell gives a parse error (inferred from PowerShell grammar, unverified).
- `$env:PLUGIN_ROOT` is set in the environment (source).

## Tools

The tools that Codex offers depend on the model slug (live). For example, `gpt-5.5` gets `apply_patch` and `tool_search`, and `gpt-5.1-codex` gets the `multi_agent_v1` namespace with `spawn_agent`. Tool names seen in live runs: `exec_command`, `write_stdin`, `apply_patch`, `request_user_input`, `view_image`, `spawn_agent`, `wait_agent`, `send_input`, `resume_agent`, `close_agent`, `get_goal`, `create_goal`, `update_goal`, `web_search`. `update_plan` was not offered in `codex exec` for any model tried. The generated tool table does not exist yet (phase 4).

## Testing

```sh
mise install
mise run smoke:codex
mise exec npm:@openai/codex@0.172.0 -- python3 harnesses/codex/fixtures/capture.py
```

The smoke tests and the capture need no credentials. They use the local model stub in `scripts/smoke/support.py`.

## Quirks

- `exec_command` reaches hooks as `tool_name` `Bash` (doc, live).
- The tool list changes with the model slug, so a test must pick a slug that has the tool under test (live).
- `spawn_agent` was offered without `[features] multi_agent = true` for `gpt-5.1-codex` and for an unknown slug (live).
- `developers.openai.com/codex/hooks` and `/codex/skills` redirect to `learn.chatgpt.com/docs/...` (checked 2026-12-09).

## Sources

| Id | Kind | Where | Date |
|---|---|---|---|
| hooks-doc | doc | https://learn.chatgpt.com/docs/hooks | checked 2026-12-09 |
| skills-doc | doc | https://learn.chatgpt.com/docs/build-skills | checked 2026-12-09 |
| plugins-doc | doc | https://developers.openai.com/plugins/build/plugins | checked 2026-12-09 |
| codex-source | source | https://github.com/openai/codex/tree/rust-v0.172.0/codex-rs (`hooks/src/engine/command_runner.rs`, `hooks/src/engine/discovery.rs`, `core/src/session/mod.rs`, `core/src/shell.rs`, `shell-command/src/shell_detect.rs`) | checked 2026-12-09 |
| live-capture | live | `mise exec npm:@openai/codex@0.172.0 -- python3 harnesses/codex/fixtures/capture.py`, linux-x64 | 2026-12-09 |
| live-smoke | live | `mise run smoke:codex`, linux-x64, 3 tests passed | 2026-12-09 |
