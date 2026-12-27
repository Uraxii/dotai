# Measure the baseline

**Agent:** `builder`

**What it does:** One command that gives the metric on a realistic case. The builder changes no product code, and keeps the command, its script, and its output in its stage directory. If the baseline already meets the target, tell the user. The run ends there, unless the user gives a new target.

See "The measurement" in [improve-performance](../improve-performance.md).

**Returns:** the output that the agent file defines for this stage.
