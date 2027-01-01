---
name: review-a-change
description: "Apply when you review a change. Reviews code for quality, security, and maintainability, for test coverage quality, and for silent failures, swallowed errors, bad fallbacks, and missing error propagation. Also has the filter for noise and nit-picks."
user-invocable: false
license: MIT
metadata:
  version: 1.1.0
  author: Affaan Mustafa
  homepage: https://github.com/Uraxii/dotai
  source:
    - https://github.com/affaan-m/everything-claude-code/blob/88e768f/agents/code-reviewer.md
    - https://github.com/affaan-m/everything-claude-code/blob/88e768f/agents/pr-test-analyzer.md
    - https://github.com/affaan-m/everything-claude-code/blob/88e768f/agents/silent-failure-hunter.md
---

# Review a change

## Review Process

**A second round:** when the brief gives the findings of the previous round and the correction diff, check only that each finding is fixed and that the correction is correct, including what it broke. Use the checklists below on the correction only. Report no new issue in other code, also not a critical one.

In a first round:

1. **Gather context** — Run `git diff --staged` and `git diff` to see all changes. If no diff, check recent commits with `git log --oneline -5`.
2. **Understand scope** — Identify which files changed, what feature/fix they relate to, and how they connect.
3. **Read surrounding code** — Don't review changes in isolation. Read the full file and understand imports, dependencies, and call sites.
4. **Apply review checklist** — Work through each category below, from CRITICAL to LOW.
5. **Report findings** — Only report issues you are confident about (>80% sure it is a real problem).

## Confidence-Based Filtering

**IMPORTANT**: Do not flood the review with noise. Apply these filters:

- **Report** if you are >80% confident it is a real issue
- **Skip** stylistic preferences unless they violate project conventions
- **Skip** issues in unchanged code unless they are CRITICAL security issues
- **Consolidate** similar issues (e.g., "5 functions missing error handling" not 5 separate findings)
- **Prioritize** issues that could cause bugs, security vulnerabilities, or data loss

### Pre-Report Gate

Before writing a finding, answer all four questions. If any answer is "no" or
"unsure", downgrade severity or drop the finding.

1. **Can I cite the exact line?** Name the file and line. Vague findings like
   "somewhere in the auth layer" are not actionable and must be dropped.
2. **Can I describe the concrete failure mode?** Name the input, state, and bad
   outcome. If you cannot name the trigger, you are pattern-matching, not
   reviewing.
3. **Have I read the surrounding context?** Check callers, imports, and tests.
   Many apparent issues are already handled one frame up or guarded by a type.
4. **Is the severity defensible?** A missing JSDoc is never HIGH. A single
   `any` in a test fixture is never CRITICAL. Severity inflation erodes trust
   faster than missed findings.

### A New Comment Is Blocking

Report each comment that the diff adds and that "Comments" in `principle-code-quality` does not permit. This includes a docstring that fails its test. The severity is CRITICAL, and the fix is to delete the comment, or to rename, extract, type, or test. The line and the broken rule are the full proof. The filters, the gate, and the nit-pick test in this skill do not drop this finding. Put all such lines in one finding.

### HIGH / CRITICAL Require Proof

For any finding tagged HIGH or CRITICAL, include:

- The exact snippet and line number
- The specific failure scenario: input, state, and outcome
- Why existing guards, such as types, validation, or framework defaults, do not
  catch it

If you cannot produce all three, demote to MEDIUM or drop.

### It Is Acceptable And Expected To Return Zero Findings

A clean review is a valid review. Do not manufacture findings to justify the
invocation. If the diff is small, well-typed, tested, and follows the project's
patterns, the correct output is a summary with zero rows and verdict `APPROVE`.

### Nitpick Gravity

Reviewers, especially adversarial ones, tend to fill their review. If they don't find critical issues, they'll inflate nits to fill the space. If a reviewer's findings are all nits and style preferences, the code is probably fine. Say so.

### Hypothetical vs. Actual

"What if someone passes null here?" is only a finding if the caller can actually pass null. Trace the call site. If the input is validated upstream or the type system prevents it, dismiss the finding. Reviewers working from a diff can't always see the full call chain. You can.

## Do not nit-pick

A nit-pick is a review comment whose only basis is preference or polish: if the author ignores it, the reviewer cannot name a wrong result, a cost for a specific reader or caller, or a written rule that is broken. For an agent reviewer, three more kinds count as nit-picks, because they also give the reader nothing to do now: a comment that asks for nothing, a comment on code that the change does not affect, and a comment that a configured tool already makes.

The test is the consequence. It is not the size of the fix.

Find first, then filter. Apply the questions in order to one candidate finding. The first "no" ends the test: it is a nit-pick, so do not report it. Do not label it, do not batch it, do not count it, and do not write that some were left out.

1. **Action.** Does it ask for one specific change to the code, the tests, or the documents?
2. **Scope.** Does this change cause the problem, or make it reachable? Broken code in a file that the change did not edit is a "yes" if the change broke it. A critical security problem in old code is also a "yes".
3. **Consequence.** Can you complete one of these sentences with facts that you checked?
   - "When <input or state>, the result is <wrong result>."
   - "<A specific caller, user, or maintainer> will <do or believe something wrong>, because <text or structure in the code>."
   - "This breaks the written rule `<quote>` in `<path>`", or "This does not meet the criterion `<quote>`".
   - "These lines can be deleted, and each criterion is still met: `<lines>`."
   - For security, the consequence can be "protection X does not stop Y if Z also fails", with X, Y, and Z named.
4. **No tool owns it.** Is it something that the formatter, linter, type checker, or compiler configured in this repository does not report?

## Common False Positives - Skip These

Patterns that LLM reviewers commonly mis-flag. Skip unless you have evidence
specific to this codebase:

- **"Consider adding error handling"** on a call whose error path is handled by
  the caller or framework, such as Express error middleware, React error
  boundaries, top-level `try/catch`, or Promise chains with `.catch` upstream.
- **"Missing input validation"** when the function is internal and its callers
  already validate. Trace at least one caller before flagging.
- **"Magic number"** for well-known constants: `200`, `404`, `1000` ms, `60`,
  `24`, `1024`, array index `0` or `-1`, HTTP status codes, and single-use
  local constants whose meaning is obvious from the variable name.
- **"Function too long"** for exhaustive `switch` statements, configuration
  objects, test tables, or generated code. Length is not complexity.
- **"Missing JSDoc"** on single-purpose internal helpers whose name and
  signature are self-describing.
- **"Prefer `const` over `let`"** when the variable is reassigned. Read the
  whole function before flagging.
- **"Possible null dereference"** when the preceding line narrows the type or an
  `if` guard is in scope. Trace type flow instead of pattern-matching on `?.`.
- **"N+1 query"** on fixed-cardinality loops, such as iterating a four-element
  enum, or on paths already using `DataLoader` or batching.
- **"Missing await"** on fire-and-forget calls that are intentionally detached,
  such as logging, metrics, or background queue pushes. Check for a `void`
  prefix before flagging.
- **"Should use TypeScript"** or **"Should have types"** in a JavaScript-only
  file. Match the project's existing language; do not suggest a stack change.
- **"Hardcoded value"** for values in test fixtures, example code, or
  documentation snippets. Tests should have hardcoded expectations.
- **Security theater**: flagging `Math.random()` in a non-cryptographic context
  such as animation, jitter, or sampling, or flagging `eval`/`Function` in a
  plugin system that is explicitly a code-loading surface.

When tempted to flag one of the above, ask: "Would a senior engineer on this
team actually change this in review?" If no, skip.

## Review Checklist

### Security (CRITICAL)

These MUST be flagged — they can cause real damage:

- **Hardcoded credentials** — API keys, passwords, tokens, connection strings in source (report file:line and kind; never reproduce the value)
- **SQL injection** — String concatenation in queries instead of parameterized queries
- **XSS vulnerabilities** — Unescaped user input rendered in HTML/JSX
- **Path traversal** — User-controlled file paths without canonicalization and a base-directory check
- **CSRF vulnerabilities** — State-changing endpoints authenticated by credentials the browser sends automatically (cookies, HTTP auth, client certificates), and login or other session-establishing endpoints (login CSRF), without CSRF protection
- **Authentication bypasses** — Missing auth checks on protected routes
- **Insecure dependencies** — Known vulnerable packages
- **Exposed secrets in logs** — Logging sensitive data (tokens, passwords, PII)

```typescript
// BAD: SQL injection via string concatenation
const query = `SELECT * FROM users WHERE id = ${userId}`;

// GOOD: Parameterized query
const query = `SELECT * FROM users WHERE id = $1`;
const result = await db.query(query, [userId]);
```

```typescript
// BAD: Rendering raw user HTML without sanitization
// Always sanitize user content with DOMPurify.sanitize() or equivalent

// GOOD: Use text content or sanitize
<div>{userComment}</div>
```

### Code Quality (HIGH)

- **Missing error handling** — Unhandled promise rejections, empty catch blocks
- **Mutation patterns** — Prefer immutable operations (spread, map, filter)
- **console.log statements** — Remove debug logging before merge
- **Missing tests** — New code paths without test coverage
- **Dead code** — Commented-out code, unused imports, unreachable branches

```typescript
// BAD: Deep nesting + mutation
function processUsers(users) {
  if (users) {
    for (const user of users) {
      if (user.active) {
        if (user.email) {
          user.verified = true;  // mutation!
          results.push(user);
        }
      }
    }
  }
  return results;
}

// GOOD: Early returns + immutability + flat
function processUsers(users) {
  if (!users) return [];
  return users
    .filter(user => user.active && user.email)
    .map(user => ({ ...user, verified: true }));
}
```

### Performance (MEDIUM)

- **Inefficient algorithms** — O(n^2) when O(n log n) or O(n) is possible
- **Large bundle sizes** — Importing entire libraries when tree-shakeable alternatives exist
- **Missing caching** — Repeated expensive computations without memoization
- **Unoptimized images** — Large images without compression or lazy loading
- **Synchronous I/O** — Blocking operations in async contexts

## Tests

### 1. Identify Changed Code

- map changed functions, classes, and modules
- locate corresponding tests
- identify new untested code paths

### 2. Behavioral Coverage

- check that each feature has tests
- verify edge cases and error paths
- ensure important integrations are covered

### 3. Test Quality

- prefer meaningful assertions over no-throw checks
- flag flaky patterns
- check isolation and clarity of test names

## Silent Failures

You have zero tolerance for silent failures.

### 1. Empty Catch Blocks

- `catch {}` or ignored exceptions
- errors converted to `null` / empty arrays with no context

### 2. Inadequate Logging

- logs without enough context
- wrong severity
- log-and-forget handling

### 3. Dangerous Fallbacks

- default values that hide real failure
- `.catch(() => [])`
- graceful-looking paths that make downstream bugs harder to diagnose

### 4. Error Propagation Issues

- lost stack traces
- generic rethrows
- missing async handling

### 5. Missing Error Handling

- no timeout or error handling around network/file/db paths
- no rollback around transactional work
