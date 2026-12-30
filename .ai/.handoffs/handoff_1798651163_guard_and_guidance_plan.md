---
title: "Implement the nikki-stack plan: guard, guidance, and shell rules"
created_unix: "1798651163"
repository: "https://github.com/Uraxii/dotai"
branch: "claude/handoff-guard-and-guidance-plan"
commit: "5c955fb"
previous: ""
next_session_name: "Nikki-stack guard and guidance plan"
---

> This handoff is a record from an earlier session. If you received it, do not edit it. To continue the chain, write a new handoff and set `previous` to this file.

## Objective

Improve the `nikki-stack` plugin. The user's goal: "Really, I just want to make it to where it's unlikely that an agent will accidentally delete files that I need."

The work has 9 items in a fixed order. The user confirmed the plan and the order. The plan file has the content, the limits, and the "done when" of each item: `.ai/runs/2026-12-30-1450-change-feature-worktree-hook-check/plan.md`.

## Next-session focus

Implement the plan, from item 1.

1. Move the code to the work branch `claude/peaceful-mayer-1sc2p3`. Take only the commit `wip(nikki-stack): correct the review findings in the command guard`. Do not take the commit that has the `.ai` files.
2. Run `mise run ci`.
3. Give the corrections to a fresh `nikki-stack:reviewer`. Scope: `fbfb059..` the corrections. Input: the 8 findings in `05-reviewer/output-reviewer.md`.
4. Correct each blocking finding. Then commit, push, and tell the user that the guard is ready to merge.
5. Continue with item 2.

## Workstream status

- **Done and pushed to the work branch:** `acf4090` (local deletes in a linked worktree), `43f8bb8` (guidance for an unclear path), `fbfb059` (follow variables). A review of these three gave BLOCK, with 8 findings. All 8 are accepted.
- **Current, item 1:** the corrections are written. The programmer was stopped before its report, so there is no report.
  - Checked on the final code: 400 hook tests pass, and the generator check passes.
  - Not checked: the full CI. The last CI run started before the final code. It had one failure, in `personal-instructions` (`inject-instructions.test.sh`): the process was killed. The programmer said that the cause was too little memory. Confirm this with a new run. That run took about 25 minutes.
  - Not measured: the coverage, and the start-up time of the hook, which now starts a thread for this check.
  - The first look at the diff by the main session found nothing suspicious. That is not a review.
- **Remaining:** items 2 to 9.

How the corrections work, for the reviewer:

- `shell-variables.mjs` follows variables only in a simple line. It has 131 lines, and the goal was fewer than 115.
- `run-hook.mjs` runs a check in a thread (`check-thread.mjs`) with a limit of 4 seconds, if the logic file exports `onFailure`. A failure or a timeout then asks the user.
- `linkedWorktree` checks that `<gitdir>/gitdir` points back to the `.git` file.
- A line with `ln` or `mv` and a delete is unclear.
- One case to check: `rm -rf .GIT` passes. On a file system that ignores case, such as the macOS default, that is `.git`.

## Decisions and constraints

`decisions.md` in the run directory has all decisions in the user's words. It is in time order, and a later entry replaces an earlier one. These apply to every item:

- **Only `plugins/nikki-stack`.** User: "Do not touch the other plugins." The generator `scripts/generate-plugin-manifests.py` was changed only for the plugin description.
- **Build only what the user asked for.** User: "you're talking about having these extra instructions that I'm not asking you to build." The user was told that you ask first if something extra seems necessary.
- **The path and the text from the agent are untrusted input.**
- **A small, unlikely chance of a write outside the folder is acceptable.** Add no more protection for rare command forms.
- **Guard and code quality stay separate.**
- **One system for all harnesses:** guidance comes when it is needed, and not from a hook at the start of an agent. The Opengrep check at session start is the exception that the user asked for.
- **Opengrep is required,** and the hook does not install it.
- **Run directories** stay in `.ai/runs/`, are local, and each agent writes directly to its own folder. No copy hook and no override feature.
- **Worktrees** are for work that changes files in a Git repository. The orchestrator makes them. Do not use `isolation: worktree`.
- **Agents may make local commits in their worktree.** The user approved this for the handoff between agents.
- **The plan is a file.** When it changes, update `plan.md` and send it. Do not write it out in chat.

For Git and pull requests:

- The base for a pull request is `develop`. Open one only if the user asks. The user merges. Never delete `develop`.
- The user was told not to merge the work branch before item 1 is complete.
- The user has not explicitly approved the commits. The first commit was pushed because of the stop hook of the environment. The user was told, was offered a revert, and did not object.

The user prefers replies in ASD-STE100. The user often speaks, so names can be misheard ("conch shell" is xonsh).

## Open items

- The user has not seen the known limits of the guard. Show them after the review. One is already known: the guard cannot see what a script deletes.
- Item 3 needs the role of the agent from `agent_type`. The exact text for an agent of a plugin is not tested. Devin documents no role.
- Item 9 needs a change to the guard: accept a command that names the worktree, such as `cd <worktree> && rm -rf dist`. The hook gets the main checkout as `cwd` for such an agent. Until then, the new rules work only for an agent that starts in a worktree.
- Opengrep is not tested here.
- Support for Codex, Copilot, and Devin comes from documentation and automatic tests only.

## References

All in `.ai/runs/2026-12-30-1450-change-feature-worktree-hook-check/`:

- `plan.md`: the 9 items.
- `tasks.md`: the task list.
- `decisions.md`: the decisions.
- `05-reviewer/output-reviewer.md`: the 8 findings.
- `shell-research.md`: versions, code smells, and log rules for items 5 to 7. The raw research reports are not kept.
- `harness-facts.md`: what each harness can do, for items 3, 4, and 9.

In the repository:

- `plugins/nikki-stack/hooks/logic/bash-destructive-command.mjs`: the guard.
- `plugins/nikki-stack/hooks/logic/edit-markdown-guidance.mjs`: the pattern for a block with guidance.
- `plugins/nikki-stack/hooks/logic/edit-code-quality.mjs`, `plugins/nikki-stack/hooks/code-quality/`, and `plugins/nikki-stack/skills/principle-code-quality/guidelines/`: the pattern for guidance files with metadata.
- `plugins/nikki-stack/agent-roles/`: the sources of the agent files. The generator writes the files for each harness.

## Suggested skills

- `nikki-stack:pipeline`: continues the run with `resume-work`. The main session writes no code.
- `nikki-stack:principle-test-first`: tests come before each code change.
- `nikki-stack:principle-smallest-complete-change`: keeps out parts that the user did not ask for.
- `nikki-stack:review-security`: for the review of item 1, because the guard reads untrusted input.
- `nikki-stack:principle-write-a-skill`: for item 8.
