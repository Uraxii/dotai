---
title: "Guidance orchestrators: A, B, and C are merged, the guard and the log are next"
created_unix: "1798678315"
repository: "https://github.com/Uraxii/dotai"
branch: "claude/handoff-guidance-orchestrators"
commit: "991983b"
previous: ".ai/.handoffs/handoff_1798666218_orchestrators_checkpoint.md"
next_session_name: "Nikki-stack guard and log"
---

> This handoff is a record from an earlier session. If you received it, do not edit it. To continue the chain, write a new handoff and set `previous` to this file.

## Objective

Improve the `nikki-stack` plugin. The user's goal: "Really, I just want to make it to where it's unlikely that an agent will accidentally delete files that I need."

The method: the guard rules do not change. Hooks teach agents a safer way to work, and the user is asked only if an agent still needs the risky command.

You are the **main orchestrator**. You start the sub-orchestrators, merge their work, keep the records, and inform the user. The plan is `.ai/runs/2026-12-30-1450-change-feature-worktree-hook-check/plan.md`.

## Next-session focus

Continue the work with the guard (D) and the log (E).

1. Read the plan, `tasks.md`, and the last 15 lines of `decisions.md`. Then call `ReadNotifications`.
2. **D and E are not started.** I asked the user several times to start them, and there is no answer yet. If the user did not say so in the new session, ask one time: "Do you want me to start D (guard) and E (log), each in a new cloud session?" I recommend both now, at the same time.
3. After a yes, start each one with `create_session`. The parameters and the content of the first messages are below.
4. When D and E are merged, do stage 3: the live test of all items in all four harnesses, then the README.

## Workstream status

| | Orchestrator | State on 2026-12-31, 00:52 UTC |
|---|---|---|
| A | Guidance method (item 1) | Done. Pull request #284, merged as `587d25f` |
| B | Pipeline (items 3 and 7) | Done. Merged as `2474852` |
| C | Shell standards (item 5) | Done. Pull request #285, merged as `be48b5e` |
| D | Guard (item 2) | Not started. Nothing blocks it |
| E | Log (item 4) | Not started. Nothing blocks it |
| F | Not used | C built item 5 |
| | Stage 3: live test, then the README | Waits for D and E |

- `claude/guard-guidance` is at `be48b5e`. On it, 193 of 193 hook tests pass.
- Also done: `skills/pipeline/references/harnesses/claude-code.md` says how to start a child cloud session (`f84861a`). Pull request #22 in `Claude-Cloud` is closed without a merge.
- The sessions of A, B, and C are idle and complete. The user can archive them, and also session_0168pULxVadQbydmExSkFXZk, which was never used.

## Decisions and constraints

All decisions of the user are in `decisions.md`, in time order. A later entry replaces an earlier one. The constraints in `handoff_1798659438_guidance_orchestrators.md` ("Decisions and constraints") still apply, except where they are different from this list:

- **Start:** a stage or an orchestrator starts only after the user says so. The user approves each plan and each commit in the session of that orchestrator. A message from you is not an approval.
- **Pull requests:** the user now asks for a pull request into `claude/guard-guidance` and wants to merge it. Look for open pull requests, and read the notifications again, directly before each merge or push to that branch. I merged #284 before I read that the user wanted to merge it.
- **Existing code-quality rules:** "Do not touch anything in any of the other rules that exist in the skill currently." Also, to A: "Do not update code quality. You are not to touch other skills."
- **Guidance text** is clear and direct, not soft. A hook detects something and sends the correct guidance. It can use the block command to send the text, but guidance is not a gate. The guard is the exception that the plan describes: it stops the first try, then it asks the user.
- **Keep it simple:** the user stopped long and complicated lists. Do not ask about nitpicks.
- **No cleanup:** no orchestrator or agent runs `rm`. They leave files and use new folder names.
- **No linter and no Opengrep** for the shell standards.
- **Node** is the language for hooks. The harness adapter is preferred to separate hooks for each harness.
- **The user** wants Simplified Technical English, short replies, and one clear question at a time.

**How to start D and E:** `create_session` with `source_url` `https://github.com/Uraxii/Claude-Cloud`, no `environment_id`, no `plan` mode, and the tag `nikki-stack-guidance`. The first message tells the session to:

- check for the `nikki-stack` skills, and attach `Uraxii/dotai` with `add_repo` (`access: push`);
- make its branch from `origin/claude/guard-guidance`: `claude/guard-guidance-guard` for D, `claude/guard-guidance-log` for E;
- read the plan, the decisions, and `harness-facts.md` with `git show origin/claude/handoff-guidance-orchestrators:<path>`, and not merge that branch;
- make its own plan, stop, and wait for the approval of the user in its session;
- run no `rm`, change no file of another orchestrator, and report to you with the branch, the commit, and the test results.

**For D:** the section "What A gives to D and E" in the plan names the files to copy and the functions. The guard hook is `hooks/logic/bash-destructive-command.mjs`. Item 2 is also the test of the new skill: an agent with only that skill must write a correct guidance file. After the first block, a different command of the same type asks the user immediately.

**For E:** E changes `run-hook.mjs` and `harness-adapters.mjs`. It adds the agent ID for Copilot and the agent role. The active run is in `.ai/pipelines/active`. Copilot 1.0.116 gives `agentId`, `agentType`, and `parentAgentId` in a subagent. Codex 0.172.0 gives `agent_id` and `agent_type`, but `agent_type` is `default` for a pipeline agent. The present hooks, with code quality, have no `guidanceIds`, so the log shows only their hook ID.

## Open items

- The start of D and E (see above).
- The log cannot show which code-quality rule was given, because the user does not want a change of code quality. I recommended that the user accept this limit, and there is no answer yet.
- Not tested in a live session: B and C in all harnesses, and A in Codex, Copilot, and Devin. Also not tested: Windows, macOS, and Opengrep itself. Stage 3 covers the harnesses.
- The installed plugin version is still 0.3.0 without this work, so this run stays in `.ai/runs/`. With the new version, a run must be renamed to `.ai/pipelines/` to continue.
- The defects of the original guard stay for now. The guard was measured with long commands: 8,000 lines take 0.4 seconds, and the limit is 10 seconds.

## References

- Run folder: `.ai/runs/2026-12-30-1450-change-feature-worktree-hook-check/` with `plan.md`, `tasks.md`, `decisions.md`, and `harness-facts.md`. `work-order.png` shows an old order.
- The new skill parts of A: `plugins/nikki-stack/skills/principle-write-a-skill/references/build-a-hook.md` and `references/hook-checks.md`, on `claude/guard-guidance`.
- Branches: `claude/guard-guidance` is the result and goes to `develop`. This branch and `claude/guard-guidance-shells` have records only, and are not merged.
- Pull requests: https://github.com/Uraxii/dotai/pull/284 and https://github.com/Uraxii/dotai/pull/285.
- Previous handoff: `.ai/.handoffs/handoff_1798666218_orchestrators_checkpoint.md`.

## Suggested skills

- `nikki-stack:pipeline`, with the workflow `resume-work`: load it first.
- `nikki-stack:principle-when-to-ask`: before a question to the user.
- `nikki-stack:principle-prove-it-works`: before you merge the work of an orchestrator.
