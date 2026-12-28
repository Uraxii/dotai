# Plan: nikki-stack

Status: draft. Not approved for build. Section 13 lists what is not complete. Section 18 lists the points for the user. All points are answered.

These files are part of the plan. All are in `nikki-stack-research/`.

- `00-workflow-map.md`: the path of a task, the places where things go wrong, and the threads that connect them.
- `01-workflows.md`: the full definition of the orchestrator, the stages, the workflows, the agents, and the run directory.
- `02-ponytail-and-pushback.md`: the pushback stage with its nine criteria, and what is taken from ponytail.
- `03-inventory.md`: every skill, agent, and hook, with its name, its source, and the hook that goes with each skill.
- `04-harness-capabilities.md`: the capabilities of Claude Code, Devin, and Copilot, from the documentation. File `08` corrects its claims about context before a tool call.
- `05-principles-full-read.md`: a full read of each principle skill, the exact text changes, the comparison with the ECC rules, and the specification of `principle-test-first`.
- `06-code-quality-hook-node-spec.md`: the specification of the Node code-quality hook, for Claude Code.
- `07-beads-test-and-branch-persistence.md`: the save and restore commands for a state branch. Its beads parts are not used (decision 43).
- `08-pre-tool-context-verification.md`: tests of hook output in Copilot and Codex, the Devin documentation, and the Codex capability summary.
- `09-workflow-explainers.md`: an explainer for each of the 13 workflows, with the source lines that show what good looks like (decision 42).

Where this file and a research file differ, this file is correct, because it has the later user decisions. The earlier `ecc-plugin-plan.md` and `evaluation-brief.md` are replaced by this plan.

## 1. Goal

Make a new dotai plugin, `nikki-stack`. It gives the user one unified harness: one orchestrator, a set of workflows with fixed stages, predefined agents, guard hooks, a context method, and an output method. It directs the agent and guides it during the work, so that bad practices are prevented and not only found later.

`nikki-stack` must work in Claude Code, Devin, Copilot, and Codex. Port only the parts that `nikki-stack` uses. Devin cloud is in scope (decision 83). The Copilot cloud agent is not in scope.

## 2. User decisions

Structure:

1. The base is the ECC pipeline: fixed stages, a size tier, one predefined agent for each stage, two human gates. The user prefers it from real use because it is more deterministic. pstack is not the base. In the user's use, pstack wastes tokens on swarms and arenas, skips architecture stages, and does not push back enough on designs.
2. Text instructions enforce the stage order. No hook enforces it.
3. The orchestrator selects the workflow, announces it, and gives an update at each stage.
4. Agents are predefined, as in ECC: a fixed role, a tool list, a model, a prompt of its own, and an output format.
5. An agent file defines its output format only. It names no input files. The orchestrator passes output between stages.
6. Only the builder has the write and edit tools. The other agents have the ECC tool lists and return their output as text.
7. Each run has its own directory with logs. The orchestrator records the output of each agent there, not shortened.
8. No swarm and no arena in a standard workflow.

Behavior:

9. The agent asks the user at design.
10. A design gets two challenges: one of the user's idea, and one of the agent's design. The challenge of the user's idea is a stage of its own, done by a subagent, with well defined criteria for when to push back. ponytail is the source of the criteria.
11. The worst bad practice to prevent: the agent receives small feedback and writes a "rule" or "standing order" that is much larger than what the user said. Feedback stays in the conversation. If a lasting rule seems necessary, the agent suggests an AGENTS.md entry in chat. Only the user edits CLAUDE.md, AGENTS.md, and rules files.
12. `.ai/` is agent scratch space. Markdown guidance fires each time a Markdown file is edited. File names that agents are expected to write are excluded. Decision 40 replaces the earlier "warning, never a block" part of this decision.
13. Output has low noise: the user gets only what the user must decide, do, or know. caveman, ponytail, and the steer Stop recap are not used.
14. Context: use both a compact suggestion and a handoff.
15. Replaced by decision 43. The units of a run are in the task list of the orchestrator. Larger planned work goes to a project tracker such as GitHub Issues.

Limits:

16. ox-vibesec is always on as a separate plugin. Nothing replaces it.
17. All hooks are Node, as ECC does: Node starts a `command` hook, and the logic is JavaScript. Decisions 28 and 37 give the full rule and its one exception.
18. Claude Code, Devin, Copilot, and Codex are supported in the build (decision 30 added Codex). Only the parts in `nikki-stack` are ported.
19. No license check of any kind.
20. The plan must be complete enough that agents can build from it with no more design work. For each component it must give the source, the reason, the new name, the exact changes, and how the component works in each of the four harnesses.

Answers of 2026-12-24:

21. The workflow list of 13 playbooks is correct.
22. Trivial and small work have no Clarify stage, no Design stage, and no Gate 1.
23. Test policy is the ECC policy: a failing test comes before the code, and the coverage target is 80 percent. The ponytail rule "one good test, not coverage" is not used.
24. Gate 2, the commit gate, applies at each tier, trivial included. The gate includes pull request guidance.
25. One `critic` agent does the two challenges. The nine pushback criteria and the trigger for the Challenge stage are correct.
26. Run directories are in `.ai/`. The workflows tell the agent to store the data that the next session needs in a throwaway branch.
27. `nikki-stack` does not mention harness memory. Memory is specific to each harness and is the user's decision.

Answers of 2026-12-25:

28. Each hook is Node. If a source hook or a part of it is not Node, it is written again in Node. Each hook follows the ECC patterns. Do not ask the user about this again. Decision 37 is the one exception.
29. The code-quality hook can announce the guidance that it issued. It announces only when it issued guidance.
30. Codex is the fourth harness. The Codex `apply_patch` adapter of the code-quality hook is ported.
31. The 80 percent coverage target follows ECC: a threshold for the full project, on branches, functions, lines, and statements (`skills/tdd-workflow/SKILL.md:484-497` in ECC, the `global` key).
32. Unit, integration, and end-to-end tests are all mandatory for each change, as in ECC.
33. `workflow-prototype` is exempt from the test policy.
34. The Copilot cloud agent is not in scope.
35. Replaced by decision 43.
36. Each plan or run has its own throwaway branch, so that one cannot pollute a different one. A single state branch for all runs is not used.
37. Exception to decision 28: the Ruff part of the code-quality hook can assume that Python is installed, and can run in Python. Ruff runs only on Python files. Thus the Ruff runner, the read of the Ruff config (TOML, with the Python standard library), and the Python `ast` detector stay in Python. The Node hook starts them. All other hook logic is Node. No TOML parser is necessary in Node.
38. `separate-before-serializing-shared-state`, `migrate-callers-then-delete-legacy-apis`, and `subtract-before-you-add` are not separate skills. Their sentences that `principle-code-quality` does not have are moved into `principle-code-quality`.
39. The Node rule and its exception test apply to all dotai hooks. This work changes only the `nikki-stack` hooks. The rule is in the dotai `AGENTS.md`, with the sections Branching, Hooks, Harnesses, and Plugins.
40. Tests show that context from a pre-tool hook reaches the model only together with the tool result, after the edit is in the file. Thus the Markdown guidance hook denies the first edit of a file one time, with the guidance as the reason. The second try passes. The state is kept for each session and each file. If the state write fails, the hook lets the edit pass.
41. `AGENTS.md` exists at the root of dotai. `CLAUDE.md` is deleted. Commit `c0b44a9` on `claude/funny-fermi-ph6kw0` has the two changes.
42. The plan does not need the exact text of each workflow. For each workflow it needs an explainer of what the workflow is, and references to the existing plugins that show what good looks like. This changes decision 20 for workflows.
43. beads is removed. It complicates the design. This replaces decisions 15 and 35. The orchestrator keeps a task list and delegates the tasks. It uses the TODO or task tool of the harness. A Markdown file is the fallback when a harness has no such tool. Use the pstack format. pstack already has this format: `plugins/pstack/skills/poteto-mode/SKILL.md` lines 22 and 141, with the tool for each harness in `references/codex-tools.md` line 22 (`update_plan`) and `references/copilot-tools.md` line 21 (the `sql` tool on the `todos` table). Claude Code uses `TaskCreate` and `TaskUpdate`, or `TodoWrite`. The fallback is an uncommitted `todo.md` checklist, or `.audit/<task-slug>.todo.md` when sessions share a checkout. The first items are the workflow steps, copied verbatim, and a step that is not done stays with `skip: <reason>`. pstack has no Devin map.
44. The `tasks.md` copy of the task list in the run directory stays. The task tool of a harness holds the list for one session only.
45. `workflow-pull-request` never opens a draft pull request. It opens a pull request that is ready for review.
46. `workflow-resume-work` continues after its announcement. It does not wait for the user. The next gate of the continued workflow stops it.
47. `workflow-hand-off` saves the code changes that are not committed as a patch in the run directory, together with the commit that the patch starts from. The state branch carries the patch. `workflow-resume-work` applies it. The handoff makes no commit on the feature branch and has no Gate 2.
48. `workflow-pull-request`, after the pull request is open: the workflow reports the failed checks and the comments first, and the user selects what to correct. The builder makes the corrections. One Gate 2 covers each group of corrections before the push.
49. `workflow-build-from-spec` stage order: read the document in Intake and Clarify, order the slices in Design, make the tasks in Plan. Build starts with the scaffold slice. Gate 1 approves the slice order.
50. `workflow-plan-project` and `workflow-improve-performance` get the Challenge and Clarify stages at the standard and large tiers. In `workflow-improve-performance`, Clarify is where the user agrees the metric, the direction, and the stop condition. At the small tier, the stage line of the baseline stage states the metric and the target, and the user can change them with one reply.
51. The smallest change is the default. A script is for an edit that repeats in many places, or for work that a reviewer must run again. This answers the conflict between `principle-build-the-lever` and `principle-smallest-complete-change`.
52. State in a cloud session: the push of the state branch comes first. If the push fails, the workflow commits the run directory on the session branch in one commit with a `state:` prefix. `workflow-pull-request` removes that commit before a pull request opens. A push test to a real remote is necessary before this is trusted.
53. The state branch name is `nikki-stack-state/<run directory name>`. The orchestrator proposes its deletion at Gate 2, after the work is merged, and the user confirms.
54. Devin uses `todo_write` for the task list when the tool is present, and the Markdown checklist when it is not.
55. Agent models are tiers, not model names, because the four harnesses have different models. Largest tier: designer, critic. Middle tier: builder, reviewer, security-reviewer. Smallest tier: explorer. The orchestrator uses the model of the session.
56. The guard hooks are advice in Devin, because Devin plugin hooks can fail open. The plugin text for Devin says so.
57. The stage lists of the eight workflows with their own stages are confirmed, with the changes of decisions 49 and 50. The builder does each stage that writes files. The orchestrator does each stage that writes only in the run directory.
58. `workflow-fix-defect` gets a Diagnose stage after Ground, at each tier. The builder reproduces the defect and finds the root cause with evidence. It changes no product code in that stage. At the standard and large tiers, Design starts from the known cause. The failing regression test stays the first move in Build.
59. In `workflow-fix-defect` the regression test is always mandatory. If the code has no correct place for a test, the builder reports that as a finding, the work to make that place becomes part of the correction, and the tier goes up to standard.
60. `nikki-stack` has its own small linter for skill files, in Node. It checks the frontmatter, that each named file exists, and the links. The checks are written again from the `skill-quality` sources. `workflow-author-skill` uses it in the Lint stage.
61. `workflow-prototype`: the default location is a scratch directory in `.ai/`. A prototype goes next to the real code only when the question needs the real page, and then each file is marked as throwaway. Throwaway code never passes Gate 2. "Keep" means that the decision and the prototype become the input of a new `workflow-add-feature` run, where the test policy applies.
62. A specification that is too large for one session: the orchestrator decides at Intake. If the slices fit one session, the workflow is `workflow-build-from-spec`. If they do not, `workflow-plan-project` runs first and makes the tasks, and each group of tasks then runs as its own `workflow-build-from-spec` or `workflow-add-feature`.
63. The orchestrator writes the handoff file, because only the orchestrator knows the conversation. The file stays in `.ai/.handoffs/`. The save to the state branch includes the handoff file together with the run directory. This changes decision 57 in one place: the orchestrator writes the run directory and the handoff file.
64. The fallback `state:` commit of decision 52 is removed with a second commit that deletes the state directory, not with a change of history. No force push is necessary. The `state:` commit is a named exception to decision 47 and to Gate 2, because it holds only the record of the run, and the code changes are in it as a patch file.
65. The orchestrator proposes the deletion of the state branch at Gate 2 of the run, when the run is complete. This changes decision 53: "after the work is merged" becomes "when the run is complete".
66. In `workflow-improve-performance` the builder does the Diagnose stage, because it has the shell tool. It changes no product code in that stage.
67. The fallback `state:` commit holds the same content as the state branch: the run directory and the handoff file. The second commit, which removes that content, is part of the same exception to Gate 2 as the `state:` commit (decision 64), because it changes no product code.
68. In a run with no Gate 2 (`workflow-plan-project`, `workflow-investigate`, `workflow-prototype`), the orchestrator proposes the deletion of the state branch in the last stage line of the run, when the run is complete.
69. The linter of decision 60 also checks agent files and workflow files. For each file type it applies the same three rules where they apply: the frontmatter or the TOML keys, that each named file exists, and the links.
70. The scratch directory of `workflow-prototype` is `.ai/runs/<run>/prototype/`, inside the run directory. The state branch carries it, and a later `workflow-add-feature` run can read it. This gives the path that decision 61 does not give.
71. In `workflow-fix-defect`, if the tier goes up to standard in Build (decision 59), the run goes back to Challenge and continues from there through Gate 1. The Diagnose output stays valid. Only the stages that were skipped run.
72. For decision 62, the orchestrator makes a first estimate at Intake from the size of the document and the feature count. If Design shows that the slices do not fit one session, the orchestrator tells the user at Gate 1 and proposes a change to `workflow-plan-project`.
73. The builder keeps the permission to write its working files, such as test logs, in its own stage directory of the run directory. The orchestrator writes all other files of the run directory and the handoff file (decision 63).
74. In `workflow-prototype` the builder writes the `prototype/` directory of the run directory. This is one more exception next to its own stage directory (decision 73). The orchestrator does not write code.
75. A run whose result is the input of a later run saves to the state branch at its end, with no `workflow-hand-off`. Examples: a `workflow-prototype` run after "keep", and a `workflow-plan-project` run. The orchestrator does not propose the deletion of that state branch until the later run is complete. This changes decision 68 for these runs.
76. In `workflow-build-from-spec`, when the user accepts the change to `workflow-plan-project` at Gate 1 (decision 72), the same run continues at Split. The outputs of the completed stages stay valid. This is the same rule as decision 71.
77. Decision 68 also applies to `workflow-pull-request` when nothing is corrected, because that run has no Gate 2.
78. The plan is final for the design, not for the exact text. One fresh agent reviews the full plan. Then the user approves the design. Each specification in section 13 is written in the build step that uses it, with the check and the fresh review of that step. This changes decision 20.
79. The plugin does not delete state branches. They stay, and the user deletes them by hand if the user wants. The orchestrator makes no deletion proposal. This replaces the deletion parts of decisions 53, 65, 68, 75, and 77. The other parts of those decisions stay: the branch name, and the save at the end of a run whose result is the input of a later run.
80. The acceptance criteria of Verify and Review come from the task. At the trivial and small tiers, no stage writes criteria and the user gets no question. The orchestrator states in the brief what the task must achieve, from the request. Verify and Review check the work against that.
81. When Challenge runs at the trivial or small tier and returns items, the orchestrator shows them in the stage line of Challenge and waits for the user. With no items, the run continues. Clarify does not run. The "any tier" trigger of Challenge applies to the five pipeline workflows and to the workflows that have Challenge in their stage list.
82. The orchestrator skips a stage or a policy that is not relevant to the task, and gives the reason in one line. This is the existing skip rule (the stage line for a skipped stage in section 4, and `skip: <reason>` in section 16). Examples: the test policy for a skill that is only text, the test-first move in `workflow-improve-performance` when no new behavior exists, Clarify in a small `workflow-author-skill` run, and Design in a small `workflow-plan-project` run. No new exemption list and no change of a minimum tier is necessary for these cases.
83. Devin cloud is in scope and can start subagents. The user does this regularly. This replaces the statement from the Devin documentation that Devin cloud does not load plugin subagents. No role-text fallback is added. The check that the plugin's own agent files load in Devin cloud stays in the Devin tests that the user does.
84. The fallback task list is only `tasks.md` in the run directory. `todo.md` and `.audit/<task-slug>.todo.md` are not used. This changes decision 43.
85. When a stage fails (a check in Verify, a blocking finding in Review, or another stage failure), the failure goes back to the orchestrator. The orchestrator returns the feedback to the stage that failed, and that stage runs again. After 3 failures of the same stage, the orchestrator stops and asks the user how to continue. For coverage: if the project was below 80 percent before the run, Gate 2 reports the number before and after, the coverage must not go down, and the user decides.
86. In `workflow-pull-request`, a round of corrections does not go through its own Build, Verify, and Review. A failed check or a review comment goes to the orchestrator, and the orchestrator returns the feedback to the stage that failed, by decision 85. The one Gate 2 before the push stays (decision 48).
87. `workflow-change-feature` permits the trivial tier. `workflow-fix-defect` stays at small, because it always has Ground and Diagnose. Trivial work in `workflow-improve-performance` uses the rule of the small tier.
88. In `workflow-plan-project` and `workflow-author-skill`, Design and Clarify can run in a trivial or small run when the orchestrator finds them relevant. This is a named exception to decision 22 for these two workflows. Gate 1 applies each time Design runs. When the stage is not relevant, the orchestrator skips it by decision 82.
89. `bash:destructive-command` does not change. It permits no special form. The state is a commit on a throwaway branch, the state branch, and the agent gets the files from that branch with commands that the hook does not block. Restore: `git fetch origin <state branch>`, then `git archive FETCH_HEAD .ai | tar -x`. With the `state:` commit as the source: `git archive <commit> .ai | tar -x`. Removal of the `state:` commit: `git ls-files -z .ai | xargs -0 git rm --cached`, then a commit. This removal keeps the local files. These commands were measured against the ECC hook at commit `88e768f` and in a scratch repository.
90. The stage that failed, in decision 85, is the stage that made the work. A failed check in Verify or a blocking finding in Review goes to Build. Then Verify and Review run again. In `workflow-improve-performance`, a failure in Measure again or Review goes to Build, then Measure again and Review run again, and Build runs all tests and reports the coverage. In `workflow-author-skill`, a failure in Lint or Review goes to Draft, then Lint and Review run again. In `workflow-pull-request`, the builder corrects, and Gate 2 comes next with no new review. This is a named exception to the standing rule that a fresh agent reviews work.
91. A change of one line needs no workflow. The agent does it directly, with a test when the line has logic, and it gives no announcement. This also applies when a defect report proves to need one line. Source: the real run, `nikki-stack-specs/08-real-run.md`.
92. A new skill, `pipeline`, is the entry point. `principle-pick-a-workflow` stays, with its name. `pipeline` tells the agent to use `principle-pick-a-workflow`. For work that is more than one line, the agent selects the workflow with `principle-pick-a-workflow`, plans it (the tier with the reason, the stages that run, the stages that it skips with one line of reason each), shows the plan, and waits for the user to confirm. No stage agent starts before the user confirms. The plan replaces the announcement line. The user can change the workflow, the tier, or the stages in the reply.
93. The plan of decision 92 is where the user controls the quantity of work. The agent sizes the plan to the change, not to the topic. A small change in an important area is still a small change.
94. The plugin supplies scripts for the run record: one command to start a run, one to close a stage and open the next, and one to save the output of an agent. The orchestrator uses them and does not write its own.
95. The save of agent output can read the Claude Code transcript. A run does not change harness, so a method for one harness is permitted. The other harnesses get the text on standard input.
96. `bash:destructive-command` warns and asks the user to confirm. It does not deny. In a harness that has no confirm form for a hook, the hook denies and tells the agent to ask the user, as before. This replaces the deny of decision 89. The command forms of decision 89 for the state branch stay.
97. The plan of decision 92 can be a variation of a predefined workflow. The orchestrator starts from one predefined workflow and does not make a new one. It can skip a stage, add a stage from a different predefined workflow, or run a stage again. Each change has one line of reason. A stage always goes to the agent that the playbooks give it. The plan shows the predefined stage list and the changes. A variation does not remove Gate 1 or Gate 2 when their stages run. This extends decision 82.
98. The reviewers give no nit-pick feedback. A new skill, `principle-do-not-nit-pick`, defines nit-pick feedback and tells a reviewer not to give it. The definition comes from research: `nikki-stack-research/12-nit-pick-feedback.md`. The `reviewer` and the `security-reviewer` read the skill.
99. Each agent file has three parts: the role (what the agent is and what it does not do), the principles and skills that the agent reads, which tell it how to do the role, and the output structure. The instructions on how to do the role are in the skills, not in the agent file. The output structure stays in the agent file.
100. The agent `designer` is renamed to `architect`.
101. Four job skills are lifts from ECC at `88e768f`, with the wording of the source: `explore-code` from `agents/code-explorer.md`; `design-a-change` from `agents/code-architect.md`; `review-a-change` from `agents/code-reviewer.md`, `agents/pr-test-analyzer.md`, and `agents/silent-failure-hunter.md`; `review-security` from `agents/security-reviewer.md`. A cut is a whole section only, and `NOTICE.md` lists each cut. The nit-pick rule of decision 98 is a section of `review-a-change`, not its own skill. Its definition and its 4 questions come from `nikki-stack-research/12-nit-pick-feedback.md`. One skill is for one job. A principle skill stays only when 2 or more agents use it, or when it is a lift that keeps the name of its source.
102. Prefer the pstack wording. A skill that comes from pstack has the pstack text. Text is cut or changed only when it tells the agent to do something that is only for pstack and is not relevant to `nikki-stack`. This also applies when pstack and a different source have text for the same rule. The reason: agents rewrite skills, and the user wants vetted text.

Standing rules of the user that apply: a fresh agent reviews work, never its author. Features branch from `develop`. A release is a merge of `develop` into `main`. A pull request opens only when the user asks. Replies are in ASD-STE100.

## 3. Evidence limits

- ECC facts come from reading source at commit `88e768f`. No ECC hook or test ran.
- The caveman, ponytail, pstack guideline, and steer hooks ran in scratch copies.
- The user's reports are the only evidence from real use. They are on pstack, on ECC, and on subagents in Devin cloud (decision 83).
- No two pieces were tested against each other.
- Copilot CLI 1.0.129 and Codex CLI 0.180.0: hook output was tested with a mock model server and user-level hook files, on the shell tool only. File edit tools, hooks that a plugin supplies, and a real model were not tested.
- Devin CLI: documentation only. A test needs a Devin login.
- Claude Code: documentation only for the hook output. The time at which pre-tool context reaches the model is not tested there.
- The save and the restore of a state branch were measured in a scratch repository. A push of a state branch to a real remote was not tested.
- The research files `04` to `08` are reports of research agents. No fresh agent reviewed them.

## 4. Orchestrator

One skill, `principle-pick-a-workflow`. It is the only entry to all workflows. Its `SKILL.md` holds the workflow selection, the size tier, the announcement, the stage lines, and the shared pipeline. Each workflow is a playbook, the skill `workflow-<name>`, in the file `skills/workflow-<name>/SKILL.md` of the plugin. The orchestrator is the main agent when it follows this skill.

- It selects the workflow by the kind of work. A chat reply or an exact one-line edit runs with no workflow and no announcement.
- It sets the size tier with the ECC method: trivial, small, standard, large. Work that touches security or a public API is at least standard.
- It announces in one line: workflow, tier with the reason, and the stage list.
- It gives one line for each stage: name, position, result in one sentence, and what the user must do. A skipped stage gets one line with the reason.
- It skips a stage or a policy that is not relevant to the task, and gives the reason in one line (decision 82). Examples: the test policy for a skill that is only text, and Design in a small `plan-project` run.
- It sends no other text between stages, unless a gate or a problem needs the user.
- The user can change the workflow or the tier with one reply.

## 5. Shared pipeline

| # | Stage | What it does | Agent |
|---|---|---|---|
| 0 | Intake | Restate the request. Select the workflow and the tier. Announce. | orchestrator |
| 1 | Ground | Learn how the code works now. Find code to reuse. | explorer |
| 2 | Challenge | A critic pushes back on the user's idea, by nine fixed criteria, each with a concrete case. "No pushback" is a correct result. | critic |
| 3 | Clarify | Show the pushback and get the user's decision on each item. Ask a small number of questions. Write 3 to 7 acceptance criteria, each with a "must not" and a check. | orchestrator |
| 4 | Design | One design, the rejected alternatives, a "NOT building" list, the patterns to copy. The critic challenges it by the same criteria. Gate 1: the user approves. | designer, critic |
| 5 | Plan | Split the approved design into tasks with a check and a way back for each, and the blocking tasks. Add them to the task list. | orchestrator |
| 6 | Build | One task at a time. Before the first change, the builder measures the coverage and records it in its stage directory. A failing test comes first. The workflow gives the first move. | builder |
| 7 | Verify | Proof for each acceptance criterion, on the real product. At the trivial and small tiers, proof for what the task must achieve (decision 80). The coverage result against the 80 percent threshold. A check that did not run is not a pass. If the project was below 80 percent before the run, a result below 80 percent is not a failure. Gate 2 reports it (decision 85). | builder |
| 8 | Review | A fresh agent reviews against the criteria, or against what the task must achieve at the trivial and small tiers (decision 80), and the standards of the repository. A security reviewer joins on the security trigger. | reviewer |
| 9 | Commit | Summary of the change, the commit messages, and the pull request guidance. Gate 2: the user confirms. | orchestrator |

Stages by tier:

| Tier | Stages | Gates |
|---|---|---|
| trivial | Intake, Build, Verify, Review, Commit | Gate 2 |
| small | Intake, Ground (short), Build, Verify, Review, Commit | Gate 2 |
| standard | all | Gate 1, Gate 2 |
| large | all | Gate 1, Gate 2 |

`workflow-fix-defect` also has a Diagnose stage after Ground, at each tier (decision 58). Section 6 has its stage lists, and the path when the tier goes up in Build (decision 71).

In the five pipeline workflows, only `workflow-change-feature` permits the trivial tier (decision 87). Section 6 has the minimum tier of each one.

Challenge also runs at any tier when the request says how to do the work and not only what is wanted. This trigger applies to the five pipeline workflows and to the workflows that have Challenge in their stage list (decision 81). At the trivial and small tiers:

- If Challenge returns items, the orchestrator shows them in the stage line of Challenge and waits for the user.
- If Challenge returns no items, the run continues.
- Clarify does not run.

Pushback criteria, in short: not needed, already exists, the platform does it, against the structure, breaks something, wrong at the expected load, cuts a protected item, a smaller design meets the same need, contradiction. The critic does not push back with no concrete case, on taste, on the size of the work alone, or on a point that the user already decided.

The acceptance criteria of Verify and Review come from the task (decision 80). When Clarify runs, it writes them in one format, and Design, Plan, Build, Verify, Review, and the report all use that format. At the trivial and small tiers, no stage writes criteria and the user gets no question. The orchestrator states in the brief what the task must achieve, from the request. Verify and Review check the work against that.

Stage failure (decision 85). A failure is a check in Verify, a blocking finding in Review, or another stage failure.

1. The failure goes back to the orchestrator.
2. The orchestrator returns the feedback to the stage that failed, and that stage runs again. The stage that failed is the stage that made the work (decision 90): for a failed check in Verify or a blocking finding in Review, the stage that failed is Build, because the reviewer does not change files. Build corrects the work. Then Verify and Review run again. In `improve-performance`, a failure in Measure again or Review goes to Build. Then Measure again and Review run again. In `author-skill`, a failure in Lint or Review goes to Draft. Then Lint and Review run again. `pull-request` is different (decision 86): the feedback goes to the builder. Verify and Review do not run again. Gate 2 comes next.
3. After 3 failures of the same stage, the orchestrator stops and asks the user how to continue.

Test policy, from ECC (decisions 23, 31, 32, 33):

- A failing test comes before the code. The builder runs it and sees it fail for the correct reason.
- Unit, integration, and end-to-end tests are all mandatory for each change.
- The coverage threshold is 80 percent for the full project, on branches, functions, lines, and statements.
- If the project was below 80 percent before the run, Gate 2 reports the number before and after. The coverage must not go down, and the user decides (decision 85).
- No commit occurs before Gate 2. The ECC commits after each test stage are not copied.
- The ECC evidence report file is not written. The proof goes into the Verify output in the run directory.
- The ECC test examples are not copied. `principle-test-behavior-not-implementation` rejects their shapes, and the ECC rule "One Assert Per Test" conflicts with that skill.
- `workflow-prototype` is exempt.
- The orchestrator skips the policy, or a part of it, when it is not relevant to the task, and gives the reason in one line (decision 82). Examples: a skill that is only text, and the test-first move in `workflow-improve-performance` when no new behavior exists.
- The skill is `principle-test-first`. Its 16 rules and the proposed text are in section 3 of `05-principles-full-read.md`.

Gate 2, at each tier (decision 24). The orchestrator shows:

1. The summary of the change and the commit messages.
2. The pull request guidance: the base branch of the repository (for dotai, `develop`), a draft title and body in the format of the repository, and the statement that no pull request opens until the user asks.
3. The coverage before and after, if the project was below 80 percent before the run (decision 85).
4. The review findings that are open and not blocking. The user decides each one. The orchestrator records the decision in `decisions.md`.

The exact text of the guidance is not written yet (section 13).

## 6. Workflows

The 13 workflows are confirmed (decision 21).

Explainers (decision 42). `09-workflow-explainers.md` has one section for each workflow: what it is, its stages, its gates, its result, the source lines that show what good looks like, and the source parts that must not be copied. It also has a table of good examples for the shared stages. The writer of a workflow file starts from that section. The stage lists of the eight workflows with their own stages are in `09`. They are confirmed (decision 57). Decision 63 changes the order in `hand-off`: the handoff file is written before the save.

What the read of the sources showed:

- `change-feature`: pstack has no guidance for a change to existing behavior. ECC is the only direct source.
- `build-from-spec`: no source has a build procedure that agrees with the decisions. ECC uses the score loop, and mpocock uses parallel agents. The procedure is new: one slice at a time.
- `prototype`: ECC has no prototype workflow. The sources are pstack and mpocock.
- `resume-work`: mpocock has no resume procedure. The sources are pstack and ECC.
- `refactor`: the mpocock architecture skill only proposes a refactor. It is a source for Design only.

On the pipeline, from ECC:

| Workflow | When | Minimum tier | First move in Build |
|---|---|---|---|
| `add-feature` | A capability that does not exist | standard | New failing tests, then build until they pass |
| `change-feature` | A capability works, and different behavior is wanted | trivial | Change the existing tests so that they fail, then the code |
| `fix-defect` | Existing behavior is broken | small | Write a failing regression test, then correct the cause that Diagnose found |
| `refactor` | Same behavior, better structure | standard | Confirm that the tests pass before any change, then change in small steps |
| `build-from-spec` | A specification document to build from | large | Build the scaffold slice. Then build one slice at a time. Each slice is a task. |

`change-feature` permits the trivial tier. `fix-defect` stays at small, because it always has Ground and Diagnose (decision 87).

Stages of `fix-defect` (decisions 58 and 59):

- Small tier: Intake, Ground (short), Diagnose, Build, Verify, Review, Commit.
- Standard and large tiers: Intake, Ground, Diagnose, Challenge, Clarify, Design, Plan, Build, Verify, Review, Commit.
- Diagnose: the builder reproduces the defect and finds the root cause with evidence. It changes no product code in this stage. Design starts from the known cause.
- The regression test is always mandatory. If the code has no correct place for a test, the builder reports that as a finding. The work to make that place becomes part of the correction, and the tier goes up to standard.
- If the tier goes up to standard in Build, the run goes back to Challenge and continues from there through Gate 1 (decision 71): Challenge, Clarify, Design, Plan, Build, Verify, Review, Commit. The Diagnose output stays valid. Only the stages that were skipped run, so Ground and Diagnose do not run again.

Stage order of `build-from-spec` (decision 49):

1. Intake and Clarify: read the document. At Intake, the orchestrator makes a first estimate, from the size of the document and the feature count, of whether the slices fit one session (decisions 62 and 72).
2. Design: order the slices. Gate 1 approves the slice order. If Design shows that the slices do not fit one session, the orchestrator tells the user at Gate 1 and proposes a change to `plan-project` (decision 72). If the user accepts, the same run continues at Split of `plan-project`. The outputs of the completed stages stay valid, so Intake to Design do not run again (decision 76). Steps 3 and 4 below then do not run in this run.
3. Plan: make the tasks.
4. Build: start with the scaffold slice.

A specification that is too large for one session (decision 62): if the slices fit one session, the workflow is `build-from-spec`. If they do not, `plan-project` runs first and makes the tasks. Each group of tasks then runs as its own `build-from-spec` or `add-feature`.

With their own stages, from pstack, changed to fixed stages, the announcement, and the gates:

| Workflow | Purpose |
|---|---|
| `investigate` | A read-only answer with file and line citations |
| `improve-performance` | Measure, diagnose, change, measure again |
| `prototype` | A throwaway test of an idea, to decide a design question. Exempt from the test policy. |
| `plan-project` | Split large work into tasks in the task list, or into GitHub Issues when other people must see them. No code. |
| `author-skill` | Write or change a skill, an agent file, or a workflow |
| `pull-request` | Open and follow a pull request. Only on request. The user merges. |
| `hand-off` | Record the state and the open tasks, write a handoff, and save the two to the state branch of the run |
| `resume-work` | Restore from a state branch, a handoff, or a run directory, load the open tasks into the task list, and continue |

Rules for these workflows:

- `improve-performance` and `plan-project` have the Challenge and Clarify stages at the standard and large tiers (decision 50). At the trivial and small tiers, Challenge runs only on its trigger, and Clarify does not run (decision 81, section 5).
- The orchestrator skips a stage that is not relevant to the task (decision 82). Examples: Clarify in a small `author-skill` run, and Design in a small `plan-project` run.
- In `improve-performance`, the user agrees the metric, the direction, and the stop condition in Clarify. At the small tier, the stage line of the baseline stage states the metric and the target. The user can change them with one reply (decision 50). Trivial work uses the rule of the small tier (decision 87).
- In `improve-performance`, the builder does the Diagnose stage, because it has the shell tool. It changes no product code in that stage (decision 66). Build runs all tests and reports the coverage, because this workflow has no Verify stage (decision 90).
- `prototype` builds in the scratch directory `.ai/runs/<run>/prototype/` by default, inside the run directory (decisions 61 and 70). The builder writes it, because the orchestrator does not write code (decision 74). The state branch carries it, and a later `add-feature` run can read it. A prototype goes next to the real code only when the question needs the real page, and then each file is marked as throwaway (decision 61).
- Throwaway code never passes Gate 2, so `prototype` has no Gate 2. "Keep" means that the decision and the prototype become the input of a new `add-feature` run, where the test policy applies (decision 61).
- `plan-project`, `investigate`, and `prototype` have no Gate 2. `pull-request` has no Gate 2 when nothing is corrected (decisions 68 and 77).
- A run whose result is the input of a later run saves to the state branch at its end, with no `hand-off`. Examples: a `prototype` run after "keep", and a `plan-project` run (decision 75). Section 8 has the details.
- `author-skill` uses the skill linter of `nikki-stack` in the Lint stage, for skill files, agent files, and workflow files (decisions 60 and 69). Section 9 describes the linter.
- `pull-request` reports the failed checks and the comments first. The user selects what to correct. The builder makes the corrections. One Gate 2 covers each group of corrections before the push (decision 48). A round of corrections does not go through its own Build, Verify, and Review. A failed check or a review comment goes to the orchestrator. After the user selects what to correct, the orchestrator gives the feedback to the builder. Verify and Review do not run. Gate 2 comes next (decisions 85 and 86).
- `hand-off` saves the code changes that are not committed as a patch in the run directory. `resume-work` applies the patch (decision 47). The orchestrator writes the handoff file before the save, so that the state branch includes it (decision 63). Section 8 has the details.
- The builder does each stage that writes files, and writes its working files in its own stage directory. In `prototype`, it also writes `prototype/`. The orchestrator writes all other files of the run directory and the handoff file (decisions 57, 63, 73, and 74). `09` names the agent for each stage.

Not adopted: the pstack fleet and unattended playbooks (orchestrate, both autopilots, autonomous-run), swarm, arena, both forensics playbooks, visual-parity, shipping, eval, worktree-cleanup, the other ECC workflow families (`prp-*`, `feature-dev`, `multi-*`, loops, `epic-*`), the ECC generator and evaluator loop, and the mpocock `ask-matt` flow. The workflows file gives the reason for each.

## 7. Agents

| Agent | Stages | Tools | Model tier | Output format | ECC source |
|---|---|---|---|---|---|
| orchestrator | Intake, Clarify, Plan, Commit, stage lines, the run directory, the handoff file | all | the model of the session | stage lines, acceptance criteria, tasks | none. The main agent with `principle-pick-a-workflow`. |
| explorer | Ground | read, search | smallest | entry points, flow, key files, code to reuse | `code-explorer` |
| designer | Design | read, search | largest | design, rejected alternatives, "NOT building" list | `planner`, `architect` |
| critic | Challenge, Design | read, search | largest | numbered items, each with the criterion, the concrete case, the option, and the consequence | new. Criteria and format from ponytail. |
| builder | Diagnose, Build, Verify | read, write, edit, shell, search | middle | what changed, and the proof for each criterion, or for what the task must achieve at the trivial and small tiers (decision 80). In Diagnose: the cause, with the evidence. | `tdd-guide`, with the ponytail build rules |
| reviewer | Review | read, search, shell | middle | numbered findings with severity, file and line, problem, fix, and consequence, then a verdict and a `Not checked:` line | `code-reviewer`, with the ponytail review method |
| security-reviewer | Review, on the trigger | read, search, shell | middle | the same format as the reviewer | `security-reviewer` |

- A model is a tier and not a model name, because the four harnesses have different models (decision 55).
- In the workflows with their own stages, the builder does each stage that writes files (decision 57).
- The builder writes its working files, such as test logs, in its own stage directory of the run directory. In `workflow-prototype`, the builder also writes the `prototype/` directory of the run directory. The orchestrator writes all other files of the run directory and the handoff file (decisions 63, 73, and 74). The orchestrator does not write code.
- The builder does Diagnose in `fix-defect` and in `improve-performance`. It changes no product code in that stage (decisions 58 and 66). The builder has the write and edit tools, so its agent file says this in text.
- A fresh agent starts for each stage.
- The orchestrator decides what each agent gets. The critic gets the criteria and the design, not the conversation.
- The reviewers have the shell tool, as in ECC. Their agent files say in text that they change nothing.
- The orchestrator does the Plan stage. It adds the tasks to the task list and gives each task to the builder in the brief. The designer does not write the tasks.
- Skills use the `principle-` prefix when they help an agent make a decision, and the `workflow-` prefix for a workflow.

Agent files in each harness. One agent file cannot serve all four, because the tool names, the file suffix, and the format are different. The role text of each agent is written one time, and the generator makes one file for each harness.

| Harness | File | Tool limit | Model | Start a subagent |
|---|---|---|---|---|
| Claude Code | `agents/<name>.md` | `tools` | `model` | `Agent` |
| Copilot CLI | `<name>.agent.md` | `tools` | `model` | `task` |
| Devin CLI | `agents/<name>.md`, experimental | `allowed-tools` | `model`, fixed in the file. `run_subagent` takes a profile, not a model. | `run_subagent` |
| Codex CLI | TOML in `.codex/agents/` | none. The agent file says in text which tools it does not use. | in the file | `spawn_agent` |

Not confirmed: that a Codex plugin can supply agent files (the Codex documentation does not say), and that the plugin's own agent files load in Devin cloud. Devin cloud can start subagents (decision 83). The Devin tests that the user does include the check of the agent files.

## 8. Run directory

Path: `.ai/runs/<date>-<time>-<workflow>-<short name>/`.

`hand-off` and `resume-work` do not start a run. They use the directory and the state branch of the run that they save or restore. If no run is active, `hand-off` makes one run directory, because the patch and the state branch need it (decisions 47 and 53).

| File | Written by | Content |
|---|---|---|
| `run.json` | orchestrator | workflow, tier and reason, stage list, state of each stage, session id, branch, state branch |
| `tasks.md` | orchestrator | a copy of the task list as a Markdown checklist. It is the task list itself when the harness has no task tool (decision 84). See section 16. |
| `stages.log` | orchestrator | the stage lines, with the time |
| `request.md` | orchestrator | the user's request in the user's words |
| `decisions.md` | orchestrator | each pushback item and review finding that the user decided |
| `<number>-<stage>/output-<agent>.md` | orchestrator | the output that one agent of the stage returned, not changed and not shortened. One file for each agent that returned output. A number is added when the same agent returns output more than one time in the stage. |
| working files in the directory of a stage that the builder does, such as `06-build/`, `07-verify/`, and the directory of Diagnose | builder (decision 73) | test logs and command output |
| `prototype/`, only in `workflow-prototype` | builder (decision 74) | the throwaway code of the prototype, when it is not next to the real code (decision 70) |
| `tools.jsonl` | a hook | one line for each tool call: time, tool, target, result state |
| a patch, only after `workflow-hand-off` with changes that are not committed | orchestrator | the code changes that are not committed, and the commit that the patch starts from (decision 47). The file name is not decided. |

The handoff file is not in the run directory. The orchestrator writes it in `.ai/.handoffs/` (decision 63).

The orchestrator writes the output of a stage before it starts the next stage. A new session reads `run.json` and continues at the first stage that is not complete.

State branch (decisions 26, 36, 47, 52, 53, 63, 64, 67, 70, 75, and 79). Git ignores `.ai/`, so a cloud session loses the run directory when the container ends. Each run has its own state branch.

- Name: `nikki-stack-state/<run directory name>` (decision 53). One branch for one run. No branch is shared between runs.
- Content: `.ai/runs/<run directory name>/`, which includes `tasks.md`, the patch, and `prototype/` (decision 70), and the handoff file from `.ai/.handoffs/` (decision 63).
- Patch (decision 47): `workflow-hand-off` saves the code changes that are not committed as a patch in the run directory, together with the commit that the patch starts from. `workflow-resume-work` applies it. The handoff makes no commit on the feature branch and has no Gate 2. The commands are not tested.
- When a run saves: in `workflow-hand-off`, and at the end of a run whose result is the input of a later run (decision 75). Examples of the second case: a `workflow-prototype` run after "keep", and a `workflow-plan-project` run. That save needs no `workflow-hand-off`, and holds a handoff file only if the run has one. Other runs do not save at their end.
- Save method, the same in the two cases: a commit made with a temporary index (`GIT_INDEX_FILE`, `git add -f`, `git write-tree`, `git commit-tree`, `git update-ref`), then a push with no force. The working branch, the index, and `HEAD` do not change. This was measured in a scratch repository, without the push to a real remote.
- Fallback (decision 52): the push of the state branch comes first. If the push fails, the workflow commits the same content as the state branch, the run directory and the handoff file, on the session branch, in one commit with a `state:` prefix (decision 67). To test: git ignores `.ai/`, so this commit needs a forced add (`git add -f`). The fallback is not tested. Do not trust it before a push test to a real remote.
- Exception (decisions 64 and 67): the `state:` commit is a named exception to decision 47 and to Gate 2, because it holds only the record of the run. The code changes are in it as a patch file. The second commit, which removes that content, is part of the same exception to Gate 2, because it changes no product code.
- Removal of the `state:` commit (decisions 64 and 67): `workflow-pull-request` removes it before a pull request opens, with a second commit that deletes the run directory and the handoff file from the branch: `git ls-files -z .ai | xargs -0 git rm --cached`, then a commit (decision 89). The local files stay. History does not change, and no force push is necessary. Thus the content of the `state:` commit stays in the history of the branch. This was measured in a scratch repository.
- Restore, in `workflow-resume-work`, and in a later run that needs the run directory of an earlier run and does not find it in `.ai/runs/` (decision 75): `git fetch origin <state branch>`, then `git archive FETCH_HEAD .ai | tar -x` (decision 89). `git restore --source` is not used, because `bash:destructive-command` blocks it. If the state branch does not exist, the restore uses the `state:` commit in the history of the session branch as the source: `git archive <commit> .ai | tar -x`. This also works after the second commit. This applies to `resume-work` and to a later run. The two forms were measured in a scratch repository, not with a real remote.
- No deletion (decision 79): the plugin does not delete state branches, and the orchestrator makes no deletion proposal. The branches stay. The user deletes them by hand if the user wants.
- The exact commands are in `07-beads-test-and-branch-persistence.md`. That file was written for one shared branch and for beads. For one branch for each run, use a different ref name, no merge step between runs, and no `bd` command. Also add the handoff file to the save.

## 9. Hooks

All hooks follow the ECC method: Node, `command` type, JavaScript logic, the ECC flag runner for a switch on each hook, and an automated test for each hook. The one exception is the Python part of `edit:code-quality` (decision 37). The IDs are proposals.

Tests show that pre-tool context reaches the model together with the tool result. Only a deny reaches the model before the tool runs. Thus a hook that must change what the agent does before an edit or a command uses "deny one time": it denies the first try with the guidance as the reason, records the state for the session and the target, and lets the second try pass. If the state write fails, it lets the call pass.

| ID | Event | Prevents | Action | Source |
|---|---|---|---|---|
| `edit:markdown-guidance` | before a Markdown write | Feedback written as rules, unrequested documents | denies one time, with the guidance | new, with the ECC `doc-file-warning` method. Decision 40. |
| `edit:code-quality` | session start, on a prompt, before and after an edit, after a read | Code that breaks a quality rule. It gives the rules for the file type, and it denies 5 rules. | gives guidance, denies | pstack guideline hook, written again in Node. The Ruff runner, the Ruff config read, and the `ast` detector stay in Python. |
| `edit:config-protection` | before an edit | Weaker lint or format config | denies | ECC `config-protection` |
| `bash:skip-git-hooks` | before a shell command | `--no-verify` and similar | denies | ECC `block-no-verify` |
| `bash:destructive-command` | before a shell command | `rm -rf`, force push, hard reset, destructive SQL | denies | ECC `block-destructive-ops`, with its switch on |
| `tool:loop-and-scope` | after a tool call | The same call 5 times, more than 20 files changed | warns | ECC `ecc-context-monitor` |
| `any:user-rules` | several | What the user's own rule files name | denies or warns | ECC `hookify-runtime` |
| `edit:compact-suggestion` | before an edit | Work past a context limit | warns. The warning arrives with the tool result, which is sufficient for advice. | ECC `suggest-compact` |
| `prompt:handoff-flag` | on each prompt | Work past 200k tokens with no handoff | warns | mpocock `handoff-token-flag`, rewritten in Node |
| `tool:run-journal` | after a tool call | none. It writes `tools.jsonl`. | records | new, with the ECC capsule method |
| `session:run-context` | session start | none. It gives the session id, any run to continue, and the reply contract, if the contract file is present. | adds text | new |

`bash:destructive-command` does not change for the state commands (decision 89). The ECC source hook also blocks `git restore --source`, `git checkout <ref> -- <path>`, and `git rm -r`. Section 8 uses commands that the hook does not block. A test runs each state command of section 8 through the hook.

`edit:code-quality`, from `06-code-quality-hook-node-spec.md`:

- The Python source is 2923 lines in 6 files, with 94 rules. 5 rules can deny: `py.comprehension.one-for`, `py.error.bare-except`, `py.function.mutable-default`, `py.import.no-star`, and `ts.binding.no-var`.
- The Node hook is the entry point for each event. It starts the Python part only for a Python file. If Python or Ruff is not found, the hook continues and gives a notice.
- `eslint_loaded.cjs` is JavaScript already and is copied with no change.
- Announcement (decision 29): the hook tells the agent to print one line with the rule IDs, only in a reply that follows issued guidance. The line names `nikki-stack`, not `pstack`.
- The Codex `apply_patch` adapter is ported (decision 30). One patch can change several files, so the engine handles several files in one event.
- Deny form: the JSON form that each harness documents, with exit code 0. Section 12 gives the form for each harness.
- All names, environment variables, and the temporary directory use `nikki-stack`.
- The lint checks of `guideline_lint.py` become a Node test.

Markdown guidance, draft text. The hook gives it as the deny reason:

> This Markdown write is stopped one time. Check these points, then try again.
> 1. Is a file necessary? If the text matters only for this task, keep it in the conversation.
> 2. Is this user feedback? Feedback applies to the task that it was given for. Do not write it to a file.
> 3. Do not write rules. Write what the user said, in the user's words, and the task that it applied to. Do not make it more general.
> 4. If you think a lasting rule is necessary, do not write it. Tell the user in chat, suggest an AGENTS.md entry, and name the mistake that it prevents.
> A later agent reads this file as fact. If the write is still correct, do it again and it will pass.

When it fires: the first write or edit of each Markdown file in a session, at any path. This includes `.ai/`.

Excluded file names, proposed. These are files that a workflow tells the agent to write:

| Excluded | Written by |
|---|---|
| `.ai/runs/*/request.md`, `decisions.md`, `tasks.md`, and `*/output-*.md` | the orchestrator, in a run directory |
| `.ai/.handoffs/handoff_*.md` | the `hand-off` workflow |

Not excluded: `SKILL.md`, agent files, `README.md`, `AGENTS.md`, `CLAUDE.md`, and all other Markdown. A skill file is a place where an agent can write a rule that is larger than what the user said, so the guidance fires there too. The exclusion list is one array in the hook, so the user can change it.

The journal hook removes line breaks, control characters, and secrets from each value, and it has a size limit.

Not taken from ECC: GateGuard, the learning hooks, the ECC session-start injection, the telemetry hooks, `stop-format-typecheck`, `context-gate`.

Skill linter (decisions 60 and 69). It is a script, not a hook. `03-inventory.md` lists it in section 7.

- It is a small linter for skill files, agent files, and workflow files, in Node. `workflow-author-skill` uses it in the Lint stage.
- For each file type it applies the same three rules where they apply: the frontmatter or the TOML keys, that each named file exists, and the links. A Codex agent file is TOML.
- The checks are written again from the `skill-quality` sources in `plugins/skills/skills/skill-quality/scripts/`: `checks/frontmatter.sh`, `checks/links.sh`, and the shared functions in `lib.sh`. `nikki-stack` does not cite that plugin.
- Its specification is not written yet (section 13).

Hooks of other plugins:

- shunt needs an exemption for the ox-vibesec guidelines file. ox-vibesec tells the agent to read the full file, and shunt denies a full read of a long file.
- `nikki-stack` hooks must not return changed tool input for a write or an edit, because ox-vibesec does that.

## 10. Feedback and learning

`nikki-stack` has no piece that records a correction on its own. These source texts are not copied:

- pstack `principle-encode-lessons-in-structure`: "Capture every correction".
- pstack orchestrate playbook: the standing-orders file.
- ECC `delivery-gate`, the `santa-method` "instincts" step, `continuous-learning-v2`, and the ECC session-start injection of learned rules.

The path for a repeated correction: the agent suggests a check or an AGENTS.md entry in chat. The user decides. A check that the user approves can be a rule file for `any:user-rules`.

`nikki-stack` does not mention harness memory (decision 27).

## 11. Context and output

Context:

1. `edit:compact-suggestion` advises a compact at 160k tokens, or 250k for the large window.
2. `prompt:handoff-flag` fires at 200k. It tells the agent to start the `hand-off` workflow.
3. `hand-off` records the state and the open tasks in the run directory, writes a handoff, and saves the two to the state branch of the run. `resume-work` restores and reads them.

Limit: no harness gives the token count to a hook at prompt time or edit time. In Claude Code the hook can read the transcript (not confirmed). In Copilot and Codex the hook estimates from the transcript file or from a count of tool calls. Devin gives a token count only in its `PreCompact` event and gives hooks no transcript, so both hooks use a count of tool calls there.

Output:

- The stage lines are the status messages.
- One short reply contract, injected at session start for the main agent. The user owns this text, because it is a rules file. Draft:

> Reply contract. Give the result first. Then give only what the user must decide, do, or know: a risk, a failure, or unfinished work. Do not describe your steps, list what you read, or offer more work. In a workflow, send one line for each stage and no other status text. If nothing needs the user, stop after the result. Write in ASD-STE100.

## 12. Four harnesses

Capabilities. "Tested" means a real hook ran against a mock model server.

| Capability | Claude Code | Copilot CLI | Codex CLI | Devin CLI |
|---|---|---|---|---|
| Deny a tool call | Yes. Documented. | Yes. Tested. | Yes. Tested. | Yes. Documented. Devin calls plugin hooks "best effort and fail open". |
| Deny reason reaches the model | Yes | Yes, with the JSON form. With exit code 2 the model sees only `hook exited with code 2`. | Yes | Yes. Documented. |
| Context before a tool call | Yes. Documented. Time of arrival not tested. | Yes. Tested. It arrives with the tool result. | Yes. Tested. It arrives with the tool result. | Not known. The two Devin pages disagree. |
| Context after a tool call | Yes | Yes, with the top-level field only | Yes | Yes. Documented. |
| Context on a prompt | Yes | In doubt. The documentation says that the output is dropped. The changelog says that it is included. | Event exists. Not tested. | Yes. Documented. |
| Context at session start | Yes | Yes | Yes | Yes. In Devin cloud the event runs in the background. |
| Skills (`SKILL.md`) | Yes | Yes | Yes | Yes. Loading of reference files on demand is a guess. |
| Predefined agents | Yes | Yes | Yes. No tool limit. | Yes. Experimental. |
| Subagent events | Yes | Yes | Yes | No |
| Plugin supplies hooks | Yes | Yes. The repository does this today. | Not confirmed for the CLI. The repository ships 6 `codex-hooks.json` files. | Yes. The repository does this today. |
| Task list tool | `TaskCreate` and `TaskUpdate`, or `TodoWrite` | the `sql` tool on the `todos` table | `update_plan` | `todo_write`. The Devin hooks documentation names it. Its parameters are not documented, and its availability can change with the mode and the model. When it is not present, Devin uses `tasks.md` in the run directory (decisions 54 and 84). |

Deny form for each harness, exit code 0 in each:

| Harness | Deny | Risk |
|---|---|---|
| Claude Code | `hookSpecificOutput` with `permissionDecision: "deny"` and `permissionDecisionReason` | none known |
| Copilot CLI | top-level `permissionDecision: "deny"` and `permissionDecisionReason` | A Claude Code form in a camelCase hook file is ignored with no message, and the tool runs. `{"decision":"block"}` is also ignored. |
| Codex CLI | `hookSpecificOutput` with `permissionDecision: "deny"` and `permissionDecisionReason` | `permissionDecision: "allow"` with added context makes the hook fail. An unknown key makes the output not valid. |
| Devin CLI | `{"decision":"block","reason":"..."}` | The hook can fail open. The guard hooks are advice in Devin (decision 56). |

Design:

- Hook logic is a JavaScript function that takes a normal event and returns allow, deny, or added context. An adapter for each harness changes the payload and the result. The ECC flag runner reads the Claude Code format, so the adapters go in front of it.
- Each adapter has a test that runs the real deny form of its harness. A guard that uses the wrong form gives no protection and no error, so this test is mandatory.
- The harnesses use different names. Example: `PreToolUse` with `Read` in Claude Code, `preToolUse` with `view` in Copilot, `PreToolUse` with `^read$` in Devin. Codex edits files with `apply_patch`, and `tool_name` is always `apply_patch`.
- Hook file names are different for each harness (`claude-hooks.json`, `copilot-hooks.json`, `codex-hooks.json`, and one for Devin), because Devin and Copilot both read the default names `hooks.json` and `hooks/hooks.json`.
- Skills, workflows, and agent files name a tool by its function. A tool map for each harness gives the real name.
- The dotai generator `scripts/generate-plugin-manifests.py` makes a manifest for each harness. It makes Copilot, Devin, and Codex manifests today.
- Each harness has predefined agents, so the role of each agent is an agent file in each harness. The fallback "role text as a skill" is not necessary, also not for Devin cloud (decision 83). For Codex, this depends on the test in section 13, item 9.
- If a harness cannot do something, the plugin has a fallback for it. The harness is not dropped (`AGENTS.md`). A guard that a harness cannot run as a hook becomes text at session start in that harness.
- The guard hooks are advice in Devin, not a guarantee, because Devin plugin hooks can fail open. The plugin text for Devin says so (decision 56).
- The deny-one-time method works in all four harnesses with a documented or tested mechanism. It does not depend on context before a tool call, so the open Devin question does not block it.

State of the source parts today, from the hook wiring files in dotai:

| Source part | Claude Code | Copilot | Devin | Codex |
|---|---|---|---|---|
| pstack router and playbooks | Yes | Yes, with a tool map | No Devin skill directory | Yes |
| steer Markdown guard | Yes | Yes | Yes | See `08`, section 10 |
| shunt read limit | Yes | Yes | Yes | See `08`, section 10 |
| ox-vibesec | Yes | No | Yes | See `08`, section 10 |
| ECC hooks and agents | Yes | Not wired | Not wired | Not wired |

All Codex hook commands in dotai today are Bash or Python. None is Node.

## 13. Not complete

These parts are deliberately not written yet (decision 78). Each one is written in the build step that uses it. They do not block the approval of the design.

Done since the last version:

- Capability table: `04` and `08`. Section 12 has the result.
- Full read of the principles and the comparison with the ECC rules: `05`. Section 17 has the result.
- Specification of the Node code-quality hook for Claude Code: `06`.
- The save and restore commands for a state branch: `07`. Section 8 has the result.
- The workflow explainers with references (decision 42): `09`. Section 6 has the result.
- The name of the Devin task list tool: `todo_write`. Section 12 has the result.

Still missing:

1. For each workflow, agent, and hook: the exact text or logic, and the four harness entries.
2. The output format for the builder, with the format for Diagnose (decisions 58 and 66).
3. The full prompt of each agent, and the model of each tier in each harness. Decision 55 gives the tiers.
4. The boundary between the security reviewer and ox-vibesec. ox-vibesec has no Copilot wiring.
5. The text of the pull request guidance at Gate 2.
6. `edit:code-quality`: the adapters for Copilot, Codex, and Devin. `06` is for Claude Code only. `06` must also change for decisions 29, 30, and 37: its open points 1, 2, 4, and 5 now have answers.
7. The state branch for one run: the changed commands, with the handoff file in the save (decision 63), and a push test to a real remote. Also a test of the `state:` commit with a forced add of the run directory and the handoff file (decisions 52 and 67), a test of the second commit that removes them (decisions 64 and 67), and the commands and a test for the patch, with new files included (decision 47).
11. The parameters of the Devin task list tool, `todo_write`, and if its list stays after a session ends. The documentation does not give them. Source: `https://docs.devin.ai/cli/extensibility/hooks/lifecycle-hooks`, the table "Tool names you can match". A post-tool hook on `^todo_write$` that records the tool input gives them. This needs a Devin login.
8. A test in Devin with a login: the three-step test in section 6.5 of `08`. Also the check that the plugin's own agent files load in Devin cloud (decision 83). The user does these tests.
9. A test of file edit tools, of hooks that a plugin supplies, and, in Codex, of agent files that a plugin supplies. Do the test of the agent files before build step 4.
10. A review of the research files `04` to `08` by a fresh agent.
13. The specification of the skill linter (decisions 60 and 69): the exact checks for each file type, the command, the output, and its test. Also how the linter reads TOML keys in Node. Decision 37 says that no TOML parser is necessary in Node, but that decision is about the code-quality hook.
14. The number of the Diagnose directory in the run directory. The numbers in section 8 are for the shared pipeline, which has no Diagnose. Also the directory of a stage that runs again, so that the first output is not lost. Examples: the second Build when `fix-defect` goes back to Challenge from Build (decision 71), and a stage that runs again after a failure (decision 85).
15. The form of the throwaway mark on a prototype file that is next to the real code (decision 61). Also how the save after "keep" includes such a file, because it is not in the run directory (decision 75).

## 14. Plugins after nikki-stack is complete

- Stay as separate plugins: ox-vibesec, codebase-memory, shunt, personal-instructions, asd-ste100, skills.
- Turned off: pstack, mpocock, steer, caveman, ponytail, open-code-review.

## 15. Build order

Each step ends with a check in all four harnesses. A fresh agent reviews each step. Work is on a branch from `develop`.

1. A fresh agent reviews the full plan. The user approves the design (decision 78). Each specification in section 13 is written in the step below that uses it.
2. Plugin skeleton: manifests for the four harnesses, the normal event, the four adapters with a deny test for each, the flag runner, the hook test setup.
3. Guard hooks, with a test for each. `edit:code-quality` is last, because it is the largest.
4. Agent files for the four harnesses, the principle skills, and `principle-pick-a-workflow` with the shared pipeline.
5. Run directory, the task list with its `tasks.md` copy, the journal hook, and the state branch.
6. The five pipeline playbooks. Then the eight other playbooks, `hand-off` and `resume-work` included. The skill linter, with a test, comes before the `author-skill` playbook.
7. The user writes the text of the contract file that `session:run-context` reads. Compare replies with and without it.
8. shunt exemption. Turn off the replaced plugins.

## 16. Task list

beads is removed (decision 43). The orchestrator keeps a task list and delegates the tasks.

- The task list is in the task tool of the harness. Section 12 names the tool for each harness.
- The fallback is `tasks.md` in the run directory, when a harness has no task tool. No other file holds the list (decision 84).
- Devin uses `todo_write` when the tool is present, and `tasks.md` when it is not (decisions 54 and 84).
- The format is the pstack format (`plugins/pstack/skills/poteto-mode/SKILL.md`, lines 22 and 141):
  - The first items are the stages of the workflow, copied verbatim. The tasks of the Plan stage come after them.
  - A stage or a task that is not done stays in the list, with one line: `skip: <reason>` (decision 82).
- Each task has its text, its check, and its blocking tasks.
- Only the orchestrator writes to the task list. It gives one task to the builder in each brief. No stage agent changes the list.
- Larger planned work that other people must see goes to GitHub Issues.

Across sessions. The task tool of a harness holds the list for one session. Thus the orchestrator writes a copy, `tasks.md`, in the run directory: at the end of the Plan stage, when a task changes state, and in `workflow-hand-off`. In a harness with no task tool, `tasks.md` is the list itself, and there is no second file (decision 84). `workflow-resume-work` reads `tasks.md` and loads the open tasks into the task tool. The user confirmed this copy (decision 44).

A review finding that stays open after a run becomes a task in `tasks.md` of that run, or a GitHub Issue if the user asks.

## 17. Principle skills

Source: `05-principles-full-read.md`, a full read of all 26 pstack principle skills, the 10 ECC `rules/common` files, and ECC `tdd-workflow`.

Result: 24 skills. `principle-code-quality` is a short form of ten other principles, so three of them are not separate skills (decision 38).

| Principle | Result | Sentence that moves into `principle-code-quality` |
|---|---|---|
| `separate-before-serializing-shared-state` | not a separate skill | "We need a lock" is a design smell to check, not the default answer. |
| `migrate-callers-then-delete-legacy-apis` | not a separate skill | This applies only when no external users depend on backward compatibility. |
| `subtract-before-you-add` | not a separate skill | none. Its two rules for skill authors move to `workflow-author-skill`. |
| `minimize-reader-load` | not a separate skill, as in the inventory | "Before adding a layer or a piece of state, ask: does this reduce reader load somewhere else by at least as much?" |
| `guard-the-context-window` | written again | one of its three pattern lines stays |
| `build-the-lever` | kept, four places written again, and line 18 for decision 51 | its fan-out text is removed |

Source text that conflicts with a decision, and is deleted or written again. `05` has each file and line.

| Conflict | Decision | Where |
|---|---|---|
| Record each correction | 11 | pstack `encode-lessons-in-structure` (not adopted) |
| Fan-out, swarm | 8 | pstack `build-the-lever`, `guard-the-context-window`. ECC `agents.md` "ALWAYS use parallel Task execution". |
| Competing prototypes | 1, 8 | pstack `exhaust-the-design-space` (not adopted) |
| Do not ask the user | 9, 24 | pstack `never-block-on-the-human`, replaced by `principle-when-to-ask` |
| Commit after each test stage | 24 | ECC `tdd-workflow`, `development-workflow.md` |
| Write report and planning files | 6, 7, 13 | ECC `tdd-workflow` evidence report, `development-workflow.md` planning documents |
| A skill cited in a different plugin | `AGENTS.md` | 8 places in the pstack principles |
| Python script, "Claude Code and Codex" only | 28, 30 | pstack `code-quality` |
| A script as the default | 51 | pstack `build-the-lever` line 18, "Default to building the lever". `05` does not list this change. |

`principle-build-the-lever` and `principle-smallest-complete-change` (decision 51): the smallest change is the default. A script is for an edit that repeats in many places, or for work that a reviewer must run again. The two skills state this same rule.

ECC rules against `principle-code-quality`: where a number or a rule differs, the pstack side is kept, because it is stricter (function 40 lines against 50, file 600 against 800, nesting 3 against 4). Four ECC lines are added: the file limit exemption for test, generated, and vendored files, user-facing error messages, no secrets in source, and a query in a loop or a list query with no limit.

## 18. Points that need the user

1. Answered: decision 51. The smallest change is the default.
2. Answered: decision 52. The fallback is a `state:` commit on the session branch. Point 16 has the answer on its removal.
3. Answered: decision 53. The state branch name is confirmed. The plugin does not delete the branch (decision 79).
4. Answered: decision 44. The `tasks.md` copy stays.
5. Answered: decision 54. Devin uses `todo_write` when the tool is present, and `tasks.md` when it is not (decision 84).
8. Answered: decision 45. No draft pull request.
9. Answered: decision 46. `resume-work` continues after its announcement.
6. Answered: decision 55. Agent models are tiers.
7. Answered: decision 56. The guard hooks are advice in Devin.
10. Answered: decision 58. `fix-defect` has a Diagnose stage after Ground, at each tier. The builder does it.
11. Answered: decision 59. The regression test is always mandatory in `fix-defect`.
12. Answered: decision 60. `nikki-stack` has its own small linter for skill files, in Node.
13. Answered: decision 61. The default location is a scratch directory in `.ai/`. Throwaway code never passes Gate 2. Point 22 has the answer on the path.
14. Answered: decision 62. The orchestrator decides at Intake. Point 24 has the answer on the estimate.
15. Answered: decision 63. The orchestrator writes the handoff file, and the save to the state branch includes it. Point 19 has the answer on the fallback.
16. Answered: decision 64. A second commit removes the `state:` commit. Point 19 has the answer on its content and on Gate 2.
17. Answered: decision 79, which replaces decision 65. The orchestrator makes no deletion proposal.
18. Answered: decision 66. The builder does Diagnose in `improve-performance`.
19. Answered: decision 67. The `state:` commit holds the run directory and the handoff file. The second commit removes them and needs no Gate 2.
20. Answered: decision 79, which replaces the deletion parts of decisions 68 and 77. The orchestrator makes no deletion proposal in a run with no Gate 2.
21. Answered: decision 69. The linter also checks agent files and workflow files, with the same three rules where they apply.
22. Answered: decision 70. The path is `.ai/runs/<run>/prototype/`, inside the run directory. Points 25 and 26 have the answers on the writer and on the state branch.
23. Answered: decision 71. The run goes back to Challenge and continues from there through Gate 1. Only the stages that were skipped run.
24. Answered: decision 72. The estimate at Intake uses the size of the document and the feature count. If the slices do not fit, the orchestrator proposes a change to `plan-project` at Gate 1. Point 27 has the answer on the next stage.
25. Answered: decision 74. The builder writes `prototype/`. The orchestrator does not write code.
26. Answered: decision 75. A run whose result is the input of a later run saves to the state branch at its end.
27. Answered: decision 76. The same run continues at Split. The outputs of the completed stages stay valid.

Findings 1 to 10 of the full review, `nikki-stack-research/10-full-plan-review.md`:

- Finding 1. Answered: decision 79. The plugin does not delete state branches. Point 28 has the other part of this finding.
- Finding 2. Answered: decision 80. The criteria come from the task. At the trivial and small tiers, the orchestrator states in the brief what the task must achieve.
- Finding 3. Answered: decision 81. At the trivial and small tiers, the orchestrator shows the Challenge items in the stage line and waits for the user.
- Finding 4. Answered: decision 82. The orchestrator skips a policy that is not relevant, and gives the reason in one line.
- Finding 5. Answered: decision 82. The orchestrator skips a stage that is not relevant, and gives the reason in one line.
- Finding 6. Answered: decision 83. Devin cloud is in scope and can start subagents. No role-text fallback is added.
- Finding 7. Answered: decision 84. The fallback task list is only `tasks.md` in the run directory.
- Finding 8. Answered: decision 85. The feedback goes to the stage that failed. After 3 failures of the same stage, the orchestrator asks the user.
- Finding 9. Answered: decision 86. A round of corrections does not go through its own Build, Verify, and Review.
- Finding 10. Answered: decision 87. `change-feature` permits the trivial tier.

28. Answered: decision 89. The guard does not change. The restore uses `git fetch` and `git archive`.
29. Answered: decision 90. The stage that failed is the stage that made the work.
30. Answered: decision 88. In `plan-project` and `author-skill`, Design and Clarify can run in a small run when they are relevant. Gate 1 applies each time Design runs.

## Changes after decision 102 (2026-12-26, pull request 275)

- 103. The user ordered the removal of parts with no basis in a source. Removed: the hooks `tool:run-journal`, `session:run-context`, `test:deny-marker`, and the script `state-branch.mjs`. The save and restore of a run are plain Git commands in the skill text (decision 89). The fallback `state:` commit is gone. This replaces the fallback part of decision 52, and decisions 64 and 67.
- 104. The user keeps as code: `edit:markdown-guidance` (decisions 11, 12, 40), `run-record.mjs` (decisions 94, 95), `lint-skill-files.mjs` (decisions 60, 69), and one translation module for the four harnesses, `harness-adapters.mjs`.
- 105. No hook loads `reply-contract.md` now. Build step 7 needs a different loader, for example one sentence in `pipeline`.
- 106. The user: pstack already has the pause and resume, and the mpocock handoff skill is good. `workflow-hand-off` and `workflow-resume-work` are that source text (commits `a4af0ec`, and the next one). New text only: commit the work that the pickup needs to a throwaway branch, not the entire `.ai` folder. The state branch `nikki-stack-state/<run>`, `uncommitted.patch`, and the end-of-run save are gone. This replaces decisions 36, 47, 53, 63, 75, and 89.
- 107. The user's rule (2026-12-27): prefer text. A CLI tool only when an action must be deterministic or saves substantial tokens. A hook gives guidance, or blocks an undesirable action and gives guidance. The rule is in `plugins/skills/skills/skill-quality` 1.4.0, section "Text, CLI tool, or hook".
- 108. The 13 workflows are reference files of `principle-pick-a-workflow` (`references/<name>.md`), not skills. Each stage is one file in `references/stages/`, and a workflow lists its stage files and says only what is different.
- 109. `run-record.mjs` and the skill linter are removed. `new-run-id.mjs` prints a run id. The run record is `tasks.md`, kept by text; `run.json` and `stages.log` are gone. The orchestrator saves an agent's output only if a later stage reads it. This replaces decisions 94 and 95, and the linter part of decisions 60 and 69.
- 110. `edit:code-quality` serves the rule files by their metadata: `warn` rules of the language one time for each agent; `block` rules through a linter after the write, only for lines that the edit wrote. Claude Code and Codex block; Copilot and Devin get guidance. The before-write deny, the keyword trigger, and the announcement line are gone. This changes decisions 29, 30, and 37.
- 111. `prompt:handoff-flag` is removed. Context guarding and handoff are separate ideas; `principle-guard-the-context-window` does not name a handoff.
- 112. Reviewer verdict: BLOCK only with a CRITICAL finding; HIGH gives APPROVE with a warning (the ECC rule). An unmet acceptance criterion is CRITICAL.
