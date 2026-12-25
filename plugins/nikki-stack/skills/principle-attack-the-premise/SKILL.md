---
name: principle-attack-the-premise
description: "Apply when two or more fixes that share one premise have failed the same check. Write the premise down and test it before the next fix, instead of writing another fix that assumes it."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-attack-the-premise
---

# Attack the premise

When two or more fixes that share one premise have failed the same check, suspect the premise, not the fixes.

1. **Write the premise down.** It is the one sentence that every failed fix assumed.
2. **Test it.** Write a check that can run again, whose result would differ if the premise were false. Two timeout increases assume that requests reach the intended destination, so log the actual destination before the third.
3. **If the premise is about actors** (workers, shards, clients, locks), count the imbalance per actor.
   - The same few actors hold most of it on every run: something assigns them that role. Find what assigns it. That is the next "why" in `principle-fix-root-causes`.
   - The count is even: the premise is not the cause. Look elsewhere and keep the count as evidence.
4. **Remove the asymmetry instead of compensating for it.** Rotate, randomize, or move the role. A return path, a shared pool, or a periodic rebalance leaves the assignment in place and adds work on every run.

Do not start the next fix before the premise is written down and tested.

This questions a fact that the current design assumes. `principle-redesign-from-first-principles` rebuilds a design around a new requirement.
