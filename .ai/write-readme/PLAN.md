# Plan: `write-readme` skill

Status: approved (section 12). Build in progress.
Research: `research/01-articles.md`, `research/02-templates-specs.md`,
`research/03-examples.md`. Source list: github.com/matiassingers/awesome-readme.

## 0. Research coverage and gaps

| Source group | Status |
|---|---|
| Templates and specs: Standard Readme spec and linter, READMINE, Zalando, Make a README (from its GitHub source), jehna best practices, Amazing GitHub Template, readme-md-generator | Read |
| 17 exemplary READMEs (libraries and CLIs) and 102 curator notes | Read and measured with scripts |
| ARCHITECTURE.md (matklad, from its GitHub source), esbuild architecture doc | Read |
| Articles: Bugayenko, thoughtbot, Preston-Werner (RDD), Changelog "top ten", freeCodeCamp, John Jago | Read (session 3). See section 13. |
| Talk "Build a Better README" (TPRC 2024) | **Not read.** The page needs a sign-in. No transcript or slides found. |

Section 13 lists the changes that the article research added.

## 1. Decisions

| # | Decision | Reason |
|---|---|---|
| D1 | Make a new plugin `readme` with one skill, `write-readme`. | No plugin can cite a skill in another plugin (root `README.md`). `pstack` is upstream-owned. `asd-ste100` is vendored. `skills` is about SKILL.md only. |
| D2 | Make the skill a **playbook** (`metadata.shape: playbook`), not a router. | It has 2 procedures (write new, improve existing). They share most steps. skill-quality says: keep a regular skill for 1-3 procedures. |
| D3 | Use evidence thresholds by default. Add a strict `--profile standard-readme` lint mode. | Standard Readme asks for a TOC at 100 lines. No exemplary README under 320 lines has one. License is an H2 in only 8/17. A strict mode keeps Standard Readme for users who want it. |
| D4 | Write a plain tagline, not a `>` blockquote. Put License last. | Standard Readme rule. It is easy to check. Sources that disagree give no reason. |
| D5 | Write all templates as paraphrase. Copy no template text. | Zalando is CC BY 4.0 and several are MIT. Paraphrase removes all notice duties. READMINE (CC0) and jehna (Unlicense) are safe to copy, but are not necessary. |
| D6 | Write the lint in Python 3, standard library only. | Markdown parsing in awk is fragile. `asd-ste100/scripts/ste-lint.py` sets the precedent. Output format follows `skill-quality` (FAIL/WARN + `fix:`), so that hooks and agents parse one format. |
| D7 | Do not cite `technical-writing`, `unslop`, or `ste-lint`. Restate the few prose rules that the skill needs. | Cross-plugin rule. |
| D8 | Make the description distinct from pstack `technical-writing`. | `technical-writing` triggers on "readmes" too. `write-readme` must own "repository README structure, sections, and facts". |
| D9 | Ask the user which license the skill gets. | `skill-frontmatter-template.md` forbids a default license. |

## 2. Skill structure

```
plugins/readme/
  plugin.json, .claude-plugin/plugin.json, .codex-plugin/plugin.json   (generated)
  README.md                                                           (generated)
  hooks.json                       Copilot wiring
  hooks/
    claude-hooks.json              PostToolUse Write|Edit|MultiEdit
    codex-hooks.json               PostToolUse apply_patch
    readme-lint-feedback           bash hook entry (exit 0 always)
    hook-json.awk, hook-input.awk, quote-stdin.awk, run-hook.cmd      (byte copies)
    tests/readme-lint-feedback.test.sh
  skills/write-readme/
    SKILL.md
    README.md                      (generated)
    references/
      section-order.md             canonical order, synonyms, required/conditional
      project-types.md             library, CLI, app/service, monorepo, docs/internal
      content-split.md             README vs ARCHITECTURE.md vs docs/ vs CONTRIBUTING
      architecture-md.md           codemap shape (matklad)
      visuals.md                   badges, images, alt text, terminal demos with vhs
      principles.md                first screen, show before tell, prose rules
    examples/
      library.md                   short paraphrased README for a library
      cli.md                       short paraphrased README for a CLI
      hub.md                       large tool: README as a hub that links to docs/
    scripts/
      discover.py                  project facts as JSON
      readme-lint.py               entry point
      readme_lint/                 one module per check group (see section 6)
      tests/                       fixtures + test_readme_lint.py, test_discover.py
```

## 3. SKILL.md frontmatter (draft)

```yaml
---
name: write-readme
description: >-
  Writes or improves a repository README.md: finds project facts in manifests
  and git, picks sections for the project type, drafts the file, and lints it.
  Use when the user asks to write, create, rewrite, review, or fix a README,
  or to split README content into ARCHITECTURE.md or docs/.
compatibility: The scripts need Python 3 (standard library only) and git.
argument-hint: "[path to repo or README]"
metadata:
  version: "1.0.0"
  author: Uraxii
  homepage: https://github.com/Uraxii/dotai
  shape: playbook
---
```

## 4. Playbook (SKILL.md body)

Each step has an expected state. Step 5 has a stop predicate.

1. **Find the target.** Find the README path and the repo root.
   - If the file holds a generated marker (`Do not edit by hand`,
     `<!-- generated`, a `dotai:` region), stop. Tell the user which
     generator writes it. Expected: a writable target, or a stop.
2. **Find the facts.** Run `scripts/discover.py <repo>`. Read its JSON:
   name, description, version, license, bins, package manager, build and
   test commands, CI, companion files, archived or deprecated flags.
   Do not invent a fact that the JSON does not hold. Mark it `TODO(ask)`.
   Expected: facts JSON, plus a list of unknowns.
3. **Classify the project.** Choose library, CLI, app/service, monorepo, or
   docs/internal from the facts. Read `references/project-types.md` only
   for the chosen type's section. Expected: one type and its section list.
4. **Choose the mode and ask.**
   - New README: show the user the section outline and the unknowns. Ask
     before you write. (This also satisfies the steer markdown-edit gate.)
   - Existing README: run the lint first. Show the findings. Ask: improve
     in place, or rewrite. Keep the author's voice and any text the lint
     does not flag. Expected: an approved outline.
5. **Draft and lint.** Write the README. Run
   `scripts/readme-lint.py <README> --repo <root>`. Repair each FAIL.
   Repair each WARN, or state why you keep it. Stop when exit 0, or after
   3 rounds; then report the remaining findings.
6. **Check the commands.** Run each install and usage command that is safe
   and local (build, `--help`, test). Do not run deploy, publish, or
   network-install commands. Paste real output where the README shows
   output. Expected: no command in the README that you saw fail.
7. **Split if large.** If the lint reports `split-suggest`, read
   `references/content-split.md`. Propose the move to the user. Do not
   create ARCHITECTURE.md or docs/ files without approval.
8. **Report.** Give the user the changed files, the lint result, the
   unknowns still marked `TODO(ask)`, and commands you did not run.

Inline rules in SKILL.md (each run needs them, so they are not references):
- The first sentence says what the project is and its main difference.
- Show code or a demo before long prose (about 130 words or less).
- Install, then Usage, then reference, then community, then License last.
- Every command block can be copied and run. Show output where it helps.
- Each image has alt text. Keep badges that carry status only.
- Prose: short sentences, active voice, no marketing adjectives, no
  placeholder text.

## 5. Context routing

| Load | When |
|---|---|
| SKILL.md | Always. |
| `references/project-types.md` (one section) | Step 3, for the chosen type. |
| `references/section-order.md` | Step 4, when you build or reorder the outline, or when the lint reports an `order` or `unknown-section` finding. |
| `examples/<type>.md` | Step 5, when you write a new README. Load one example only. |
| `references/content-split.md` | Step 7, or when the user asks where content belongs. |
| `references/architecture-md.md` | Only when the user approves an ARCHITECTURE.md or a codemap section. |
| `references/visuals.md` | When the README gets images, badges, or a terminal demo. |
| `references/principles.md` | Only for "review" requests, where the user wants reasons for each finding. |

Each lint finding carries a `ref:` field that names the reference to read.
The hook passes it to the agent. This routes context by finding, not by
guess.

## 6. Lint checks (`readme-lint.py`)

CLI contract, same as `skill-quality`:
- `readme-lint.py README.md [--repo DIR] [--profile default|standard-readme] [--json] [--disable a,b]`
- Text line: `FAIL  README.md:LINE check-id: message` then `      fix: ...` and `      ref: references/x.md`.
- Last line: `readme-lint.py: <path>: N failed, M warnings`.
- Exit 0 when no FAIL, 1 on FAIL, 2 on usage error.
- `--repo` turns on the checks that need repo files. Without it they skip.
- No network. Link checks for http(s) URLs are out of scope.

Levels: FAIL blocks "done". WARN needs repair or a stated reason. INFO is
advice. Numbers come from `research/03-examples.md` section 3. `L` numbers
point to `research/02-templates-specs.md` section 4.

### Structure (`readme_lint/structure.py`)

| ID | Level | Rule | Source |
|---|---|---|---|
| `one-h1` | FAIL | Exactly one H1, and it is the first heading. HTML `<h1>` counts. | L3 |
| `title-name` | WARN | H1 matches the package, repo, or folder name, or ends with `(name)`. Needs `--repo`. | L4 |
| `tagline` | FAIL | A plain paragraph before the first H2 says what the project is. | L10; 14/17 samples |
| `tagline-length` | WARN | Tagline under 120 characters (strict profile: FAIL). | L11 |
| `tagline-quote` | WARN | Tagline does not start with `>`. | L12 |
| `intro-length` | WARN | Prose before the first H2 is 120 words or less. | median 66, 14/17 at 118 or less |
| `section-order` | WARN (strict: FAIL) | Known H2s follow the canonical order. | L20 |
| `license-last` | FAIL if a License H2 exists | License is the last H2. | L22; 8/8 samples |
| `empty-section` | FAIL | No H2 without body text. | L19 |
| `min-structure` | WARN | 3 or more H2s when the file is over 60 lines. | H2 range 4-27 |

### Content (`readme_lint/content.py`)

| ID | Level | Rule | Source |
|---|---|---|---|
| `install` | FAIL (not docs type) | An Install / Getting started / Quick start section, or an install command in the first code block. | L18; 15/17 |
| `usage` | FAIL (not docs type) | A Usage / Example section with a code block. | L18, L27; 14/17 |
| `code-early` | WARN | 250 words of prose or less before the first code block. | 14/16 |
| `cli-section` | WARN | If `discover` finds a binary: a CLI subsection, or a `--help` example. | L28 |
| `placeholder` | FAIL | No `TODO:`, `**[?]**`, `Name of the project`, `{{ ... }}`, `<%=`, `Foobar`, `your-username`. `TODO(ask)` is reported as WARN with the list of open questions. | L36 |
| `fence-lang` | INFO | Each fenced block has a language tag. | L39 |
| `status-notice` | WARN | Archived or deprecated project (from facts) has a status line before the first H2. | L37 |
| `marketing` | INFO | Flags words such as "blazing", "revolutionary", "simply", "just", "easy". | principles |

### Links and files (`readme_lint/links.py`)

| ID | Level | Rule | Source |
|---|---|---|---|
| `anchor` | FAIL | Each `#anchor` link resolves to a heading slug (GitHub rules, with `-1` suffixes). | L16 |
| `relative-link` | FAIL | Each relative link and image path exists. Needs `--repo`. | L17 |
| `license-file` | WARN | License section links the LICENSE file and names the same SPDX id as the manifest. | L23-L25 |
| `companion-files` | WARN | If CONTRIBUTING.md, SECURITY.md, or CODE_OF_CONDUCT.md exists, the README links it. | L34, L35 |
| `description-match` | INFO | Tagline matches the manifest description. | L13 |

### Visuals and navigation (`readme_lint/visuals.py`)

| ID | Level | Rule | Source |
|---|---|---|---|
| `alt-text` | FAIL empty, WARN generic ("image", "screenshot") | Each content image has alt text. | 92% of sample images |
| `badge-count` | WARN | 6 badges or fewer. | median 2, 15/17 at 6 or less |
| `badge-place` | WARN | Badges sit before the first H2. | L7 |
| `toc` | WARN | TOC when 350 lines or more, or 10 H2s or more (strict: 100 lines). TOC links match the H2s. | 5/17 samples; L14, L15 |
| `split-suggest` | INFO | Over 500 lines and no links to docs, or over 20 H2s: suggest a split. | release-it, httpie, dbt |

### Not mechanical (skill review, not the lint)

L5 (name mismatch explained), L33 (Contributing says where to ask), L41
(each command explained), L42 (usage shows output), and the "why /
limitations / alternatives" pattern. The SKILL.md step 5 review covers them.

## 7. `discover.py`

Output: one JSON object. Each fact has `value` and `source` (file and key),
so that the agent can cite it and the user can check it.

- Name: manifest, then git remote, then folder.
- Manifests: `package.json`, `pyproject.toml` (with `tomllib`), `Cargo.toml`,
  `go.mod`, `composer.json`, `*.gemspec`, `pom.xml` (name only), `mise.toml`.
- Binaries: `bin`, `[project.scripts]`, `[[bin]]`, `cmd/*/main.go`.
- Package manager: from lockfiles.
- Commands: `scripts.*`, `Makefile` and `justfile` targets, `mise` tasks.
- License: manifest field, and the first line of `LICENSE*`.
- Companion files: CONTRIBUTING, SECURITY, CODE_OF_CONDUCT, CHANGELOG,
  ARCHITECTURE in root, `docs/`, `.github/`.
- CI: `.github/workflows/*.yml` names, for a CI badge.
- Size: tracked file count and lines of code (for the ARCHITECTURE.md rule
  at about 10k lines and more).
- Default branch from git. Do not assume `master` (a readme-md-generator bug).
- No network. `gh repo view` only if the user asks; it is opt-in.

## 8. Hooks

One hook: `readme-lint-feedback`. It follows `skills/hooks/skill-quality-guidance`.

| Harness | Event | Matcher | Action |
|---|---|---|---|
| Claude | PostToolUse | `Write\|Edit\|MultiEdit` | Lint the edited README, add findings as `additionalContext`. |
| Codex | PostToolUse | `apply_patch` | Same. Paths from the patch headers. |
| Copilot | postToolUse | `edit\|create` | Same, with bash and powershell commands. |

Rules:
- Act only on paths that match `(^|/)README(\.[A-Za-z-]+)?\.md$`, and on
  `ARCHITECTURE.md`. Skip files with a generated marker.
- Exit 0 on every path. The hook never blocks (a failed Copilot hook can
  deny the call).
- Once per session per README: add a one-line pointer to the skill
  ("This README has a lint: run the write-readme skill"). Use the
  noclobber marker of `skill-quality-guidance`.
- On every edit: add the FAIL and WARN lines. Cap at 200 bytes per line,
  40 lines, 32,000 bytes.
- If Python 3 is missing, print nothing and exit 0.
- No `jq`. Use the shared `hook-json.awk` (byte-identical copies, checked by
  `run-hook-tests.sh`).

Not proposed:
- No PreToolUse block. A README edit by the user's request must not fail.
- No Stop hook. The playbook step 5 gate does this job, and a Stop hook
  would fire on sessions that only read a README.

Interaction with steer `block_markdown_edits.sh`: a prompt with "readme"
unlocks `README.md`. A prompt such as "document this project" does not.
Step 4 asks the user and names the file, so a "yes" unlocks it. Drafts in
`.ai/` always pass. Note this in the plugin README.

## 9. Tests and CI

- `scripts/tests/fixtures/`: one good README per type, and one bad README
  per check id. Each bad file must produce exactly its check id.
- `test_readme_lint.py`, `test_discover.py`: `unittest`. Add the run to
  `scripts/run-hook-tests.sh`, as for `principle-code-quality`.
- `hooks/tests/readme-lint-feedback.test.sh`: use
  `scripts/hook-test-assertions.sh`. Test the 3 harnesses, the Windows
  wiring, non-README paths, generated-marker skip, the once-per-session
  pointer, and the caps.
- Run `scripts/generate-plugin-manifests.py`, then `mise run ci`.
- Run `skills/skill-quality/scripts/lint-skills.sh` on the new skill to exit 0.
- Optional smoke test: `scripts/smoke/test_claude_readme_lint.py`.

## 10. Repository changes

1. Branch from `origin/develop` (CLAUDE.md rule).
2. Add a `PLUGINS` entry in `scripts/generate-plugin-manifests.py`: `name`,
   `description`, `short`, `long`, `keywords`, `prompts`,
   `hooks: ["claude", "codex", "copilot"]`.
3. Change the plugin count in the root `README.md` intro by hand
   ("Twenty-one plugins ... The other twenty").
4. Add a `plugins/readme/hooks/` row to the root `README.md` Layout table.
5. Run the generator and commit the generated files.

## 11. Build order

1. `discover.py` + tests.
2. `readme-lint.py` with structure and content checks + fixtures.
3. Links and visuals checks, `--profile standard-readme`.
4. SKILL.md, references, examples. Run `lint-skills.sh`.
5. Hook + hook tests.
6. Generator entry, README changes, `mise run ci`.
7. Held-out check: run the skill on 3 repos it was not tuned on (one
   library, one CLI, one tooling repo such as dotai itself). Compare the
   output with the lint and the measured patterns.

## 12. Answers from the user (session 2)

1. Plugin name: `readme`.
2. License: the same license as the dotai repository.
3. Default lint profile: evidence thresholds. `--profile standard-readme` is the strict mode.
4. Article hosts: no answer. The network is not changed. The build starts
   without the article research. The article research stays open.

## 13. Changes from the article research (session 3)

Source: `research/01-articles.md`, "Plan deltas". Accepted:

| ID | Change | Level |
|---|---|---|
| A1 | `tagline` also fails when the first block before the first H2 is a list, quote, or table. | FAIL |
| A2 | New `tagline-echo`: the tagline only restates the H1. | INFO |
| A3 | New `license-present`: no LICENSE or COPYING file and no License H2. A LICENSE file alone passes. Needs `--repo`. | WARN |
| A4 | New `help-path`: no link or heading that tells where to get help. | INFO |
| A5 | New `examples-link`: `examples/` exists, but the README does not link it. Needs `--repo`. | INFO |
| A7 | `fence-lang` also flags indented code blocks. | INFO |
| A8 | New `heading-depth`: H5 and H6 only. | INFO |
| A9 | New `dev-commands`: a test command from `discover.py` is in neither README nor CONTRIBUTING.md. Needs `--repo`. | INFO |

Rejected: A6 (`demo` for apps only). The lint has no reliable project
type, and nobody checked the rule against the 17 samples.

For SKILL.md and references (unit B): B1-B10 go to `references/principles.md`.
C1: step 8 proposes a one-line GitHub "About" text. C2: a README-first
draft is allowed for a project with no code; mark unchecked commands
`TODO(verify)`. C3: inline rule 1 adds "one paragraph, no list".
