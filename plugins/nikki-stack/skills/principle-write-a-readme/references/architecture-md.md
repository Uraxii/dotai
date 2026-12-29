# ARCHITECTURE.md

Use this file only after the user approves an ARCHITECTURE.md, or a codemap
section in the README. The reader is a new contributor who must find where
to change the code. Finding the place takes longer than writing the patch.

## Rules

- Keep it short. Each regular contributor reads it.
- Write only facts that change rarely. Do not try to keep it in step with
  each commit. Review it a few times a year.
- Name important files, modules, and types. Do not link them, because links
  go stale. The reader can use symbol search.
- Describe what each part does and how parts relate. Do not describe how
  each part works inside.

## Shape

1. **Overview.** One paragraph on the problem that the project solves, its
   inputs, and its outputs. Add one diagram if the data flows through
   stages.
2. **Entry points.** The main function, the request handler, or the main
   API types.
3. **Codemap.** One H3 for each top-level directory, package, or crate.
   Give each entry:
   - the path or name, as text, not a link
   - its job in one line
   - its key types or entry points
   - its invariants and boundaries
   - how it relates to its neighbors
4. **Invariants.** Mark each one with a bold `Invariant:` label. Many
   invariants say that something is absent, for example "the parser does
   not read files".
5. **Boundaries.** Name the layer and API boundaries, and what may cross
   them.
6. **Cross-cutting concerns.** Error handling, testing, logging,
   configuration, code generation, and similar topics that touch many
   parts.

The codemap answers two questions: "where is the code that does X?" and
"what does this code that I see do?". It is a map of the country, not an
atlas of each region.

## Example codemap entry

```markdown
### `src/parser`

Turns source text into a syntax tree. Main types: `Parser`, `SyntaxNode`.

**Invariant:** the parser never fails. Bad input gives a tree with error
nodes, so that later stages always get a tree.

It depends on `src/lexer` only. Nothing in `src/parser` reads files or
knows about the build.
```

## Link from the README

Add one line in the README, near Contributing: "To find your way in the
code, read ARCHITECTURE.md." Link the file.
