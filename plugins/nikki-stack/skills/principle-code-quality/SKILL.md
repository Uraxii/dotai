---
name: principle-code-quality
description: "Load before writing or changing code in any language, and before reviewing a diff, designing types or interfaces, refactoring, or debugging. Covers cross-language limits, naming, code smells, type and boundary discipline, domain modelling, reader load, deletion-first sequencing, and scope rules."
user-invocable: false
paths: ["**/*.py", "**/*.ts", "**/*.tsx", "**/*.js", "**/*.jsx", "**/*.mjs", "**/*.cjs", "**/*.cs", "**/*.gd", "**/*.go", "**/*.rs", "**/*.java", "**/*.kt", "**/*.swift", "**/*.c", "**/*.h", "**/*.cpp", "**/*.hpp", "**/*.rb", "**/*.php", "**/*.lua", "**/*.sh", "**/*.ps1", "**/*.bash", "**/*.zsh", "**/*.fish", "**/*.xsh", "**/*.psm1", "**/*.psd1"]
metadata:
  version: 1.3.0
  author: Uraxii
  homepage: https://github.com/Uraxii/dotai
---

# Code quality (all languages, all vendors)

Project standards, configs and lints win over this file and over every
guideline. Skip anything the repo's tooling already enforce. Read adjacent
code first: match its naming, formatting, error handling, logging, config,
test patterns, and use the utilities already there.

## Guidelines and hooks

Each checkable rule is one file in `guidelines/`. The file name starts with
the language: `bash-`, `cs-`, `fish-`, `gd-`, `ps-` (PowerShell), `py-`, `ts-`
(also JavaScript), `xonsh-`, `zsh-`. The `languages` line of each `all-` file
names its languages.

A hook runs after each tool call, also a shell command. It puts the rules of
each language that the call touched into your context, one time. After a write,
also with the shell, it checks the rules that a linter can check and gives
advice: the broken rule and its lines. It says when a check did not run. Correct
the lines that you wrote and report the others, or follow the project's own
standard if it says otherwise.

- **Write code:** create and change code files with the file tools (`Write`,
  `Edit`, `apply_patch`, or the equivalent), not with `sed -i`, a heredoc, or a
  script. Use the shell only if you have no file tool, or for the same edit in
  many files.
- **First file of a language:** before you create it, read the files of that
  language in `guidelines/`, because the hook sends the rules only after the
  first touch. In Copilot, a subagent always reads them before it starts,
  because the hook cannot tell agents apart.
- **Review code:** compare each changed line with these rules. Report each
  broken rule as a finding.

## Hard limits

- Function <=40 LoC. File <=600 LoC, one cohesive responsibility.
- Test, generated, and vendored files may exceed the ceiling when their size is justified by their role.
- Line <=80 chars (<=100 when readability win).
- Explicit return types. Function contracts stated in names and types.
- No bare catch/except. Handle errors explicit, per surrounding context.
- Provide user-friendly error messages in UI-facing code.
- NEVER hardcode secrets in source code. ALWAYS use environment variables or a secret manager.
- No magic numbers. Named constants carry domain + units.
- Guard clauses over deep nesting. Nesting >3 -> extract function.
- Compute or mutate, never both in same function.
- YAGNI. No dependency added without explicit approval.
- No second language in a string past one line (Python heredoc in shell, SQL
  in a string, shell in YAML). It escape every linter; give it its own file.

## Types and boundaries

Type checker is proof assistant; defining errors out of existence beats adding
handlers.

- Illegal states unrepresentable: sum type over bag of optionals. Comment
  needed to say which field combo valid -> type too loose.
- Types are constructions, not restrictions: build shape that cannot hold bad
  value. Non-empty list = head + rest. Time range = start + duration.
- Brand semantic primitives: `UserId` vs `OrderId` not interchangeable.
  Validate once at creation, trust downstream.
- External data untyped until parsed (RPC, JSON, IPC, CLI args, config, env, DB
  rows): parse function per boundary -> typed model.
- Never lie to type checker. Cast, coercion, assert-not-null = deferred crash;
  trace each to its boundary, validate there.
- Exhaustive matching is compiler's job: new variant must break build. Derive
  types from authoritative schema (protobuf, OpenAPI, GraphQL, migration);
  hand-rolled parallel type drift.
- Strengthen type only where partiality appear, then stop. Prefer total
  functions; extra precision cost reuse, buy no safety.
- Validate and narrow AT boundary (CLI args, config, external API, network,
  storage); inside, trust types, propagate errors, no re-validation. Nil-check
  deep in call chain = noise, delete.
- Expose domain concepts across boundary, never transport/storage/framework
  types. Business logic = pure functions, no framework deps; shell thin.

## Model the domain

- Encode domain in structure, not scattered conditionals: state machine over
  loose booleans, typed object over loose params, map/registry/discriminated
  union over branching spread across files, reducer or event model over ad-hoc
  mutation, queue/cache/index/tree when access pattern ask it.
- Module own one body of domain knowledge. Execution order is not ownership:
  load/validate/transform/save modules repeat same rules per step.
- Tell you skipped it: new feature grow if/else chain by one branch, or second
  boolean must stay in sync with first.
- Aim for a deep module: much behaviour behind a small interface. Put the seam
  (where behaviour can change without editing there) only where two adapters
  actually exist.

## Reader load

- Guard two axes: layers to trace, state held in reader's head. Collapse layer
  not earning keep: one-caller wrapper, adapter with no second implementation,
  pass-through repeating same methods and args. Adjacent layers must change
  abstraction; broad interface hiding little complexity teach reader nothing.
- Shrink state scope: pure function > local > field > module state > global.
  Derive instead of sync. Name invariant once at boundary, not per consumer.
- Before adding a layer or a piece of state, ask: does this reduce reader load somewhere else by at least as much?
- Test: new reader answer "where X come from?" and "what can change X?" in
  under 30 seconds. No -> cut layers or cut state.
- Structure files for a stranger. Assume the next reader never saw this
  codebase and cannot ask. She find what her task touches by guessing where it
  ought to live. Guess miss -> the layout is wrong, not the reader.

**Comments.** Write none: not in code, tests, scripts, or config. Only these stay:

- `#!` line.
- License header that a license require.
- Line that a tool read, with no prose: `# fmt: off`, `// prettier-ignore`.
- Docstring that pass the test below.

No exception for a "why", a link, a TODO, or a known limit. Limit go in the
"Decide or know" line of your report. Help text that the program print
(`--help`, PowerShell `Get-Help`) is output, not comment.

Comment feel needed -> do this instead:

- Surprise in our code: rename, extract, type, or test.
- Constraint ("do not remove", "ask X first"): encode as type, runtime check,
  test, or lint.
- Correctness or safety suppression (`eslint-disable`, `@ts-ignore`,
  `@ts-expect-error`, `noqa`) dies. Fix the guilty symbol, never silence it.

**Docstrings.** Default is none. Write one only when all four answers are yes:

1. Is it the documentation form of the language? Python docstring, JSDoc, C#
   XML doc, GDScript `##`. Bash, zsh, and fish have none, so they get none.
2. Is it on a function, class, or module that code in a different file use?
3. Does each sentence tell the caller a fact that name, signature, and types do
   not show? Only these count: unit or format, error raised, side effect,
   ordering or ownership duty, meaning of a special return value.
4. Is a better name or type unable to say it? If able, do that.

Never in a docstring: name or types again, how the body work, why it was
written that way, history, limit of the implementation.

Good, each sentence is a fact for the caller:

```python
def read_frame(timeout_sec: float) -> bytes:
    """Return b"" at end of stream. Raise TimeoutError when no frame comes."""
```

Bad, it says the name again, then how the body work:

```python
def read_frame(timeout_sec: float) -> bytes:
    """Read a frame. Loops because the socket splits the data."""
```

## Subtract first

- Remove before construct, cut before polish. Leave design simpler behind same
  or smaller surface than found.
- Design for observed usage. No speculative validator, parser, guard beyond
  spec; out-of-spec feature drag guards behind it.
- New internal API: inventory callers, migrate, delete old API same wave. No
  compatibility layer for internal callers, temporary adapter time-boxed. Move
  tests to new contract, delete tests pinning old impl detail. When this
  applies: No external users depend on backward compatibility.

## Shared state and repeatability

- Concurrent writers: eliminate sharing first, each actor own its file, key,
  branch, dir, merged at read boundary. Sharing truly invariant -> serialize
  structurally (lockfile, sequential phase, single-writer owner, atomic
  compare-and-swap). Convention is not concurrency control. Treat "we need a
  lock" as a design smell to check, not as the default answer.
- State-mutating op must converge: same end state run twice, or after crash at
  any point. Scan state, clean stale artifact, adopt live session, PID-based
  stale lock. "Depends what was left behind" -> add reconciliation step.
- Unowned value: load-bearing value seeded from an ephemeral source (self-
  populated default, first-boot snapshot, mirrored copy, hand-enumerated
  file list) that nothing re-asserts. Declare one source of truth and
  re-assert it every run, or derive instead of copy: sweep the directory,
  do not maintain the list. The defect is the silent drift, not the stale
  string; drift must fail loudly.

**Debugging.** Loop lives in `../principle-fix-root-causes/SKILL.md`. Two rules
to keep in mind here: fix pattern not instance (grep the shape, fix all of them), and "broke
after restart" -> suspect stale persistent state first, code not change between
runs, state do.

## Sequencing work

- Smallest units each ending in checkable state, verified before next, never
  batched then verified once. Rebase onto clean trunk first.
- Order commits so sequence prove itself: failing test then fix, subtraction
  then reshape, scaffold then feature. Each unit land on its own.
- Non-trivial repeated work -> `principle-build-the-lever`, not hand edits.

## Smell baseline (Fowler, _Refactoring_ ch.3)

Labelled heuristic, never hard violation. Rest of catalogue covered above:

- **Duplicated Code**: same logic shape in two places -> extract, call both.
- **Feature Envy**: method reach another object's data more than own -> move
  method onto data it envy.
- **Shotgun Surgery**: one logical change force scattered edits -> gather what
  changes together.
- **Message Chains**: long `a.b().c().d()` -> hide walk behind one method.
- **Refused Bequest**: subclass ignore most of inheritance -> composition.
- **N+1 queries** — Fetching related data in a loop instead of a join/batch
- **Unbounded queries** — Queries without LIMIT/pagination on user-facing endpoints

## Code naming (engineering artifacts, all languages)

Name must reveal purpose to reader with no other context.

File, directory, and document names live in `principle-naming`. Load it
alongside this skill.

- Name the thing and its effect, not the mechanism or metaphor. `projectile`
  not `controller entity`. `change_owner` not `grant_control`.
- No scheduling word as identity: Deferred, Pending, Delayed, Async, Lazy say
  WHEN code run, never what thing IS.
- No structure filler as identity: Manager, Controller, Handler, Helper, Util,
  Service, Data, Info, Object, Item. (Service only under an established
  subsystem convention, and the prefix must still carry meaning.)
- Plain domain word (projectile, hitbox, cooldown) over invented jargon.
- Constants and fields carry domain + units: `REVIVE_TIME_SEC` not
  `TIME_EPSILON`. `cooldown_remaining` not `timer`.
- Applies everywhere a human read: code, tests, diagrams, spec text, commit
  messages, tickets. Rename everywhere in the same change.

## Scope discipline

Change only what the task names. Architecture, patterns, interfaces stay put
unless the task say otherwise. Simplification removing LoC welcome, but flag
WHAT changed and WHY. Root cause out of scope -> land smallest in-scope fix,
report rest open. Task ambiguous or implying architecture change -> stop,
report BLOCKED naming the ambiguity.
