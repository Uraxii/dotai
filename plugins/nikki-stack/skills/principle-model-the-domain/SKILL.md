---
name: principle-model-the-domain
description: "Apply when designing or writing stateful logic, or when code branches a lot or repeats a shape assumption across files. Encode the domain in a structure instead of scattered conditionals."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-model-the-domain
---

# Model the domain

Encode the real domain in a data structure instead of scattering it across conditionals. The right structure makes invalid states impossible and deletes branches. It is cheap to choose at write time and expensive to recover later.

**Structures to reach for:**

- A state machine instead of scattered booleans or lifecycle checks.
- A typed object instead of loose parameters or repeated shape assumptions.
- A map, registry, lookup table, or discriminated union instead of branching across files.
- A reducer or event model instead of ad hoc state mutations.
- A module that owns one body of domain knowledge instead of a sequence such as load, validate, transform, save. Execution order is not ownership.
- A queue, cache, index, tree, or normalized collection where the access pattern calls for it.

When none fits, work out what the code must never allow and how the data is read. Then find the structure that encodes exactly that.

**Do not force it.** Prefer boring code when the current shape is clear, local, and unlikely to grow. An abstraction must remove branches, duplicated rules, or invalid states.

**Signs that you skipped this:** a new feature grows an if/else chain by one more branch, a second boolean must stay in sync with the first, or modules named after phases repeat the same rules.
