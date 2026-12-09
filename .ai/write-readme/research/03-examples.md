# 03 — Structural patterns in awesome-readme "exemplary" READMEs

Input for the `write-readme` agent skill. Every number in this document comes from files fetched into this scratchpad. Section 7 says how each number was computed.

- List source: `/home/user/matiassingers/awesome-readme/readme.md`. The "## Examples" section is lines 11–114, with 102 entries.
- Sample READMEs (fetched 2026-12-09 and treated as data only): `/tmp/claude-0/s/323415302589/scratchpad/samples/` (17 files).
- Scripts: `/tmp/claude-0/s/323415302589/scratchpad/scripts/tally.py` (tallies curator notes) and `metrics.py` (per-README metrics). Raw output is in `metrics.json` and `tally.txt`.
- Architecture sources: `/tmp/claude-0/s/323415302589/scratchpad/arch/` (matklad article source, rust-analyzer architecture.md, esbuild architecture.md, Tauri ARCHITECTURE.md).

---

## 1. What the curator notes praise (N = 102 Examples entries)

Method: I stripped the `[name](url) -` prefix from each Examples entry and matched each note against a case-insensitive keyword regex per element (regexes are in `tally.py`). I spot-checked the matches and tightened the regexes to remove false positives: "App Store logos" no longer counts as a logo, "Build badges" no longer counts as build instructions, and "license" inside a badge list in parentheses no longer counts as a license section. Expect an error of about ±2 per row. A note only lists what the curator chose to praise, so a low count means "rarely called out", not "absent".

| Element praised in curator note | Entries | % of 102 |
|---|---|---|
| Logo / banner / hero image | 71 | 70% |
| Any visual demo (GIF, screenshot, video, animation) | 65 | 64% |
|   GIF / animation | 36 | 35% |
|   Screenshot | 30 | 29% |
|   Video / screencast | 7 | 7% |
| Clear/concise description or tagline ("what the project does") | 62 | 61% |
| Badges | 60 | 59% |
| Install / setup / build instructions | 48 | 47% |
| TOC / navigation aid (TOC, quick links, menu) | 47 | 46% |
| Usage / code examples | 47 | 46% |
| Feature list | 36 | 35% |
| Links to fuller docs / further reading | 26 | 25% |
| Live demo / playground / website | 17 | 17% |
| Architecture / diagram / flowchart | 16 | 16% |
| Contributors / backers / stargazers shown | 13 | 13% |
| Quickstart / getting started | 12 | 12% |
| Emoji / icons in headings | 12 | 12% |
| Tables (comparison, components, downloads) | 12 | 12% |
| Contributing guidelines / section | 11 | 11% |
| Community / support / contact links | 9 | 9% |
| File / folder map | 8 | 8% |
| Collapsible / expandable sections | 8 | 8% |
| Philosophy / motivation / "why" | 8 | 8% |
| Comparison / alternatives / similar projects | 8 | 8% |
| Credits / acknowledgements | 7 | 7% |
| License info | 5 | 5% |
| FAQ | 5 | 5% |
| Changelog / release history | 5 | 5% |
| API reference | 5 | 5% |
| Use cases / showcase | 5 | 5% |
| i18n / language switcher | 4 | 4% |
| Roadmap | 4 | 4% |
| Tech stack | 4 | 4% |
| Benchmarks / performance | 3 | 3% |
| Back-to-top links | 2 | 2% |
| Code of conduct | 2 | 2% |

Reading the tally:
- The four most-praised elements all sit above the fold: identity (logo), proof (a visual demo), a one-line pitch, and status badges. Together they define what "exemplary" means to this list.
- The practical core is install, usage/code, and navigation, each praised in 46–47% of entries.
- Curators almost never praise License, Contributing, or Code of Conduct (2–11%). These sections are expected but do not make a README stand out. In the samples, License is still present as an H2 in 8 of 17 READMEs (see section 2).
- The list is biased toward visuals. Its intro says "images, screenshots, GIFs, text formatting". For a dev tool with no UI, the equivalent of a screenshot is a terminal recording or a code block with its output: "Output example" in github-changelog-generator, "Common code examples" in edlib, "TL;DR usage" in redoc.

---

## 2. Per-sample metrics (17 READMEs, mostly libraries and CLIs)

I fetched the 15 requested repos plus themer and hicat. ogma's root README.md is a symlink to `ogma-cli/README.md`, so I fetched that file. httpie now lives at `httpie/cli`. kotlin-faker and revup could not be fetched (404/429) and were dropped.

Column definitions:
- **pre-H2 w**: prose words before the first H2, after stripping HTML, images, badges, and link URLs.
- **1st fence**: source line of the first fenced code block, its percentage position in the file, and its language.
- **1st shell**: first fenced block that is a shell language, or whose line starts with `$`, `npm`, `pip`, `go`, `brew`, etc.
- **badges**: images whose URL matches shields.io, badge, CI, codecov, and similar.
- **imgs/GIF**: non-badge images, and how many of them are GIF/webp/video.
- **alt**: non-badge images that have non-empty alt text.
- **TOC**: a "Contents" heading, or 5 or more in-page `#anchor` links. The number of anchor links is in parentheses.
- **doc links**: unique links to docs sites, wikis, or `docs/*.md`.
- **1st sentence**: whether the first prose sentence says what the project does. I judged this by reading each file.

| repo | lines | H2s | pre-H2 w | 1st fence (line, %, lang) | 1st shell | fences | badges | imgs / GIF | alt | TOC | doc links | 1st sentence says what it does | where reference lives |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Martinsos/edlib | 320 | 15 | 98 | 12 (4%) c | — | 17 | 5 | 1/0 | 1/1 | Y (20) | 2 | Y ("lightweight and super fast C/C++ library for sequence alignment…") | API overview in README, full API in generated docs |
| NASA/ogma | 922 | 9 | 118 | 66 (7%) sh | 67 | 34 | 0 | 2/2 | 2/2 | Y (22) | 1 | Y ("tool to facilitate the integration of safe runtime monitors…") | all in README, one H2 per backend |
| Redocly/redoc | 183 | 11 | 10 | 56 (31%) bash | 57 | 3 | 4 | 1/1 | 1/1 | N | 29 | Y (H1 = "Generate beautiful API documentation from OpenAPI…") | links out to redocly.com docs |
| ai/size-limit | 665 | 7 | 208 | 105 (16%) sh | 106 | 33 | 1 | 4/0 | 4/4 | N | 0 | Y ("performance budget tool for JavaScript…") | all in README (config, JS API) |
| choojs/choo | 701 | 16 | 37 | 113 (16%) js | 516 | 10 | 6 | 60/0 (backer avatars) | 0/60 | Y (20) | 7 | Y ("A 4kb framework for creating sturdy frontend applications") | all in README (API, FAQ) |
| create-go-app/cli | 315 | 10 | 85 | 28 (9%) bash | 29 | 7 | 6 | 4/2 | 4/4 | N | 4 | Y ("Create a new production-ready project with backend… by running only one command") | commands in README, more in Wiki |
| dbt-labs/dbt-core | 73 | 7 | 66 | none | — | 0 | 1 | 3/0 | 3/3 | N | 10 | Delayed (a WARNING admonition comes first, then "dbt enables data analysts and engineers to transform their data…") | everything links out (docs.getdbt.com) |
| github-changelog-generator | 368 | 11 | 212 | 143 (39%) none | 336 | 9 | 3 | 3/0 | 3/3 | Y (24, doctoc) | 7 | Delayed (a 30-line TOC comes before "Fully automated changelog generation") | README + wiki for advanced examples |
| gofiber/fiber | 902 | 18 | 47 | 79 (9%) bash | 80 | 21 | 9 | 15/0 | 13/15 | N | 27 | Y ("Express inspired web framework built on top of Fasthttp…") | many examples in README, docs site for reference |
| httpie/cli | 113 | 6 | 68 | 76 (67%) bash | 77 | 4 | 10 | 3/1 | 2/3 | N | 5 | Y ("HTTPie … is a command-line HTTP client") | links out to httpie.io/docs (anchors per topic) |
| karan/joe | 135 | 4 | 17 | 32 (24%) bash | 33 | 12 | 0 | 2/1 | 0/2 | N | 0 | Y ("A .gitignore magician in your command line…") | all in README (small) |
| release-it/release-it | 470 | 27 | 98 | 29 (6%) bash | 30 | 8 | 2 | 2/1 | 0/2 | N | 21 | Y ("Generic CLI tool to automate versioning and package publishing-related tasks") | README is a hub: short H2 per topic plus a link to `docs/*.md` |
| rstacruz/hicat | 72 | 4 | 36 | 8 (11%) sh | 9 | 5 (+ indented) | 2 | 1/1 | 1/1 (alt="image") | N | 0 | Y ("`cat` with syntax highlighting") | all in README |
| shama/gaze | 195 | 6 | 24 | 14 (7%) javascript | — (inline `npm install`) | 4 | 2 | 2/0 | 2/2 | N | 0 | Y ("A globbing fs.watch wrapper…") | all in README (API) |
| sindresorhus/pageres | 288 | 6 | 45 | 12 (4%) sh | 13 | 3 | 2 | 1/0 | 1/1 | N | 6 | Y ("Capture screenshots of websites in various resolutions") | all in README (API) |
| themerdev/themer | 402 | 8 | 19 | 66 (16%) sh | 67 | 11 | 1 | 38/0 | 38/38 | Y (42) | 5 | Y ("takes a set of colors and generates editor themes, terminal themes…") | all in README (CLI + API docs) |
| zenml-io/zenml | 246 | 8 | 221 | 84 (34%) bash | 85 | 3 | 5 | 20/2 | 19/20 | N | 18 | Partial (the first sentence names the audience, "built for ML or AI Engineers…", and the function comes in sentence 2) | links out to docs.zenml.io |

H2 sequences, verbatim with emoji kept:
- edlib: Features > Contents > Using Edlib in your project > Building > Usage and examples > API documentation > Alignment methods > Aligner > Running tests > Time and space complexity > Test data > Development and contributing > Publication > Acknowledgements > FAQ
- ogma: Table of Contents > Linux Installation > Mac installation > Troubleshooting > cFS Application Generation > ROS Application Generation > F' Component Generation > Generating Monitors from Diagrams > Struct Interface Generation
- redoc: About Redoc > Live demo > Redoc features > Usage > Redoc vs. hosted Redoc > Showcase > Configuration > Examples > Releases > Telemetry > Development
- size-limit: Who Uses Size Limit > How It Works > Usage > Reports > Config > Analyze with `--why` > JS API
- choo: Table of Contents > Features > Example > Philosophy > Events > State > Routing > Server Rendering > Components > Optimizations > FAQ > API > Installation > See Also > Support > License
- create-go-app: Quick start > Project Wiki > Commands & Options > Production-ready project templates > Pre-configured Ansible roles > Project assistance > Support the author > A win-win cooperation > Other projects from the author > License
- dbt-core: About dbt v2.0 > Understanding dbt > Getting started > Join the dbt Community > Reporting bugs and contributing code > Code of Conduct > License
- github-changelog-generator: Installation > Usage > Output example > Migrating from a manual changelog > Features and advantages of this project > Practical Use Cases > Am I missing some essential feature? > FAQ > Contributing > Contact us > License
- fiber: Installation > Migrate > Quickstart > Zero Allocation > Benchmarks > Features > Philosophy > Limitations > Examples > Internal Middleware > External Middleware > Awesome List > Contribute > Development > Supporters > Code Contributors > Stargazers > License
- httpie: We lost 54k GitHub stars > Getting started > Features > Examples > Community & support > Contributing
- joe: Features > Installation > Usage > Contributing
- release-it: Installation > Usage > Yarn & pnpm > Monorepos > Global Installation > Containerized > Videos, articles & examples > Configuration > Interactive vs. CI mode > Latest version > Git > npmjs.com Releases > GitHub Releases > GitLab Releases > Changelog > Publish to npm > Manage pre-releases > Update or re-run existing releases > Hooks > Dry Runs > Troubleshooting & debugging > Plugins > Use release-it programmatically > Projects using release-it > Node.js version support > Links > License
- hicat: Installation > Tips and tricks > Btw > Thanks
- gaze: Usage > Documentation > Similar Projects > Contributing > Release History > License
- pageres: Install > Usage > API > Task runners > Built with Pageres > Related
- themer: Table of contents > Getting started > CLI documentation > API documentation > Themer color sets > Themer templates > Prior art > Contributing
- zenml: Get Started (5 minutes) > Demo > Resources > Chat With Your Pipelines: ZenML MCP Server > Kitaru: Replay-Based Evals for AI Agents > Join ML Engineers Building the Future of AI > FAQs from ML Engineers Like You > License

Section presence and position, from H2 regex matching over the 17 samples:

| Section type | present as H2 | position of first match (sorted) |
|---|---|---|
| Install / getting started / quickstart | 14/17 | 1,1,1,1,1,1,1,2,2,2,2,3,3,13 (median 2) |
| Usage / example(s) / quickstart | 14/17 | 1,1,2,2,2,2,2,3,3,3,3,3,4,5 (median 2.5) |
| Features | 7/17 | 1,1,2,3,3,5,6 |
| API / config / commands reference | 8/17 | 3,3,3,5,6,7,8,12 |
| Contributing / development | 9/17 | 4–13 |
| Related / alternatives / prior art / see also | 7/17 | 3–14 |
| License | 8/17 (last H2 in all 8) | 6–27 |
| FAQ | 4/17 | 7–15 |
| TOC as H2 | 4/17 (+1 doctoc TOC without heading) | 1–2 |

Only choo puts Installation late, at position 13. It compensates with an "Example" H2 at position 3.

---

## 3. Summary statistics and thresholds a linter could use

All medians are over the 17 samples unless n is stated. Each sorted list shows the raw data.

| Metric | Median | Range | Sorted data | Suggested lint rule |
|---|---|---|---|---|
| README length (lines) | 315 | 72–922 | 72,73,113,135,183,195,246,288,315,320,368,402,470,665,701,902,922 | Informational only. Exemplary READMEs range from 72 to 922 lines. Warn at > 500 lines if there is no TOC and no links out to docs (size-limit, choo, ogma, and fiber are long, but each is a single-purpose reference). |
| H2 count | 8 | 4–27 | 4,4,6,6,6,7,7,8,8,9,10,11,11,15,16,18,27 | Warn when < 3 (no structure). Above about 15, suggest moving topics to docs/ (release-it's 27 H2s are each about 5–15 lines plus a link to `docs/*.md`). |
| Prose words before first H2 (intro) | 66 | 10–221 | 10,17,19,24,36,37,45,47,66,68,85,98,98,118,208,212,221 | Intro should be ≤ 120 words; 14/17 are at or under 118. Error if 0 (no description before sections). The three above 200 (size-limit, gcg, zenml) are dense feature pitches. |
| Source line of first fenced code block | 61 (n=16) | 8–143 | 8,12,12,14,28,29,32,56,66,66,76,79,84,105,113,143 | Source lines are inflated by HTML headers and badge blocks, so prefer the next two rows. |
| First code block position as % of file | 13.5% (n=16) | 4–67% | 4,4,6,7,7,9,9,11,16,16,16,24,31,34,39,67 | First code block within the first 25% of the file (12/16 comply). |
| Prose words before first code block | 133.5 (n=16, excluding dbt, which has no code) | 14–491 | 14,26,43,46,102,109,114,133,134,149,179,224,227,267,470,491 | Warn when > 250 words of prose come before the first runnable example (14/16 comply; the 2 outliers have feature essays or a TOC up front). |
| Line of first shell/install block | 67 (n=14) | 9–516 | 9,13,29,30,33,57,67,67,77,80,85,106,336,516 | Install command reachable within the first ~110 lines (12/14). |
| Badge count | 2 | 0–10 | 0,0,1,1,1,2,2,2,2,3,4,5,5,6,6,9,10 | Badges are optional (2/17 have 0). Warn when > 6 (15/17 have ≤ 6). Only keep badges that carry status: version, CI, coverage, license, downloads. |
| Non-badge images | 3 | 1–60 | 1,1,1,1,2,2,2,2,3,3,3,4,4,15,20,38,60 | Every sample has at least 1 (logo, screenshot, or demo). For a no-UI tool, a code-plus-output block can replace the screenshot. |
| GIF / animated demo present | 8/17 | — | — | Recommended for CLIs (joe, hicat, httpie, release-it, create-go-app, and ogma use one). Not required. |
| Alt text on non-badge images | 94/102 images (92%) after excluding choo's 60 avatar images; 11/17 READMEs are fully covered | — | — | Error on empty alt (`![]()` in joe; `<img>` without alt in release-it). Warn on generic alt ("image" in hicat). |
| In-file TOC present | 5/17 | — | READMEs with TOC have 320, 368, 402, 701, 922 lines (median 402). READMEs without have 72–902 lines (median 220.5). | No README under 320 lines has a TOC. Recommend a TOC at ≥ 350 lines or ≥ 10 H2s. GitHub's rendered outline button reduces the need, which explains why fiber, release-it, and size-limit omit one. |
| License H2 | 8/17, always the last H2 | — | — | If present, put it last. Its absence is common when the LICENSE file exists. |
| Unique links to docs/wiki/docs/*.md | 5 | 0–29 | 0,0,0,0,1,2,4,5,5,6,7,7,10,18,21,27,29 | When there are > 20 H2s or > 500 lines and 0 doc links, suggest a split. |

Rules a linter can apply with confidence, because every or nearly every sample satisfies them:
1. A single H1 or title block, followed by a one-sentence description of what the project does within the first prose paragraph. 14/17 do this; dbt, gcg, and zenml delay or blur it.
2. At least one fenced code block. 16/17 have one; dbt-core is a hub that links everything out.
3. An install section, or an install command in the first code block. 15/17 have an Install/Getting started/Quick start H2 or open with a shell block; gaze uses inline `npm install`.
4. A Usage or Example section placed directly after Install. 14/17 have one, at median H2 position 2.5.
5. Non-empty alt text on content images (see the alt row above).

---

## 4. Patterns that separate strong READMEs from average ones

These come from comparing curator notes with the measured samples.

1. **The first screen answers "what is it, and does it work for me".** The order is name or logo, a one-line description (often in the H1 or a tagline: redoc, hicat, httpie, choo), then a few status badges, then proof (a GIF, screenshot, or code-plus-output). The curator praises "Clear description of what the project does" in 61% of notes.
2. **Show it running before explaining it.** The median README has about 134 words of prose before the first code block, and in 12/16 the first code block sits in the first quarter of the file. The best CLI READMEs (hicat at line 8, pageres at line 12, edlib at line 12, gaze at line 14) reach code within 15 lines. edlib puts "Calculating edit distance of two strings is as simple as:" and a C snippet before any H2.
3. **Install, then Usage, then Reference, then Community, then License.** This is the dominant H2 order. Install and Usage take positions 1–3 and License comes last. Feature lists come early (positions 1–3) when they exist.
4. **Copy-pasteable commands with their output.** Curators praise "Output example" (gcg), "TL;DR usage" (redoc), "Fast and simple copy-paste instructions" (Buzz-OS), and "copy-paste-ready configurations" (bia-bob). For tools with no UI, a code block with its output plays the role of the screenshot.
5. **A README for a large tool works as a hub.** release-it keeps 27 short H2s, each a paragraph plus a link to `docs/<topic>.md`. httpie links to `httpie.io/docs#<anchor>` per topic, and dbt-core links out entirely (73 lines). Curators call this "concise links to other comprehensive pages" (dbt) and "clear getting-started instructions with a link to the full documentation website" (kotlin-faker).
6. **Small libraries keep the full API in the README.** pageres (288 lines), gaze (195), and size-limit (665) document options inline under an "API" or "Config" H2, and curators praise "Great API documentation" (gaze). Rule of thumb: inline the reference when it fits on a few screens; otherwise link out.
7. **Navigation aids scale with length.** A TOC appears only at ≥ 320 lines. Collapsible `<details>` blocks hide long examples (fiber, spark-resources-metrics-plugin), and quick-link rows (choo's "menu above the fold", zenml's link bar) are praised. Back-to-top links are rare (2%).
8. **A "why" or philosophy section plus alternatives builds trust.** fiber ("Philosophy", "Limitations"), choo ("Philosophy"), create-go-app ("the why another"), gcg ("List of alternatives"), and themer ("Prior art") are each praised for it. Being honest about limitations (fiber's "Limitations" H2) is a differentiator.
9. **Badges are curated, not maximal.** The median is 2. The curator wording is "useful", "informative", "selected badges that only show relevant information" (python-game-server), and "Badges that only show relevant information". Average READMEs pile up 10 or more.
10. **The tone is plain and specific.** Strong first sentences name the category and the differentiator, for example "A globbing fs.watch wrapper", "`cat` with syntax highlighting", or "performance budget tool for JavaScript". Weaker openings lead with audience ("built for ML or AI Engineers…"), a warning banner, or a TOC.
11. **Some things look polished but signal low quality.** Images without alt text (joe, release-it, choo's avatars), sponsor or logo walls before the install step (fiber spends 75 source lines on header, badges, and sponsors before its first H2), and announcement H2s at the top (httpie's "We lost 54k GitHub stars") push the useful content down. Curators praise these READMEs for other reasons, not for these traits.

---

## 5. README vs ARCHITECTURE.md vs docs/

### Sources
- **matklad, "ARCHITECTURE.md" (2021).** The matklad.github.io host is blocked from this session, so I read the article's source from `raw.githubusercontent.com/matklad/matklad.github.io/master/content/posts/2021-02-06-ARCHITECTURE.md.dj`.
- **John Jago, "Two open source projects with great documentation."** `johnjago.com` and its gwern.net mirror are blocked here (DNS not allowed). A web search confirms the article uses **esbuild and Redis** as its two case studies (HN title: "Two open source projects with great architecture documentation"). I could not read its text, so instead I read esbuild's `docs/architecture.md` directly. Redis's README returned HTTP 429. For Redis I rely on the awesome-readme curator note: "Good source code map. Overviews of key files. Good use of documentation comments in-code." To read the article itself, allow `johnjago.com` in the session's network settings.
- **The awesome-readme "Architecture Examples" section**, 9 entries.
- **rust-analyzer `architecture.md`**, which matklad cites as the model, and **Tauri `ARCHITECTURE.md`**.

### Key claims (quoted from matklad)
- Scope: "If you maintain an open-source project in the range of 10k-200k lines of code… add an `ARCHITECTURE` document next to `README` and `CONTRIBUTING`."
- Why: "it takes 2x more time to write a patch if you are unfamiliar with the project, but it takes 10x more time to figure out *where* you should change the code."
- "Keep it short: every recurring contributor will have to read it… only specify things that are unlikely to frequently change. Don't try to keep it synchronized with code. Instead, revisit it a couple of times a year."
- Structure: "Start with a bird's eye overview of the problem being solved. Then, specify a more-or-less detailed *codemap*."
- Codemap: "Describe coarse-grained modules and how they relate to each other. The codemap should answer 'where's the thing that does X?'. It should also answer 'what does the thing that I am looking at do?'. Avoid going into details of *how* each module works… A codemap is a map of a country, not an atlas of maps of its states."
- "*Do* name important files, modules, and types. Do *not* directly link them (links go stale). Instead, encourage the reader to use symbol search."
- "Explicitly call-out architectural invariants. Often, important invariants are expressed as an *absence* of something."
- "Point out boundaries between layers and systems as well."
- "After finishing the codemap, add a separate section on cross-cutting concerns."

### What a codemap section contains, from rust-analyzer and Tauri
rust-analyzer's structure: Bird's Eye View (one diagram plus inputs and outputs) > Entry Points (`main.rs`, the request handler, the main API types) > Code Map (one H3 per directory or crate, e.g. `crates/parser`, with 2–10 sentences on its responsibility and its notable types) > **Architecture Invariant:** callouts (10 of them, e.g. "`syntax` crate is completely independent from the rest of rust-analyzer", "parsing never fails") > **API Boundary** markers > Cross-Cutting Concerns (stability guarantees, code generation, cancellation, testing, error handling, observability, configurability).

Tauri's structure: Introduction > "What Tauri is NOT" > Major Components (one H4 per crate or package with a language tag) > External crates > Workflows (development, release, end-user, and update flows).

esbuild's structure: Purpose statement > Design principles (5 bullets, each with its rationale) > Overview of phases (scan, compile) > notes per pipeline stage (parsing, linking, printing).

So a codemap entry is: **path or name (not a link) + one-line responsibility + key types or entry points + invariants or boundaries + how it relates to its neighbours.**

The curator section's summary: "Diagrams, source code maps, and discussing invariants and design decisions are essential. This can also be a dedicated section of your README.md files." (Redis does this in its README; Neovim does it in `src/nvim/README.md`.)

### Split guidance for the skill
| Content | README.md | ARCHITECTURE.md | docs/ (or a docs site or wiki) |
|---|---|---|---|
| What it is, one-line pitch, who it is for | yes | first paragraph only | — |
| Demo (GIF or code-plus-output) | yes | — | — |
| Install, quickstart, top 3–5 usage examples | yes | — | full matrix (every OS/package manager) once install exceeds ~1 screen (ogma's Linux, Mac, and Troubleshooting H2s are the counterexample: kept inline, 922 lines) |
| Full CLI flags / config / API reference | only if it fits in about 150–300 lines (pageres, gaze, themer); otherwise a summary and a link | — | yes (release-it `docs/*.md`, httpie.io/docs, docs.zenml.io) |
| Tutorials, recipes, migration guides, troubleshooting | link only (release-it, fiber "Migrate" links out) | — | yes |
| Bird's-eye design, codemap, invariants, layer boundaries, cross-cutting concerns | at most a 1-paragraph "How it works" (size-limit) plus a link | yes, for about 10k–200k LOC or more than 1 top-level component | deeper per-subsystem notes (esbuild-style "notes about linking") |
| File/folder map | small projects only (the 8% "file description" praise comes from student/data-science repos) | yes, as the codemap | — |
| Contributing workflow, dev setup, tests | 1–3 lines plus a link to CONTRIBUTING.md (dbt, kotlin-faker) | link to it | CONTRIBUTING.md |
| License | last H2, 1–2 lines plus a link to LICENSE | — | — |
| Changelog / release history | link only (gaze's inline history is legacy) | — | CHANGELOG.md / GitHub Releases |

Heuristics for the agent:
- Move content out of the README when it changes faster than the public interface (e.g. internal module layout), when it is for contributors rather than users, or when a section would exceed about one screen of reference.
- Write ARCHITECTURE.md (or an "Architecture" README section for small repos) when the repo has several packages, crates, or services, or when a newcomer could not guess from `tree` where X lives.

---

## 6. Terminal demo tools (from the "Creating GIFs" section)

| Tool | Scriptable by an agent? | Notes |
|---|---|---|
| **vhs** (charmbracelet) | **Yes, best fit.** | Declarative `.tape` file (`Output demo.gif`, `Type "cmd"`, `Enter`, `Sleep 2s`) rendered headlessly with `vhs demo.tape`. Deterministic and re-runnable in CI, so the GIF can be regenerated when the CLI changes. Needs `ttyd` and `ffmpeg`. |
| terminalizer | Partly | Recording is interactive; afterwards the YAML recording can be edited and rendered with `terminalizer render`. You can hand-write the YAML, but it is fiddly. |
| ttystudio | No | Interactive recording only. |
| ezgif, Gifski, Giphy Capture, LICEcap, ScreenToGif | No | GUI/web tools; Gifski has a CLI for converting video frames, not for recording. |

Recommendation for the skill: when a CLI has no visual, generate a `demo.tape` for vhs (or, without tooling, a fenced `console` block showing a command and its real output). Commit the tape next to the GIF so it can be reproduced, and give the GIF alt text describing what the command does.

---

## 7. Method notes and caveats

- The curator tally uses keyword regexes over the note text (`tally.py`), and synonym choices are judgment calls. Run `python3 -I /tmp/claude-0/s/323415302589/scratchpad/scripts/tally.py "<category name>"` to print the matched notes for audit.
- Metrics come from `metrics.py` (run as `python3 -I metrics.py samples/*.md`):
  - Headings are found from ATX `#`, `<hN>` tags, and setext underlines, outside code fences. A centered `<h2>` used as a page title in the first 3 lines (httpie) is treated as the title.
  - Code blocks count fenced blocks only; hicat also uses 4-space indented blocks.
  - Badges are detected by URL pattern and could misclassify custom badge hosts. httpie's "badges" are partly navigation buttons.
  - "Words before first H2" strips HTML tags, images, link URLs, reference definitions, and the H1.
- These are snapshots of HEAD on 2026-12-09. They may differ from the versions the curators praised; the release-it TOC that one note calls "Expandable" is no longer present, for example.
- Not fetched: kotlin-faker and revup (404/429), the Redis README (429), and the johnjago.com article (host blocked; see section 5).
- The sample is biased toward libraries and CLIs as requested. Logo and GIF prevalence is higher in the full list, which includes GUI apps.
