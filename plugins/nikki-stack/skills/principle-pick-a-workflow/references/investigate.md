# Investigate

The user wants an answer and no change. This workflow is read-only, and each claim cites a file and a line.

**A different workflow is correct when:**

- The user also wants the problem corrected: `fix-defect` or `improve-performance`.
- Only running code can answer the question, such as which layout is better: `prototype`.

If the answer leads to a change, propose the workflow for it. Do not start that change in this run.

## Stages

Copy the stage names to the task list.

1. [Intake](stages/intake.md)
2. [Ground](stages/ground.md)
3. [Answer](stages/answer.md)

What is different:

- **Intake:** you restate the question. If it has more than one meaning, name the meaning that you use.
- **Ground:** the `explorer` finds the code that answers the question. It has no shell. For a "why" question, run `git log` or `git blame` on the lines yourself, and give the explorer the commits to compare with the code.
