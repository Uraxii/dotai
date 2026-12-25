---
name: principle-make-operations-idempotent
description: "Apply when designing commands, lifecycle steps, or processing loops that run amid crashes, restarts, and retries. Converge to the same end state regardless of partial prior runs."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-make-operations-idempotent
---

# Make operations idempotent

Design an operation that changes state so that it reaches the same correct state however many times it runs and wherever it starts.

**The test:**

1. What happens if this runs twice in a row?
2. What happens if the previous run crashed at each possible point?
3. Does a new run converge to the same end state?

If an answer is "it depends on what was left behind", add a reconciliation step.

**Patterns:**

- Startup scans for existing state, cleans stale artifacts, and adopts live sessions.
- Cleanup compares by content, not by creation order.
- A lock detects a stale owner, for example by its process ID.
- Failed work starts again cleanly, with fresh input for each cycle.
