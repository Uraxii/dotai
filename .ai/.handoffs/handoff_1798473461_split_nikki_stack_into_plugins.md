---
title: "Split nikki-stack into individual installable plugins"
created_unix: "1798473461"
repository: "https://github.com/Uraxii/dotai.git"
branch: "claude/funny-fermi-ph6kw0"
commit: "763d916"
previous: ".ai/.handoffs/handoff_1798434680_nikki_stack_released_as_default.md"
next_session_name: "Split nikki-stack into plugins"
---

> This handoff is a record from an earlier session. If you received it, do not edit it. To continue the chain, write a new handoff and set `previous` to this file.

## Objective

The plugin `plugins/nikki-stack` in `uraxii/dotai` is the user's one development workflow for Claude Code, Devin, Copilot, and Codex. It is released and is the default in the cloud sessions. The next step: break it into individual installable plugins, similar to what the repository had before, so that a user can pick the pieces that they want.

## Next-session focus

Plan the split with the user before any change. This is a large change to agent and skill text, so show the plan first.

1. Read the previous handoff (the `previous` field) for the state of the plugin and the binding rules.
2. Read what the plugin holds now: `plugins/nikki-stack/` (29 skills, 6 stage agents in `agent-roles/`, the main agent `agents/claude/zakia.md`, the Devin rule `rules/zakia.md`, 8 hooks in `hooks/logic/` with shared modules in `hooks/`).
3. Find the dependencies between the pieces, because they decide where a cut is possible:
   - which skill names each agent file lists under "Skills to read";
   - which skills `pipeline` and `principle-pick-a-workflow` name (stage files, workflow files, harness files);
   - which shared modules each hook imports (`run-hook.mjs`, `harness-adapters.mjs`, `session-state.mjs`, `hook-switches.mjs`, `hooks/code-quality/`), and that `edit:code-quality` reads the rule files of the skill `principle-code-quality`.
4. Propose the list of plugins to the user, with what each holds and what each needs from the others. Ask the user for the pieces that they want; do not guess the cut.

## Workstream status

- Done: see the previous handoff. In short: `nikki-stack` is on `main` of `dotai` (`7d29990`) and is the default in `uraxii/claude-cloud` (`main` at `f3b2bc0`), with `pstack`, `mpocock`, and `steer` off.
- Current: none. No work on the split has started.
- Remaining:
  - Plan the split and get the user's approval.
  - Build it on a branch from `develop`: plugin directories, manifests for the four harnesses through `scripts/generate-plugin-manifests.py` (its `PLUGINS` list has one entry for each plugin), `.claude-plugin/marketplace.json`, `NOTICE.md` and the license files for the copied sources, the hook tests.
  - Update `uraxii/claude-cloud`: one `claude/plugins/<plugin>.toml` for each new plugin, and the task `mise/tasks/build/set-zakia-as-default-claude-agent.py`, which requires `nikki-stack@Uraxii` and writes `"agent": "nikki-stack:zakia"`.
  - Release order as before: `dotai` `develop`, then `dotai` `main`, then Claude-Cloud. A Claude-Cloud change that reaches `main` before the `dotai` release leaves a new session with no main agent.

## Decisions and constraints

All rules of the previous handoff still apply. Those that matter most for the split:

- `AGENTS.md` of `dotai`: "A plugin does not cite a skill in a different plugin." Each plugin supports the four harnesses. Each hook is Node. Only the user edits `AGENTS.md`.
- Composition is preferred: small files that can change independently. Do not put the instructions of one harness in front of the others.
- Prefer plain text. A CLI tool only for a deterministic action or a substantial token saving. A hook gives guidance, or blocks and gives guidance.
- Move text; do not paraphrase. The copied pstack, ECC, and mpocock text stays as it is, and `NOTICE.md` records each difference.
- No hardening and no extra features. One fresh-agent review for each step; correct only what breaks normal use.
- Work on a branch from `develop`. `main` changes only by a release. Merge only when the user says so.
- The user refused a full test run of a workflow.
- Replies: ASD-STE100, short, one clear question at the end. Recommendations must be specific.

## Open items

- The citation rule conflicts with a split. Today the agents name skills, `pipeline` names `principle-pick-a-workflow`, and the workflows name agents, all inside one plugin. After a split, those names cross plugin borders. The user must decide: change the rule, keep the pieces that cite each other in one plugin, or cite by bare skill name (the user chose a bare name for `AGENTS.md` line 27 in Claude-Cloud: `principle-naming` with no plugin prefix).
- The hooks share one runner and several modules. A plugin for each hook needs a copy of the runner or one hooks plugin with switches (`hook-switches.mjs` exists).
- A split plugin can be installed without the piece that it needs. Decide what happens then: for example, an agent that names a skill that is not installed.
- The plugin id changes for whatever moves. `"agent": "nikki-stack:zakia"`, the Devin rule path `agents/claude/zakia.md` of the `nikki-stack` plugin, and the skill ids `nikki-stack:<name>` are in use now.
- What "similar to what we have before" means is not defined. The repository still has `pstack`, `mpocock`, `steer`, `skills`, `shunt`, `personal-instructions`, and others as separate plugins; ask the user which earlier layout they mean.
- Not tested, from before: no workflow ran with a real model after the move to text, no real new cloud container was started, and nothing ran in Devin.

## References

- Previous handoff: `.ai/.handoffs/handoff_1798434680_nikki_stack_released_as_default.md`.
- Plan and decisions 1 to 112: `.ai/plans/nikki-stack-plan.md`. Known minor problems, items 1 to 51: `.ai/plans/nikki-stack-specs/later-hardening.md`. Both are on this branch, added by force, because Git ignores `.ai/`.
- Entry points: `plugins/nikki-stack/skills/pipeline/SKILL.md`, `plugins/nikki-stack/skills/principle-pick-a-workflow/SKILL.md`.
- Generator: `scripts/generate-plugin-manifests.py` (run it, then `--check`). Marketplace: `.claude-plugin/marketplace.json`.
- Checks: `node --test plugins/nikki-stack/hooks/tests/*.test.mjs`, `scripts/lint-hook-references.sh`, `claude plugin validate plugins/<plugin>`, `mise run ci`.
- Pull requests: `dotai` 275 to 279; `claude-cloud` 12 to 15.

## Suggested skills

- `nikki-stack:pipeline`: the entry point. The split is a refactor of the plugin, and it needs a plan.
- `nikki-stack:principle-pick-a-workflow`: to select the workflow, and `references/resume-work.md` for the pickup.
- `skills:skill-quality`: before a change to skill text, and for its section "Text, CLI tool, or hook".
- `nikki-stack:design-a-change`: for the map of dependencies and the list of plugins.
- `asd-ste100:asd-ste100`: the user wants replies in ASD-STE100.
