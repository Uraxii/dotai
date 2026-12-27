# Diagnose

**Agent:** `builder`

**What it does:** Reproduce the problem and find the cause. The builder changes no product code.

For a small change, ask Diagnose for one reproduction and the evidence for one cause.

**Returns:** the output that the agent file defines for this stage. The stage is done when the output says "cause found", with the evidence. "Cause not found" is a failure of Diagnose. Run it again with the causes that are already ruled out. Build does not start from a guess.
