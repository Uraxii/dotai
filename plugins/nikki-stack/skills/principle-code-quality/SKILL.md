---
name: principle-code-quality
description: "Load before writing or changing code in any language, and before reviewing a diff, designing types or interfaces, or refactoring. Covers size limits, types and boundaries, reader load, comments, shared state, code smells, and scope."
user-invocable: false
paths: ["**/*.py", "**/*.ts", "**/*.tsx", "**/*.js", "**/*.jsx", "**/*.mjs", "**/*.cjs", "**/*.cs", "**/*.gd", "**/*.go", "**/*.rs", "**/*.java", "**/*.kt", "**/*.swift", "**/*.c", "**/*.h", "**/*.cpp", "**/*.hpp", "**/*.rb", "**/*.php", "**/*.lua", "**/*.sh", "**/*.ps1"]
metadata:
  version: 1.0.0
  author: Uraxii
  homepage: https://github.com/Uraxii/dotai
---

# Code quality

The standards, configs, and lints of the project win over this file. Read the adjacent code first. Match its naming, formatting, error handling, logging, and test patterns, and use the utilities that are already there.

## Hard limits

- Function: 40 lines or less. File: 600 lines or less, with one cohesive responsibility.
- Test files, generated files, and vendored files can be longer than the file limit.
- Line: 80 characters or less, or 100 when it reads better.
- Explicit return types.
- No bare catch or except. Handle each error for its context.
- An error message for a user says what to do next. It does not contain secret data or internal detail.
- No secret in source code. Read each secret from the environment or a secret manager.
- No magic numbers. A named constant carries its domain and units.
- Guard clauses instead of deep nesting. More than 3 levels: extract a function.
- A function computes or mutates, not both.
- No code for a future need. No new dependency without explicit approval.
- No second language in a string longer than one line. Give it its own file, so that its linter sees it.

## Types and boundaries

- Make illegal states unrepresentable: a sum type, not a bag of optional fields.
- Brand semantic primitives. `UserId` and `OrderId` are not interchangeable.
- Parse external data at the boundary into a typed model. Inside, trust the types and propagate errors. A nil check deep in a call chain is noise.
- Do not lie to the type checker with a cast or a not-null assertion.
- Make matching exhaustive. Derive types from the authoritative schema.
- Business logic is pure functions with no framework dependencies. Do not expose transport, storage, or framework types.

Read `principle-type-system-discipline` or `principle-boundary-discipline` when the task is mainly about types or validation.

## Structure

- Encode the domain in a structure, not in scattered conditionals. See `principle-model-the-domain`.
- A module owns one body of domain knowledge, not one step of a sequence.
- Prefer much behavior behind a small interface. Add an interface seam only where two implementations exist.

## Reader load

- Count the layers to trace and the state to remember. Collapse a wrapper with one caller, an adapter with no second implementation, and a pass-through.
- Before adding a layer or a piece of state, ask: does this reduce reader load somewhere else by at least as much?
- Shrink the scope of state: pure function, then local, field, module state, global. Derive a value instead of keeping two in sync.
- A new reader can answer "where does X come from?" and "what can change X?" in less than 30 seconds.
- Put a file where a person who never saw this codebase would look for it.

## Comments

The default is no comment. Keep a comment only for one of these:

- A license or legal header.
- The contract of a public API.
- A link to the issue or RFC of a constraint that code cannot express.
- Behavior that an external dependency, platform, or protocol forces. Read the named symbol before you judge it, never the claim of the comment.
- A suppression that is only about style.
- A `shortcut:` comment that names a limit.

If our own code surprises the reader, rename, extract, or restructure it until the comment is not necessary. Turn a "do not remove" comment into a type, a runtime check, a test, or a lint. Do not suppress a correctness or safety lint. Correct the code.

## Subtract first

- Remove before you construct. Leave the design simpler than you found it.
- Design for observed usage. Add no speculative validator, parser, or guard.
- New internal API: list the callers, migrate them, and delete the old API in the same change. Keep no compatibility layer for internal callers. Move the tests to the new contract. This applies only when no external users depend on backward compatibility.

## Shared state

- Concurrent writers: remove the sharing first. Each actor owns its file, key, or branch, and a reader merges them. "We need a lock" is a design smell to check, not the default answer.
- If the sharing is a real invariant, serialize it in the structure: a lockfile, a sequential phase, a single writer, or an atomic compare-and-swap. A convention is not concurrency control.
- An operation that changes state must converge when it runs again. See `principle-make-operations-idempotent`.
- A value that is copied from an ephemeral source needs one source of truth that is applied again on every run. Better, derive it. Drift must fail loudly.

## Code smells

Each one is a hint, not a violation.

- **Duplicated code:** the same logic in two places. Extract it and call it from both.
- **Feature envy:** a method uses the data of a different object more than its own. Move it to that data.
- **Shotgun surgery:** one logical change forces scattered edits. Gather what changes together.
- **Message chain:** a long `a.b().c().d()`. Hide the walk behind one method.
- **Refused bequest:** a subclass ignores most of what it inherits. Use composition.
- **Query in a loop:** one query for each item. Use one batched query. A list query with no limit needs a limit.

## Names

`principle-naming` has the general rules. In code, also:

- Use a plain domain word (projectile, hitbox, cooldown), not invented jargon.
- Constants and fields carry domain and units: `REVIVE_TIME_SEC`, not `TIME_EPSILON`.
- Rename everywhere in the same change.

## Scope

- Change only what the task names. Architecture, patterns, and interfaces stay, unless the task says otherwise.
- You may simplify the code that the task touches. Say what changed and why.
- If the root cause is out of scope, make the smallest correction in scope and report the rest as open.
- If the task is ambiguous or implies an architecture change, stop and report BLOCKED with the ambiguity.

Debugging: see `principle-fix-root-causes`. Order of work: see `principle-sequence-verifiable-units`.
