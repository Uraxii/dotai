---
title: "Checkpoint: guidance orchestrators A and C work, B is merged"
created_unix: "1798666218"
repository: "https://github.com/Uraxii/dotai"
branch: "claude/handoff-guidance-orchestrators"
commit: "2648426"
previous: ".ai/.handoffs/handoff_1798659438_guidance_orchestrators.md"
next_session_name: "Nikki-stack guidance orchestrators"
---

> This handoff is a record from an earlier session. If you received it, do not edit it. To continue the chain, write a new handoff and set `previous` to this file.

## Objective

Improve the `nikki-stack` plugin. The user's goal: "Really, I just want to make it to where it's unlikely that an agent will accidentally delete files that I need."

The method: the guard rules do not change. Hooks teach agents a safer way to work, and the user is asked only if an agent still needs the risky command.

You are the **main orchestrator**. You start the sub-orchestrators, merge their branches, keep the records, and inform the user. You make no product change. The plan is `.ai/runs/2026-12-30-1450-change-feature-worktree-hook-check/plan.md`.

## Next-session focus

The user cleared the context of the main session. The sub-orchestrators did not stop. The user works directly with them in their sessions.

1. Read the plan, `tasks.md`, and the last 20 lines of `decisions.md`. Then call `ReadNotifications`, and look at A and C with `list_sessions` (`children: true`). They can have new results.
2. Tell the user the state in a few lines. Do not ask again for decisions that the user makes in the sessions of A or C.
3. Continue as the results come:
   - **A complete:** check its branch, run the hook tests on a local merge, and push the merge to `claude/guard-guidance`. Then ask the user to start D and E.
   - **C has the final selection:** ask the user to start F.
4. After each report, add the decision to `decisions.md`, correct `plan.md`, commit, and push this branch.

## Workstream status

| | Orchestrator | Session | State at 21:30 UTC, 2026-12-30 |
|---|---|---|---|
| A | Guidance method (item 1) | [session_0168pULu7egm9ktNdmRS6zAH](https://claude.ai/code/session_0168pULu7egm9ktNdmRS6zAH) | Current. An `architect` works on the design, then a `critic` challenges it. The user then approves the design in that session. Nothing is built |
| B | Pipeline (items 3 and 7) | [session_0168pULumocMc3WwMwzCB2e4](https://claude.ai/code/session_0168pULumocMc3WwMwzCB2e4) | Done. `d56736b`, merged into `claude/guard-guidance` as `2474852`. On the merge, 187 hook tests passed |
| C | Shell research (items 5 and 6, no build) | [session_0168pULxgetM7JLof8m7dpUM](https://claude.ai/code/session_0168pULxgetM7JLof8m7dpUM) | Current. 32 guidelines are accepted. The user selects from 31 more candidates |
| D | Guard (item 2) | Not started | Waits for A |
| E | Log (item 4) | Not started | Waits for A |
| F | Code quality (builds items 5 and 6) | Not started | Waits for the final selection in C, and for the "start" of the user |

- **Remaining after that:** stage 3, the live test of all items in all four harnesses, then the README.
- **Not used:** session_0168pULxVadQbydmExSkFXZk, the first A session without plugins. The user can archive it.
- **Other work, open:** [pull request #22](https://github.com/Uraxii/Claude-Cloud/pull/22) in `Claude-Cloud`, to `develop`. It adds the section "Create a child cloud session" to `AGENTS.md`. The user merges it. The user did not ask to watch it.

**Changes against the first plan:**

- C does research only. F is new and builds the shell guidelines.
- Opengrep, its official skill (item 8), and all linters for shell files are out of the work of F.
- There are no reference files. Each script task is its own guideline.
- B has no hook. The brief names the folder and the worktree of each agent, and the user accepts the risk.

## Decisions and constraints

All decisions of the user are in `decisions.md`, in time order. A later entry replaces an earlier one. The constraints of the previous handoff ("Decisions and constraints") still apply, except for the changes above. These are new:

- **Start of a stage or an orchestrator:** only after the user says so. The user approves each plan in the session of that orchestrator. A message from you is not an approval.
- **How to start a child session:** `create_session` with `source_url` `https://github.com/Uraxii/Claude-Cloud`, no `environment_id`, no `plan` mode, and the tag `nikki-stack-guidance`. With `dotai` as the source, the session has no plugins. The first message tells it to check for the `nikki-stack` skills, to attach `Uraxii/dotai` with `add_repo` (`access: push`), and to make its branch from `origin/claude/guard-guidance`. This worked for A, B, and C.
- **No cleanup:** no orchestrator or agent runs `rm`. They leave files and use new folder names. Put this in the first messages of D, E, and F.
- **Shell guidelines** are for script files that an agent creates or changes, not for commands that it runs. They give guidance and never block. The hook selects them by file name or file type.
- **Node** is the language for hooks, and the harness adapter is preferred to separate hooks for each harness. The skill has a template for this.
- **A needs an architect.** The user stopped version 4 of its plan because no architect made it. Do not use the names from the old plans of A (`stopThenAsk`, `hitsOf`, `new-hook.mjs`). The file form and `guidanceIds` are not final either. A sends the contract after the approval.
- **The guard** asks immediately for a different command of the same type after the first block. The log is sufficient, with no live line on the screen.

**For the first message of E:** B did not change `harness-adapters.mjs` or the hook wiring. So E adds the agent ID for Copilot and the agent role. The active run is in `.ai/pipelines/active`. Copilot 1.0.116 gives `agentId`, `agentType`, and `parentAgentId` in a subagent. Codex 0.172.0 gives `agent_id` and `agent_type`, but `agent_type` is `default` for a pipeline agent. B tested both with a local model stub.

**For the first message of F:** the files are on `claude/guard-guidance-shells`, which is only for the handover and is not merged, in `.ai/runs/2026-12-30-1945-add-feature-shell-rules/`: `shell-guideline-inventory.md` (the accepted content), `shell-guideline-candidates.md`, `shell-rules-build-notes.md` (the files that change, and the traps), and `shell-references.md`.

## Open items

I asked the user these questions, and there is no answer yet in this session. The user can answer them in the session of C:

1. Add the 31 candidates? I recommended yes.
2. Make the small changes to the accepted guidelines? I recommended yes.
3. Give 7 existing general rules to shells too? I recommended not now, because they are mainly style.
4. Require `set -e` in each script? I recommended no.
5. Remove the automatic delete from the three guidelines for temporary folders (`bash.temporary.folder`, `fish.temporary.folder`, `ps.temporary.folder`)? I recommended yes, because of the goal of the user. C does not know this question.
6. Start F after the final selection? I recommended yes. F can use the file form that code quality has now.

Risks:

- B is not tested live in Codex, Copilot, and Devin.
- No second agent examined part 2 of the shell inventory. F must do that check.
- When a session gets the new plugin version, a run in `.ai/runs/` must be renamed to `.ai/pipelines/` to continue. The installed version is still 0.3.0 without the change, so this run stays in `.ai/runs/`.
- A hook message holds 9,000 characters. With all candidates, Bash gets 44 guidelines, so some come only with a later read or edit.

## References

- Run folder: `.ai/runs/2026-12-30-1450-change-feature-worktree-hook-check/` with `plan.md`, `tasks.md`, `decisions.md`, `harness-facts.md`, and `shell-research.md`. `work-order.png` shows the old order, without F.
- Branches on GitHub: `claude/guard-guidance` (the result, goes to `develop`), `claude/guard-guidance-pipeline` (merged), `claude/guard-guidance-shells` (handover only), and this branch (records only).
- A local worktree of `claude/guard-guidance` is in the scratchpad of the earlier session. `git worktree list` shows it. It has no work that is not pushed.
- Previous handoff: `.ai/.handoffs/handoff_1798659438_guidance_orchestrators.md`.

## Suggested skills

- `nikki-stack:pipeline`, with the workflow `resume-work`: load it first.
- `nikki-stack:principle-when-to-ask`: before a question to the user.
- `nikki-stack:principle-prove-it-works`: before you merge the branch of an orchestrator.
