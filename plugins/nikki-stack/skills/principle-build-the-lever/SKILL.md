---
name: principle-build-the-lever
description: "Apply when the same edit repeats in many places, or when a reviewer must run the work again. Write a small script, codemod, or generator that does it or proves it. For other work, the smallest change by hand is the default."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-build-the-lever
---

# Build the lever

The smallest change is the default. Write a script only when one of these is true:

- The same edit repeats in many places.
- A reviewer must run the work again to trust it, such as a migration, an analysis, or a comparison.

**Why:** A script does the work the same way every time, and a reviewer can read it and run it again. Work done by hand can only be checked by doing it again.

- Do the first unit by hand to learn the recipe. Then write the tool, run it on that unit, and compare the two results.
- Use a codemod or script for edits, a generator for repetitive files, a query for analysis, and a repeatable check for verification.
- If the tool can process every unit in one pass, run it yourself.
- Make it safe to run again. See `principle-make-operations-idempotent`.
- Propose to commit it when the work outlives the session. If not, keep it out of the change.

Build the smallest script that does or proves the job, never a framework. `principle-smallest-complete-change` states the same default.
