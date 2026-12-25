---
name: principle-fix-root-causes
description: "Apply when debugging or correcting a defect. Trace each symptom to its root cause and fix it there; reproduce first, ask why until you reach it, resist nil-check guards that silence crashes."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-fix-root-causes
---

# Fix root causes

When debugging, do not fix symptoms. Trace every problem to its root cause and fix it there.

**Why:** Each workaround makes the system harder to reason about, and the real bug remains.

- Reproduce first.
- Ask "why" until you hit the root cause.
- Do not add a guard to silence a crash. A nil check there is a symptom fix.
- If a workaround needs a paragraph-long comment to justify it, fix the code, not the comment.
- Check for the pattern, not only the instance. Grep for the same pattern and fix all instances.
- When stuck, instrument. Add logging and read the actual error. Do not guess.

**Fails after a restart:** suspect stale persistent state before code: config files, caches, lock files, serialized state. If clearing a state file restores behavior, make state validation the fix.
