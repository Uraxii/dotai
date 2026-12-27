# Split

**Agent:** you

**What it does:** You split the work by the rules below, and the user approves the split. Follow `principle-sequence-verifiable-units`. Also:

- A task is a thin, complete path that a person can see or a test can check. One layer of the product is not a task.
- A new agent can do the task in one session, with only the design and the text of the task.
- Work that makes later tasks easier comes first.
- Put the tasks into groups. Each group is one later run. Name its workflow, `build-from-spec` or `add-feature`.

**Gate:** Show the split as a numbered list, and wait for the approval of the user:

> 1. **Read the config file** (group A, `add-feature`)
>    - Delivers: `app --config x.json` starts with the values of the file
>    - Check: the end-to-end test for `--config` passes
>    - Blocked by: none

If the user wants a change, correct the list and show it again.

**Leaves:** the approved split, for [Publish](publish.md).
