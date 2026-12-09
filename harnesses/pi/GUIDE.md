# Pi

## Summary

Tier `extension`. CLI package `npm:@earendil-works/pi-coding-agent`, binary `pi`, needs Node.js 22.19.0 or later. This repository pins no Pi version. The profile records 1.8.0, the npm `latest` on 2026-12-09 and the version of the live run.

## Install

No README section installs dotai on Pi today. The verified path is a local checkout:

```
pi install <checkout>/plugins/<plugin>
```

This writes the package to `~/.pi/agent/settings.json`. Add `--local` to write `.pi/settings.json` instead. A local path is loaded in place, not copied.

For pstack, `pi install` loads the skills but not the extension (see Quirks). To load the extension, add it per run:

```
pi -e <checkout>/plugins/pstack/pi/index.ts
```

Remote sources (`npm:`, `git:`) are not verified for dotai.

## Skills

Pi reads skills from:

- a package's `skills/` directory, or the paths in its `package.json` `pi.skills` key;
- `~/.pi/agent/skills/` and `~/.agents/skills/` for the user;
- `.pi/skills/` and `.agents/skills/` for the project. Pi searches `.agents/skills/` from the working directory up to the repository root.

Pi does not read `.claude/skills/`.

Frontmatter that Pi honors: `name`, `description`, and `disable-model-invocation`. Pi does not load a skill that has no `description`. Pi parses `allowed-tools` but ignores it. Pi does not warn when `name` differs from the directory name. Pi puts each skill's name, description, and path in the system prompt. The model reads the full `SKILL.md` when a task matches. `/skill:<name>` forces a skill to load.

## Hooks

Not supported as command hooks. Pi has no hooks manifest, no stdin payload, no output envelope, and no exit-code contract. The hook surface is the extension API. An extension is a TypeScript or JavaScript module that Pi loads in process and calls with `pi.on(<event>, handler)`.

The pstack extension (`plugins/pstack/pi/index.ts`) uses these events:

| Event | pstack use |
|---|---|
| `session_start` | Restore agent records; reset one-shot state |
| `session_shutdown` | Stop agents, wakeups, and one-shot holds |
| `before_agent_start` | Add the mandate, the model sheet, and the `pi-tools.md` pointer to the system prompt |
| `agent_start`, `agent_settled` | Arm and fire `schedule_wakeup` |
| `agent_before_settle` | Hold print and JSON mode open while background agents run |
| `tool_call` | Block long `sleep` while a background agent runs |
| `tool_result` | Add a note when a file matches a skill's `paths:` globs |

A `tool_call` handler blocks a call by returning `{ block: true, reason }`. A `tool_result` handler can replace the result. Pi supplies `@earendil-works/pi-coding-agent` and `typebox` to extensions, so the extension needs no install step.

## Windows

Pi runs no hook commands, so no manifest field selects a Windows shell. Extension code runs in the Pi Node.js process.

The model-facing `bash` tool uses Git Bash on native Windows. Pi checks `shellPath` in settings first, then the Git for Windows locations, then `bash.exe` on `PATH`.

The optional `powershell` tool exists only on native Windows. It starts `pwsh.exe` (PowerShell 7) when found, and falls back to `powershell.exe` (Windows PowerShell 5.1). So Pi can start both `ps-7` and `ps-5.1`, but only as a model tool, not for hooks. Enable it with `defaultTools` in `~/.pi/agent/settings.json`.

Not verified on a Windows host: that the pstack extension loads and runs there.

## Tools

The Pi tool mapping is `plugins/pstack/skills/poteto-mode/references/pi-tools.md`. A generated table does not exist yet.

Default tools are `read`, `bash`, `edit`, and `write`. `grep`, `find`, and `ls` are built in but off by default. The pstack extension adds `agent`, `send_message`, `list_agents`, `stop_agent`, `ask_user_question`, and `schedule_wakeup`.

No equivalent:

- Web search. Use an MCP server that provides it.
- Task list. Keep a `todo.md` checklist.

## Testing

Run the live skills check from the repository root:

```
mise exec npm:@earendil-works/pi-coding-agent@1.8.0 -- bash harnesses/pi/fixtures/skills-load.sh
```

It needs no credentials. It runs Pi offline against a local stub model. See `fixtures/README.md` for the last result.

No Pi smoke test exists under `scripts/smoke/`, and no `mise` task or CI job runs Pi. The extension has no tests in this repository.

## Quirks

- `pi install plugins/pstack` loads the skills but not the extension. Pi finds extensions in a package's `extensions/` directory or its `package.json` `pi.extensions` key. pstack has neither; its extension is in `pi/`. Source: packages doc, and the 2026-12-09 live run.
- `pi -p` reads stdin as part of the prompt when stdin is not a terminal. A script that runs `pi -p` with an open stdin pipe hangs. Redirect stdin from `/dev/null`. Source: cli doc, and the live run.
- Skill names have no plugin prefix. The skill is `poteto-mode`, not `pstack:poteto-mode`. Source: live run system prompt.

## Sources

| Source | Checked |
|---|---|
| https://registry.npmjs.org/@earendil-works/pi-coding-agent | 2026-12-09 |
| https://github.com/earendil-works/pi/blob/v1.8.0/packages/coding-agent/docs/skills.md | 2026-12-09 |
| https://github.com/earendil-works/pi/blob/v1.8.0/packages/coding-agent/docs/packages.md | 2026-12-09 |
| https://github.com/earendil-works/pi/blob/v1.8.0/packages/coding-agent/docs/extensions.md | 2026-12-09 |
| https://github.com/earendil-works/pi/blob/v1.8.0/packages/coding-agent/docs/configuration.md | 2026-12-09 |
| https://github.com/earendil-works/pi/blob/v1.8.0/packages/coding-agent/docs/environment-variables.md | 2026-12-09 |
| https://github.com/earendil-works/pi/blob/v1.8.0/packages/coding-agent/docs/cli.md | 2026-12-09 |
| https://github.com/earendil-works/pi/blob/v1.8.0/packages/coding-agent/docs/windows.md | 2026-12-09 |
| Live run: `fixtures/skills-load.sh`, pi 1.8.0, linux-x64 | 2026-12-09 |
