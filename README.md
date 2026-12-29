# dotai

Skills and agents for Claude Code, Codex, GitHub Copilot CLI, Devin, opencode,
and Hermes, written in the open Agent Skills format. Twenty-two plugins live under
`plugins/`, and each one installs on its own. `pstack` carries the shared
machinery: the poteto-mode workflow, the principles, the playbooks, and the
agent files. The other twenty-one each cover one tool or one job. Only
`codex-worker` refers to `pstack` skills and agents, so install it next to
`pstack`.

## Plugins

<!-- dotai:plugins:start -->

| Plugin | What it does |
|---|---|
| `pstack` | If you want to go fast, go deep first. pstack helps you write less, but higher quality code. rigorous agent workflows you can parallelize with confidence. Ported from cursor/plugins/pstack to Claude Code. Original pstack by Lauren Tan (poteto). |
| `artifact` | Explain a code change as a self-contained interactive HTML page. |
| `notion` | Reach Notion from the command line, and publish a code-change explainer as a Notion page. |
| `azure` | Read Azure DevOps projects, repos, pipelines, releases, and work items over the REST API. |
| `llm-wiki` | Keep research findings in a searchable project knowledgebase instead of re-deriving them. |
| `proton` | Read and store secrets in Proton Pass through pass-cli, so none lands in a repo or a shell history. |
| `sandbox` | Give an agent a throwaway podman container with its own clone of the repo, ports, and a virtual display. |
| `codex-worker` | Delegate a code change from Claude Code to an outside Codex CLI worker. |
| `ox-vibesec` | Wire the OX Security VibeSec hooks and its status and login commands through a plugin instead of settings.json. |
| `mpocock` | Matt Pocock's skills for planning, building, and reviewing code: grilling and domain modeling, specs and tickets, TDD, bug diagnosis, code review, wayfinding maps, session handoffs, and more. |
| `skills` | Review and author SKILL.md files, finding and repairing the smells that stop a skill triggering. |
| `readme` | Write, review, and repair README.md files from repository facts, with a lint that checks structure, content, and links. |
| `codebase-memory` | Query a code graph through the codebase-memory-mcp server, skill, and graph-verification agents. |
| `caveman` | Answer in a compressed register that drops filler and keeps every technical fact. |
| `asd-ste100` | Rewrite ambiguous English into ASD-STE100 Simplified Technical English so agents and readers cannot misread it. |
| `gaming` | Install ANR FG frame generation into PC games through OptiScaler, with GPU spoofing and per-game recipes. |
| `nexus-mods` | Manage Nexus Mods with Vortex on Windows. |
| `steer` | Harness hooks that steer agent behaviour, independent of any skill. |
| `nikki-stack` | One unified development harness. This version has the guard hooks, the stage agents, the principle skills, the 12 workflows, and a code-quality hook. |
| `shunt` | Delegate large reads to subagents to save main-agent context. |
| `personal-instructions` | Inject a hand-edited instructions.md at session start and, where the harness has a subagent-start hook, subagent start. |
| `mise` | Set up and change mise in a repository: tools, environment values, tasks, the lockfile, test runs, and CI. |
| `playwright` | Automate browsers with playwright-cli, set up story-gallery component testing, and inspect Playwright trace files. |

<!-- dotai:plugins:end -->

Every plugin keeps its skills in `plugins/<plugin>/skills/<name>/SKILL.md`.
No plugin cites a skill in another plugin, because a reader may have
installed only one of them.

## Layout

| Path      | What                                                    |
|-----------|---------------------------------------------------------|
| `plugins/<plugin>/skills/` | Every skill, `skills/<name>/SKILL.md`. Source of truth. |
| `plugins/pstack/models.json` | Model picks per role and harness. The only copy in the repository. Every skill that picks a model by role ships in `pstack` and points at it by path. A per-harness override sheet in the user's config directory replaces a role for one harness without touching this repo (see the `setup-pstack` skill). |
| `plugins/pstack/agents/` | Claude and Copilot agent files. |
| `scripts/` | `generate-plugin-manifests.py` writes every plugin manifest, both marketplace files, the plugin table above, and the README of every plugin and skill from one list. `run-hook-tests.sh` runs `lint-hook-references.sh`, which checks that every hook manifest names files that exist through the root variable its harness sets, then every plugin hook test and the shunt evals. |
| `themes/` | Editor themes. Source of truth only. Nothing installs them, so copy one into `~/.claude/themes/` yourself. |
| `output-styles/` | Output styles, `output-styles/<name>.md`. Nothing installs them, so copy one into `~/.claude/output-styles/` and select it with `/output-style` yourself. |
| `statusline.sh` | Statusline command: usage bars and tokens per minute. Nothing installs it, so copy it to `~/.claude/statusline.sh` and set `statusLine` yourself. |
| `plugins/mpocock/hooks/` | `handoff-token-flag.sh` warns before context compaction and points the agent at the `handoff` skill, which ships in this same plugin. Plugin installation wires it for Claude Code and Codex. |
| `plugins/ox-vibesec/hooks/` | `ox` runs OX Security's VibeSec hook, `~/.claude/hooks/ox_mind.js`, with the newest node under `~/.ox/node/`. OX's installer puts both there, and this repo does not copy them. `hooks.json` wires it for five Claude Code events. OX's `--status` check looks for that exact path. Plugin installation wires it for Claude Code only. See `plugins/ox-vibesec/README.md`. |
| `plugins/pstack/hooks/` | `session-start.sh` injects the poteto-mode routing mandate at session start, wired by `hooks.json` (Claude Code), `codex-hooks.json` (Codex), and `copilot-hooks.json` (Copilot CLI, which also gets `pre-tool-use.sh`). A `session hook: off` line in the user's `pstack-models.md` sheet turns it off. See [Session-start reminder](#session-start-reminder). Add `.ai/` to the exclude config of your editor, LSP, and any semantic index: `.git/info/exclude` covers git, ripgrep, and fd, but an indexer that keeps its own ignore list walks the worktrees and ends up crawling six figures of files in a repo with a few hundred tracked ones. |
| `plugins/readme/hooks/` | `readme-lint-feedback.py` runs the `write-readme` lint after each edit of a README and adds its FAIL and WARN lines to the agent's context. It never blocks the edit, skips files with a generated marker, and adds a pointer to the skill once per session for each README. `claude-hooks.json` (Claude Code), `codex-hooks.json` (Codex), and `../hooks.json` (Copilot CLI) wire it. It needs Python 3.11 or later, and adds nothing without it. On Windows, `readme-lint-feedback.cmd` finds the Python. |
| `plugins/steer/hooks/` | `opus_5_reduce_output.sh` is a Claude Code `Stop` hook that asks for a plain-English recap at the end of a turn on Opus 5 or Fable 5 that changed something. A turn that mutated nothing has nothing to recap, so it ends silently. Spawning a subagent counts as a mutation, because a delegate's own edits never reach this transcript. `block_markdown_edits.sh` is a Claude Code `PreToolUse` hook that denies `Write`, `Edit` and `MultiEdit` on `.md`, `.markdown` and `.mdx` files unless the file is inside the project's `.ai/` scratch folder (`<git top level>/.ai/`, so a worktree's own `.ai/` counts), is a plan file an agent harness writes (Claude Code's `$CLAUDE_CONFIG_DIR/plans/`, default `~/.claude/plans/`; Copilot CLI's `$COPILOT_HOME/session-state/<id>/plan.md`, default under `~/.copilot/`; Hermes' `<git top level>/.hermes/plans/`), or the user's latest prompt names the file or says "markdown" or ".md". A short "yes" or "go ahead" also unlocks, when the assistant's last message before it names the file. Inside a subagent the user's prompt in the main session still decides. Plugin installation wires both on Claude Code. On Devin, steer reminds the agent to ask before editing Markdown. It does not block edits or request a recap without a transcript. |

Codex and Copilot CLI also run Steer's recap hook at turn end. On these two
harnesses the hook defaults to Opus 5 or Fable turns that changed something.

## Test

Install [mise](https://mise.jdx.dev/) and use a shell with Bash, Git, awk, and
standard Unix utilities. The CI runners use Ubuntu 24.04.

```sh
mise trust
mise install
mise run ci
mise run smoke:claude
mise run smoke:codex
mise run smoke:copilot
```

`ci` runs the hook tests, Shunt evals, manifest check, and workflow lint.
You can also run `test`, `check:manifests`, `lint:hooks`, and `lint:workflows`
individually. The smoke tasks install pinned CLIs through mise. They use a
temporary home and workspace and a model stub on loopback. They check Shunt's
large-read denial, Personal Instructions, and Steer's one-time recap on an
Opus 5 or Fable mutation, with read-only and other-model controls. Claude also
checks first-tool Markdown writes. If Copilot starts `agentStop` before saving
its transcript, the probe skips the live recap assertion and replays the
recorded event against the saved transcript.

Each smoke test has its own file in `scripts/smoke/`. The mise tasks discover
the files for each CLI with Python's `unittest` runner. To run one test, pass
its file to Python with that CLI on your path. For example:

```sh
mise exec npm:@openai/codex@0.172.0 -- python3 scripts/smoke/test_codex_shunt_large_read.py -v
```

`mise run smoke:devin` runs only locally and skips unless
`DEVIN_SMOKE_CREDENTIALS_FILE` is set.
To opt in, install the [Devin CLI](https://docs.devin.ai/cli/reference/commands.md),
run `devin auth login`, and set the variable to the path of the resulting
[`credentials.toml`](https://docs.devin.ai/cli/enterprise/devin-auth.md#credentials-file-location).
Keep that file outside the checkout and do not share or commit it. The task
copies it into a temporary home, installs the plugins with `--local`, and
runs a live headless prompt. GitHub Actions runs the checks and the Claude,
Codex, and Copilot smoke tests on pull requests and pushes to `develop` or
`main`. The workflow uses no model credentials and does not publish plugins.

## Install

Every plugin installs the same way. Replace `<plugin>` with a name from the
table above.

Claude Code:

```
/plugin marketplace add Uraxii/dotai
/plugin install <plugin>@Uraxii
```

Codex CLI:

```
codex plugin marketplace add Uraxii/dotai --ref main
codex plugin add <plugin>@uraxii
```

In the Codex app, open `/plugins`, add `Uraxii/dotai` as a marketplace, then
install the plugins you want.

Copilot CLI:

```
copilot plugin marketplace add Uraxii/dotai
copilot plugin install <plugin>@Uraxii
```

Devin supports native setup for `shunt`, `steer`, and `personal-instructions`.
Install each plugin separately in Customize with the source
`Uraxii/dotai#plugins/<plugin>`, or use the CLI:

```
devin plugins install Uraxii/dotai#plugins/<plugin>
```

Cursor and the other targets skills.sh lists:

```
npx skills@latest add Uraxii/dotai/plugins/<plugin>
```

Hermes: `hermes skills tap add Uraxii/dotai/plugins/<plugin>`.

opencode: clone the repo and point `~/.config/opencode/skills` at
`plugins/<plugin>/skills/`.

Claude Code and Copilot CLI read the agent files in `plugins/pstack/agents/`
from the `pstack` plugin. opencode and Hermes use their native delegation
with dotai roles carried in scoped briefs. This repo no longer ships Codex
agent files, so a spawner on Codex reads the role preferences in
`plugins/pstack/models.json` instead. The skills.sh and opencode targets read
`plugins/<plugin>/skills/` only.

`plugins/pstack/models.json` is the only copy of the model picks. No skill
repeats it. Every skill that picks a model by role ships in `pstack`, and
each one points at the file by path and tells the reader to resolve it two
directories up from the skill's own directory, so a spawner working outside
this repo still finds it. A per-harness override sheet in the user's own config
directory can replace a role for one harness without touching this repo (see
the `setup-pstack` skill).

After changing the plugin list in `scripts/generate-plugin-manifests.py`,
rerun it and commit what it writes:

```
python3 scripts/generate-plugin-manifests.py
```

Harness prefs (`CLAUDE.md`, `AGENTS.md`, `settings.json`, secrets) are not
tracked here.

## Session-start reminder

The `pstack` plugin injects the "load `poteto-mode`" mandate at session start through `plugins/pstack/hooks/session-start.sh`. Each harness has its own hooks file, and each passes its name to the script.

| Harness | Hooks file | Event |
|---|---|---|
| Claude Code | `plugins/pstack/hooks/hooks.json` | `SessionStart` (`startup\|resume\|clear\|compact`) |
| Codex | `plugins/pstack/hooks/codex-hooks.json` | `SessionStart` (same matcher; Windows runs `session-start.ps1`) |
| Copilot CLI | `plugins/pstack/hooks/copilot-hooks.json` | `sessionStart` (same matcher), plus a `PreToolUse` hook, `pre-tool-use.sh` |
| Pi | `plugins/pstack/pi/` (extension) | Adds the mandate to the system prompt at every agent start |

Plugin installation wires the hooks. Codex asks the user to trust plugin hooks through `/hooks` first. Setting `session hook: off` in the harness's `pstack-models.md` sheet (see `setup-pstack`) stops injection on every harness above.

opencode, Hermes, Gemini CLI, and the other skills.sh targets read the skills only. They get no session-start reminder from this repo, so load `poteto-mode` by hand there.
