# Plan: guidance, guard, and shell rules for nikki-stack

- **Branch:** `claude/guard-guidance`, from `develop`. It has the merged work of B (`2474852`)
- **Old branch:** `claude/peaceful-mayer-1sc2p3` stays on GitHub. Do not merge it
- **Scope:** `plugins/nikki-stack` only
- **This plan** stages the work. It does not have the details. Each orchestrator does its own research and makes its own plan
- **Tests:** only the related tests, locally. No full CI
- **Start:** a stage starts only after the user says so

## Orchestrators

| | Orchestrator | Items | Starts | Must wait for |
|---|---|---|---|---|
| A | Guidance method | 1. Hook guidance in the skill that writes skills | Stage 1 | Nothing |
| B | Pipeline | 3. Each agent writes only in its own folder. 7. Code changes occur in a worktree | Stage 1 | Nothing |
| C | Shell research | Research for 5 and 6: which shell smells need guidance, with recommendations. It builds nothing | Stage 1 | Nothing |
| D | Guard | 2. Guidance files for the guard | Stage 2 | A: the method |
| E | Log | 4. One log for tool calls and guidance | Stage 2 | A: the field for the guidance IDs. B: the agent role, and the same hook files |
| F | Code quality | Builds 5. Shell rules. 6. Guidelines for script tasks | Stage 2 | C: the final selection of the user. A: merged, because A changes `rule-files.mjs`, `runners.mjs`, and `edit-code-quality.mjs` |
| | Main orchestrator | Live test of all items, then the README | Stage 3 | All |

The diagram is in `work-order.png`.

**The main orchestrator** (this session) starts the others, gives them their items, merges their branches one at a time, and tells them when something that they need is merged. It makes no product change.

**Each orchestrator** is its own cloud session with the pipeline skill, because an agent inside this session cannot start agents. It does these phases:

1. Research: how it works now, and what is still unknown.
2. Plan: its own steps, agents, and open questions. Then it stops.
3. The user approves the plan in that session. A message from this session is not an approval.
4. Build, with tests first, and agents in parallel where the files are different.
5. Review by a different agent.
6. Push its own branch, and report to the main orchestrator.

**Inputs:** the plan, the decisions, and the facts are on the branch `claude/handoff-guidance-orchestrators`. An orchestrator reads them there with `git show origin/claude/handoff-guidance-orchestrators:<path>`. It does not merge that branch.

**Branches:** each orchestrator starts from `claude/guard-guidance` and pushes `claude/guard-guidance-<name>`. The user merges the result into `develop`.

## Where a new hook or rule goes

This is a definition only. It changes no existing hook or file.

| Group | A new hook or rule belongs here if it |
|---|---|
| Guard | Stops a dangerous action, in each session |
| Pipeline | Needs a run and the role of the agent |
| Code quality | Says how to write code and commands |
| General | Helps in each session, and fits no other group |

`principle-write-a-skill` gets this table in item 1, so that an agent that adds a hook can find it.

## 1. Hook guidance in the skill that writes skills

The skill `principle-write-a-skill` already says when to use a hook. It does not say how to build one. Add that. Make no new skill.

- A new reference file, `references/hook-guidance.md`. The section "Text, CLI tool, or hook" says when to read it.
- **Which type:** guidance that adds text, guidance that blocks the first time, or a block that asks the user.
- **Where it goes:** the table above.
- **The guidance file:** a template with metadata such as `id` and `enabled`, and how to write the text: name the safer method, and say what to do if the agent still needs the action.
- **How to deliver it:** which event, one time for each agent and session, the field with the guidance IDs for the log, and what occurs when a file is missing.
- **The harnesses:** what Claude Code, Codex, Copilot, and Devin can do, and the fallback. The facts are in `harness-facts.md`.
- **Node and the harness adapter:** hooks are written in Node. The logic is written one time, and an adapter translates it for each harness. The skill has a template for the adapter.
- **Good and bad examples.** The code-quality rules and the Markdown guidance exist now, so they are the first examples.
- The step **Write** in the workflow `author-skill` names the file for work on hook guidance.

Done when: an agent that has only this skill writes a correct guidance file for the guard. Item 2 is that test. If item 2 or 4 changes the method, that orchestrator corrects the skill too.

### Contract of A for D, E, and F

Reported by A at 21:41 UTC. The names are final, the code is not merged yet.

- **Guidance file:** one Markdown file for each guidance. Keys: `id`, `severity` (`warn` or `block`), `enabled`, `detectors` (list of `checker:code`, can be empty). Optional: `languages`, `paths`, `exclude`, `pattern`. The file name is the ID with `-` for each `.`. The code-quality files stay in their skill.
- **Checkers:** `ruff`, `eslint`, `shellcheck`, `code_quality`, `text`, `opengrep`, `command`. A hit `checker:code` leads to the guidance file that lists it.
- **D:** `stopThenAsk(event, name, rules, commandHits)` in `hooks/give-guidance.mjs`. A command hit is `{ detector, effect }`. It stops one time for each session, agent, and guidance file, and then asks. It asks immediately if the file is missing, broken, or off. Wrap `run` in `askIfFails`.
- **E:** `guidanceIds`, which the harness does not get. E adds the Copilot agent ID to the adapter. A does not change the adapter.
- **F:** `warn` files in the code-quality guidelines. F also changes `SHEBANG_LANGUAGES` in `rule-files.mjs`. The contract says `languages: shell`, but the decision is one language for each shell (`bash`, `powershell`, `zsh`, `fish`, `xonsh`). The build notes of C apply.

## 2. Guidance files for the guard

Goal: an agent learns the safer method when it uses a risky command. The user is asked only if the agent still needs the command.

- **The rules do not change.** The guard stops the same commands as the original.
- **First time:** the guard blocks the command and gives the guidance for that type of command.
- **The same command again,** from the same agent in the same session: the guard asks the user, as in the original. Codex and Devin cannot ask, so the guard blocks, and the agent must ask the user.
- **The files** are in `hooks/guidance/<hook ID with ->/`, with the metadata of the contract below. They are not a part of code quality.
- **A file that is off, missing, or broken:** the guard asks the user immediately. The command never passes because of a file.

| File | Commands | Guidance (first proposal) |
|---|---|---|
| `guard-delete-files` | `rm -rf`, `git rm` | Use a new folder name in your run folder. Run the build or `npm ci` again. Leave temporary files, and name them in your report |
| `guard-discard-changes` | `git restore`, `git checkout -- <file>`, `git reset --hard`, `git clean`, `git switch` that discards changes | Edit the file back. Use `git stash push`. Use `git show` or `git worktree add` for an older version |
| `guard-rewrite-history` | `git commit --amend`, forced push, `git reflog expire`, `git update-ref -d` | Make a new commit, or use `git revert` |
| `guard-delete-saved-work` | `git branch -D`, `git stash drop` or `clear` | Use `git branch -d`. Leave the stash |

Done when: in Claude Code, the first `rm -rf` gives the guidance with no question, the second asks the user, and a guidance file can be turned off.

## 3. Each agent writes only in its own folder

> Reported by B: the user changed this item in the session of B. No hook: all agents get write permission, and the brief names the folder and the worktree of each agent. The run directory becomes `.ai/pipelines/`, and a Node script makes the run name, the directories, and the worktree. The design waits for approval there. It replaces the text below where it is different.

- Each agent writes only in its folder in `.ai/runs/<run>/`, such as `05-reviewer/`.
- The programmer and the skill writer can also change product files.
- The read-only roles, such as the reviewer, get the Write tool for their folder.
- The hook goes in `hooks/logic/`.
- The old branch has a version that was reviewed and tested live (`5325a23`, `7cd54b4`, `f22b267`). Use it again if the user agrees.

Done when: a write outside the folder is blocked, and the message names the correct folder.

Limits: this checks the file tools, not Bash commands. Devin gives no role to the hook, and neither does the way that the pipeline starts agents in Codex.

## 4. One log for tool calls and guidance

Goal: the user can see when an agent got guidance, and which guidance. The tool calls are in the same file.

- **Bring back `tool:run-journal`** (removed in `4eb1bbc`). It writes one line for each tool call, with the time, the session, the tool, the target, and the result. It hides passwords and tokens.
- **Add the guidance.** `run-hook.mjs` starts each hook, so it writes the guidance line. Thus one place covers all hooks and all harnesses. The log hook cannot do this, because it runs after a tool call, and a blocked call never gets there.
- Each hook returns the IDs of its guidance in the array `guidanceIds`. Read it in `run-hook.mjs` directly after `hook.run(event)`. For a present hook with its text in the code, log the hook ID.
- E adds the agent ID and role to `harness-adapters.mjs` itself, because B adds no hook (reported by B, its design is not approved yet). The active run is then in `.ai/pipelines/active`.
- Each line also gets the agent ID and role. They are empty if the harness does not give them.
- A guidance line has the hook, the guidance IDs, and if the guidance blocked the action. It has no command and no file text.
- The file is `tools.jsonl` in the folder of the active run. With no run, it is in the temporary folder where the hooks keep their state.
- If the log cannot be written, the hooks work as usual.

Done when: after a test with one main agent and one subagent, the log shows the tool calls and the guidance of each of them.

Not used: the log of ECC itself (`session-activity-tracker.js`). It has 787 lines, runs Git, saves parts of the tool output, and writes for Claude Code only. It has no agent ID and no guidance.

## 5. Shell rules

- 24 rules, selected by the user: 9 for Bash and sh, 6 for PowerShell, 8 for zsh, fish, and xonsh, and 1 for all shells. The text is in part 1 of `shell-guideline-inventory.md` on the branch `claude/guard-guidance-shells`.
- Only script files that an agent creates or changes. Not the commands that an agent runs in its shell tool.
- **Newer decision:** each shell gets its own guidelines with examples that work: Bash with sh, zsh, PowerShell, fish, and xonsh. No guideline is shared. No existing rule file changes. Do not use the present inventory: C writes it again.
- The text is clear and direct. The hook can use the block command to send guidance, but it is not a gate.
- They are a part of code quality. The present hook finds the shell from the file name, the file type, or the first line, and gives the rules one time.
- Guidance only. No block, no linter, and no Opengrep.

Done when: an agent that creates a script in one of these shells gets the rules for that shell one time.

## 6. Guidelines for script tasks

- No reference files. Each task becomes its own guideline, and the hook gives it by file type, the same as the rules in item 5.
- 8 guidelines, accepted by the user. The user also accepted the 43 candidates with their corrections, and wants a dry run in scripts and guidelines for style. C makes the final inventory.
- A script can delete its own temporary folder, but C tests this first. `set -e` is not required.
- The 8 guidelines are in part 2 of `shell-guideline-inventory.md` on the branch `claude/guard-guidance-shells`.

Done when: an agent that creates a script gets these guidelines one time, and each example that can run here is tested.

## 7. Code changes occur in a worktree

- An agent that changes files in a Git repository works in a worktree. The rule depends on the work, not on the role. Other agents need no worktree.
- The orchestrator makes the worktree with `git worktree add`, and gives its path to the agent. This is the same in all harnesses.
- Each agent writes its report directly to its own folder in the run directory.

Done when: a programmer changes code in a worktree, and writes its report to its run folder.

## 8. Removed: the official Opengrep skill

The user removed Opengrep from this work: the checks, the check at session start, and the skill.

## Decided: not part of this work

- The defects of the original guard stay as they are for now. Example: a line such as `rm -rf /x; git constructor` makes the check fail, and the delete passes.
