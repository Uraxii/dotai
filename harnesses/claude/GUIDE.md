# Claude Code

Facts in this guide come from the docs in Sources (checked 2026-12-09) or from live runs of Claude Code 2.1.332 on linux-x64. The docs describe the current release, which is newer than the pin. Where a fact rests on docs alone, the text says so. Where neither docs nor a run settle it, the text says "unverified".

## Summary

| Item | Value |
|---|---|
| Tier | `agents` |
| CLI package | `npm:@anthropic-ai/claude-code` |
| Pinned version | `2.1.332` (`mise.toml`, task `smoke:claude`) |
| Binary | `claude` |

## Install

```bash
claude plugin marketplace add Uraxii/dotai
claude plugin install <plugin>@Uraxii
```

In a session, the same commands are `/plugin marketplace add Uraxii/dotai` and `/plugin install <plugin>@Uraxii`. `Uraxii` is the `name` in `.claude-plugin/marketplace.json`. `claude -p` cannot run `/plugin`, so scripts use the shell form. For one session without installing, pass `--plugin-dir <plugin>`. The smoke tests do that.

## Skills

| Location | Path |
|---|---|
| Plugin | `<plugin>/skills/<name>/SKILL.md`, invoked as `/<plugin>:<name>`. A `skills` key in `plugin.json` adds directories to this scan. |
| Project | `.claude/skills/<name>/SKILL.md` in the start directory and each parent up to the repository root |
| User | `~/.claude/skills/<name>/SKILL.md` |

Claude Code does not read `.agents/skills/` according to the skills page (docs only).

Frontmatter fields it honors: `name`, `description`, `when_to_use`, `argument-hint`, `arguments`, `disable-model-invocation`, `user-invocable`, `allowed-tools`, `disallowed-tools`, `model`, `effort`, `context`, `agent`, `background`, `hooks`, `paths`, `shell`, `metadata`, `license`, `compatibility`. No field is required. `name` defaults to the directory name. `description` defaults to the first non-empty line of the body. Claude Code ignores an unknown field without an error. Malformed YAML loads the skill with no fields set. All of this is from docs; no live run loaded a skill.

Agents: plugin agents are Markdown files under `agents/`. A plugin `agents` key replaces that scan and takes `.md` file paths only (docs only).

## Hooks

**Manifest.** `hooks/hooks.json` loads by default. A `hooks` key in `.claude-plugin/plugin.json` names more files, and they merge with the default file. dotai plugins point `hooks` at `./hooks/claude-hooks.json`. pstack uses the default `hooks/hooks.json`. A hooks file wraps the event map in a top-level `"hooks"` key. Docs, and live in the smoke run and the capture run.

**Events dotai uses.** `SessionStart`, `SubagentStart`, `UserPromptSubmit`, `PreToolUse`, `PostToolUse`, `Stop`, `SessionEnd`. All seven fired in the capture run. `SessionStart` matchers are `startup`, `resume`, `clear`, `compact`, and `fork` (docs). `claude -p` sends `source: "startup"` (live).

**Matchers.** `*`, `""`, or no matcher matches all. A value of only letters, digits, `_`, `-`, spaces, `,`, and `|` is an exact name or a list of exact names. Any other character makes it an unanchored JavaScript regular expression (docs).

| Role | Matcher | Evidence |
|---|---|---|
| File edit | `Write\|Edit` | Docs and live. No `MultiEdit` tool exists in 2.1.332. |
| Shell | `Bash\|PowerShell` | Docs say to match both. Live on Linux showed only `Bash`. |
| Read | `Read` | Docs and live |
| Search | `Grep\|Glob` | Live. The tools page says both are absent by default on macOS, Linux, and WSL, but the 2.1.332 run against the stub offered both. |
| Subagent | `Agent` | Docs and live |

**Stdin.** Every payload has `session_id`, `transcript_path`, `cwd`, and `hook_event_name`. Tool events add `tool_name`, `tool_input`, `tool_use_id`, `prompt_id`, `permission_mode`, and `effort`. `PostToolUse` adds `tool_response` and `duration_ms`. `SessionStart` adds `source`. `UserPromptSubmit` adds `prompt`. `SubagentStart` adds `agent_id` and `agent_type`, and has no `permission_mode`. `Stop` adds `stop_hook_active`, `last_assistant_message`, `background_tasks`, and `session_crons`. `SessionEnd` adds `reason` (`other` for a `-p` run). See `fixtures/` for one real payload per event (live).

**Output envelopes.**

| Purpose | JSON on stdout | Evidence |
|---|---|---|
| Add context | `{"hookSpecificOutput": {"hookEventName": "<event>", "additionalContext": "..."}}` | Docs; live through `test_claude_personal_instructions` |
| Deny a tool call | `{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "..."}}` | Docs; live through `test_claude_shunt_large_read` and `test_claude_steer_markdown_block` |
| Block a stop | `{"decision": "block", "reason": "..."}` | Docs; live through `test_claude_steer_recap` |
| User notice | `{"systemMessage": "..."}` | Docs only |

**Exit codes.** 0 applies the JSON output. 2 blocks the action on events that can block, and stderr is the message. Any other code is a non-blocking error unless the hook sets `onFailure: "block"` (docs only).

**Timeouts.** A `command` hook defaults to 600 seconds. `UserPromptSubmit` defaults to 30 (docs only).

**Runner.** Shell form (no `args`) runs `sh -c` on macOS and Linux. The capture run saw `$0` = `/bin/sh` (live). Exec form (`command` plus `args`) spawns the executable with no shell. The capture run's exec-form `SessionStart` hook ran (live).

**Variables.** Claude Code substitutes `${CLAUDE_PLUGIN_ROOT}`, `${CLAUDE_PLUGIN_DATA}`, and `${CLAUDE_PROJECT_DIR}` in `command` and `args`, and exports them to the hook process. The capture run saw all three set and `PLUGIN_ROOT` unset (live). `CLAUDE_ENV_FILE` is set only for `SessionStart` (live). Config home is `CLAUDE_CONFIG_DIR`, default `~/.claude` (docs). The run saw transcripts and plugin data under `$HOME/.claude` with the variable unset (live).

## Windows

No Windows run was made. Everything in this section is from the docs.

**Which shell runs hook commands.** It depends on the hook's form and its `shell` field:

| Hook | Runs in |
|---|---|
| Shell form, `shell` unset or `"bash"`, Git Bash installed | Git Bash |
| Shell form, `shell` unset, Git Bash not installed | PowerShell |
| Shell form, `"shell": "powershell"` | PowerShell, whatever `CLAUDE_CODE_USE_POWERSHELL_TOOL` says |
| Exec form (`args` set) | The named executable, no shell. `shell` is ignored. |

So Claude Code does not require Git Bash for hooks. It runs PowerShell for a hook that sets `"shell": "powershell"`, and it falls back to PowerShell when Git Bash is missing. `CLAUDE_CODE_GIT_BASH_PATH` points it at a Git Bash that is not on `PATH`.

**Manifest field for Windows.** Claude Code has no separate Windows command field like Codex's `commandWindows`. The per-hook `shell` field picks the shell for one command string on every OS. `"shell": "powershell"` therefore runs PowerShell on macOS and Linux too, which needs `pwsh` there (unverified for hooks; the tools page states it for the PowerShell tool). A hook that must run bash on Unix and PowerShell on Windows has no single-entry form. Unverified: whether one entry can carry both.

**Which PowerShell.** Exec form can start either one by name: `"command": "powershell.exe"` starts Windows PowerShell 5.1 (`ps-5.1`), and `"command": "pwsh.exe"` starts PowerShell 7 (`ps-7`) when it is installed. The hooks page shows the `powershell.exe` form with `-NoProfile -ExecutionPolicy Bypass -File`. For `"shell": "powershell"`, the hooks page does not name the executable. The tools page says the PowerShell tool picks `pwsh.exe` first and falls back to `powershell.exe`. Unverified: that hooks use the same order.

**Other Windows behavior.**

- Without Git Bash, the `Bash` tool is not registered, and a hook that matches only `Bash` never fires. With Git Bash, the `PowerShell` tool is on by default for claude.ai and Console accounts, and Claude treats it as the primary shell.
- Without Git Bash, any exit code other than 0 or 2 counts as a hook failure, even when stdout holds JSON that does not deny.
- Paths in `tool_input` use backslashes, even under Git Bash.
- Substituted plugin paths use forward slashes (`C:/Users/...`), except in exec form and under PowerShell, where they keep backslashes.
- Exec form needs a real executable. `.cmd` and `.bat` shims cannot be spawned.

## Tools

The generated tool table is not built yet (phase 4). `harness.json` `tools` holds the names: `Bash`, `Read`, `Edit`, `Write`, `Agent`, `AskUserQuestion`, `TaskCreate`. The stub run's first request offered `Agent`, `Bash`, `Edit`, `Glob`, `Grep`, `Read`, `Write`, and others, but not `AskUserQuestion` or `TaskCreate`. The tools page says the task tools ship by default only on some models. `MultiEdit` and `Task` do not exist in 2.1.332.

## Testing

Smoke tests live in `scripts/smoke/test_claude_*.py` and run with `mise run smoke:claude`. They start `claude -p` against the local model stub in `scripts/smoke/support.py`, so they need no credentials and no network after install.

`support.install_claude` gives npm only `PATH` and `HOME`. Behind an HTTPS proxy, every test then errors with an npm timeout. The workaround is to install the pinned CLI to a prefix yourself and run the suite with that `bin` directory first on `PATH` and `DOTAI_SMOKE_CLAUDE_PACKAGE` unset. All five tests passed that way on 2026-12-09.

`fixtures/capture.py` refreshes the fixtures. See `fixtures/README.md`.

## Quirks

- In `-p` mode with the stub, `Agent` launched the subagent in the background (`tool_response.isAsync: true`). The first `Stop` then fired with the subagent still in `background_tasks`. A second `UserPromptSubmit` carried a `<task-notification>` prompt, and a second `Stop` followed. A `Stop` hook can therefore run more than once per user prompt. Source: capture run, 2026-12-09.
- `SessionStart` payloads from `-p` have no `permission_mode` or `prompt_id`. Source: capture run.
- The tools page says `Grep` and `Glob` are absent by default on macOS, Linux, and WSL, yet the pinned CLI offered both to the stub model. The list may depend on the model name. Source: tools page and capture run.
- `CLAUDE_PLUGIN_DATA` for a `--plugin-dir` plugin was `~/.claude/plugins/data/<name>-inline`. Source: capture run.

## Sources

| Source | Checked |
|---|---|
| https://code.claude.com/docs/en/hooks | 2026-12-09 |
| https://code.claude.com/docs/en/tools-reference | 2026-12-09 |
| https://code.claude.com/docs/en/plugins-reference | 2026-12-09 |
| https://code.claude.com/docs/en/discover-plugins | 2026-12-09 |
| https://code.claude.com/docs/en/skills | 2026-12-09 |
| https://code.claude.com/docs/en/env-vars | 2026-12-09 |
| Live: `python3 -I harnesses/claude/fixtures/capture.py`, Claude Code 2.1.332, linux-x64 | 2026-12-09 |
| Live: `python3 -m unittest discover -s scripts/smoke -p 'test_claude_*.py' -v`, Claude Code 2.1.332, linux-x64, 5 tests OK | 2026-12-09 |
