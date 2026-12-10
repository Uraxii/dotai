# Claude Code hook fixtures

Each `*.json` file here is one real hook stdin payload from Claude Code 2.1.332 on linux-x64, captured on 2026-12-09.

## How they were captured

`capture.py` runs one `claude -p` turn against the model stub in `scripts/smoke/support.py`. A throwaway plugin registers a hook on each event in `EVENTS`. The hook saves its stdin and the shell that ran it. The stub calls `Read`, `Write`, `Edit`, `Bash`, `Grep`, `Glob`, and `Agent` in order, so every tool payload is real. The script then scrubs the payloads and writes one file per entry in `FIXTURES`.

Run it from the repository root:

```bash
python3 -I harnesses/claude/fixtures/capture.py
```

It installs the CLI pinned in `mise.toml` through `support.install_claude`. `DOTAI_SMOKE_CLAUDE_PACKAGE` overrides the package. That install passes only `PATH` and `HOME` to npm, so it times out behind an HTTPS proxy. In that case, install the CLI yourself and pass its `bin` directory:

```bash
npm install --global --prefix "$SCRATCH/npm-claude" --no-audit --no-fund \
  --allow-scripts=@anthropic-ai/claude-code @anthropic-ai/claude-code@2.1.332
DOTAI_CAPTURE_CLAUDE_BIN="$SCRATCH/npm-claude/bin" python3 -I harnesses/claude/fixtures/capture.py
```

The 2026-12-09 run used the second form. The script prints the CLI version, the tool names in the first model request, the shells that ran the hooks, and whether the exec-form hook ran.

## Scrubbing

| Value | Placeholder |
|---|---|
| Temporary run directory | `<scratch>` |
| Claude Code project key (cwd with each non-alphanumeric character replaced by `-`) | `<project-key>` |
| Claude Code temp root (`$TMPDIR/claude-<uid>`) | `<claude-tmp>` |
| UUIDs (`session_id`, `prompt_id`) | `<uuid-N>`, numbered by first appearance |
| Subagent ids | `<agent-id-N>` |
| `duration_ms`, `durationMs` | `0` |

`tool_use_id` values come from the stub (`toolu_capture_N`), so they are already stable.

## Files

| File | Event | Tool | dotai hooks that read it |
|---|---|---|---|
| `session-start.json` | `SessionStart` (`source: startup`) | | codebase-memory, personal-instructions, pstack |
| `user-prompt-submit.json` | `UserPromptSubmit` | | mpocock, steer, pstack |
| `pre-tool-use.read.json` | `PreToolUse` | `Read` | shunt |
| `pre-tool-use.file-edit.write.json` | `PreToolUse` | `Write` | skills, steer, pstack |
| `pre-tool-use.file-edit.edit.json` | `PreToolUse` | `Edit` | skills, steer, pstack |
| `pre-tool-use.shell.json` | `PreToolUse` | `Bash` | shunt, codebase-memory |
| `pre-tool-use.search.grep.json` | `PreToolUse` | `Grep` | codebase-memory |
| `pre-tool-use.search.glob.json` | `PreToolUse` | `Glob` | codebase-memory |
| `post-tool-use.read.json` | `PostToolUse` | `Read` | codebase-memory, pstack |
| `post-tool-use.file-edit.write.json` | `PostToolUse` | `Write` | skills, pstack |
| `post-tool-use.file-edit.edit.json` | `PostToolUse` | `Edit` | skills, pstack |
| `subagent-start.json` | `SubagentStart` | | codebase-memory, personal-instructions |
| `stop.json` | `Stop` (last one in the run) | | steer |
| `session-end.json` | `SessionEnd` | | steer |

No fixture exists for `MultiEdit`, because Claude Code 2.1.332 offers no tool with that name. No fixture exists for `PowerShell`, because that tool is opt-in on Linux and the run did not enable it.
