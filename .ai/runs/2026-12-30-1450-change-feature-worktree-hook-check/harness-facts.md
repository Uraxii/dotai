# Harness facts for items 3, 4, and 9

## Claude Code 2.1.358 (tested live)

- `PreToolUse` input of a subagent has `agent_id` and `agent_type`. The main agent has no `agent_id`.
- An agent without `isolation: worktree` gets the main checkout as `cwd` in the hook, also when it works in a worktree by path. `cd` does not stay between its Bash calls.
- That agent can use Write in a worktree made with `git worktree add` (added with `--add-dir`) and in `.ai/runs/<run>/<folder>/` of the main checkout.
- An agent with `isolation: worktree` cannot use Write on the main checkout, also not through a link. For this reason the plan does not use it.
- `systemMessage` of a `PreToolUse` hook: the user sees it when the main agent runs the tool, and the agent does not. From a subagent, the user does not see it.
- To test the plugin of this repository live, use `claude -p ... --plugin-dir plugins/nikki-stack`. The installed plugin is version 0.3.0 without these changes.

Not tested: the exact `agent_type` text for an agent of a plugin, and Write to a worktree outside the project in default permission mode without `--add-dir`.

## Codex (documentation and source)

- `agent_id` and `agent_type` in `PreToolUse`. No worktree or `cwd` for each subagent. `cwd` follows the directory of the command from 0.166.
- No "ask": the adapter changes a confirm into a deny. `systemMessage` is supported. `.git` is read-only in the sandbox.
- `codex exec -C <path>` starts an agent in a directory.

## Copilot CLI (documentation)

- Hook input has `agentId`, `agentType`, `parentAgentId`. The adapter reads `agentId`, and not yet `agentType`.
- `copilot -C <path> -p` starts an agent in a directory. Status lines show in the timeline. An "ask" is denied in autopilot.

## Devin CLI (documentation)

- No agent ID, role, or `cwd` is documented. Only approve or block, and no message to the user.
- `cd <path> && devin -p` starts an agent in a directory. In Devin Cloud, each managed Devin has its own machine.

`mise.toml` has the tasks `smoke:codex`, `smoke:copilot`, and `smoke:devin`. This run did not use them.

## Tested later: the role name in Claude Code 2.1.358

- An agent of a plugin has `agent_type: "nikki-stack:reviewer"` (plugin name, colon, role), and an `agent_id`.
- The main agent can also have an `agent_type` (`nikki-stack:zakia` when it is set as the main agent), but it has no `agent_id`.

## Tested live: write limits for each subagent, Claude Code 2.1.358 on Linux

- The built-in Bash sandbox had one set of write folders for the session. A subagent with `isolation: worktree` could still write in the main checkout and in the other run folders. A `sandbox` field in the agent file had no effect.
- One `PreToolUse` hook that reads `agent_type` and puts the Bash command in `bwrap` with `updatedInput` works. Two agents that ran in one session each wrote only in their own run folder. The kernel applied the limit, so it does not depend on how the command is written.
- A `hooks` field for one agent worked for an agent from `--agents`. It had no effect for agent files of the project in this `-p` test. The cause is not known.
- Not tested: macOS (`sandbox-exec`), the wrapper together with the built-in sandbox, commands that need the network or a temporary folder.

## Documentation: sandbox and write limits (read 2026-12-30)

- Claude Code: "Subagents use the same sandbox." No field for an agent sets write folders. The file tools do not run in the sandbox. A hook of a plugin applies in subagents, and `updatedInput` replaces the tool input. An agent file of a plugin ignores `hooks` and `permissionMode`. Sources: code.claude.com/docs/en/sandboxing.md, hooks.md, plugins/components.md.
- Codex CLI: sandbox with extra `writable_roots`. A difference for each subagent is not documented. Source: learn.chatgpt.com/docs/sandboxing.md.
- Copilot CLI (local): sandbox, the working directory is writable, extra paths with `/sandbox config` or the settings file. A difference for each subagent is not documented. Source: docs.github.com, "understanding local sandboxing".
- Devin CLI: sandbox, writable are the workspace and the granted `Write(...)` scopes. Its file tools run outside the sandbox. Subagents are not mentioned. Source: docs.devin.ai/cli/sandbox.md.
- Not checked: if a hook in Codex, Copilot, or Devin can change the command, as in Claude Code.
