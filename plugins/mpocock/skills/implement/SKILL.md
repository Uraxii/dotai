---
name: implement
description: "Implement a piece of work based on a spec or set of tickets."
disable-model-invocation: true
compatibility: >
  Reads the spec or tickets from the issue tracker that setup-matt-pocock-skills
  configures.
license: MIT
metadata:
  version: 1.0.0
  author: Matt Pocock
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/mattpocock/skills/tree/72188b29f453b07d5759c56e303e1542cb1cea92/skills/engineering/implement
---

Implement the work described by the user in the spec or tickets.

If the user passes a ticket reference, fetch it (and its spec, if any) from the issue tracker and state its title before starting. If the reference is ambiguous, ask.

Call the Skill tool with "tdd" where possible, at pre-agreed seams.

Run typechecking regularly, single test files regularly, and the full test suite once at the end.

Once done, commit your work to the current branch.

Then call the Skill tool with "code-review" to review the work. Commit any fixes on top.
