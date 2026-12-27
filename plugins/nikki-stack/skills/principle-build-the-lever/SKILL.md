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

# Build the Lever

The smallest change is the default. Write a script only when one of these is true:

- The same edit repeats in many places.
- A reviewer must run the work again to trust it, such as a migration, an analysis, or a comparison.

**Why:** Two payoffs. Throughput: a codemod, generator, or script does the work the same way every time and reruns for free. Confidence: the tool is one artifact a reviewer can read and rerun to check the work. Hand-done changes can only be re-verified by redoing them. A deterministic script turns "trust me" into "run this".

**Pattern:**

- Do the first unit by hand to learn the recipe, then build the tool. Prove it by rerunning it on that unit and diffing against your hand-done version. Make the lever safe to rerun.
- Codemod or script for edits, generator for repetitive files, a dump-to-sqlite query for analysis, a rerunnable check for verification.
- A deterministic lever beats fan-out. If the tool can process every unit in one pass, run it yourself. Don't fan out delegates to hand-apply what a script can do.
- Applying this principle produces a file.
- Commit the lever when the work outlives the session.

**Balance:** Per the [Smallest Complete Change](../principle-smallest-complete-change/SKILL.md), build the smallest script that does or proves the job, never a framework.

For scripting the verification itself, see [Prove It Works](../principle-prove-it-works/SKILL.md).
