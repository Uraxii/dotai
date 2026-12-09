# 02 - README templates and specifications (input for the `write-readme` skill)

Research date: 2026-12-09. All sources were read from shallow clones (default branch, `--depth 1`) under
`/tmp/claude-0/s/323415302589/scratchpad/clones/`, except where noted.

Source keys used in citations below:

| Key | Source | What was read |
|---|---|---|
| **SR** | RichardLitt/standard-readme | `spec.md`, `README.md`, `example-readmes/maximal-readme.md`, `LICENSE` |
| **SRP** | RichardLitt/standard-readme-preset (the linter) | `README.md`, `index.js`, `rules/*.js`, `util/*.js`, `LICENSE` |
| **SRG** | RichardLitt/generator-standard-readme | `app/index.js`, `app/templates/README.md`, `license` |
| **RM** | mhucka/readmine | `README.md` (the template is the README itself), `LICENSE` |
| **ZL** | zalando/zalando-howto-open-source | `READMEtemplate.md`, `README.md`, `LICENSE` |
| **MAR** | Make a README (makeareadme.com) | **The website itself was UNFETCHED** (host `www.makeareadme.com` is not reachable from this session's network). Content was read instead from the site's source repo `dguo/make-a-readme` (`pages/index.tsx`, `components/Template.tsx`, `LICENSE`). Text matches the site source, but the live page was not checked. |
| **JB** | jehna/readme-best-practices | `README-default.md` (the template), `README.md`, `LICENSE` |
| **AGT** | dec0dOS/amazing-github-template | `{{cookiecutter.repo_slug}}/README.md` (Jinja template), `docs/CONTRIBUTING.md`, `docs/SECURITY.md`, `docs/CODE_OF_CONDUCT.md`, `cookiecutter.json`, `.markdownlint.json`, top-level `README.md`, `LICENSE` |
| **RMG** | kefranabg/readme-md-generator | `src/project-infos.js`, `src/utils.js`, `src/questions/*.js`, `src/choose-template.js`, `templates/default-no-html.md`, `LICENSE` |

---

## 1. Source-by-source extraction

### 1.1 Standard Readme (SR spec.md)

Scope: "designed for open source libraries ... historically made for Node and npm ... also applies to libraries in other languages" (SR spec.md, note at top).

**File-level requirements** (SR spec.md "Requirements"):
- MUST be called `README` (capitalised) with a format extension (`.md`, `.org`, `.html`, ...).
- i18n: MUST be named `README.<BCP47>.md` (e.g. `README.de.md`); prefer non-regional subtags. If there is only one README in a non-English language, `README.md` may be non-English. With multiple languages, `README.md` is reserved for English.
- MUST be a valid file in the chosen format.
- Sections MUST appear in the order below; optional sections may be omitted.
- Sections MUST have the titles listed, unless otherwise specified; titles MUST be translated if the README is in another language.
- MUST NOT contain broken links.
- Code examples SHOULD be linted the same way as the project's code.

**Section order and rules** (SR spec.md "Sections"):

| # | Section | Status | MUST rules | SHOULD / suggestions |
|---|---|---|---|---|
| 1 | Title | Required | Title MUST match repository, folder and package-manager names, OR be another relevant title followed by the name in italics and parentheses: `# Standard Readme Style _(standard-readme)_`. If folder/repo/package names differ, there MUST be a note in the Long Description explaining why. | Should be self-evident. |
| 2 | Banner | Optional | MUST NOT have its own heading. MUST link to a local image in the repo. MUST appear directly after the title. | - |
| 3 | Badges | Optional | MUST NOT have its own heading. MUST be newline delimited. | Use shields.io or similar; locally hosted images for static badges (avoid tracking); add the Standard Readme badge. Badge placement "near the top" and "avoid adding too many badges" (SR README.md "Badge"). |
| 4 | Short Description | Required | MUST NOT have its own heading. MUST be < 120 characters. MUST NOT start with `> `. MUST be on its own line. MUST match the package manager's `description` field. MUST match the GitHub description (if on GitHub). | Use `gh-description`; `npm show . description`. |
| 5 | Long Description | Optional | MUST NOT have its own heading. Holds the note if names mismatch (see Title). | If too long move to Background; cover main reasons for building; "a few paragraphs", "refresh memory without hitting page down" (quoting perlmodstyle). |
| 6 | Table of Contents | Required; optional for READMEs < 100 lines | MUST link to all sections. MUST start with the next section (do not include Title or ToC heading). MUST capture all level-2 headings. | May include h3/h4; optional in a long ToC. |
| 7 | Security | Optional | "May go here if it is important to highlight security concerns. Otherwise, it should be in Extra Sections." | - |
| 8 | Background | Optional | Cover motivation; abstract dependencies; intellectual provenance (a `See Also` subsection fits). | - |
| 9 | Install | Required (optional for documentation repos) | Code block showing how to install. Subsection `Dependencies` required if unusual / manually installed dependencies. | Link to language prerequisite sites; system-specific info; an `Updating` subsection. |
| 10 | Usage | Required (optional for documentation repos) | Code block of common usage. If CLI compatible: code block of CLI usage. If importable: code block showing import and usage. Subsection `CLI` required if CLI functionality exists. | Cover basic choices (promises/callbacks etc.); point to a runnable file. |
| 11 | Extra Sections | Optional | None. | 0..n sections, each with its own title (never literally "Extra Sections"), placed after Usage and before API. Security goes here if not placed above. |
| 12 | API | Optional | Describe exported functions and objects. | Signatures, return types, callbacks, events, caveats; may point to external `API.md` as the only content. |
| 13 | Maintainer(s) | Optional | MUST be titled `Maintainer` or `Maintainers`. List maintainers with one contact method each. | Small list of people in charge; list past maintainers. |
| 14 | Thanks | Optional | MUST be titled `Thanks`, `Credits` or `Acknowledgements`. | - |
| 15 | Contributing | Required | State where users can ask questions; whether PRs are accepted; contribution requirements (e.g. sign-off). | Link CONTRIBUTING file, GitHub issues and a Code of Conduct; be friendly; contributors subsection welcome. |
| 16 | License | Required | State license full name or SPDX identifier (`UNLICENSED` if none; `SEE LICENSE IN <filename>` with link). State license owner. MUST be the last section. | Link to the local LICENSE file. |

Definition: "Documentation repositories: Repositories without any functional code" (SR spec.md "Definitions").

Observation: SR's own `example-readmes/maximal-readme.md` places "More optional sections" *after* API, which contradicts the spec (Extra Sections between Usage and API) and would be flagged by the SRP linter. Treat spec.md as authoritative.

### 1.2 standard-readme-preset linter (SRP)

A `remark-lint` preset (SRP README.md "Rules", `index.js`). Rules, with implementation details from `rules/` and `util/`:

| Rule | What it checks | Implementation detail |
|---|---|---|
| `remark-lint:appropriate-heading` (wrapped in `rules/appropriate-heading.js`) | First heading matches the directory name; also accepted if it ends with a parenthesised alias matching the directory name, e.g. `# Standard Readme Style _(standard-readme)_` | `util/matches-alias.js`: regex `/\(([^()]+)\)\s*$/` on the first heading's text; alias compared (lower-cased) to last dir segment, to `scope/name` (last 2 segments), or to the github-slugger slug of the alias. |
| `standard-readme:file-extension` | Extension is `md` | - |
| `standard-readme:file-stem` | Stem is `README` (allows `README.de`, `README.en-GB`) | `file.stem.split('.')[0] === 'README'` |
| `standard-readme:require-file-extension` | A file extension is present | - |
| `standard-readme:no-unknown-sections` | Only known sections, except in the extra-sections slot | State machine over h2 slugs: `head = [table-of-contents, security, background, install, usage]`, `tail = [api, maintainer, maintainers, contributing, license]`. Unknown h2 after head and before tail is OK ("custom"); unknown h2 inside tail -> error "move it to the extra sections"; a head section after custom sections -> error. |
| `standard-readme:require-sections` | `contributing` and `license` always required; `table-of-contents` required if option `toc: true`, or inferred when file lines (excluding the ToC section itself) > 100; `install` and `usage` required if option `installable: true`. Also reports a required section that is **empty** (next node is another h2 or end of file). | `util/schema.js` collects only **depth-2** headings, ids = github-slugger slugs. |
| `standard-readme:section-order` | Known sections appear in order | `order = [table-of-contents, security, background, install, usage, api, maintainer, maintainers, contributing, license]`; message "Expected `X` before `Y`". |

Gaps between SRP and SR spec (derived from the code above): SRP does **not** check short-description length, `>` prefix, match with package.json/GitHub description, badges/banner placement, broken links, ToC completeness, License being last when unknown sections follow, `Thanks/Credits/Acknowledgements` (absent from both `head` and `tail`, so a `## Thanks` before Contributing is treated as an unknown section in the tail and flagged - a linter/spec mismatch), or `CLI`/`Dependencies` subsections. SR README.md itself says the linter is "work in progress".

### 1.3 generator-standard-readme (SRG)

Yeoman generator (SR README.md "Generator"). Prompts (SRG `app/index.js`): module name (default: dir name, slugified), description (required), banner + path, standard-readme badge, TODO for more badges, TODO for long description, prioritized security section, background section, API section, hosted domain (default github.com), main maintainer (default `git config user.name`, else OS username), CONTRIBUTING.md present?, PRs accepted?, MIT ok? / license, licensee (default full name of OS user), year.

Output order (SRG `app/templates/README.md`): `# name` -> banner -> badges -> description -> long description TODO -> `## Table of Contents` -> Security? -> Background? -> Install -> Usage -> API? -> Maintainers -> Contributing ("See the contributing file", "PRs accepted.") -> License (`MIT © <year> <licensee>`). Note: the generator always emits a ToC regardless of length.

### 1.4 READMINE (RM)

Self-documenting template; order (RM README.md, ToC and headings):

1. Title (`#`) - "Replace the title heading ... with the name of your software".
2. First paragraph = summary, "preferably using no more than one or two sentences" (RM "Basic operation").
3. Badges - "The space under the first paragraph and before the Table of Contents is a good location for optional badges" (RM "Basic operation").
4. Table of contents.
5. Introduction - motivations, needs addressed, what it does, optional orienting links; "short and use plain language. Keep in mind that not all readers will be familiar with the topic area."
6. Installation - prerequisites first (hardware, OS, frameworks, compilers/interpreters), then step-by-step copy-pasteable commands; package-manager commands in code blocks; screenshots for non-CLI installs; subsections per OS allowed; complexity warning.
7. Quick start - "Nobody wants to read long explanations ... before they can try it"; minimal configuration + simplest working example; for GUI use annotated screenshots; videos/GIFs only to augment, not replace text.
8. Usage - more detail, basic and advanced; repetition of Quick start acceptable; if complex, point to a docs site (GitHub Pages, Read the Docs) and shorten to a sentence or two. Subsections `Basic operation` (start with `--help` / help system) and `More options`.
9. Known issues and limitations - omit if none (and remove from ToC) or write "none are known at this time".
10. Getting help - how to contact / report problems; issue tracker, forums, mailing lists.
11. Contributing - welcome contributions; mention `CONTRIBUTING.md` if present.
12. License - state copyright and terms of use.
13. Acknowledgments - "This final section": funding, institutional support, prior work, resources used, contributors.

Note RM puts License *before* Acknowledgments (conflicts with SR "License must be last").

### 1.5 Zalando README template (ZL READMEtemplate.md)

Checklist, "Not every section/subsection will be relevant ... pick and choose". Headings and contents:

1. **Project Name/Intro** - describe briefly what it does; state if out-of-the-box user-friendly; most noteworthy features; goals/problem solved; key concepts; links to blog posts/main pages; **development status**; **badges**; screenshots/demo videos.
2. **Core Technical Concepts/Inspiration** - why it exists; frame for user; compare/contrast with similar projects; technical concepts (brief).
3. **Getting Started/Requirements/Prerequisites/Dependencies** - getting it, installing, configuring, running.
4. **More Specific Topics** - versioning (services, APIs, systems), common error messages, tests, language-specific doc guides.
5. **Contributing** - contributor guidelines, code style, commit message format, thank contributors.
6. **TODO** - next steps, planned features, known bugs (shortlist).
7. **Contact** - email, mailing list, IRC/Slack.
8. **License** (empty heading in template).

Context: ZL README.md says the guide is deprecated in favour of opensource.zalando.com, and rule "You MUST create a meaningful README" (ZL README.md line 50). The newer zalando.github.io docs were not fetched (UNFETCHED).

### 1.6 Make a README (MAR)

"Suggestions for a good README" (MAR `pages/index.tsx`, in this order): Name ("self-explaining"), Description (what it does, context, links; may add Features list or Background subsection; differentiators vs alternatives), Badges (shields.io), Visuals (screenshots, GIFs; ttygif, Asciinema), Installation (ecosystem install command, but assume a novice; explicit steps; `Requirements` subsection if specific language version/OS/manual deps), Usage ("Use examples liberally, and show the expected output"; smallest inline example, link to longer ones), Support (issue tracker, chat, email), Roadmap, Contributing (whether open, requirements; dev setup steps, scripts, env vars; how to lint and run tests), Authors and acknowledgment, License ("For open source projects, say how it is licensed"), Project status ("put a note **at the top** of the README" if development slowed/stopped; request maintainers).

General guidance (MAR): "Every project is different, so consider which of these sections apply"; "while a README can be too long and detailed, too long is better than too short. If you think your README is too long, consider utilizing another form of documentation rather than cutting out information"; "There is no standard README format" (FAQ); name `README.md`, "traditionally uppercase"; Markdown is most common (CommonMark); larger projects: wiki or docs site (Docusaurus, MkDocs, Read the Docs, ...); a CONTRIBUTING.md split is "another approach" and GitHub links it on issue/PR creation; changelog is a separate file (Keep a Changelog).

Editable template (MAR `components/Template.tsx`): `# Foobar` -> one-sentence description -> `## Installation` (pip command) -> `## Usage` (python code block with `# returns ...` comments showing expected output) -> `## Contributing` ("Pull requests are welcome. For major changes, please open an issue first ...", "update tests") -> `## License` (`[MIT](https://choosealicense.com/licenses/mit/)`).

### 1.7 README best practices (JB README-default.md)

Order: logo image (**before** the title) -> `# Name of the project` -> `> Additional information or tagline` (blockquote) -> brief description -> `## Installing / Getting started` ("minimal setup you need to get a hello world up & running", code block, then "say what actually happens when you execute the code above"; subsection `### Initial Configuration`) -> `## Developing` (clone + install; `### Building`; `### Deploying / Publishing`) -> `## Features` -> `## Configuration` (per-argument `#### Argument N` with `Type:` and `Default:` lines and an example) -> `## Contributing` (fork + feature branch, PRs welcome; move to `CONTRIBUTING.md` if long and say so) -> `## Links` (homepage, repository, issue tracker, security-sensitive bug contact, related projects) -> `## Licensing` ("state what the license is and how to find the text version").

Recurring rule: after each code block, explain what the commands do (JB "Installing", "Developing", "Building", "Deploying"). JB README suggests platform-specific variants as `README-<platform>.md` (e.g. `README-grunt.md`) (JB README.md "Contributing").

### 1.8 Amazing GitHub Template (AGT)

README template order (AGT `{{cookiecutter.repo_slug}}/README.md`):
1. Header. `modern_header=y`: centered HTML `<h1>` with logo `docs/images/logo.svg`, project name, "Explore the screenshots/docs" link, links "Report a Bug · Request a Feature · Ask a Question" (pre-filled issue-template URLs). `modern_header=n`: `# Project` + `> short description` blockquote.
2. Badges (license, PRs welcome, "code with love by").
3. Table of Contents inside `<details open>`.
4. `---` rule.
5. `## About` (problem, purpose, why) with collapsible Screenshots and `### Built With`.
6. `## Getting Started` -> `### Prerequisites`, `### Installation`.
7. `## Usage` (use cases, code examples).
8. `## Roadmap` (links to open issues, top feature requests, top bugs).
9. `## Support` (contact places: Discussions or issues, GitHub profile).
10. `## Project assistance` (optional; star, tweet, write articles).
11. `## Contributing` (thanks + link to `docs/CONTRIBUTING.md`).
12. `## Authors & contributors` (optional; original author + contributors page link).
13. `## Security` (optional; "as is" disclaimer + link to `docs/SECURITY.md`).
14. `## License` (omitted when "Not open source"; name + link to `LICENSE`).
15. `## Acknowledgements` (optional; funding, libraries, inspiration).

Placeholders are marked `> **[?]**` blockquotes (AGT template) - useful as an "unfilled placeholder" lint target.

**README vs companion files** (AGT): the split is shown by the template structure, not stated as an explicit rule:
- README keeps a short `Contributing` paragraph that **links** to `docs/CONTRIBUTING.md`; the full process lives in CONTRIBUTING.md: discuss change first, link to CoC, development environment setup, issue/feature request quality rules (reproducible, specific, unique, single bug), PR steps (fork, branch, commit, Conventional Commits notice, push, open PR).
- README keeps a short `Security` section (disclaimer + link); `docs/SECURITY.md` holds the vulnerability-reporting procedure (private contact, describe, fix, no public disclosure until fixed).
- `docs/CODE_OF_CONDUCT.md` is a full Contributor Covenant v1.4 adaptation; README does not inline it (linked from CONTRIBUTING.md).
- Issue/PR templates live in `.github/ISSUE_TEMPLATE/*` and `.github/PULL_REQUEST_TEMPLATE.md`; README links to them from the header.
- Top-level AGT README: "This README.md file is not a template itself ... replace the predefined values, then remove unused sections."
- AGT lints Markdown with markdownlint (`.markdownlint.json`): default rules on, `line-length` off, `first-line-heading` off (because of the HTML header), MD033 allows only `h1,h2,h3,HR,p,a,div,img,br,details,summary,strong,table,tr,td`.

### 1.9 readme-md-generator (RMG)

Template order (RMG `templates/default-no-html.md`; `default.md` is the HTML variant chosen by prompt in `src/choose-template.js`): `# Welcome to <name> 👋` -> badges (npm version if published else static version; engines prerequisites; documentation; maintenance; license; Twitter) -> `> description` blockquote -> `### 🏠 Homepage` / `### ✨ Demo` links -> `## Prerequisites` (engines) -> `## Install` (code block) -> `## Usage` (code block) -> `## Run tests` -> `## Author` -> `## 🤝 Contributing` -> `## Show your support` -> `## 📝 License` (`Copyright © <year> [author](github)` + "This project is [X] licensed") -> footer "generated with readme-md-generator". Its auto-discovery is in section 5.

---

## 2. Comparison table

Normalised section names (synonyms merged): **Intro/Overview** = Long Description / Introduction / About / Project Intro / Description; **Install** = Install / Installation / Installing / Getting Started / Requirements; **Quick start** = Quick start / "hello world" part of Installing/Getting started; **Usage** = Usage; **Help/Support** = Getting help / Support / Contact / Links-issue tracker; **Credits** = Thanks / Credits / Acknowledgements / Authors and acknowledgment / Authors & contributors / Author; **Roadmap** = Roadmap / TODO.

Cell format: `R`=required, `O`=optional/recommended, `-`=absent; number = position in that source (1 = first). Only SR uses formal required/optional status; for other templates, `O` means "present in template, author says pick what applies" (RM, ZL, MAR, AGT all state sections are optional/adaptable; JB and RMG emit conditionally). Positions come from the files cited in section 1.

| Section | SR spec | RM | ZL | MAR | JB | AGT | RMG |
|---|---|---|---|---|---|---|---|
| Title / Name (h1) | R 1 | O 1 | O 1 | O 1 | O 2 | O 1 (HTML h1 or `#`) | O 1 |
| Logo / Banner | O 2 (directly after title, local image) | - | O 1 (screenshots in intro) | - | O 1 (before title) | O 1 (in header) | - |
| Badges | O 3 | O 3 (after 1st paragraph, before ToC) | O 1 (in intro) | O 3 | - | O 2 | O 2 (before description) |
| Short description (1 line, no heading) | R 4 (<120 chars, not `>`) | O 2 (1-2 sentences) | O 1 | O 2 | O 3 (`>` tagline) + 4 | O 1 (`>` blockquote, plain header) | O 3 (`>` blockquote) |
| Project status | - | - | O 1 (in intro) | O 12 (note "at the top") | - | - | - |
| Table of Contents | R 6 (O if <100 lines) | O 4 | - | - | - | O 3 | - |
| Security | O 7 or extra section | - | - | - | O 10 (inside Links) | O 13 | - |
| Intro / Background / About | O 5 (long desc) + O 8 (Background) | O 5 | O 2 (Core concepts) | O 2 | - | O 5 | - |
| Visuals / Screenshots | - | (in Quick start/Install) | O 1 | O 4 | - | O 5 (inside About) | - |
| Features | - | - | O 1 (in intro) | (inside Description) | O 7 | - | - |
| Built with / dependencies | O (Install > Dependencies) | (Install prereqs) | O 3 | (Install > Requirements) | - | O 5 (Built With) | O 5 (Prerequisites) |
| Install | R 9 | O 6 | O 3 | O 5 | O 5 | O 6 | O 6 |
| Quick start | (inside Usage) | O 7 | O 3 (Running it) | (inside Usage) | O 5 (same section as Install) | (inside Getting Started) | - |
| Usage | R 10 (`CLI` subsection R if CLI) | O 8 | O 3 | O 6 | - (covered by Getting started) | O 7 | O 7 |
| Configuration | (extra) | - | O 3 (Configuring) | - | O 8 | - | - |
| Extra / project-specific | O 11 (between Usage and API) | O 8 (More options) | O 4 (More Specific Topics) | - | - | - | - |
| API | O 12 | - | - | - | - | - | - |
| Development / Building / Tests | (extra) | - | O 4 (Tests) | O 9 (inside Contributing) | O 6 (Developing, Building, Deploying) | (CONTRIBUTING.md) | O 8 (Run tests) |
| Known issues / limitations | - | O 9 | O 6 (Known bugs in TODO) | - | - | (Roadmap links) | - |
| Roadmap | - | - | O 6 (TODO) | O 8 | - | O 8 | - |
| Help / Support / Contact | (Contributing: where to ask) | O 10 | O 7 | O 7 | O 10 (Links) | O 9 | - |
| Maintainers / Authors | O 13 | - | - | O 10 | - | O 12 | O 9 |
| Thanks / Acknowledgements | O 14 | O 13 (last) | (in Contributing) | O 10 | - | O 15 (last) | - |
| Support the project (stars, sponsor) | - | - | - | - | - | O 10 | O 11 |
| Contributing | R 15 | O 11 | O 5 | O 9 | O 9 | O 11 | O 10 |
| Links | - | - | (in intro) | - | O 10 | - | O 4 (Homepage/Demo) |
| License | R 16 (MUST be last) | O 12 | O 8 (last) | O 11 | O 11 (last) | O 14 | O 12 (last before footer) |

Consensus observations:
- Every source has Title, Install, Contributing and License; every source except JB has a separate Usage (JB merges it into "Installing / Getting started").
- Description comes first, right after the title (all 7).
- Badges sit between title and ToC/first section in all sources that have them; RM puts them after the summary paragraph, SR/RMG/AGT before.
- License is last in SR, ZL, JB, RMG; RM and AGT put Acknowledgements after License. MAR's ordering puts License second-to-last and Project status last, but MAR says status belongs "at the top".
- Short description as a `>` blockquote is used by JB, AGT (plain header) and RMG but forbidden by SR. This is a real conflict; the skill needs to pick one.

---

## 3. Proposed canonical section order

This is a synthesis (my proposal), based on SR order plus the consensus in section 2. "R" = always required by the skill, "C" = required when the condition holds, "O" = optional.

| # | Section (canonical heading) | Status | Accepted synonyms | Basis |
|---|---|---|---|---|
| 1 | `# <Title>` | R | - | all |
| 2 | Banner/logo (no heading, local image) | O | - | SR, JB, AGT |
| 3 | Badges (no heading, one line block) | O | - | SR, RM, MAR, AGT, RMG |
| 4 | Short description (no heading, single line, < 120 chars, not `>`) | R | - | SR (rule), all (concept) |
| 5 | Status notice (no heading, e.g. "Unmaintained", "Alpha") | C: if not actively maintained / pre-1.0 | - | MAR "Project status ... at the top"; ZL "Note its development status" |
| 6 | Long description / overview (no heading, or `## Background`/`## About`) | O | About, Introduction, Overview, Background | SR, RM, AGT, ZL, MAR |
| 7 | `## Table of Contents` | C: README > 100 lines | Contents | SR, SRP |
| 8 | `## Security` (early) | C: only if security warnings are critical | - | SR |
| 9 | `## Background` / Features / Visuals | O | Features, Screenshots, Demo, Core Concepts | SR, ZL, MAR, JB |
| 10 | `## Install` | R (except doc repos) | Installation, Installing, Getting Started, Requirements, Prerequisites (subsection) | all |
| 11 | `## Usage` | R (except doc repos) | Quick start (as first subsection), Getting Started, Examples | SR, RM, MAR, AGT, RMG |
| 12 | Extra sections: Configuration, Development/Building/Testing, Deploying, Known issues, Roadmap, FAQ, Security (if not at 8) | O | TODO = Roadmap | SR (slot), JB, RM, MAR, ZL, AGT |
| 13 | `## API` | C: library with public API | Reference | SR |
| 14 | `## Support` / `## Getting help` | O | Contact, Help, Links | RM, ZL, MAR, AGT, JB |
| 15 | `## Maintainers` | O | Maintainer, Authors | SR, AGT, RMG, MAR |
| 16 | `## Acknowledgements` | O | Thanks, Credits | SR, RM, AGT, MAR |
| 17 | `## Contributing` | R | - | all |
| 18 | `## License` | R, last | Licensing | SR (must be last), ZL, JB, RMG |

Decision points the skill must fix (conflicts between sources):
- Acknowledgements before or after License: SR says License last; RM and AGT put Acknowledgements last. Proposal: follow SR (License last).
- Blockquote tagline: SR forbids `> `; JB/AGT/RMG use it. Proposal: follow SR (plain line), since it is lint-checkable and renders the same as the GitHub description.
- Support before Contributing (RM, AGT) vs SR placing "where to ask questions" inside Contributing. Proposal: allow a separate Support section before Maintainers; SR's linter would flag it as unknown in the tail, so place it in the extra-sections slot if strict SR compliance is wanted.

### Per-project-type variants

Source-backed signals:
- **Library**: SR is designed for libraries; Usage MUST show import + usage; API section (SR). MAR template is a library example (Python `import foobar`).
- **CLI**: SR requires a `CLI` subsection under Usage with a CLI code block. RM: start Basic operation with `--help`; Quick start with a command example.
- **App / service / GUI**: JB `Developing`, `Building`, `Deploying / Publishing`, `Configuration` (Type/Default per option); AGT and RM/MAR screenshots (RM: annotated screenshots for non-CLI; videos only as supplement); ZL "Versioning: Services, APIs, Systems"; AGT Roadmap/Support/issue-template links.
- **Documentation repo**: Install and Usage optional (SR Definitions).
- **Monorepo**: no source covers monorepos. UNSOURCED proposal: root README lists packages in a table (name, path, short description, link to each package README); each package keeps its own README following the library/CLI variant.
- **Internal / tooling repo**: no source covers this directly. UNSOURCED proposal: drop badges/Contributing boilerplate for public audiences, keep Install, Usage, Configuration, Development, Maintainers/owners (SR Maintainers: "people who should be pinged"), and Support channel; License may be `UNLICENSED`/`SEE LICENSE IN <file>` (SR License rule allows both).

| Type | Required beyond core (Title, short desc, Install, Usage, Contributing, License) | Typical optional |
|---|---|---|
| Library | Usage with import example (SR); API or link to API docs (SR "API" optional, proposal: required if public API) | Background, Dependencies |
| CLI | `### CLI` under Usage (SR); Quick start command (RM) | Configuration (JB), Known issues (RM) |
| App/service | Configuration (JB), Development/Building/Deploying (JB) | Screenshots (MAR, AGT, RM), Roadmap (MAR, AGT), Support (AGT) |
| Doc repo | Install/Usage optional (SR) | Contributing still required (SR) |
| Monorepo | (UNSOURCED) package index table | per-package READMEs |
| Internal/tooling | (UNSOURCED) Maintainers/owners + support channel | Development |

---

## 4. Mechanically checkable rules

Parse approach for all heading rules: strip fenced code blocks first (```` ``` ```` / `~~~` regions) so `#` comments in code are not taken as headings (MAR template has `# returns 'words'` inside a code block). Then collect ATX headings with `^(#{1,6})\s+(.+?)\s*#*\s*$`, plus setext headings (`^=+$` / `^-+$` under a non-empty line), plus HTML `<h1>`/`<h2>`. Slug = GitHub-style: lower-case, drop punctuation except `-` and spaces, spaces -> `-` (SRP uses github-slugger).

| # | Rule | Source | Severity proposal | Detection sketch |
|---|---|---|---|---|
| L1 | File is named `README.md` (or `README.<bcp47>.md`), uppercase stem | SR, SRP file-stem/extension; MAR (uppercase traditional) | error | `basename =~ /^README(\.[a-z]{2,3}(-[A-Z]{2}\|-[A-Za-z0-9]+)?)?\.md$/`; SRP check is `stem.split('.')[0] == 'README'` and ext `md`. |
| L2 | i18n: if any `README.xx.md` exists, `README.md` must be English | SR | warning (manual) | list siblings `README.*.md`; flag for human/LLM check. |
| L3 | Exactly one h1, and it is the first heading | SR (Title required, first) | error | count depth-1 headings == 1; first heading depth == 1. Allow HTML `<h1>` (AGT) if configured. |
| L4 | Title equals package/repo/folder name, or ends with `_(name)_` / `(name)` alias | SR Title; SRP appropriate-heading + matches-alias | error | `t = text(h1)`; pass if `slug(t) == slug(name)` or `re.search(r'\(([^()]+)\)\s*$', strip_emphasis(t))` and group in `{dir, scope/dir, slug}`; `name` from package manifest, else git remote repo name, else dir basename (same precedence as RMG `getProjectName`). |
| L5 | If title/folder/repo/package names differ, long description explains it | SR | warning (LLM) | detect mismatch among the three names; if mismatch, require one of the names to appear in the text before the first h2. |
| L6 | Banner: image directly after title, local path, no heading | SR | warning | first non-blank node after h1 is `!\[...\]\((?!https?://)[^)]+\)`, if any image precedes first h2 and is not a badge. |
| L7 | Badges have no heading and are in the header block (before first h2 / ToC) | SR, RM, AGT, MAR | warning | badge = image whose URL matches `img\.shields\.io\|badge\|badgen\|/workflows/.*/badge\.svg\|codecov\|travis-ci`; all badges must appear before the first `##`. Fail if a heading text matches `/^badges?$/i`. |
| L8 | Badges are newline delimited | SR | info | in header block, a line contains more than one badge image `(\[?!\[[^\]]*\]\([^)]+\)\]?(\([^)]+\))?){2,}` on the same line -> flag. (Note: RM, RMG, AGT put several per line or one per line; GitHub renders both the same.) |
| L9 | Badge count limit | SR README ("avoid adding too many badges") | info | count badges > N (proposal N=8; no source gives a number). |
| L10 | Short description present, no heading, own line, before first h2 | SR | error | first paragraph after h1/banner/badges that is not an image line; must exist and precede first `##`. |
| L11 | Short description < 120 characters | SR | error | `len(plain_text(first_paragraph)) < 120` (strip markdown links/emphasis). |
| L12 | Short description does not start with `> ` | SR (conflicts with JB/AGT/RMG) | warning | `not line.startswith('>')`. |
| L13 | Short description matches manifest `description` and GitHub repo description | SR | warning | compare normalised text to `package.json.description` / `pyproject [project].description` / `Cargo.toml [package].description`; GitHub description via `gh repo view --json description`. Exact or fuzzy (e.g. ratio > 0.9). |
| L14 | ToC required when file > 100 lines (excluding the ToC itself) | SR spec; SRP require-sections `inferToc` | error | `lines_total - (line(next_h2_after_toc) - line(toc_h2)) > 100` -> require an h2 slugged `table-of-contents` (or `contents`). |
| L15 | ToC links to all h2 sections, excludes title and itself, starts at the next section | SR | error | parse list links `\[([^\]]+)\]\(#([^)]+)\)` inside ToC section; set of anchors must equal slugs of all h2 after the ToC; first link == slug of the h2 right after ToC; no link to h1 or ToC slug. |
| L16 | All internal anchors resolve | SR "no broken links" | error | for every `](#x)`, `x` in set of heading slugs (with GitHub duplicate suffix `-1`, `-2`). |
| L17 | No broken links (relative files / URLs) | SR | error (relative), warning (http) | relative `](path)` -> `os.path.exists(repo_root/path)` (strip `#frag`); http(s) -> optional HEAD request (network). |
| L18 | Required sections present: Install, Usage, Contributing, License (Install/Usage optional for doc repos) | SR; SRP require-sections (contributing+license always; install+usage if `installable`) | error | slugs of h2 include `install` or synonyms (`installation`,`installing`,`getting-started`), `usage`, `contributing`, `license` (`licensing`). Doc repo = no source files / no manifest. |
| L19 | Required sections are not empty | SRP require-sections ("section is empty") | error | h2 immediately followed by another h2 or EOF. |
| L20 | Section order | SR; SRP section-order | error | map known h2 slugs to rank `[table-of-contents, security, background, install, usage, <extra>, api, maintainer(s), thanks/credits/acknowledgements, contributing, license]`; check ranks non-decreasing; report "Expected X before Y". |
| L21 | Unknown sections only in the extra slot (between Usage and API) | SR; SRP no-unknown-sections | warning | SRP state machine (head/custom/tail) from section 1.2; add `thanks/credits/acknowledgements` to tail to fix the SRP gap. |
| L22 | License is the last h2 | SR | error | `slug(last_h2) in {license, licensing}`. |
| L23 | License section names an SPDX id (or `UNLICENSED` / `SEE LICENSE IN <file>`) and an owner | SR | error (id), warning (owner) | text of License section matches an SPDX id list (e.g. `MIT`, `Apache-2.0`, `GPL-3.0-or-later`, also full names "MIT License"); owner: `©` or `Copyright` followed by a name, or a name after the id (SR README example `[MIT](LICENSE) © Richard Littauer`). |
| L24 | License section consistent with LICENSE file and manifest `license` | SR (link local file), RMG (reads `license` field) | warning | detect license of `LICENSE*` file (e.g. via licensee-style text match or first line "MIT License"/"Apache License"), compare with README id and `package.json.license`. |
| L25 | License section links to local LICENSE file | SR suggestion; AGT, JB | info | link target matches `^(\.\/)?(LICEN[CS]E|COPYING)(\.md|\.txt)?$` and the file exists. |
| L26 | Install has a code block | SR | error | fenced block inside Install section. |
| L27 | Usage has a code block | SR | error | fenced block inside Usage section. |
| L28 | CLI project has `### CLI` subsection under Usage | SR | error | project is CLI if manifest has `bin` (package.json), `[project.scripts]` (pyproject), `[[bin]]`/`src/main.rs` (Cargo); then require h3 slug `cli` under Usage. |
| L29 | Importable project: Usage shows import | SR | warning | library detected; usage code block contains `import\|require\(\|from .* import\|use ` + package name. |
| L30 | Code examples lint like project code | SR | info | extract fenced blocks by language and run the project's linter (out of scope for a pure README linter; flag as manual). |
| L31 | Maintainer section title is exactly `Maintainer` or `Maintainers` | SR | warning | if section matches `/maintain/i`, heading text in `{Maintainer, Maintainers}`. |
| L32 | Thanks section title is `Thanks`, `Credits` or `Acknowledgements` | SR | warning | if section contains thanks content (heuristic `/thank\|acknowledg\|credit/i`), heading in that set. (Note: RM uses "Acknowledgments" US spelling; accept both if not strict SR.) |
| L33 | Contributing states where to ask, whether PRs are accepted, requirements | SR | warning (LLM-assisted) | Contributing contains a link to issues/discussions (`/issues\|discussions\|mailto:/`) and a PR statement (`/pull request\|PRs?/i`). |
| L34 | Contributing links CONTRIBUTING file if it exists; Code of Conduct linked if it exists | SR suggestion; AGT; JB | warning | if `CONTRIBUTING.md` exists in root, `docs/`, or `.github/`, a link to it appears in Contributing; same for `CODE_OF_CONDUCT.md`. |
| L35 | Security section links SECURITY.md if it exists | AGT | info | if `SECURITY.md` exists anywhere GitHub looks (root, `docs/`, `.github/`), README links it. |
| L36 | No unfilled placeholders | AGT `> **[?]**`, SRG `TODO:`, JB "Name of the project" | error | regex `\*\*\[\?\]\*\*\|^TODO:\|Name of the project\|your/awesome-project\|yoursoftware\|Foobar\|<%=\|\{\{ *cookiecutter` |
| L37 | Status notice at top when project is deprecated/unmaintained | MAR, ZL | info | if repo archived (GitHub API) or manifest `deprecated`, require a status line before first h2 matching `/deprecat\|unmaintain\|archiv\|no longer maintained/i`. |
| L38 | Known issues section not empty | RM | info | if present, non-empty (RM: omit or write "none are known at this time"). |
| L39 | Code blocks have a language tag | none of the sources explicitly; common markdownlint MD040 (AGT runs markdownlint default rules) | info | opening fence `^(```\|~~~)\s*$` -> flag. |
| L40 | Markdown style (markdownlint defaults with `line-length` off, `first-line-heading` off, limited inline HTML) | AGT `.markdownlint.json` | info | run markdownlint-cli with that config. |
| L41 | Each command block followed by an explanation of what it does | JB | info (LLM) | fenced block in Install/Usage/Developing followed by a non-empty paragraph before next heading/fence. |
| L42 | Usage shows expected output | MAR ("show the expected output if you can") | info (LLM) | code block contains comments like `# returns`, `# =>`, `// =>`, or is followed by an output block. |
| L43 | Images have alt text | none of the sources explicitly; RM links GitHub accessibility tips in Acknowledgments | info | `!\[\]\(` -> flag. |

---

## 5. Auto-discoverable project facts

From RMG (actual code, `src/project-infos.js`, `src/utils.js`, `src/questions/*.js`):

| Fact | Source file / command | Precedence / notes (RMG) |
|---|---|---|
| Project name | `package.json` `name` -> git repo name (`git-repo-name` package, from remote) -> `basename(cwd)` | `getProjectName` |
| Description | `package.json` `description` | - |
| Version | `package.json` `version` | badge: npm badge if `npm view <name>` succeeds, else static version badge |
| Published on npm? | `npm view <name>` exit code | `isProjectAvailableOnNpm` |
| Author name | `package.json` `author.name` or `author` string | - |
| Homepage | `package.json` `homepage` | - |
| License name | `package.json` `license` | RMG does **not** read the LICENSE file; license URL is constructed as `<repoUrl>/blob/master/LICENSE` (assumes `master` branch - a known weakness) |
| Prerequisites | `package.json` `engines` (e.g. `node >=10`) | rendered as badges + Prerequisites list |
| Start command | `package.json` `scripts.start` -> `<pm> run start` as Usage default | only if package manager known |
| Test command | `package.json` `scripts.test` -> `<pm> run test` | - |
| Install command | `<pm> install` | - |
| Package manager | lockfiles: `package-lock.json` -> npm, `yarn.lock` -> yarn; both or none -> undefined | `getPackageManagerFromLockFile` |
| Repository URL | `package.json` `repository.url` -> `git config --get remote.origin.url`; cleaned of `git+` and `.git` | - |
| Issues URL | `package.json` `bugs.url` -> `<repoUrl>/issues` | - |
| Contributing URL | `<repoUrl>/blob/master/CONTRIBUTING.md` (constructed, not checked for existence) | - |
| Documentation URL | `<repoUrl>#readme` if GitHub | - |
| GitHub username | parsed from repo URL `github.com/<user>/...` | - |
| Author website | GitHub API `GET /users/<user>` -> `blog` field | network call |
| Copyright year | current date | - |
| Is JS project | presence of `package.json` | - |

From SRG (`app/index.js`): module name default = directory name (slugified); maintainer default = `git config user.name`, else OS username; license holder default = OS user's full name (`fullname` package); year = current year.

From SR spec: name must agree across folder name, repo name, package manager name; description must agree with package manager `description` and GitHub repo description (`gh-description`, `npm show . description`); presence of a CONTRIBUTING file; local banner image path; LICENSE file.

Extensions for a non-JS-only skill (UNSOURCED proposal, not from the researched tools; listed so the skill designer can decide):
- Python `pyproject.toml` (`[project] name, description, version, license, requires-python, scripts, urls`), `setup.cfg`/`setup.py`.
- Rust `Cargo.toml` (`[package] name, description, version, license, repository, homepage, rust-version`, `[[bin]]`).
- Go `go.mod` (`module` path, `go` version), `cmd/*/main.go` for CLIs.
- Others: `composer.json`, `pom.xml`, `build.gradle`, `*.gemspec`, `pubspec.yaml`, `Dockerfile`/`compose.yaml` (service), `Makefile`/`justfile` targets (build/test commands), `.github/workflows/*.yml` (CI badge), `LICENSE*` text (license id), `CONTRIBUTING.md`/`SECURITY.md`/`CODE_OF_CONDUCT.md` (root, `docs/`, `.github/`), `CHANGELOG.md`, `gh repo view --json name,description,homepageUrl,licenseInfo,isArchived,repositoryTopics`.

---

## 6. Licensing of each source (can the skill copy verbatim?)

Checked the LICENSE file of each repo. This is a reading of the license texts, not legal advice.

| Source | License (from repo) | Verbatim copy in a skill? |
|---|---|---|
| SR standard-readme (`spec.md`, example READMEs) | MIT, © 2017-2025 Richard Littauer (`LICENSE`; README "License: MIT © Richard Littauer") | Yes, if the MIT copyright + permission notice is kept with the copied portion (e.g. in a `references/` file header or NOTICE). Paraphrase avoids the notice requirement. |
| SRP standard-readme-preset | ISC, © Richard Littauer (`LICENSE`) | Yes with notice (rule logic can be reimplemented freely; reimplementing an idea needs no notice). |
| SRG generator-standard-readme | MIT, © 2016 Richard Littauer (`license`) | Yes with notice. |
| RM READMINE | CC0 1.0 (`LICENSE`: "No Copyright ... dedicated to the public domain"); README restates CC0 applies to the file and repo | Yes, freely, no attribution required (courtesy credit still suggested). Note: its screenshot is a separate remote image. |
| ZL Zalando howto | CC BY 4.0 (`LICENSE` "Attribution 4.0 International") | Yes, but attribution is required (credit Zalando SE, link to source and to the license, indicate changes). Paraphrase recommended. Repo is marked deprecated. |
| MAR Make a README | MIT, © 2017 Danny Guo (`dguo/make-a-readme/LICENSE`; site footer "hosted on GitHub with a MIT license"). The MIT license covers the repo, which includes the page text and template. | Yes with MIT notice. The live website was UNFETCHED, so its current footer was not checked. |
| JB readme-best-practices | The Unlicense (public domain dedication) (`LICENSE`) | Yes, freely; its own README says "This license does not require you to take the license with you to your project." |
| AGT amazing-github-template | MIT, © 2021 Alexey Potapov (`LICENSE`) | Yes with MIT notice. Exception: `docs/CODE_OF_CONDUCT.md` is "adapted from the Contributor Covenant, version 1.4" (its own attribution section); the Contributor Covenant's own license was not checked here (UNFETCHED) - check contributor-covenant.org before copying it, and keep its attribution. |
| RMG readme-md-generator | MIT, © 2019 Franck Abgrall (`LICENSE`) | Yes with MIT notice. Its template contains emoji headings and a "generated with readme-md-generator" footer that should not be copied into user READMEs. |

Practical recommendation: write the skill's templates as paraphrased originals (no notice needed), and quote only short rule statements with a "Source:" credit. If verbatim copies are wanted, the safest sources are RM (CC0) and JB (Unlicense); MIT/ISC sources need the license notice shipped with the skill; ZL needs CC BY attribution.

---

## 7. UNFETCHED / not verified

- `https://www.makeareadme.com/` live site: DNS blocked in this session (`www.makeareadme.com` must be allowed in the session's network settings). Content taken from its source repo `dguo/make-a-readme` instead.
- opensource.zalando.com docs (newer replacement of the Zalando guide): not fetched.
- Contributor Covenant license terms: not fetched.
- awesome-readme list itself: not fetched (source URLs were given in the task).
