---
name: principle-test-first
description: "Apply before you change production code: a new feature, a changed behavior, a defect, a refactor. A failing test comes first. Unit, integration, and end-to-end tests are mandatory, and the coverage threshold is 80 percent."
user-invocable: false
license: MIT
metadata:
  version: 1.0.1
  author: Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/affaan-m/everything-claude-code/tree/88e768f/skills/tdd-workflow
---

# Test first

Do not change production code until a test fails for the intended reason. An approved plan does not remove this rule.

1. Find the test command and the coverage command of the project. Do not assume one.
2. Measure the coverage before the first change, and record it.
3. Write one test for the current task, from an acceptance criterion or from what the task must achieve.
4. Run it. It must fail. A test that you wrote but did not run is not a failing test.
5. Read the failure. It must be the missing behavior or the defect. A syntax error, a broken setup, or a missing dependency is not valid. A compile failure is valid only when the new test refers to the code that is missing or wrong.
6. Write the minimum code that makes the test pass.
7. Run the same test target again. It must pass.
8. Refactor only after a pass. Keep the tests green.
9. After the last task, run all tests and the coverage command.

**Test types.** Each change has unit, integration, and end-to-end tests.

**Coverage.** The threshold is 80 percent for the full project, on branches, functions, lines, and statements. If the project was below 80 percent before the run, the coverage must not go down. Report the number before and after.

**Rules:**

- Test edge cases and error paths, not only the normal path.
- Each test sets up its own data.
- If a test fails, correct the code. Change the test only when the test is wrong or the wanted behavior changed.
- Do not skip or disable a test.
- Report the commands that ran and their real results. Do not report a pass for a test that did not run.
- For a refactor, run the existing tests first. They must pass before any change. If they do not cover the code, add tests that record the current behavior.
- Do not commit. A commit waits for the user.

**Exceptions.** A prototype is exempt. The plan or the workflow step can skip a part that is not relevant to the task, with the reason in one line. The agent that writes the code does not skip a part on its own decision.

Each test must also obey `principle-test-behavior-not-implementation`.
