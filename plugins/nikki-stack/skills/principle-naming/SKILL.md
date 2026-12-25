---
name: principle-naming
description: "Apply when you name or rename anything that another reader will meet later: a file, directory, document, variable, function, type, constant, branch, or commit subject, and when you review names in a diff."
user-invocable: false
license: MIT
metadata:
  version: 1.0.0
  author: Michael Denyer
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/michael-denyer/pstack-claude/tree/1bfdab4/plugins/pstack/skills/principle-naming
---

# Naming

A name must make sense to a reader who was not in this session.

## Every name

- Say what the thing is and its effect. Do not name the mechanism, a metaphor, or the timing.
- Do not use structure filler as identity: manager, controller, handler, helper, util, service, wrapper, data, info, object, item.
- Do not use a scheduling word as identity: deferred, pending, delayed, async, lazy.
- One word per concept, one concept per word.
- Descriptiveness scales with reach. A three-line loop counter may be `i`. A filename, a directory, an export, and a committed document get full words.

## Filesystem names

- Subject plus kind, two elements minimum: `naming-research-findings.md`, not `findings.md`.
- A series (session log, decision record, dated report) gets the prefix `YYYY-MM-DD-`, so that it sorts by date.
- Version numbers are permitted (`-v001`). Version words are not (`final`, `latest`, `new`).
- A number is zero-padded to three digits and is never the only difference between two files.
- Keep one canonical file, not near-duplicates that a suffix tells apart.
