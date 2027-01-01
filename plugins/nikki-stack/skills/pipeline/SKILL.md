---
name: pipeline
description: "Entry point for all work in a repository. Use when a request starts: a defect report, or a request to build, change, fix, refactor, investigate, speed up, prototype, or plan something, to write a skill, to open a pull request, or to resume work. Does a one-line change directly. For other work, selects a workflow, shows the plan, waits for the user to confirm, and gives each step to an agent."
license: MIT
metadata:
  version: 2.2.0
  author: Uraxii, Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/orch-pipeline
---

# Pipeline

This skill is for the main session. An agent that was started with a brief does not follow it. That agent follows its brief.

A workflow is a list of steps, and each step has one owner. The workflow file says what happens and in which order. The agent files say how each agent works and what it returns. In a run, the main session writes no code and no product file, also for a small correction.

## Start here

The pipeline directory is `.ai/pipelines/` at the root of the checkout. It has one run directory for each run, and the file `active` with the name of the current run.

- **A chat reply** needs no workflow. Reply.
- **The `active` file exists, and this session did not start that run:** a run is not complete. Tell the user, and use `resume-work` if the request continues it.
- **All other requests:** read only the code that shows the size of the change.

If one line of the product must change, change it now. This also applies when a defect report proves to need one line. Use no workflow, no plan, and no announcement. If the line has logic, also write or change a test for it. The test does not count as a line. Run the tests, and tell the user the result.

For all other work:

1. Select a workflow and a tier.
2. Read the workflow file, and show the plan. End the turn. Start no agent and change no file before the user confirms.
3. After the user confirms, make the run record and do the steps.

`resume-work` starts no new run and needs no plan.

## Select a workflow

| Workflow | Use it when | Not for | Minimum tier |
|---|---|---|---|
| [`add-feature`](references/add-feature.md) | A capability does not exist yet | A specification document: `build-from-spec` | standard |
| [`change-feature`](references/change-feature.md) | A capability works, and different behavior is wanted | Wrong behavior or an error: `fix-defect` | trivial |
| [`fix-defect`](references/fix-defect.md) | Existing behavior is broken | Only the cause, with no correction: `investigate` | small |
| [`refactor`](references/refactor.md) | The behavior stays the same, and the structure improves | Speed: `improve-performance` | standard |
| [`build-from-spec`](references/build-from-spec.md) | There is a specification document, and its slices fit one session | More than one session: `plan-project` first | large |
| [`investigate`](references/investigate.md) | The user wants an answer and no change | A question that only running code can answer: `prototype` | none |
| [`improve-performance`](references/improve-performance.md) | Something is slow, and a number can show it | A wrong result: `fix-defect` | trivial |
| [`prototype`](references/prototype.md) | Throwaway code can answer one design question | No open decision: `add-feature` | none |
| [`plan-project`](references/plan-project.md) | The work is too large for one session. No code. | Work that one open question blocks: `prototype` first | none |
| [`author-skill`](references/author-skill.md) | The result is a skill, an agent file, or a workflow file | Mainly code, such as a hook: the workflow that fits the code | none |
| [`pull-request`](references/pull-request.md) | The user asks for a pull request. The user merges. | A change that is not committed: finish its run first | none |
| [`resume-work`](references/resume-work.md) | Earlier work continues from a handoff | | none |

If two workflows fit, select the one that matches the result that the user wants.

## Select a tier

Take the highest tier that one of the signals reaches, and raise it to the minimum tier of the workflow:

| Tier | Size of the change, without tests | New dependency or contract | Open design choices |
|---|---|---|---|
| trivial | 1 file, a few lines | none | none, the change is obvious |
| small | 1 file or 1 function, or a few lines in 2 or 3 files | none | none after the code is read |
| standard | more than that, in 2 to 5 files | perhaps a new internal module | one real choice |
| large | many files, or cross-cutting | an external dependency, a public API, or a specification | several |

The tier is the size of the change, not the importance of its area. A correction of 4 lines in payment code is small.

**Security triggers:** authentication or authorization, user input, database queries, file system paths, external API calls, cryptography, secrets, payments. A trigger adds the **Security review** step. It does not raise the tier.

## The plan

Start from the steps of the workflow for the tier. A step with tiers after it runs only in those tiers. Do not make a new workflow. The plan can skip a step that is not relevant, repeat a step, or take a step from a different workflow. Give each change its reason in one line.

- **Challenge at the trivial and small tiers** runs when the workflow has that step and the request says how to do the work: a mechanism, a library, a structure, a file layout, or a new option. If the `critic` returns items, wait for the user. If not, continue.
- **Each time Design runs,** Challenge the design and Approve the design run too, at each tier.
- **During the run,** skip a step that proves not relevant, and give the reason in its line.
- **Never skip** the regression test in `fix-defect`, or the user's approval of a design or a commit when the workflow reaches it.

Give the facts, the plan, and one word to confirm:

> The coupon discount ignores the quantity in `src/coupon.js`, and `src/refund.js` has a copy of the same formula.
>
> **Plan:** `fix-defect`, small: about 4 lines in 2 files, no open design choice.
>
> **Steps:** Explore, Diagnose, Build, Verify, Review, Approve the commit.
>
> **Changes:** Add Measure the baseline before Build, from `improve-performance`: the query time must not go up.
>
> I recommend this plan. Reply "ok" to start, or say what to change.

If the reply changes the plan, apply the change and start. Show the plan again only if a choice is still open. The user can change the workflow or the tier at any time.

## Give a step to an agent

Read the file of the harness before the first agent starts: [Claude Code](references/harnesses/claude-code.md), [Copilot](references/harnesses/copilot.md), [Codex](references/harnesses/codex.md), [Devin CLI and Desktop](references/harnesses/devin-local.md), or [Devin Cloud](references/harnesses/devin-cloud.md).

Start a fresh agent for each step, one step at a time. The agent that reviews is never the agent that built. The agent reads the step in the workflow file, so the brief does not repeat it:

> Workflow: `fix-defect`, step **Build**.
> Task: apply the discount to each item, not to the order.
> Must achieve: the refund and the order show the same amount.
> Inputs: `/repo/.ai/pipelines/<run>/02-diagnoser/output-diagnoser.md`
> Decisions: the user keeps the rounding as it is.
> Size: about 4 lines in 2 files. Coverage threshold: 80 percent.
> Home directory: `/repo/.ai/pipelines/<run>/03-programmer/`
> Worktree: `/repo/.ai/worktrees/<run>/`. Make your changes here.
> Cleanup: delete only files that you made. Use `rm <file>` with each file name, then `rmdir <directory>` for an empty directory. Do not use `rm -rf` or `git clean`, because they stop the work to ask the user. If there are too many files to name, leave them and give their directory in your report.

- Use the name of the step, not its number.
- Copy the cleanup line into each brief. Obey it in the main session too.
- For an agent that does not change the product, the worktree line ends with "Read and run it. Do not edit it." If the run has no worktree, leave the line out.
- Give file paths, not pasted files. Give only the earlier outputs that the step needs.
- Give one task in each brief. Ask for more only when a result leaves a doubt, and name the doubt.
- Give the `critic` the request in the user's words, or the design. Do not give it the conversation.
- State the decided points, so that the agent does not raise them again without a new concrete case.
- For a step from a different workflow, name that workflow.
- If the report does not list a skill that the step adds, the step is not done.

When a step ends, send one line with its name, its position, and its result. Send no other text between steps, unless the user must act:

> Verify (4/6): all 3 checks pass, coverage 84 percent.

## Decisions of the user

The work stops only for a step that the user owns, for Challenge items, or when a step fails 3 times. See `principle-when-to-ask`.

**Criteria.** Show the Challenge items first, and get a decision on each. Then ask a small number of questions. Write the criteria by `principle-acceptance-criteria`, and save them with the answers in `decisions.md`. When this step does not run, write no criteria and ask nothing. The brief then says what the task must achieve, from the request.

**Approve the design.** Show the design, the rejected alternatives, the "NOT building" list, and each item of the `critic` with a recommendation. Write no product code until the user approves. If the user wants a change, the `architect` corrects the design, and the user sees it again.

**Approve the commit.** Commit only after the user confirms, in the worktree of the run. Show:

1. The summary of the change and the commit messages, one commit for each logical change, in the format of the repository.
2. The base branch that the repository instructions name, a draft title and body for a pull request, and the statement that no pull request opens until the user asks.
3. The coverage before and after, if the project was below 80 percent before the run. The user decides.
4. The open findings that are not blocking. The user decides each one.

If the user wants a change, go back to the step that made the work. The steps after it run again.

Apply feedback to this run by `principle-feedback-stays-in-the-conversation`.

## When a step fails

A step fails when a check fails, when a review has a blocking finding, or when the step does not give its result. First sort a review finding by `principle-finding-needs-a-case`.

1. Go back to the step that the workflow names, and give it the feedback. If the workflow names none, run the same step again. Then run the steps after it again, by "A second round" below.
2. After 3 failures of the same step, stop. Tell the user what failed and what was tried, and ask how to continue.

**A second round.** A Verify, Review, Security review, or Challenge that runs again after a correction answers only two questions: is each finding of the previous round fixed, and is the correction itself correct, including what it broke? It looks for no new issues in other code. Put only these two inputs in the brief, after the usual lines:

- **The findings** of the previous round: the path of that report, and which findings went back for correction.
- **The correction diff.** In the worktree, run `GIT_INDEX_FILE=<run directory>/index git add -A && GIT_INDEX_FILE=<run directory>/index git write-tree` before the correction and again after it, with the full path of the run directory. It makes no commit and stages nothing in the worktree, and it prints an ID of all the files that Git does not ignore, also the new ones. Save the output of `git diff <first ID> <second ID>` in the run directory, and give its path. For a design, save the `diff` of the two design reports.

A step that did not run before gets the full change.

A diagnosis without a cause is a failure of Diagnose. Run it again with the causes that are already ruled out. No correction starts from a guess.

A coverage below 80 percent is a failure only if the project was at 80 percent or more before the run. If it was below, the coverage must not go down.

## The run record

`node <skill directory>/scripts/make-run-directories.mjs` makes the directories. Each command prints the full path.

**When the user confirms the plan,** use `run <workflow> <short name>`. It makes the run directory and writes its name to the `active` file. Then write in the run directory:

- `request.md`: the request in the user's words.
- `tasks.md`: the task list. Its first lines give the workflow, the tier, the branch, and the worktree.

**If the run will change the product,** use `worktree <branch> <base>` before the first agent. For a branch that exists, leave out the base. If a checkout already has that branch, use that checkout as the worktree. A new worktree has only committed files: the first agent that runs the tests installs the dependencies. If the request needs changes that are not committed, ask the user.

**The task list** is in the task tool of the harness, with a copy in `tasks.md`. If there is no task tool, `tasks.md` is the list. Only the main session changes it. The first items are the steps of the plan, with their names copied. The tasks of Split come after them. A step or a task that is not done stays in the list with its reason:

```markdown
- [x] Explore
- [ ] Design, `skip: the user gave the design`
- [ ] Correct the token check
  - Check: `npm test` passes
  - Way back: revert `src/token.js`
  - Blocked by: none
```

`resume-work` uses the directory of the run that continues. Its steps go only to the task tool. `tasks.md` holds the work that continues.

**Before each step that an agent does,** use `agent <agent>`. It makes the home directory, for example `02-diagnoser`. A step that runs again gets a new directory and a new line in `tasks.md`. The agent writes its report there. If it replies with the full text, save the text there. The main session writes all other files of the record. Write no script of your own for the record.

**When the user decides** on a Challenge item or a finding, add the item and the decision to `decisions.md`.

**At the end of the run,** delete the `active` file. `resume-work` writes it again if it is missing. Give the path of the worktree. Do not remove it: `git worktree remove` deletes ignored files with no message. The user decides. An open finding becomes a task in `tasks.md`, or a GitHub Issue if the user asks. Larger planned work that other people must see goes to GitHub Issues.

When context fills up, use `principle-guard-the-context-window`.
