---
name: principle-boundary-discipline
description: "Apply when you add validation, error handling, or framework adapters. Put guards at system boundaries (CLI, config, network, external APIs); trust internal types and keep business logic in pure functions."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-boundary-discipline
---

# Boundary discipline

Put validation, type narrowing, and error handling at system boundaries. Trust internal code. Business logic lives in pure functions, and the shell around them is thin.

**Why:** Scattered validation is noise and gives a false sense of safety. Logic outside the framework wiring can be tested without the framework.

- **At a boundary** (CLI arguments, config files, external APIs, network protocols): validate, parse raw data into domain types, return errors.
- **Inside:** typed data, propagated errors, no second validation. No nil check deep in a call chain when the boundary already checked.
- **Across the boundary:** expose domain concepts. Do not export transport, storage, framework, or wire types.
- Keep general-purpose mechanism inside and special-purpose policy at the edge.

**The tests:**

- "Is this data crossing a system boundary right now?" If not, validation is redundant.
- "Can this be a pure function that the shell calls?" If yes, extract it.
