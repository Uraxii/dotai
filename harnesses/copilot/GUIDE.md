# GitHub Copilot CLI

## Summary

Tier `agents`. CLI package `npm:@github/copilot`, pinned at `1.0.116` in `mise.toml`. Binary `copilot`.

## Install

```
copilot plugin marketplace add Uraxii/dotai
copilot plugin install <plugin>@Uraxii
```

Marketplace installs land in `~/.copilot/installed-plugins/<marketplace>/<plugin>`; direct installs in `~/.copilot/installed-plugins/_direct/<source-id>/` (plugin reference). For a local test, pass `--plugin-dir <plugin>` and set `COPILOT_PLUGIN_DIR_ONLY=true`, as `scripts/smoke/support.py` does.

## Skills

Copilot reads a legacy plugin manifest from the first of `.plugin/plugin.json`, `plugin.json`, `.github/plugin/plugin.json`, `.claude-plugin/plugin.json` (plugin reference). dotai uses root `plugin.json`, except pstack, which uses `.github/plugin/plugin.json`. Plugin skills default to `skills/<name>/SKILL.md`.

Repository skills load from all three of `.github/skills/`, `.claude/skills/`, and `.agents/skills/`. Personal skills load from `~/.copilot/skills/` and `~/.agents/skills/`. A live run on 2026-12-09 put one probe skill in each of these five directories plus one in the plugin; all six reached the model's prompt under both `claude-fable-5` and `gpt-5.4` (`fixtures/capture.py`). The skills doc lists the same paths.

Frontmatter: unverified. The docs do not list which fields Copilot honors or ignores. The probes used `name` and `description` only.

Plugin agents load from `agents/*.agent.md`. A probe agent in the capture plugin appeared in the `task` tool's `agent_type` list (live).

## Hooks

Hook file. A plugin's `plugin.json` `hooks` field names a file or holds an inline object. Without the field, Copilot reads `hooks.json` at the plugin root (live: `capture.py` and `envelopes.py` omit the field) or `hooks/hooks.json` (hooks reference). dotai points the field at `hooks/copilot-hooks.json`.

Two config formats load side by side:

| Format | Event names | Payload | Tool names in payload and matcher |
|---|---|---|---|
| Copilot | camelCase: `sessionStart`, `subagentStart`, `userPromptSubmitted`, `preToolUse`, `postToolUse`, `agentStop`, `subagentStop`, `sessionEnd`, ... | camelCase: `sessionId`, `toolName`, `toolArgs`, numeric ms `timestamp` | Copilot: `bash`, `view`, `edit`, `task` |
| Claude | PascalCase: `SessionStart`, `PreToolUse`, `Stop`, ... | snake_case: `session_id`, `tool_name`, `tool_input`, ISO `timestamp`, `hook_event_name` | Claude: `Bash`, `Read`, `Agent`; matcher also accepts Copilot names |

Copilot-format entries are flat: `{"type": "command", "bash": ..., "powershell": ..., "timeoutSec": ...}` with an optional `matcher`. Claude-format entries nest `{"matcher": ..., "hooks": [...]}` and use `command` and `timeout`.

Matchers. The Copilot format anchors the matcher as a regex `^(?:PATTERN)$` against `toolName` (hooks reference). Live: a `view` matcher did not fire on a `bash` call. In the Claude format, `PreToolUse` matched `view` calls with both `Read` and `view`, but not with `Bash` or `bash` (live scratch run on 2026-12-09; not in the committed levers). A `SessionStart` matcher is ignored: a matcher of `zzz` still fired, and `source` is `new` on a fresh `-p` run, never `startup` (live scratch run for the matcher; `source` is in the fixtures).

Stdin. See `fixtures/`. `toolArgs` is a JSON object for function tools and a raw string for the freeform `apply_patch`. The read tool's argument is `path`, not `file_path`, in both formats.

Output envelopes (hooks reference; live in `envelopes.py` and `mise run smoke:copilot`):

| Event | stdout JSON |
|---|---|
| `sessionStart`, `subagentStart` | `{"additionalContext": "..."}` |
| `preToolUse` deny | `{"permissionDecision": "deny", "permissionDecisionReason": "..."}` |
| `agentStop` block | `{"decision": "block", "reason": "..."}` |

A user-visible notice envelope: unverified.

Exit codes (hooks reference). `0` parses stdout as JSON. `2` denies for `preToolUse` and `permissionRequest`, and warns elsewhere. Other non-zero codes are skipped, except `preToolUse`, which fails closed. Timeouts always fail open.

Timeouts. `timeoutSec`, default 30 seconds. `timeout` is an alias read only when `timeoutSec` is absent (hooks reference).

Environment. Plugin hooks receive `PLUGIN_ROOT`, `COPILOT_PLUGIN_ROOT`, and `CLAUDE_PLUGIN_ROOT` (same value), `COPILOT_PLUGIN_DATA` and `CLAUDE_PLUGIN_DATA`, `COPILOT_PROJECT_DIR` and `CLAUDE_PROJECT_DIR`, `COPILOT_HOOK_DIR`, and `COPILOT_HOOK_DEPTH` (live). `PLUGIN_DATA` is not set for hooks (live). Copilot also substitutes `${PLUGIN_ROOT}` in the command text before the shell sees it (live: a single-quoted `'${PLUGIN_ROOT}'` arrived as the path).

Config home. `COPILOT_HOME`, default `~/.copilot` (hooks reference, plugin reference). Transcripts live at `<config home>/session-state/<session id>/events.jsonl` (live `transcriptPath`).

## Windows

Manifest field: `powershell` holds the Windows command; `command` is the cross-platform fallback when `bash` or `powershell` is absent (hooks reference). The use-hooks guide says its Windows examples "require you to have PowerShell 7.0 or later installed and in your PATH".

Which executable runs a hook's `powershell` command: unverified. The bundled settings schema says the shell tool runs `pwsh.exe` when it is on PATH and otherwise `powershell.exe` (5.1). That text covers the shell tool, not hooks, and no Windows run was made.

`ps-7`: documented for hooks (use-hooks guide). `ps-5.1`: unverified.

## Tools

The generated tool table is not built yet (phase 1). Live tool names on 1.0.116:

| Action | Claude model slugs | `gpt-5.4` |
|---|---|---|
| Shell | `bash` | `bash` |
| Read | `view` | `view` |
| Edit | `edit` | `apply_patch` (freeform) |
| Create | `create` | `apply_patch` (freeform) |
| Search contents | `grep` | `rg` |
| Find files | `glob` | `glob` |
| Subagent | `task` | `task` |
| Skill | `skill` | `skill` |

No `ask_user` tool appeared in prompt mode (`-p`) with either slug. Whether the interactive CLI offers it: unverified.

## Testing

```
mise run smoke:copilot
```

The smoke tests run Copilot against the local model stub in `scripts/smoke/support.py` with `COPILOT_OFFLINE=true` and `COPILOT_PROVIDER_BASE_URL`. They need no GitHub login. Recapture fixtures and envelopes with the commands in `fixtures/README.md`.

## Quirks

- `agentStop` also fires when a subagent ends, with extra `agentId`, `agentType`, and `parentAgentId` fields. A stop hook that should act only on the main agent must skip payloads with `agentId` (live).
- `subagentStart`'s `sessionId` is the parent session; the subagent's id is `agentId` (live).
- The Claude-format `SubagentStart` payload mixes cases: camelCase `sessionId`, `transcriptPath`, `agentName` next to snake_case `agent_id`, `agent_type`, `parent_agent_id` (live, scratch run on 2026-12-09; not in the committed fixtures).
- The file-edit tool depends on the model: `edit`/`create` for Claude slugs, `apply_patch` for `gpt-5.4` (live). A file-edit matcher must cover all three.
- Claude-format hooks accept the flat Copilot output: `additionalContext` from `SessionStart`, `permissionDecision: deny` from `PreToolUse`, and `decision: block` from `Stop` all reached the model (live scratch run on 2026-12-09; not in the committed levers). Claude's `hookSpecificOutput` wrapper was not tested.
- An `agentStop` block forces another turn; after 8 consecutive blocks the CLI ends the turn anyway (hooks reference).
- Prompt mode (`-p`) gates repository hooks behind `GITHUB_COPILOT_PROMPT_MODE_REPO_HOOKS` (changelog 1.0.40). Plugin hooks are not gated (live).

## Sources

- Hooks reference, https://docs.github.com/en/copilot/reference/hooks-reference, checked 2026-12-09.
- Using hooks with Copilot CLI, https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/use-hooks, checked 2026-12-09.
- About agent skills, https://docs.github.com/en/copilot/concepts/agents/about-agent-skills, checked 2026-12-09.
- CLI plugin reference, https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-plugin-reference, checked 2026-12-09.
- `changelog.json` bundled in `@github/copilot@1.0.116`, read 2026-12-09.
- Live: `harnesses/copilot/fixtures/capture.py`, 2026-12-09, Copilot CLI 1.0.116, linux-x64.
- Live: `harnesses/copilot/fixtures/envelopes.py`, 2026-12-09, Copilot CLI 1.0.116, linux-x64.
- Live: `mise run smoke:copilot`, 2026-12-09. Personal-instructions and shunt pass. Steer recap fails for `claude-fable-5` (0 recaps, expected 1).
