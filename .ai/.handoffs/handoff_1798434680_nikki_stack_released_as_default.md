---
title: "nikki-stack is released and is the default workflow"
created_unix: "1798434680"
repository: "https://github.com/Uraxii/dotai.git"
branch: "claude/funny-fermi-ph6kw0"
commit: "713df5a"
previous: ".ai/.handoffs/handoff_1798219897_nikki_stack_agent_rebuild.md"
next_session_name: "nikki-stack first real sessions"
---

> This handoff is a record from an earlier session. If you received it, do not edit it. To continue the chain, write a new handoff and set `previous` to this file.

## Objective

The plugin `plugins/nikki-stack` in `uraxii/dotai` is the user's one development workflow for Claude Code, Devin, Copilot, and Codex. It replaces pstack, mpocock, and steer. A workflow is a list of stages, each stage goes to a specific agent, and each agent has a fixed output structure.

## Next-session focus

Nothing is in progress. The next session is the first one that runs on `nikki-stack`, so it is the real test.

1. Confirm the new setup in the first reply: the main agent is `nikki-stack:zakia`, the skill list has `nikki-stack:pipeline`, and no skill of pstack, mpocock, or steer is present.
2. If something is wrong, report it to the user before any change. The way back is to revert merge `8b3124f` in `uraxii/claude-cloud`.
3. Then do what the user asks. Do not start a full test run of a workflow; the user refused that ("That has caused us in the past to add a lot of extra things").

## Workstream status

- Done:
  - `nikki-stack` is on `main` of `dotai` (release pull requests 277 and 279; `main` at `7d29990`). It has 29 skills, 13 workflows as reference files of `principle-pick-a-workflow`, 26 stage files in `references/stages/`, 5 harness files in `references/harnesses/`, 6 stage agents, 8 hooks, and 94 code-quality rule files.
  - Main agent: `plugins/nikki-stack/agents/claude/zakia.md` (hand-written, a copy of the pstack Zakia with the skill changed to `nikki-stack:pipeline`). Devin: `plugins/nikki-stack/rules/zakia.md`, an always-on rule of two sentences that points to that file. Codex and Copilot have no main agent.
  - `uraxii/claude-cloud` `main` (at `f3b2bc0`): `nikki-stack` is on; `pstack`, `mpocock`, and `steer` have `enabled = false`; `set-zakia-as-default-claude-agent` writes `"agent": "nikki-stack:zakia"`; `AGENTS.md` line 27 names `principle-naming` without a plugin.
  - Reviewer verdict rule: BLOCK only with a CRITICAL finding; an unmet acceptance criterion is CRITICAL.
  - `skill-quality` 1.4.0 has the section "Text, CLI tool, or hook".
- Current: none.
- Remaining (each needs the user; do not start alone):
  - `plugins/nikki-stack/reply-contract.md` does not exist. The user writes it. How to load it is not decided.
  - Devin: nothing ran in Devin. The user tests it. Each Devin fact in `rules/zakia.md` and `references/harnesses/devin-cloud.md` comes from a Devin session and is not verified.
  - The plugin has no license file for its own code and no icon.
  - The shunt exemption from the earlier plan.

## Decisions and constraints

- Prefer plain text. "Trust the agents to follow instructions." A CLI tool only when an action must be deterministic or saves substantial tokens. A hook gives guidance, or blocks an undesirable action and gives guidance.
- Composition: one file for each stage and for each harness, so that each can change independently. Do not put the instructions of one harness in front of the others.
- Use the sources (pstack, ECC, mpocock) as they are. Copy source text; do not paraphrase. `NOTICE.md` records each difference.
- No hardening and no adversarial testing. Review findings are mostly nitpicks: correct only what breaks normal use; record the others in `.ai/plans/nikki-stack-specs/later-hardening.md` (items 1 to 51).
- A fresh agent reviews each step, never its author. One normal review for each step.
- Only the user edits `AGENTS.md`, `CLAUDE.md`, and rules files. The user gave permission for one line one time; that is not a standing permission.
- Both repositories: work on a branch from `develop`; `main` changes only by a merge from `develop`, which is a release. Merge only when the user says so.
- Replies: ASD-STE100, short, with one clear question at the end when a decision is necessary. Recommendations must be specific.
- A hook line that says "start your next message with this line" applies to one message only.
- In Devin Cloud only, a stage that changes files commits and pushes to the branch of the run before Gate 2. The user approved this.
- Pull request watching is off by the user's order.

## Open items

- No workflow ran with a real model after the move to text: the run record by text, the stage files, the hand-off and pickup text, and the `edit:code-quality` block. The user chose no full run.
- No real new cloud container was started after the Claude-Cloud change. `uraxii/claude-cloud` has no automatic checks.
- The `skills:` entry of a main agent does not load `pipeline` automatically. The session depends on the sentence "First action ...: load `pipeline`".
- Zakia says that code edits go to a delegate; `pipeline` says to make a one-line change yourself. Worst case: a one-line change goes to a delegate.
- `agent-roles/security-reviewer.md` still says that a HIGH finding blocks.
- User decisions not answered: cuts in `principle-build-the-lever`, `design-a-change`, and `review-a-change`; add `principle-finding-needs-a-case` to the `reviewer` skill list; Verify at the trivial tier; two principle skills that nothing names (`principle-type-system-discipline`, `principle-make-operations-idempotent`); the test policy; the `edit:compact-suggestion` hook.
- Three minor review threads on pull request 275 were open at its merge.
- Old sessions used the agent type `pstack:poteto-agent` for delegates. A new session does not have it; use the `nikki-stack` stage agents.

## References

- Plan and decisions 1 to 112: `.ai/plans/nikki-stack-plan.md` (on this branch, added by force).
- Known minor problems: `.ai/plans/nikki-stack-specs/later-hardening.md` (on this branch, added by force).
- `dotai` pull requests: 275 (the plugin), 276 (Zakia agent), 277 (release), 278 (Devin rule and harness files), 279 (release).
- `claude-cloud` pull requests: 12 and 13 (switch to `nikki-stack`), 14 and 15 (`AGENTS.md` line 27).
- Entry points: `plugins/nikki-stack/skills/pipeline/SKILL.md`, `plugins/nikki-stack/skills/principle-pick-a-workflow/SKILL.md`.
- Generator: `scripts/generate-plugin-manifests.py` (run it, then `--check`).
- Checks: `node --test plugins/nikki-stack/hooks/tests/*.test.mjs`, `scripts/lint-hook-references.sh`, `claude plugin validate plugins/nikki-stack`, `mise run ci`.
- ECC source used: `affaan-m/everything-claude-code` at `88e768f`.

## Suggested skills

- `nikki-stack:pipeline`: the entry point for each task that is more than a chat reply.
- `nikki-stack:principle-pick-a-workflow`: to select the workflow and to read `references/resume-work.md` for the pickup.
- `skills:skill-quality`: before a change to skill text.
- `asd-ste100:asd-ste100`: the user wants replies in ASD-STE100.
