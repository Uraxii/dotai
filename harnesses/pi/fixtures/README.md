# Pi fixtures

Pi has no command hooks, so there are no stdin payload fixtures. Its hook surface is the extension API, which runs in process. This folder holds one live check instead.

## Skills load (live run, 2026-12-09)

Command, from the repository root:

```
mise exec npm:@earendil-works/pi-coding-agent@1.8.0 -- bash harnesses/pi/fixtures/skills-load.sh
```

The script makes a throwaway `HOME` and `PI_CODING_AGENT_DIR`, starts a local OpenAI-compatible stub, runs `pi install plugins/pstack`, then runs `pi --offline --no-session -p` twice. It reads the request the stub received and checks the system prompt. It needs no credentials and no network after the npm install.

Result on linux-x64, pi 1.8.0:

| Run | Skills in prompt | `SKILL.md` dirs | Extension tools | Extension loaded |
|---|---|---|---|---|
| `pi install plugins/pstack` only | 61 | 61 | none | no |
| same, plus `-e plugins/pstack/pi/index.ts` | 61 | 61 | `agent`, `send_message`, `list_agents`, `stop_agent`, `ask_user_question`, `schedule_wakeup` | yes |

`pi install` finds the skills through the conventional `skills/` directory. It does not find the extension, because `plugins/pstack` has no `package.json` with a `pi.extensions` key and no `extensions/` directory.

The script asserts the skill count only. It prints `extension_loaded` for each run and does not fail on it.

Not run: a Windows host, and any remote install source (`npm:` or `git:`).
