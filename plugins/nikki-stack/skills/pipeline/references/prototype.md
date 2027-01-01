# Prototype

Throwaway code answers one design question, and the user decides. The code is not the product.

1. **Question**, main session: state the one question, the variants to compare, and what the user will look at to decide. Continue without a reply.
2. **Build the throwaway**, `programmer`: make all the variants by the rules below. The test skills do not apply.
3. **Decide**, user: discard or keep. Show the command that starts it, what each variant showed, the tradeoffs, and a recommendation. Say that the code is throwaway.
4. **Record**, main session: write the question and the answer to `decisions.md`. For "keep", also commit the prototype to a throwaway branch, not to the main branch, and name that branch and the answer on the issue of the work, or in `decisions.md` if there is no issue.
5. **Remove**, `programmer`: remove the marked code that is next to the real code. Only if there is some, and only after Record. The files in `prototype/` can stay.
6. **Next run**, main session: for "keep", show the plan of a new `add-feature` run. Its `request.md` names the throwaway branch and the path of this run.

Throwaway code never goes into a commit of product code.

## Rules for the throwaway

- Write the code in `prototype/` of the run directory. The brief names `prototype/` as a second place to write. Put it next to the real code only if the question needs the real page. Then the main session makes the worktree first. Use new files where possible, and start each file, or each block that you add to an existing file, with the comment `THROWAWAY PROTOTYPE: <run name>`. Only throwaway code can have this comment, and it goes away with the code.
- Write no test, no abstraction, and no polish.
- Use the lightest tools that show the answer. One command starts it.
- With more than one variant, give each a label and put them behind one switch. Make them different in structure, not only in color or wording.
- Show the state after each action. Keep data in memory, unless the question is about storage.
- Run it, and observe the behavior that the question is about. Report what you saw: a screenshot, the output, or the time.

**Result:** the answer to the question, and what showed it. After "keep", also a throwaway branch and a run directory that the `add-feature` run reads.
