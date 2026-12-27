# Build the throwaway

**Agent:** `builder`

**What it does:** One `builder` makes all the variants. The brief for the builder:

- Write the code in `prototype/` of the run directory. Put it next to the real code only if the question needs the real page. Then use new files where possible, and start each file, or each block that you add to an existing file, with the comment `THROWAWAY PROTOTYPE: <run name>`.
- Skip the test policy: no failing test, no coverage, no abstraction, no polish.
- Use the lightest tools that show the answer. One command starts it.
- With more than one variant, give each a label and put them behind one switch. Make them different in structure, not only in color or wording.
- Show the state after each action. Keep data in memory, unless the question is about storage.
- Run it, and observe the behavior that the question is about. Report what you saw: a screenshot, the output, or the time.

**Returns:** the output that the agent file defines for this stage.
