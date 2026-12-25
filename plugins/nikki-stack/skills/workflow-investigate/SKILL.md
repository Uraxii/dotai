---
name: workflow-investigate
description: "Playbook of the investigate workflow. Use when principle-pick-a-workflow selects it: the user asks how the code works, why it is built this way, or which option is better, and wants no change."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Uraxii, Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/poteto-mode/playbooks/investigation.md
---

# Investigate

The user wants an answer and no change. This workflow is read-only, and each claim cites a file and a line.

**A different workflow is correct when:**

- The user also wants the problem corrected: `fix-defect` or `improve-performance`.
- Only running code can answer the question, such as which layout is better: `prototype`.

If the answer leads to a change, propose the workflow for it. Do not start that change in this run.

## Stages

Copy the stage names to the task list.

1. Intake
2. Ground
3. Answer

What each stage does:

- **Intake:** you restate the question. If it has more than one meaning, name the meaning that you use.
- **Ground:** the `explorer` finds the code that answers the question. It has no shell. For a "why" question, run `git log` or `git blame` on the lines yourself, and give the explorer the commits to compare with the code.
- **Answer:** you write the answer. First open the cited lines that decide it, and confirm that they say what the explorer reported. If a claim has no source, run Ground again for that claim or mark it as inferred.

## Gates

None.

## Result

An answer in this order. Leave out a part that does not apply:

1. The answer, in one to three sentences.
2. How it works or why, each claim with its `path:line` or commit.
3. For a choice between options: a table of the tradeoffs, and the one that you recommend.
4. What you inferred and did not see in a source.
5. What you did not find, and where you looked.

Explain how the parts work together. Do not go through the source line by line. If the question has a wrong premise, say so first, with the line that shows it.
