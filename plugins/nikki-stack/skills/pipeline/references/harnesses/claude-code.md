# Claude Code

- Task list: `TaskCreate` and `TaskUpdate`, or `TodoWrite`.
- Start an agent: `Agent`.
- Start a child cloud session: `create_session`, with `source_url` set to `https://github.com/Uraxii/Claude-Cloud`. The setup script needs that checkout to install the plugins. In the first message, tell the child session to attach its work repository with `add_repo` and `access: push`.
