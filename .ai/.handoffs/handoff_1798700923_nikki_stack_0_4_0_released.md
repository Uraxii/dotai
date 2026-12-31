---
title: "nikki-stack 0.4.0 is released: summary of the work done"
created_unix: "1798700923"
repository: "https://github.com/Uraxii/dotai"
branch: "claude/handoff-guidance-orchestrators"
commit: "c824084"
previous: ".ai/.handoffs/handoff_1798678315_guard_and_log_next.md"
next_session_name: "Nikki-stack 0.4.0 follow-up"
---

> This handoff is a record from an earlier session. If you received it, do not edit it. To continue the chain, write a new handoff and set `previous` to this file.

## Objective

Improve the `nikki-stack` plugin. The user's goal: "Really, I just want to make it to where it's unlikely that an agent will accidentally delete files that I need."

## Next-session focus

The planned building is complete and released. **No task is in progress, and the user asked for no next task.** This handoff is a summary of the work done.

If the user wants to continue, show the list in "Open items" and ask which one to do. Start none of them without a request.

## Workstream status

**Done.** Version 0.4.0 is on `main` (`dde86c5`), and the 4 checks on `main` pass. `develop` (`a1fd492`) has the same files.

| Item in the plan | Result | Where |
|---|---|---|
| 1. How to build a hook that gives guidance | Released | #284, `skills/principle-write-a-skill/` |
| 2. Guidance files for the guard | Stopped by the user. The guard did not change. A cleanup line in each agent brief replaces it | `f99555c`, `skills/pipeline/SKILL.md` |
| 3. A separate folder for each agent | Released | `d56736b` |
| 4. One log for tool calls and guidance, with secretlint | Released | `09c2c3d`, `cef54af`, `hooks/logic/tool-run-journal.mjs`, `hooks/run-log.mjs`, `hooks/secretlint/` |
| 5. Shell standards, 160 rules for five types of shell | Released | #285, `skills/principle-code-quality/` |
| 6 and 8. Script task guidelines, Opengrep skill | Removed from the plan | `plan.md` |
| 7. Code changes in a worktree | Released | `d56736b` |
| Live test | Claude Code, Codex, and Copilot pass. It found one Copilot defect, which is corrected | `7170439` |
| README and version | Released | `a31cd92`, `538ba9f` |

**Verified:** 250 of 250 hook tests, the generator check, and one pipeline run with a real model in Claude Code. The live tests in Codex and Copilot used a simulated model. The body of #286 has the full evidence.

**Current:** nothing.

**Remaining:** nothing that is planned, except the live test in Devin. It needs a Devin program and a login.

## Decisions and constraints

All decisions of the user are in `decisions.md`, in time order. A later entry replaces an earlier one. These apply to later work:

- **Cleanup:** agents delete only files that they made, with `rm <file>` by name and then `rmdir`. They do not use `rm -rf` or `git clean`. This replaces "no `rm`" in the previous handoff.
- **Do not guard too much:** "You don't have to worry about every single weird edge case, just common things. Keep it simple for now. If we find problems, we'll correct them later."
- **Guidance is not a gate.** The guard is the only exception.
- **Secrets in the log:** secretlint is the base, a few rules of our own fill known gaps, and `secretlint-disable` is respected.
- **Nitpicks:** the user does not want questions about them. The user called the 7 review findings of #286 nitpicks and released without a correction.
- **Style:** Simplified Technical English, short replies, one clear question at a time.
- **Releases:** `main` changes only by a merge of `develop`. Never delete `develop`.

## Open items

None of these blocks anything.

- **Not tested:** Devin live, the pipeline with a real model in Codex and Copilot, Windows, and macOS.
- **Review findings of #286, not corrected.** Confirmed: a second run with the same name in the same minute uses the same folder; `handoff` has no commit place for a run with no worktree; the log of a run misses calls from a worktree in a different folder. Security: the example hooks, and the code-quality hook since before 0.4.0, start check programs from the project folder first, so a bad project can start its own program. The other findings are in the comments of #286.
- **Limits of the log:** it shows which hook gave guidance, but not which code-quality rule. No filter finds all secrets: 25 of 28 made-up secrets are hidden. The copy of secretlint is updated by hand (`hooks/secretlint/update-the-bundle.md`).
- **Copilot** gives no agent ID to the hooks, so a Copilot subagent can miss a code-quality rule that a different agent already got.
- **Older pull requests** in `dotai` that are not part of this work: #274 (targets `main`), #258, and #91.
- **Branches** of this work are still on GitHub: `claude/guard-guidance` and its `-method`, `-pipeline`, `-log`, `-readme`, and `-shells` branches, and `claude/shell-writing-standards`. The user did not ask to delete them.

**Know before you start:**

- The new version uses `.ai/pipelines/`, not `.ai/runs/`. This run is complete, so its `active` file is deleted and it does not have to move.
- Hooks need Node 22.18 or later.
- A session can still have the installed plugin 0.3.0. Update it to get this work.
- The sessions A to E, the live test session, and the unused session are archived.

## References

- Run folder: `.ai/runs/2026-12-30-1450-change-feature-worktree-hook-check/` with `plan.md`, `tasks.md`, `decisions.md`, and `harness-facts.md`
- Release: https://github.com/Uraxii/dotai/pull/286 and https://github.com/Uraxii/dotai/pull/287
- Parts: https://github.com/Uraxii/dotai/pull/284 and https://github.com/Uraxii/dotai/pull/285
- This branch has records only. Do not merge it.

## Suggested skills

- `nikki-stack:pipeline`: load it first, if the user asks for one of the open items. Use a new run, not `resume-work`, because this run is complete.
- `nikki-stack:principle-finding-needs-a-case`: if the user wants the review findings corrected.
