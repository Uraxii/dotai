---
name: principle-guard-the-context-window
description: "Apply when context fills up: large outputs, long files, repeated reads, or advice from a hook to compact or hand off. Keep summaries in the main thread, not raw payloads."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-guard-the-context-window
---

# Guard the context window

Context is finite in a session. When it overflows, reasoning gets worse and work stops.

- **Isolate large payloads.** Give verbose output, screenshots, and large documents to a subagent. The main context gets the result, not the raw data.
- **Compact at a stage boundary.** When a hook advises it, finish the stage, write its output to the run directory, then compact.
- **Hand off before the window is full.** When the handoff notice appears, finish the current step and start the `hand-off` workflow of `principle-pick-a-workflow`.
- **Do not start these in the last 20 percent of the window:** a large refactor, a feature across several files, or the debugging of a complex interaction. Hand off first.
