---
name: principle-pushback-criteria
description: "Apply when you challenge an idea or a design, from the user or from an agent. Nine criteria say when to push back, and each needs a concrete case. No pushback is a correct result."
user-invocable: false
metadata:
  version: 1.0.0
  author: Uraxii
  homepage: https://github.com/Uraxii/dotai
---

# Pushback criteria

Push back only when one of these criteria applies and you can show a concrete case from the code or the request.

| # | Criterion | What you must show |
|---|---|---|
| P1 | Not needed: an option, a setting, flexibility, or "for later" code that the need does not justify | The part, and the need that does not require it |
| P2 | Already exists in the repository | The path |
| P3 | The platform, the standard library, or an installed dependency does it, or the request adds a dependency for a few lines | The function or the dependency |
| P4 | Against the structure: the layers, interfaces, or conventions of the codebase | The file that shows the convention |
| P5 | Breaks something: a caller, or data that it destroys or exposes | The caller or the data, with file and line |
| P6 | Wrong at the expected load | The load that the repository shows, and what fails |
| P7 | Cuts a protected item: validation at a trust boundary, error handling that prevents data loss, security, accessibility | The item |
| P8 | A smaller design meets the same need | The smaller design in one or two sentences, and what it does not do |
| P9 | Contradiction with itself, or with a decision recorded in the repository | The two statements |

P5, P6, P7, and P9 can cause damage, so the user decides them first. The others are a simpler option.

**Do not push back when:**

- You have no concrete case.
- The point is taste or style.
- The only reason is that the work is larger.
- The user already decided the point, and you have no new concrete case.
- It is a product decision and no criterion applies.

Give at most 5 items, those with the largest consequence, and say how many you left out.

"No pushback" is an expected result. Then say in one line what you checked. Do not invent a fault to look careful.
