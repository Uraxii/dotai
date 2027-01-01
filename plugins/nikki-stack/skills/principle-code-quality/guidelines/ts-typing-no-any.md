---
id: ts.typing.no-any
languages: typescript
scope: contextual
severity: warn
enabled: true
detectors: eslint:@typescript-eslint/no-explicit-any
---
No `any`. Use `unknown` and validate at the boundary. `any` may stay only in a generic constraint that `unknown` cannot express.
