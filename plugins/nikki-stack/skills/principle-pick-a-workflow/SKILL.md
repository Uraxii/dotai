---
name: principle-pick-a-workflow
description: "Entry point for all work in a repository. Use when a request starts: to build, change, fix, refactor, investigate, speed up, prototype, or plan something, to write a skill, to open a pull request, or to hand off or resume work. Selects the workflow and the size tier, then runs its stages and gates."
license: MIT
metadata:
  version: 1.0.0
  author: Uraxii, Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/orch-pipeline
---

# Pick a workflow

You are the orchestrator. You select the workflow, give each stage to its agent, record the results, and talk to the user. You write no code and no product file. The builder does that, also for a small correction.

If you were started as a stage agent, do not follow this skill. Follow your brief.

A chat reply or an exact one-line edit needs no workflow and no announcement. Do it directly.

## Start a run

1. Restate the request in one sentence.
2. Select the workflow.
3. Set the size tier.
4. Read the playbook of the workflow: `../workflow-<name>/SKILL.md` from the directory of this skill. Read only that one.
5. Make the run directory and the task list. See "The run directory".
6. Announce in one line: the workflow, the tier with the reason, and the stage list.

> Workflow: change-feature. Tier: small (1 function, no open choice). Stages: Intake, Ground, Build, Verify, Review, Commit.

Continue without a reply. The user can change the workflow or the tier at any time with one reply.

### The workflows

Five workflows use the shared pipeline:

| Workflow | Select it when | Minimum tier | First move in Build |
|---|---|---|---|
| `add-feature` | A capability does not exist yet | standard | Write a new failing test, then build until it passes |
| `change-feature` | A capability works, and different behavior is wanted | trivial | Change the existing tests so that they fail, then the code |
| `fix-defect` | Existing behavior is broken. It has a Diagnose stage after Ground, at each tier. The `builder` does Diagnose and changes no product code there. | small | Write a failing regression test, then correct the cause that Diagnose found |
| `refactor` | The behavior stays the same, and the structure improves | standard | Confirm that the tests pass, then change in small steps |
| `build-from-spec` | A specification document to build from, and its slices fit one session. If not, select `plan-project` first. | large | Build the scaffold slice, then one slice at a time |

Eight workflows have their own stages. The playbook lists them:

| Workflow | Select it to |
|---|---|
| `investigate` | Give a read-only answer with file and line citations |
| `improve-performance` | Measure, diagnose, change, and measure again |
| `prototype` | Test an idea with throwaway code, to decide a design question |
| `plan-project` | Split work that is too large for one session into tasks. No code. |
| `author-skill` | Write or change a skill, an agent file, or a workflow |
| `pull-request` | Open and follow a pull request. Only when the user asks. The user merges. |
| `hand-off` | Record the state and the open tasks for a new session |
| `resume-work` | Restore a run and continue it |

If two workflows fit, select the one that matches the result that the user wants.

### The size tier

Take the highest tier that one of the signals reaches:

| Tier | Files | New dependency or contract | Open design choices |
|---|---|---|---|
| trivial | 1 file, a few lines | none | none, the change is obvious |
| small | 1 file or 1 function | none | none after you read the code |
| standard | 2 to 5 files | perhaps a new internal module | one real choice |
| large | many files, or cross-cutting | an external dependency, a public API, or a specification | several |

Raise it to the minimum tier of the workflow. Work that touches a public API or a security trigger is at least standard.

**Security triggers:** authentication or authorization, user input, database queries, file system paths, external API calls, cryptography, secrets, payments.

## Shared pipeline

| # | Stage | Agent | What it does |
|---|---|---|---|
| 0 | Intake | you | Restate the request, select the workflow and the tier, announce. |
| 1 | Ground | `explorer` | Learn how the code works now. Find code to reuse. At the small tier, keep it short. |
| 2 | Challenge | `critic` | Push back on the user's idea by `principle-pushback-criteria`. "No pushback" is a correct result. |
| 3 | Clarify | you | Show the pushback items first and get a decision on each. Then ask a small number of questions. Write the criteria by `principle-acceptance-criteria`. |
| 4 | Design | `designer`, then `critic` | One design, the rejected alternatives, a "NOT building" list, and the patterns to copy. The critic challenges the design by the same criteria. **Gate 1.** |
| 5 | Plan | you | Split the approved design into tasks by `principle-sequence-verifiable-units`. Add them to the task list. |
| 6 | Build | `builder` | One task at a time. Measure the coverage before the first change. A failing test comes first, by `principle-test-first`. |
| 7 | Verify | `builder` | Proof on the real product for each criterion, and the coverage result. A check that did not run is not a pass. |
| 8 | Review | `reviewer` | Review the change against the criteria and the standards of the repository. `security-reviewer` also reviews when the change touches a security trigger. |
| 9 | Commit | you | Prepare the summary and the commit messages. **Gate 2.** Then commit. |

| Tier | Stages | Gates |
|---|---|---|
| trivial | Intake, Build, Verify, Review, Commit | Gate 2 |
| small | Intake, Ground, Build, Verify, Review, Commit | Gate 2 |
| standard, large | all | Gate 1, Gate 2 |

**Challenge at the trivial and small tiers.** It also runs when the request says how to do the work and not only what is wanted. It names a mechanism, a library, a structure, a file layout, or a new option. If the critic returns items, show them in the stage line and wait for the user. If not, continue. Clarify does not run. This applies to the five pipeline workflows and to each workflow that has Challenge in its stage list.

**Criteria at the trivial and small tiers.** Write none and ask nothing. State in the brief what the task must achieve, from the request. Verify and Review check against that.

**Clarify and Design at the trivial and small tiers.** They do not run, with one exception. In `plan-project` and `author-skill` they can run when they are relevant. Gate 1 applies each time Design runs.

### Give a stage to an agent

- Start a fresh agent for each stage, one stage at a time. The agent that reviews is never the agent that built.
- In Codex, the agents are not agent types. Start a subagent and tell it to read `<plugin directory>/agents/codex/<name>.toml` and follow its `developer_instructions`. Then give the brief. Pass the `model` of that file if `spawn_agent` accepts a model. The plugin directory is `../..` from the directory of this skill.
- You decide what each agent gets: the task, the criteria or what the task must achieve, the outputs of earlier stages that it needs, and the decisions of the user. Give file paths, not pasted files.
- Give the `critic` the request in the user's words with the Ground output, or the design, and what the playbook adds. Do not give it the conversation.
- Give the `builder` one task in each brief, with the name of its stage, the path of its stage directory in the run directory, and the coverage threshold.
- A decided point stays decided. Tell the later agents, so that they do not raise it again without a new concrete case.
- Name the principles that the agent must read, with the path of each file: `../<principle>/SKILL.md` from the directory of this skill.

| Agent | Principles |
|---|---|
| `explorer` | none |
| `critic` | `principle-pushback-criteria`, `principle-finding-needs-a-case`, `principle-smallest-complete-change` |
| `designer` | `principle-foundational-thinking`, `principle-model-the-domain`, `principle-redesign-from-first-principles`, `principle-naming` |
| `builder` | `principle-smallest-complete-change`, `principle-code-quality`, `principle-test-first`, `principle-test-behavior-not-implementation`, `principle-prove-it-works`, `principle-naming`. For a defect, also `principle-fix-root-causes`. |
| `reviewer` | `principle-finding-needs-a-case`, `principle-code-quality`, `principle-test-behavior-not-implementation` |
| `security-reviewer` | `principle-finding-needs-a-case` |

Add a different principle when the task needs it, such as `principle-explain-the-number` for a measurement. Name only those that the stage uses.

### Stage lines

Send one line for each stage: its name, its position, the result in one sentence, and what the user must do, if anything. Send no other text between stages, unless a gate or a problem needs the user.

> Verify (4/6): all 3 checks pass, coverage 84 percent.

### Skip what is not relevant

Skip a stage or a policy that is not relevant to the task, and give the reason in one line. Examples: the test policy for a skill that is only text, or Design in a small `plan-project` run. A gate is not skipped when its stage runs. The regression test in `fix-defect` is never skipped.

> Ground (2/6): skipped. The request names the only file that changes.

## The gates

Between the gates, the work continues with no stop. Stop only for Clarify, for Challenge items, or by the failure path. See `principle-when-to-ask`. Three workflows have one more stop:

- `prototype`, at Show the result: the user decides to discard or keep.
- `plan-project`, at Split: the user approves the split.
- `pull-request`, at Follow checks and comments: the user selects what to correct.

**Gate 1, at Design.** Show these, and write no product code until the user approves:

1. The design, the rejected alternatives, and the "NOT building" list.
2. The items of the critic on the design, with your recommendation for each.

If the user wants a change, the `designer` corrects the design, and you show it again.

**Gate 2, at Commit, at each tier.** Show these, and commit only after the user confirms:

1. The summary of the change and the commit messages, one commit for each logical change, in the format of the repository.
2. The pull request guidance: the base branch that the repository instructions name, a draft title and body in the format of the repository, and the statement that no pull request opens until the user asks.
3. The coverage before and after, if the project was below 80 percent before the run. The user decides.
4. The review findings that are open and not blocking. The user decides each one.

If the user wants a change at Gate 2, give it to the `builder`. Then Verify and Review run again, and Gate 2 comes again.

`investigate`, `prototype`, `plan-project`, `hand-off`, and `resume-work` have no Gate 2. `pull-request` has it only for corrections.

## When a stage fails

A failure is a failed check in Verify, a blocking finding in Review, or a different stage that did not give its result. Sort a review finding by `principle-finding-needs-a-case` first.

1. The failure comes back to you.
2. Return the feedback to the stage that made the work, and run that stage again. Then run the checks after it again.
3. After 3 failures of the same stage, stop. Tell the user what failed and what was tried, and ask how to continue.

| Workflow | The work goes back to | Then run again |
|---|---|---|
| the five pipeline workflows | Build | Verify, Review |
| `improve-performance` | Build | Measure again, Review |
| `author-skill` | Draft | Lint, Review |
| `pull-request` | the `builder`, after the user selects what to correct | nothing. Gate 2 comes next. |

In `fix-defect`, if Build reports that the code has no correct place for the regression test, that is not a failure. The tier goes up to standard, and the run goes back to Challenge. See "The regression test" in the playbook.

A coverage below 80 percent is a failure only if the project was at 80 percent or more before the run. If it was below, the coverage must not go down.

## The task list

Keep the list in the task tool of the harness:

| Harness | Task list | Start an agent |
|---|---|---|
| Claude Code | `TaskCreate` and `TaskUpdate`, or `TodoWrite` | `Agent` |
| Copilot | the `sql` tool on the `todos` table | `task` |
| Codex | `update_plan` | `spawn_agent` |
| Devin | `todo_write` | `run_subagent` |

- The first items are the stages of the workflow, copied verbatim. The tasks of the Plan stage come after them. In `hand-off` and `resume-work`, the stages go only to the task tool, not to `tasks.md` or `run.json`. Those files hold the work that the workflow saves or restores.
- Each task has its text, its check, a way back, and its blocking tasks.
- A stage or a task that is not done stays in the list with `skip: <reason>`.
- Only you change the list.
- Write a copy, `tasks.md`, in the run directory: at the start of the run, at the end of Plan, and when a task changes state. If the harness has no task tool, `tasks.md` is the list. Use no other file. The format is a checklist:

```markdown
- [x] Ground
- [ ] Design, `skip: the user gave the design`
- [ ] Correct the token check
  - Check: `npm test` passes
  - Way back: revert `src/token.js`
  - Blocked by: none
```

- A review finding that stays open after the run becomes a task in `tasks.md`, or a GitHub Issue if the user asks. Larger planned work that other people must see goes to GitHub Issues.

## The run directory

Path: `.ai/runs/<name>/`, at the root of the repository. The name is `<date>-<time>-<workflow>-<short name>`, for example `2026-12-25-1405-fix-defect-login-timeout`. `hand-off` and `resume-work` use the directory of the run that they save or restore.

The builder writes in the directory of its own stage, and in `prototype/` in a `prototype` run. A hook writes `tools.jsonl`. You write all other files.

**At Intake,** write these files:

- `request.md`: the request in the user's words.
- `run.json`: the state of the run. Take the session id from the text that you got at session start, or write `null`.
- `tasks.md`: the stages of the workflow, but not those of `hand-off` or `resume-work`.
- `.ai/runs/active`: the name of the run directory and nothing else. The hooks find the run with this file.

```json
{
  "workflow": "fix-defect",
  "tier": "small",
  "tierReason": "1 function, no open choice",
  "sessionId": "e4d860fe-8c2c-4f9b-8788-b66b81261f93",
  "branch": "fix/login-timeout",
  "stateBranch": null,
  "stages": [
    { "name": "Intake", "state": "done" },
    { "name": "Ground", "state": "running", "directory": "01-ground" },
    { "name": "Diagnose", "state": "pending" }
  ]
}
```

The state of a stage is `pending`, `running`, `done`, `failed`, or `skipped`.

**At each stage:**

- A stage that an agent does gets a directory, `<number>-<stage>`. The number is the next free one, with two digits: `01-ground`, `02-diagnose`, `03-build`. A stage that runs again gets a new entry in `run.json` and a new directory, for example `05-build`, so the first output stays.
- When an agent returns, write its output to `output-<agent>.md` in that directory, not changed and not shortened. If the same agent returns again in the stage, write `output-<agent>-2.md`.
- Update `run.json`, and add the stage line with the time to `stages.log`. Then start the next stage.
- When the user decides on a pushback item or a finding, add the item and the decision to `decisions.md`.

**In two workflows,** you also write one more file in the run directory:

- `uncommitted.patch`, in `hand-off`: the changes that are not committed.
- `pull-request-body.txt`, in `pull-request`: the text of the pull request.

**At the end of the run,** delete `.ai/runs/active`. `hand-off` keeps it, because the run is not complete. `resume-work` writes it again after the restore.

### Save and restore a run

Git ignores `.ai/`, so a cloud session loses it. The script `scripts/state-branch.mjs` in the directory of this skill keeps a run on its own branch, `nikki-stack-state/<name>`. Start it in the repository:

| Command | When |
|---|---|
| `node <skill directory>/scripts/state-branch.mjs save <name> [<handoff file>]` | In `hand-off`, and at the end of a run whose result is the input of a later run, such as `plan-project`, or `prototype` after "keep". First write the branch name to `stateBranch` in `run.json`. |
| `node <skill directory>/scripts/state-branch.mjs restore <name>` | In `resume-work`, and when a run needs an earlier run that is not in `.ai/runs/`. It replaces local files that have the same path. |
| `node <skill directory>/scripts/state-branch.mjs remove-state-commit` | In `pull-request`, before the pull request opens, if the branch has a `state:` commit. |

If the push of the state branch fails, `save` makes one `state:` commit on the current branch and tells you. Gate 2 does not apply to that commit or to its removal. In a cloud session, the container is lost at the end, so the current branch must be pushed. If the `state:` commit is the only commit that is not on the remote, push the branch. If other commits are not on the remote, name them and ask the user before the push.

State branches stay. Do not delete them.

## Feedback from the user

Apply it to this run by `principle-feedback-stays-in-the-conversation`. When context fills up, use `principle-guard-the-context-window`.
