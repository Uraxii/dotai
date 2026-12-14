# Content split

Use this file to decide what stays in the README and what moves to
ARCHITECTURE.md, `docs/`, or CONTRIBUTING.md. The README is the entry
point. It holds what a new user needs first, and links the rest.

## Where content goes

| Content | README.md | ARCHITECTURE.md | docs/ or a docs site | CONTRIBUTING.md |
|---|---|---|---|---|
| What it is, who it is for | Yes | First paragraph only | No | No |
| Demo, or code with output | Yes | No | No | No |
| Install, quick start, 3 to 5 key uses | Yes | No | Full install matrix, when install is longer than one screen | No |
| Full CLI, config, or API reference | Only when it fits in about 150 to 300 lines. Else a summary and a link | No | Yes | No |
| Tutorials, recipes, migration, troubleshooting | A link | No | Yes | No |
| Design overview, codemap, invariants | At most one "How it works" paragraph and a link | Yes | Deep notes per subsystem | A link |
| Dev setup, build, test, PR process | 1 to 3 lines and a link | A link | No | Yes |
| Changelog | A link | No | No | No (use CHANGELOG.md or releases) |
| License | Last H2, one line and a link | No | No | No |

## When to move content

Move a part out of the README when one of these is true:

- It is for contributors, not users.
- It changes faster than the public interface, for example the internal
  module layout.
- It is reference text longer than about one screen.

Write ARCHITECTURE.md when the project has about 10,000 lines of code or
more, or more than one top-level component. Use the size from the facts.
For a smaller project, an "Architecture" H2 in the README is enough. Read
[architecture-md.md](architecture-md.md) only after the user approves.

## The hub pattern

A large tool can keep a long README as a hub. Give each topic a short H2:
one paragraph, then a link to `docs/<topic>.md` or to the docs site. Keep
Install and Usage complete in the README, so that a new user does not leave
the page to start.

## Propose the move

1. List each section to move, its line count, and the target file.
2. Show the new README outline, with the links that replace the moved text.
3. Ask the user to approve. Do not create ARCHITECTURE.md or `docs/` files
   before the user approves.
4. After approval, move the text. Do not copy it, because two copies drift
   apart. Run the lint again.

## split-suggest

The README has more than 500 lines and no links to the project's own docs,
or more than 20 H2s, or a `## API` section longer than 300 lines. Own docs
are a relative link, or a link to the repository or the homepage host. A
link to another project's `/docs/` does not count. Use the table above to choose the parts to move, then propose the move.
This check is advice. Keep a long README when it is one reference for a
small tool, and say so in the reply.

## dev-commands

The facts hold a test command, but neither the README nor CONTRIBUTING.md
shows it. Add the test command to CONTRIBUTING.md when it exists. Else add
it to a short `## Development` or `## Contributing` section. Show how to run
one test, not only the full suite.
