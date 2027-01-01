---
name: principle-smallest-complete-change
description: "Apply when you build, change, or refactor code, choose a dependency, or challenge a design. Take the smallest change that fully solves the task: reuse before new code, deletion before addition, and no feature that nobody asked for."
user-invocable: false
license: MIT
metadata:
  version: 1.1.0
  author: DietrichGebert, Michael Denyer
  homepage: https://github.com/Uraxii/dotai
---

# Smallest complete change

Solve the whole problem with the least new code. The smallest change is the default.

## Before you write

Read the task and the code it touches. List every place your change must reach: callers, tests, fixtures, config, exports. Check what it could break for users: data it would destroy or expose, callers that stop working. That is scope. Extra features are not.

## The ladder

Take the first option that fully works:

1. Does it need to exist? Skip features, options, and flexibility that nobody asked for, and name them in one line.
2. Is it already in this codebase? Use it the way the surrounding code does.
3. Does the standard library or the platform do it? Use it, unless the project has its own.
4. Does an installed dependency do it? Use it. Never add a dependency for a few lines.
5. Can it be one line that a reader gets at a glance? Write one line.
6. Otherwise, write the minimum code that works.

## Rules

- Finish every part that the task needs, including the callers, tests, and fixtures that your change breaks.
- Write no abstraction, wrapper, option, config, or "for later" code that nobody asked for. Deletion beats addition.
- Keep the structure that the codebase has: its layers, interfaces, and conventions.
- Put a repeated choice behind one source of truth, and pass the result.
- If a task asks you to thread a new signal through types, schemas, or layers, stop and look for a more direct path.
- Remove tiny pass-throughs and duplicated choices in the code you touch before they spread.
- For a defect, grep every caller of the function you touch, then fix the root cause once in the shared code.
- Code that you move or merge keeps its error handling and validation.
- Between options of equal size, take the one that is correct on edge cases.
- Report a shortcut that has a known limit in the "Decide or know" line of your report: the limit, and when to upgrade. Write no comment for it.
- Write a script only for an edit that repeats in many places, or for work that a reviewer must run again. See `principle-build-the-lever`.

**Never cut:** validation at trust boundaries, error handling that prevents data loss, security, accessibility, the calibration that real hardware needs, the tests of `principle-test-first`, and anything the user asked for.
