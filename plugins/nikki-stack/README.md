# nikki-stack

nikki-stack makes a coding agent plan before it edits, prove its work, and ask before it destroys something. It is one plugin of skills, agents, and hooks for Claude Code, Codex, Copilot CLI, and Devin.

You describe the work. The `pipeline` skill picks a workflow and shows you the plan:

```text
Plan: fix-defect, small: about 4 lines in 2 files, no open design choice.
Steps: Explore, Diagnose, Build, Verify, Review, Approve the commit.
Reply "ok" to start, or say what to change.
```

After you confirm, agents do the exploring, building, checking, and reviewing. The agent that reviews is never the one that built. The pipeline stops for you to approve a design or a commit. On Devin Cloud, agents commit and push to the branch of the run first, and you approve the merge or the pull request. One-line changes skip all of this.

## Install

The hooks need Node 22.18 or later on `PATH`.

Claude Code:

```
/plugin marketplace add Uraxii/dotai
/plugin install nikki-stack@Uraxii
```

Codex CLI:

```
codex plugin marketplace add Uraxii/dotai --ref main
codex plugin add nikki-stack@uraxii
```

Copilot CLI:

```
copilot plugin marketplace add Uraxii/dotai
copilot plugin install nikki-stack@Uraxii
```

Devin CLI:

```
devin plugins install Uraxii/dotai#plugins/nikki-stack
```

Some checks need more tools, and do not run without them:

- Python code checks: Python 3.11 or later, and Ruff.
- JavaScript and TypeScript code checks: ESLint, with a config in your project. They find only the rules that your config turns on.
- The README lint in `principle-write-a-readme`: Python 3.11 or later.

## Workflows

| Workflow | Use it when |
|---|---|
| [`add-feature`](skills/pipeline/references/add-feature.md) | A capability does not exist yet. |
| [`change-feature`](skills/pipeline/references/change-feature.md) | A capability works, and you want different behavior. |
| [`fix-defect`](skills/pipeline/references/fix-defect.md) | Something is broken. |
| [`refactor`](skills/pipeline/references/refactor.md) | The structure must improve and the behavior must not change. |
| [`improve-performance`](skills/pipeline/references/improve-performance.md) | Something is slow, and a number can show it. |
| [`build-from-spec`](skills/pipeline/references/build-from-spec.md) | You have a specification that fits one session. |
| [`plan-project`](skills/pipeline/references/plan-project.md) | The work is too large for one session. |
| [`prototype`](skills/pipeline/references/prototype.md) | Throwaway code can answer a design question. |
| [`investigate`](skills/pipeline/references/investigate.md) | You want an answer, not a change. |
| [`author-skill`](skills/pipeline/references/author-skill.md) | The result is a skill, an agent file, or a workflow file. |
| [`pull-request`](skills/pipeline/references/pull-request.md) | You want a pull request. You do the merge. |
| [`resume-work`](skills/pipeline/references/resume-work.md) | You continue from a handoff. |

Each run keeps its request, tasks, decisions, and agent reports in `.ai/pipelines/<run>/`. A run changes code in a separate Git worktree, which stays when the run ends.

To stop and continue in a new session, run the `handoff` skill. It commits the unfinished work to a throwaway branch and pushes that branch, without asking you first.

## Agents

| Agent | Job |
|---|---|
| `explorer` | Finds how the code works now, and what to reuse. |
| `architect` | Makes one design, and lists the alternatives it rejected. |
| `critic` | Challenges the request or the design. |
| `diagnoser` | Reproduces a problem and finds its cause. |
| `programmer` | Writes code and tests. |
| `skill-writer` | Writes skills, agent files, and READMEs. |
| `verifier` | Checks the real product. |
| `reviewer` | Reviews the change. |
| `security-reviewer` | Reviews the change for security problems. |

There is also Zakia, a main agent that starts with `pipeline` and talks in a cute voice. Devin loads her automatically. In Claude Code, add this to your settings:

```json
{ "agent": "nikki-stack:zakia" }
```

Codex and Copilot have no main agent, so load the `pipeline` skill there.

## Hooks

| Hook ID | What it does |
|---|---|
| `bash:destructive-command` | Asks you before commands such as `rm -rf`, `git reset --hard`, or `DROP TABLE`. Codex and Devin block them instead. |
| `bash:skip-git-hooks` | Blocks `--no-verify` and other ways to skip Git hooks. |
| `any:user-rules` | Applies your own rules (see below). |
| `edit:config-protection` | Blocks edits to existing lint and format configs. |
| `edit:markdown-guidance` | Stops the first write to each Markdown file, and asks the agent if the file is necessary. |
| `edit:compact-suggestion` | Suggests that you compact a large context. |
| `edit:code-quality` | Gives the agent the [guidelines](skills/principle-code-quality/guidelines/) for each language it touches, also through the shell. After a write, it gives advice on broken rules. It blocks nothing. |
| `tool:loop-and-scope` | Warns after 5 identical tool calls in a row, or when a session changes more than 20 files. |
| `tool:run-journal` | Logs tool calls to `tools.jsonl`. |

Treat the hooks as a safety net, not a sandbox. If a hook fails, the command still runs. Devin gives no guarantee that it runs plugin hooks.

### Turn hooks off

To turn off single hooks, list their IDs:

```sh
export NIKKI_STACK_DISABLED_HOOKS=edit:markdown-guidance,tool:run-journal
```

To keep only the first three hooks in the table, use the minimal profile:

```sh
export NIKKI_STACK_HOOK_PROFILE=minimal
```

### Add your own rules

Put a file named `hookify.<name>.local.md` in the `.claude/` folder of your project. This one blocks `npm install`:

```markdown
---
name: use-pnpm
event: bash
pattern: \bnpm install\b
action: block
---
This project uses pnpm. Run `pnpm install`.
```

`event` is `bash`, `file`, `prompt`, or `all`. Without `action: block`, the agent gets the message and the command runs.

### The log

`tools.jsonl` is in the folder of the active run, or in `nikki-stack/` in your temporary folder when there is no run. It stays on your machine. The hook hides common secrets, but it can miss some, so read the log before you share it.

## Skills

You run [`pipeline`](skills/pipeline/README.md) and [`handoff`](skills/handoff/README.md) yourself. The agent loads the others when they fit the work. They are not in the Claude Code `/` menu, but you can ask for one by name.

**Tasks**

- [`explore-code`](skills/explore-code/README.md): find how existing code works.
- [`design-a-change`](skills/design-a-change/README.md): design a change before you build it.
- [`review-a-change`](skills/review-a-change/README.md): review for quality, tests, and hidden failures.
- [`review-security`](skills/review-security/README.md): review for security problems.
- [`handoff`](skills/handoff/README.md): save the state for a new session, and push it to a throwaway branch.
- [`principle-write-a-readme`](skills/principle-write-a-readme/README.md): write and lint a README.
- [`principle-write-a-skill`](skills/principle-write-a-skill/README.md): write or review a skill, or build a hook.

**Scope and decisions**

- [`principle-acceptance-criteria`](skills/principle-acceptance-criteria/README.md): define what done means.
- [`principle-smallest-complete-change`](skills/principle-smallest-complete-change/README.md): solve the full task with the least change.
- [`principle-when-to-ask`](skills/principle-when-to-ask/README.md): when to ask you, and when to continue.
- [`principle-pushback-criteria`](skills/principle-pushback-criteria/README.md): when to challenge an idea.
- [`principle-finding-needs-a-case`](skills/principle-finding-needs-a-case/README.md): report a finding only with a concrete case.
- [`principle-feedback-stays-in-the-conversation`](skills/principle-feedback-stays-in-the-conversation/README.md): do not turn a correction into a permanent rule.

**Design and code**

- [`principle-code-quality`](skills/principle-code-quality/README.md): limits, code smells, and language guidelines.
- [`principle-naming`](skills/principle-naming/README.md): names that make sense to a new reader.
- [`principle-foundational-thinking`](skills/principle-foundational-thinking/README.md): get the data structures right first.
- [`principle-model-the-domain`](skills/principle-model-the-domain/README.md): replace scattered conditionals with a structure.
- [`principle-type-system-discipline`](skills/principle-type-system-discipline/README.md): make illegal states impossible to write.
- [`principle-boundary-discipline`](skills/principle-boundary-discipline/README.md): validate at the edges, and trust the inside.
- [`principle-make-operations-idempotent`](skills/principle-make-operations-idempotent/README.md): make retries and restarts safe.
- [`principle-redesign-from-first-principles`](skills/principle-redesign-from-first-principles/README.md): redesign as if a new requirement was always there.

**Debugging and proof**

- [`principle-fix-root-causes`](skills/principle-fix-root-causes/README.md): fix the cause, not the symptom.
- [`principle-attack-the-premise`](skills/principle-attack-the-premise/README.md): question the premise after two failed fixes.
- [`principle-test-first`](skills/principle-test-first/README.md): write a failing test before the code.
- [`principle-test-behavior-not-implementation`](skills/principle-test-behavior-not-implementation/README.md): test what the user of the code sees.
- [`principle-prove-it-works`](skills/principle-prove-it-works/README.md): check the real result before you say done.
- [`principle-explain-the-number`](skills/principle-explain-the-number/README.md): know what a measurement measured.

**Working method**

- [`principle-sequence-verifiable-units`](skills/principle-sequence-verifiable-units/README.md): split work into steps you can check.
- [`principle-build-the-lever`](skills/principle-build-the-lever/README.md): script repeated edits, or work that a reviewer must run again.
- [`principle-guard-the-context-window`](skills/principle-guard-the-context-window/README.md): keep bulk output out of the main session.

## Contributing

Report problems and ask questions in [GitHub issues](https://github.com/Uraxii/dotai/issues). The [repository README](https://github.com/Uraxii/dotai#test) says how to run the tests.

## License

MIT. Parts of this plugin come from other MIT projects. [NOTICE.md](NOTICE.md) lists the sources and their licenses.
