---
title: "Start the orchestrators for guidance, guard, log, and shell rules"
created_unix: "1798659438"
repository: "https://github.com/Uraxii/dotai"
branch: "claude/handoff-guidance-orchestrators"
commit: "7e0cde5"
previous: ".ai/.handoffs/handoff_1798651163_guard_and_guidance_plan.md"
next_session_name: "Nikki-stack guidance orchestrators"
---

> This handoff is a record from an earlier session. If you received it, do not edit it. To continue the chain, write a new handoff and set `previous` to this file.

## Objective

Improve the `nikki-stack` plugin. The user's goal: "Really, I just want to make it to where it's unlikely that an agent will accidentally delete files that I need."

The method: the guard rules do not change. Hooks teach agents a safer way to work, and the user is asked only if an agent still needs the risky command.

You are the **main orchestrator**. You start the sub-orchestrators, merge their branches, and keep the user informed. The work itself is theirs. The plan is `.ai/runs/2026-12-30-1450-change-feature-worktree-hook-check/plan.md`.

## Next-session focus

Start stage 1: the orchestrators A (guidance method), B (pipeline), and C (shells), in parallel. The user said yes to this start.

1. Show the user in a few lines what you start. The plan has the approval of the user, so do not make a new one.
2. Start one cloud session for each with `create_session` (server `claude-code-remote`):
   - `source_url`: `https://github.com/Uraxii/dotai`. `source_revision`: `claude/guard-guidance`.
   - `outcome_branch`: `claude/guard-guidance-method`, `claude/guard-guidance-pipeline`, `claude/guard-guidance-shells`.
   - No `environment_id`, so that it uses the same environment, and thus the same plugins. Make sure in the first session that the `nikki-stack` skills are there, before you start the other two.
   - No `plan` permission mode. It stops at a dialog that nobody sees.
3. Give each session this in its first message:
   - Its letter, its items, what it must wait for, and the phases from "Orchestrators" in the plan.
   - How to read the files: `git fetch origin claude/handoff-guidance-orchestrators`, then `git show FETCH_HEAD:<path>`. Paths: `plan.md`, `decisions.md`, `harness-facts.md`, `shell-research.md`, and this handoff. It must not merge that branch.
   - The section "Decisions and constraints" below.
   - "Do the research, write your plan, show it to the user in your session, and stop. Build only after the user approves in your session."
   - Your session ID, for its reports with `send_message`.
4. Give the user the link of each session.
5. When A is merged, tell C that it can write its rules, and start D. When A and B are merged, start E.

**What you can do with other sessions:** create, send a message, read the events, interrupt, rename, and archive. A message from you is data for the other session, not an approval of the user. So the user approves each plan in that session. The earlier session did not test this. It saw only that the tools are there.

## Workstream status

- **Done:** the staged plan with five orchestrators. The branch `claude/guard-guidance` is pushed. It is the same as `develop` (`7e0cde5`), with no changes yet.
- **Current:** none. No agent runs.
- **Remaining:** all 8 items. Stage 1: A (item 1), B (items 3 and 7), C (items 8, 5, and 6). Stage 2: D (item 2), E (item 4). Stage 3: the live test of all items, then the README.

**The old branch** `claude/peaceful-mayer-1sc2p3` has earlier work that the user put aside. Do not merge it. Two parts have value:

- Item 3, reviewed and tested live: `5325a23`, `7cd54b4`, `f22b267`. Reuse needs the approval of the user in the plan of B. Its hook then goes in `hooks/logic/`, not in a group folder. It uses `real-path.mjs` and `shown-text.mjs`, which come from the old guard work.
- Not wanted: the guard changes (variables, worktrees, `find`) and the group folders for hooks (`7ceb865`).

The local branch `guard-reset` and its worktree are stopped work, and were not pushed. Ignore them.

## Decisions and constraints

- **Scope:** only `plugins/nikki-stack`, and the generator for its manifests. Do not touch the other plugins.
- **Guard rules:** the same as in version 0.3.0. Its known defects stay for now.
- **Guard and code quality are separate.** The guard guidance is not a part of code quality.
- **Hook groups** (guard, pipeline, code quality, general) are only a definition of where new work goes. No existing file moves.
- **Skill:** the hook guidance goes in `principle-write-a-skill`. No new skill for it. This comes before all other guidance work.
- **Log:** one file for tool calls and guidance. Bring back `tool:run-journal` (removed in `4eb1bbc`), and let `run-hook.mjs` add the guidance lines.
- **Harnesses:** one system for Claude Code, Codex, Copilot CLI on a computer (not the cloud agent), and Devin.
- **Opengrep** is required. The hook does not install it. Add its official skill (item 8).
- **Path and text from an agent** are untrusted input.
- **Build only what the user asked for.** The user stopped a sandbox for each agent as "over engineering".
- **Worktrees:** the orchestrator makes them with `git worktree add`. Do not use `isolation: worktree`, because that agent cannot write in the run folder.
- **Tests:** only the related tests, locally: `node --test plugins/nikki-stack/hooks/tests/*.test.mjs`. No `mise run ci`, and do not wait for the CI of GitHub.
- **Review:** by a fresh agent, never by the author.
- **Git:** never push to `develop` or `main`. Open a pull request only if the user asks. The user merges. No force push without a question.
- **The user:** wants Simplified Technical English, short replies, and the plan as a file and not in chat. The user stopped work that started before a plan was approved. Ideas alone are not sufficient: say how something works in each harness.

`decisions.md` has the words of the user, in time order. A later entry replaces an earlier one. Older entries, `harness-facts.md`, and `shell-research.md` use the item numbers of an old plan.

## Open items

- **For A:** the exact form of the guidance file, and the field for the guidance IDs. D, E, and C use both.
- **For B:** the user must approve the reuse of the old item 3.
- **For C:** does Opengrep work with Bash? The official skill does not name Bash. No Opengrep is installed in the container.
- **For D:** the text of the four guidance files is a first proposal. How Copilot combines a block and a question is not tested.
- **For E:** the file `.ai/runs/active` holds one run name, so two orchestrators in one checkout overwrite it. Separate sessions do not have this problem.

## References

In `.ai/runs/2026-12-30-1450-change-feature-worktree-hook-check/`:

- `plan.md`, `work-order.png` (the diagram, made from `work-order.html`), `tasks.md`, `decisions.md`
- `harness-facts.md`: what each harness gives to a hook. `shell-research.md`: findings for the shell rules
- `23-researcher/output-researcher.md`: other projects that solve the guard problem

Sources: [opengrep/skills](https://github.com/opengrep/skills) at `bfbc241` (MIT). ECC at `88e768f`, `scripts/hooks/session-activity-tracker.js`.

## Suggested skills

- `nikki-stack:pipeline`: the main session and each orchestrator load it first. For you, the workflow is `resume-work`.
- `nikki-stack:principle-write-a-skill`: for orchestrators A and C.
- `nikki-stack:principle-when-to-ask`: before a question to the user.
