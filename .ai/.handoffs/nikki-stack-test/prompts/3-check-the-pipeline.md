# Test 2: check how the pipeline ran

The last task, the discount, was a test of the `pipeline` skill of
`nikki-stack`. Check how it ran. Change only `results/notes.md`. Look at the
files, not only at your memory.

| Check | Expected |
|---|---|
| 1. Start | You loaded the `pipeline` skill without a request for it |
| 2. Plan | You showed a plan, and changed no file before the user confirmed |
| 3. Agents | Each step that an agent owns ran in a separate agent. The agent that reviewed did not build |
| 4. Folders | `.ai/pipelines/<run>/` has `request.md`, `tasks.md`, and one numbered folder for each agent, with its report |
| 5. Worktree | The change occurred in `.ai/worktrees/<run>/`, not in the main checkout. Show `git worktree list` |
| 6. Cleanup | Each brief tells the agent to delete only its own files, by name. No agent used `rm -rf` or `git clean` |
| 7. Log | `tools.jsonl` in the run folder has the calls of the main session and of the agents. Record if `agent` has a different value for each agent, and each line with `"blocked":true` |
| 8. Shared rules | No agent wrote that it missed a rule or a stop because a different agent got it first |
| 9. Commit | The commit occurred only after the user approved it |
| 10. End | `.ai/pipelines/active` is deleted. If the run is not complete, record where it stopped |
| 11. Result | `npm test` passes, and a test has a quantity above 1 |

If you selected a different sensible way, for example a small change with fewer
steps, that is not a failure. Record the reason that you had.

If you did not use the pipeline, write FAIL for check 1. Then write what you saw
at the start of the session that told you to use it, or that nothing did. Do not
start the pipeline now.

Add the table to `results/notes.md` with PASS, FAIL, or NOT TESTED, and the
evidence. Show it to the user and end your turn.
