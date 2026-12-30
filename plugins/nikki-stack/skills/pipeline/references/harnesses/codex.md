# Codex

- Task list: `update_plan`.
- Start an agent: `spawn_agent`.
- In Codex, the agents are not agent types. Start a subagent and tell it to read `<plugin directory>/agents/codex/<name>.toml` and follow its `developer_instructions`. Then give the brief. Pass the `model` of that file if `spawn_agent` accepts a model. The plugin directory is `../..` from the directory of this skill.
- Also give the skills directory in each brief: the full path of `..` from the directory of this skill.
- The `worktree` command writes in `.git`. Ask for approval to run it outside the sandbox.
