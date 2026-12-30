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
