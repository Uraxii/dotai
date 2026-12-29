# Plan a project

The work is too large for one session. The result is a design, split into tasks that later runs build. No code is written.

1. **Explore**, `explorer`: find how the area works now, and which code to reuse.
2. **Challenge**, `critic`: challenge the request. *Standard, large.*
3. **Criteria**, user: agree what done means, what is out of scope, and who must see the tasks. *Standard, large.* At the smaller tiers, only when a decision is open.
4. **Design**, `architect`: make one design that meets the criteria. *Standard, large.* At the smaller tiers, only when the tasks depend on a structure that does not exist yet.
5. **Challenge the design**, `critic`. Each time Design runs.
6. **Approve the design**, user. Each time Design runs.
7. **Split**, main session: split the work into tasks by `principle-sequence-verifiable-units` and the rules below.
8. **Approve the split**, user: show the split as a numbered list. If the user wants a change, correct the list and show it again.
9. **Publish**, main session: write the tasks to `tasks.md`. If other people must see them, also make one GitHub Issue for each task, blocking tasks first, so that each issue can name the issues that block it.

## Rules for the split

- A task is a thin, complete path that a person can see or a test can check. One layer of the product is not a task.
- A new agent can do the task in one session, with only the design and the text of the task.
- Work that makes later tasks easier comes first.
- Put the tasks into groups. Each group is one later run. Name its workflow, `build-from-spec` or `add-feature`.

> 1. **Read the config file** (group A, `add-feature`)
>    - Delivers: `app --config x.json` starts with the values of the file
>    - Check: the end-to-end test for `--config` passes
>    - Blocked by: none

**Result:** the approved design, if Design ran, and the tasks. The last line of the run names this run and the first group that can start. Each later run reads the design and its group of tasks from the directory of this run.
