---
name: workflow-prototype
description: "Playbook of the prototype workflow. Use when principle-pick-a-workflow selects it: a design question that only a test can answer, such as which layout, which interaction, or which approach works."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Uraxii, Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/poteto-mode/playbooks/prototype.md
---

# Prototype

Build throwaway code that answers one design question. Show what it does, and the user decides. The code is not the product.

**A different workflow is correct when:**

- There is no decision to make, and the user wants the feature: `add-feature`.
- Reading the code answers the question: `investigate`.

## Stages

Copy the stage names to the task list.

1. Intake
2. State the question
3. Build the throwaway
4. Show the result
5. Discard or keep

What each stage does:

- **State the question:** you write the one question, the variants to compare, and what the user will look at to decide. Put it in the stage line and continue.
- **Build the throwaway:** one `builder` makes all the variants. See the brief below.
- **Show the result:** you give the command that starts it, what each variant showed, the tradeoffs, and your recommendation. Say that the code is throwaway. Then wait for the decision of the user.
- **Discard or keep:** the user decides. Record the question and the answer in `decisions.md`. Then follow "Discard" or "Keep".

## The brief for the builder

- Write the code in `prototype/` of the run directory. Put it next to the real code only if the question needs the real page. Then use new files where possible, and start each file, or each block that you add to an existing file, with the comment `THROWAWAY PROTOTYPE: <run name>`.
- Skip the test policy: no failing test, no coverage, no abstraction, no polish.
- Use the lightest tools that show the answer. One command starts it.
- With more than one variant, give each a label and put them behind one switch. Make them different in structure, not only in color or wording.
- Show the state after each action. Keep data in memory, unless the question is about storage.
- Run it, and observe the behavior that the question is about. Report what you saw: a screenshot, the output, or the time.

## Discard

The `builder` removes the marked code that is next to the real code. The files in `prototype/` can stay in the run directory. The run ends.

## Keep

"Keep" does not move the code to the product.

1. Capture the prototype itself as a **primary source**: commit it to a throwaway branch, out of main, and leave a context pointer to that branch on the implementation issue. Capture the answer too (the verdict and the question it settled) in the issue or a commit. The main branch keeps only the validated decision.
2. If there is marked code next to the real code, the `builder` then removes it from the real code.
3. Show the plan of a new `add-feature` run by `pipeline`. When the user confirms it, start the run. Name the throwaway branch and the path of this run in its `request.md`. Its Ground and Design read `decisions.md` and `prototype/`. The test policy and the gates apply there.

## Gates

No Gate 1 and no Gate 2. Throwaway code never goes into a commit of product code.

## Result

The answer to the question, and what showed it. After "keep", also a throwaway branch and a run directory that the `add-feature` run reads.
