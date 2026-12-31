# Investigate

The user wants an answer and no change. No product file changes, and each claim cites a file and a line. If the question has more than one meaning, the plan names the meaning that is used.

1. **Explore**, `explorer`: find the code that answers the question. For a "why" question, the main session first runs `git log` or `git blame` on the lines and names the commits in the brief, because the `explorer` has no shell.
2. **Answer**, main session: open the cited lines that decide the answer, and confirm that they say what the report says. If a claim has no source, run Explore again for that claim, or mark it as inferred. Then write the answer.

**Result:** an answer in this order. Leave out a part that does not apply.

1. The answer, in one to three sentences.
2. How it works or why, each claim with its `path:line` or commit.
3. For a choice between options: a table of the tradeoffs, and the recommended option.
4. What was inferred and not seen in a source.
5. What was not found, and where the search looked.

Explain how the parts work together, not the source line by line. If the question has a wrong premise, say so first, with the line that shows it. If the answer leads to a change, propose the workflow for it. Do not start that change in this run.
