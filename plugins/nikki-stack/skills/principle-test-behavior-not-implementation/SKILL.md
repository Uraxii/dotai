---
name: principle-test-behavior-not-implementation
description: "Apply when you write, change, review, or keep a test. Call the code the way its users do and assert the result they observe against a literal expected value. If the test would still pass when every imported function returns undefined, rewrite the assertion or delete the test."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-test-behavior-not-implementation
---

# Test behavior, not implementation

A test calls the code the way its users do and asserts the result they observe against a literal expected value.

**The check:** would the test still pass if every function it imports returned `undefined`? If yes, it cannot fail for a defect. Rewrite the assertion or delete the test. A test that fails this check does not count toward the coverage target.

**Five shapes that fail the check:**

- **Weak or no assertion.** No `expect`, or only `toBeDefined`, `toBeTruthy`, `not.toThrow`, `toBeInstanceOf`, `toBeGreaterThan(0)`.
- **Mock or absence only.** Only `toHaveBeenCalled`, `not.toHaveBeenCalled`, `toBeUndefined`, `toEqual([])`, `toHaveLength(0)`.
- **Self-referential.** The expected value comes from the code under test: `expect(f(a)).toBe(f(a))`.
- **Constant pin.** The assertion restates a constant, a config default, or a prompt string: `expect(LIMITS.maxTools).toBe(8)`.
- **Fixture asserts fixture.** The assertion reads data that the test built, and the subject never runs in the body.

**The fix:** call the subject in the test body with one concrete input and assert the literal output or the observable effect: `expect(slugify("Hello, World!")).toBe("hello-world")`.

- For an absence, assert the presence on the other input in the same test.
- For a constant, test the mechanism that reads it.
- For a mock, assert the payload it received or the state after the call. Mock only at a system boundary.

**Keep these:**

- A test of a relation across the rows of a table, and a compile-time type check.
- An absence-only test, when the contract requires the absence and the test fails if the subject produces it. Example: a denied operation must send no email.
- A constant pin, when the value is a promise to users. Name that promise.
