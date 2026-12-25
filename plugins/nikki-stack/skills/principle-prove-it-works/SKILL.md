---
name: principle-prove-it-works
description: "Apply after completing a task, before declaring it done. Verify against the real product (run the feature, read the actual value, inspect the diff), not a proxy, a self-report, or 'it compiles'."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-prove-it-works
---

# Prove it works

Verify every result by checking the real thing directly. Do not infer from proxies, self-reports, or "it compiles".

- Check process liveness directly, not through derived state.
- Read the actual value, not a cached or derived representation.
- When verification fails, suspect the observation method before the system.
- For each fact you relied on, name the record it came from. Confirm that it is the record the project's rules point at.

**A check that did not run is not a pass.** A blocked or failed required check means that the work is not ready. Report it as blocked or failed, with the reason.

**Read why a check is red.** A failing check proves something only when its content is the disagreement you predicted. An exception, an empty collection, and a real mismatch all print red. Quote the difference that the assertion printed, not the assertion.

**Prefer a check that can run again.** A script that repeats the same comparison is stronger proof than one look. Keep the output of the check in the run directory.
