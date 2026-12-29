---
name: principle-fix-root-causes
description: "Apply when debugging. Trace each symptom to its root cause and fix it there; reproduce first, ask why until you reach it, resist nil-check guards that silence crashes."
user-invocable: false
license: MIT
metadata:
  version: 1.1.0
  author: Michael Denyer, Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-fix-root-causes
---

# Fix Root Causes

When debugging, do not fix symptoms. Trace every problem to its root cause and fix it there.

**Why:** Symptom fixes accumulate. Each workaround makes the system harder to reason about, and the real bug remains. Root-cause fixes are slower upfront but reduce total debugging time.

**Pattern:**
- Reproduce first
- Ask "why" until you hit the root cause
- Do not add guards (adding a nil check to silence a crash is a symptom fix)
- If a workaround needs a paragraph-long comment to justify it, the code is wrong (fix the code, not the comment)
- Check for the pattern, not just the instance (grep for the same pattern, fix all instances)
- When stuck, instrument. Don't guess (add logging, read the actual error)

**Find the cause**

1. Reproduce the problem in the way that the user saw it. Get one command, or a short list of steps, that fails with the symptom of the user. Run it before you look for a cause.
2. Make the reproduction as small as possible.
3. If the reproduction does not already show the cause, write 3 to 5 possible causes. For each one, say what you will see if it is the cause. Test one at a time and rule it out with evidence.
4. Stop when one cause is left, and the running code confirms it. For a small defect, the reproduction and the lines that cause it are enough.

**Restart bugs: suspect state before code**

When something "fails after restart," suspect stale persistent state first: config files, caches, lock files, serialized state. If clearing a state file restores behavior, prioritize state validation as the fix.
