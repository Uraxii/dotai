---
name: principle-redesign-from-first-principles
description: "Apply at the Design stage, when a new requirement goes into an existing design. Redesign as if the requirement had been there from the start, instead of bolting it on."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-redesign-from-first-principles
---

# Redesign from first principles

When you integrate a change, do not bolt it onto the existing design. Design as if the requirement had been there from the start.

- Read all affected files and understand the current design.
- Ask: "if we wrote this from scratch with the new requirement, what would we build?"
- Carry the change through every reference: types, docs, examples, rationale.
- Think about the whole redesign, then plan to deliver it in increments.

Use this at the Design stage only. The builder does not change a design that the user approved. A larger redesign must earn its place against `principle-smallest-complete-change`: show the smaller option as a rejected alternative.
