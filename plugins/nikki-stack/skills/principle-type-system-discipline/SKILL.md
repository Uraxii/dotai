---
name: principle-type-system-discipline
description: "Apply when designing types, reviewing a function signature, or writing code in any statically typed language. Make illegal states unrepresentable, brand semantic primitives, parse external data at boundaries, and let the compiler check every variant."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-type-system-discipline
---

# Type system discipline

Use the type checker to remove impossible states, mixed-up primitives, and unhandled variants at compile time. Defining an error out of existence beats adding a handler.

- **Make illegal states unrepresentable.** Model variants as a sum type, not as a bag of optional fields. `{ completed: boolean; completedAt?: Date }` permits `completed: true` with no date. Derive the boolean from `completedAt`, or use `{ kind: 'open' } | { kind: 'done'; at: Date }`.
- **Build the type up from the values you want.** A non-empty list is a head plus a rest. A valid time range is a start plus a duration.
- **Brand semantic primitives.** `UserId` and `OrderId` are both strings, but must not be interchangeable. Validate once at creation, then trust the type.
- **External data is untyped until parsed.** Give each boundary a parse function that returns the typed model. `principle-boundary-discipline` says where.
- **Do not lie to the type system.** A cast or a not-null assertion is a crash that waits. Validate, narrow, or refine the model.
- **Make matching exhaustive.** A new variant with no handler must fail compilation. Use the idiom of the language.
- **Derive types from the authoritative schema** (protobuf, OpenAPI, GraphQL, a migration). Do not write a parallel type by hand.
- **Strengthen a type only where partiality appears, then stop.** A "this should never happen" throw marks the place. `sum` of an empty list is 0, so it takes the plain list. `head` has no answer for one, so it demands the non-empty list.

**The tests:**

- "Do I need a comment to say when this combination of fields is valid?" The type is too loose.
- "Do two arguments share a primitive type but mean different things?" Brand them.
- "Where did this `any` or cast come from?" Trace it to the boundary and validate there.
- "If a variant is added next month, will the compiler say where to add a case?" If not, the match is not exhaustive.
- "Do I strengthen this type to keep an operation total, or only to be more precise?" If only precision, keep the plain type.
