---
name: principle-write-a-readme
description: >-
  Apply when you write, change, or review a README, or split README content
  into ARCHITECTURE.md or docs/. Finds project facts in manifests and git,
  picks sections for the project type, drafts the file, and lints it.
user-invocable: false
compatibility: The scripts need Python 3.11 or later (standard library only) and git.
argument-hint: "[path to repo or README]"
metadata:
  version: "1.0.0"
  author: Uraxii
  homepage: https://github.com/Uraxii/dotai
  source: https://github.com/Uraxii/dotai/tree/1b09b2e/plugins/readme/skills/write-readme
  shape: playbook
---

# Write a README

Use for "write a README", "fix the README", "review this README", or "move
this out of the README". Not for general prose style in other documents.
The deliverable is a README.md that passes the lint and holds only facts
that you found or the user gave. A draft in chat is not the deliverable.

## Steps

1. **Find the target.** Find the README path and the repository root. The
   lint reads Markdown: `README.md`, `readme.md`, or `README.<lang>.md`. For
   a `README.rst` or `README.adoc`, stop and ask the user if they want a
   conversion to Markdown. If the file holds a generated marker (`Do not
   edit by hand`, `<!-- generated`, or a `dotai:` region), stop and tell the
   user which generator writes it. Expect a writable target, or a stop.
2. **Find the facts.** Run `python3 scripts/discover.py <repo>` and read its
   JSON: name, description, homepage, version, license, binaries, package
   manager, build and test commands with the script each runs, CI,
   companion files, and the deprecated flag. Each fact has a `value` and a
   `source`. Read `problems` too: it lists manifests that do not parse and
   names that disagree. Do not invent a fact that
   the JSON does not hold. Write `TODO(ask)` in its place. Expect the facts
   and a list of unknowns.
3. **Classify the project.** Choose one type from the facts: library, CLI,
   app or service, monorepo, tooling or collection, or docs and internal.
   Read only that type's section in
   [project-types.md](references/project-types.md). For a collection, pass
   `--type collection` to the lint; for docs without a repository, pass
   `--type docs`. Expect one type and its section list.
4. **Choose the mode and ask.** Pause here before you write the file.
   - New README: show the user the section outline and the unknowns. Ask
     the user to approve the outline. If the project has no code yet, you
     can write the README first. Mark each command that cannot run yet
     `TODO(verify)`.
   - Existing README: run the lint (step 5 command) first. This is lint
     round 0. Show the findings. Ask the user: improve in place, rewrite,
     or findings only. Keep the author's voice and all text that the lint
     does not flag.
   - Review only (the request asks only for a review, or the user answers
     findings only): report each finding with its reason from its `ref:`
     section, then stop. Do not edit the file.
   - Nobody can answer (a non-interactive run) and the request is not
     review only: improve in place, and list the open questions in the
     report.
   Expect an approved outline, the in-place choice, or a findings report.
5. **Draft and lint.** Write the README. For a new README, read one file in
   `examples/` first (see the routing table). Run
   `python3 scripts/readme-lint.py <README> --repo <root>`. Repair each FAIL.
   Repair each WARN, or state why you keep it. Without `--type`, an
   `install` or `usage` FAIL can be wrong for a collection or docs project:
   rerun with `--type` to confirm. Each finding has a `ref:`
   line. Read that reference section before you repair. Before you repair a
   finding that compares the README with a fact (a name, a description, a
   license), check that fact's `source`. If the fact is wrong, keep the
   finding and state why. Do not change the README to match a wrong fact.
   Repeat the lint at most 3 rounds after round 0, until it exits 0. After 3 rounds, report the remaining
   findings. Then check the items that the lint cannot check: a name that
   differs between title, folder, and package is explained; Contributing
   says where to ask; each command has a line that says what it does; usage
   shows output; the README says why to use the project and its limits.
6. **Check the commands.** Run no command from a repository that you do
   not trust: a third-party clone, or code that the user did not write.
   Its build and test scripts can run any code. In a trusted repository,
   run each install and usage command that is safe and local: build,
   `--help`, and test. Do not run deploy, publish, or network install
   commands, because they change state outside the repository. Paste real output where the README shows output. Skip a
   command marked `TODO(verify)`. Expect no command in the README that you
   saw fail.
7. **Split if large.** The lint reports `split-suggest` for a long file,
   and for a library `## API` section longer than 300 lines. Skip this step
   when the lint reports no `split-suggest`. Record "skip: no split-suggest". Otherwise, read
   [content-split.md](references/content-split.md) and propose the move to
   the user. Do not create ARCHITECTURE.md or docs/ files without approval.
   Expect an approved split, or a declined one.
8. **Report.** Propose a one-line GitHub "About" text that does not restate
   the title. The lint cannot read GitHub, so the user sets it. Expect the
   reply below.

Done when the lint exits 0, or after 3 lint rounds with the remaining
findings reported.

**Reply:** the changed files, the lint result, the open `TODO(ask)` and
`TODO(verify)` items, the open questions from a non-interactive run, the
commands you did not run, and the proposed "About" text.

## Rules for every README

- The first paragraph says what the project is and its main difference. Use
  one paragraph, not a list.
- Show code or a demo before long prose: 250 words of prose or less before
  the first code block.
- Put sections in this order: Install, then Usage, then reference, then
  community, then License last.
- Make each command block possible to copy and run. Show output where it
  helps the reader.
- Give each image alt text. Keep only badges that show status.
- Write short sentences in active voice. Use no marketing adjectives and no
  placeholder text.

## What to load

| Load | When |
|---|---|
| This file | Always. |
| [project-types.md](references/project-types.md), one section | Step 3, for the chosen type. |
| [section-order.md](references/section-order.md) | Step 4, when you build or reorder the outline. |
| One file in [examples/](examples/): [library.md](examples/library.md), [cli.md](examples/cli.md), or [hub.md](examples/hub.md) | Step 5, for a new README. Load one example only. Use `hub.md` for a large tool with a docs site or `docs/`. |
| [content-split.md](references/content-split.md) | Step 7, or when the user asks where content belongs. |
| [architecture-md.md](references/architecture-md.md) | Only when the user approves an ARCHITECTURE.md or a codemap section. |
| [visuals.md](references/visuals.md) | When the README gets images, badges, or a terminal demo. |
| [principles.md](references/principles.md) | For "review" requests, when the user wants a reason for each finding. |
| The file and section in a finding's `ref:` line | When the lint reports that finding. |

Each section heading in a reference that a lint finding names is the check
id, so `ref: references/section-order.md#tagline` goes to the `tagline`
section.
