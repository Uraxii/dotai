---
name: principle-explain-the-number
description: "Apply before you trust, report, or act on a number you measured: a speedup, a regression, a throughput, a latency, or an eval result. Find what limits it, and rule out that it measured something other than the work you think."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-explain-the-number
---

# Explain the number

A measured number is a claim about a system. A run that went wrong still prints a plausible number.

- **Ask "why not double?"** Name the resource or code path that bounds the result: a core, a lock, the disk, the network, or the load generator itself. Get it from a profile or from system counters taken during a run, then map it to source. A guess from reading the code is not a limiter.
- **List what else the number could measure, and rule out each one with evidence.** The usual suspects are errors, skipped or cached work, an untuned side, noise, and a piece too small to matter end to end.
- **Keep the evidence with the number:** the run count, the spread, and the limiter.

For an eval result, ask the same of the trials. Did every run do the task? Does the gap hold across trials and models? Does the scenario matter?

You skipped this when the number has no run count, no spread, or no named limiter, or when the time saved is larger than the time that the changed piece took.
