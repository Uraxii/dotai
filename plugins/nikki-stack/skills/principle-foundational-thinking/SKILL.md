---
name: principle-foundational-thinking
description: "Apply before writing or designing logic: choosing core types and data structures, ordering scaffold and feature work, asking what concurrent actors share. Get the data structures right so that the code after them becomes obvious."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-foundational-thinking
---

# Foundational thinking

**Data structures first.** Get the data shape right before the logic. Define core types early, trace every access pattern, and choose structures that match the dominant paths.

**Share the structure, not every line.** Types and data models should converge. Three similar statements still beat a premature abstraction. Prefer explicit over clever. Test behavior and edge cases.

**Concurrency.** Before actors share state, ask "what happens if another actor modifies this at the same time?" If the answer is not "nothing", isolate it.

**Order of work.** Remove dead code first. Then do the scaffold: what every later phase needs, such as CI, linting, test infrastructure, and shared types. Then do the features.

Each increment lands a coherent abstraction or deepens one that exists. Do not spread a new capability across callers as special cases.
