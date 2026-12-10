# 01 - README articles (input for the `write-readme` skill)

Research date: 2026-12-10. Each page was downloaded with `curl` and converted to text.
Then I read the text in full. Scratch copies are under
`/tmp/claude-0/s/300860518174/scratchpad/src/`.

Claim labels used below:
- **Q** = quoted from the source (text in quotes is verbatim).
- **P** = paraphrased from the source.
- **I** = my inference. The source does not say it.

Source keys used in citations below:

| Key | Source | Date | What was read |
|---|---|---|---|
| **YB** | Yegor Bugayenko, "Elegant READMEs", yegor256.com | 2019-04-23 | Full article |
| **TB** | thoughtbot, "How To Write A Great README" | 2013-05-19 | Full article (it is short: 4 sections) |
| **TPW** | Tom Preston-Werner, "Readme Driven Development" | 2010-08-23 | Full article |
| **CL** | Changelog, "Top ten reasons why I won't use your open source project" | 2011-01-31 | Full article (only items 1, 2 and 7 are about the README) |
| **FCC** | TOAST UI (KyuWoo Choi), "What I learned from an old GitHub project that won 3,000 Stars in a Week", freeCodeCamp | 2018 (I) | Full article. Its charts and README screenshots are images. I did not see them. |
| **JJ** | John Jago, "Two open source projects with great documentation", johnjago.com/great-docs | 2024-03-23 | Full article. Its screenshots are images. I did not see them. |
| **BBR** | Jason A. Crome, "Build a Better README", TPRC 2024 talk (YouTube `vfZuFo1gTB8`) | 2024-06-27 | **NOT READ.** See section 1.7. |

---

## 1. Source-by-source extraction

### 1.1 Elegant READMEs (YB)

Scope: open source repositories on GitHub. YB lists elements "in the order those elements
should show up" (Q).

**Rules (imperatives):**
1. Do not write a title or a repeated description. GitHub shows both already (P). Start with
   a logo, then badges (P).
2. Set the logo `height` attribute. Keep the logo at 100px high or less (P).
3. Put 5 badges or fewer on one line. Group badge lines by topic: CI and quality first, then
   management (P). Put only badges of the same height on one line (P).
4. Keep lines at 80 characters or less. Badge lines are the exception (P). "Treat your README
   document as a piece of source code." (Q)
5. Write the first paragraph after the badges as "one single paragraph. No bullets here, no
   new lines, no indentations." (Q) It says what the product is and its key benefits (P).
6. Put no heading before the description and the first usage example (P).
7. Show how to try it next: an install command, then a run command (`--help`) (P). The reader
   gives you "another 60 seconds" (Q).
8. Use triple-backtick fences. Do not indent text or code (P).
9. Do not copy the generated API docs into the README. Show "a few of the most interesting
   use cases" (Q). Link to the generated docs for details (P).
10. Start each use case with an H2. Avoid H3. "the fourth level is absolutely prohibited" (Q).
11. Keep the README "as short as possible and as high-level as possible" (Q). "No philosophy,
    no prose." (Q)
12. Write a "How to contribute" H2. Address it to a junior developer: install the tools,
    build, run, run one unit test, fork, and what happens after the PR (P). YB calls this
    part "the most important one" (Q).
13. Link to the tools' own docs. Do not teach the tools ("don't tell me 'first, you have to
    learn Docker.'") (Q).
14. Do not write about downloads or releases. Use the GitHub Releases tab (P).
15. Do not write a License section. Put a LICENSE file in the root. A License section is
    "pure noise" (Q).
16. Do not keep a changelog. Use the Releases tab (P).
17. Do not list contributors. Write an "Acknowledgements" H2 only to promote the most active
    contributors with their links (P).

**LINTABLE:**
| Rule | Detection sketch |
|---|---|
| R3 badges per line | Count badge images on one source line. Flag > 5. |
| R4 line length | Flag a prose line > 80 chars, except badge and table lines and URLs. |
| R5 one-paragraph description | First block before the first H2, after images and badges, is a paragraph, not a list or a quote. |
| R7 code early | First fenced block comes before the first H2 or right after the description. |
| R8 fence style | Flag indented (4-space) code blocks. |
| R10 heading depth | Flag H4 or deeper. |
| R2 logo size | First `<img>` in the header has a `height` attribute. |

**Anti-patterns (P):** a page of text as the intro; bullets in the intro; prose about the
author ("Don't focus on yourself, we don't care about you." (Q)); a README that replaces the
API docs; deep heading nests; a contributor list; a changelog in the README; a License section.

**Disagreements:**
- With TB and the plan (`one-h1` FAIL): YB says to omit the title. TB says "Put the name of the
  library in an `<h1>`" (Q). The plan keeps `one-h1`. (I) Keep it. A README is read outside
  GitHub too (npm, PyPI, local clones), where the repo name is not on screen.
- With SR and CL: YB says no License section. CL #7 accepts "a LICENSE file or section" (Q).
  SR requires a License section. The plan's `license-last` only applies when a License H2
  exists, so it is compatible with YB.
- With CL: YB says no contributor list. CL wants a "Contributor list" (Q).
- With TB: YB says "No philosophy, no prose." TB says technical writing "need not be dry and
  boring" (Q).
- With the plan: the plan has no line-length or heading-depth check. 02 L40 notes that AGT
  turns `line-length` off. (I) GitHub soft-wraps Markdown, so an 80-char limit is a source
  style rule, not a reader rule.

### 1.2 How To Write A Great README (TB)

**Rules (imperatives):**
1. Say what your project makes easier (P). Give code examples. Document the install. TB calls
   these "the basic elements which define a README" (Q).
2. Grab attention early with "a well-written introductory paragraph" (Q).
3. Use strong or emphasised text for a short description of what the software does, "such as
   'Receive emails in your Rails app'" (Q).
4. Optionally add an image that relates to the function or to a pun in the name (P).
5. Put the library name in an H1 at the start. Use "two or three levels of header beneath" (Q).
6. Link related libraries. Link definitions of words a reader may not know (P).
7. Show code: "a few lines of syntax highlighted source are worth a thousand words" (Q).
8. If you know of a persistent problem (for example a dependency the package manager cannot
   install), "call that out in a section of its own and provide a solution or workaround.
   Right in the README." (Q)
9. Add CI and quality badges. Know that a failing build badge "can give them pause" (Q).

**LINTABLE:**
| Rule | Detection sketch |
|---|---|
| R5 one H1 at the start | Same as plan `one-h1`. |
| R5 header depth | H1 plus 2 or 3 levels = H2 to H4. Flag H5 or deeper. |
| R7 highlighted code | Fenced block has a language tag (plan `fence-lang`). |
| R3 short description | Tagline exists and is short (plan `tagline`, `tagline-length`). TB's example is 31 chars. |

**Anti-patterns (P):** a dry intro that does not catch the reader; a README that hides a known
install problem; a red build badge.

**Disagreements:**
- With the plan's prose rules (inline rule 6, `marketing` INFO): TB says "Make amusing cultural
  references." (Q) (I) This conflicts with the plan's plain-prose and STE direction. Do not
  adopt it as a default.
- With YB: TB wants an H1 and allows up to H4. YB bans H4.

### 1.3 Readme Driven Development (TPW)

**Rules (imperatives):**
1. "Write your Readme first." (Q) Write it before code, tests, or stories (P).
2. Use the README as the design document for the public API (P).
3. Keep design documentation to a single introductory file. This "punish[es] you for lengthy
   or overprecise specification" (Q) and rewards small, modular libraries (P).
4. Share the README with the team early, so others can build against the interface (P).

**LINTABLE:** none. (I) TPW is about process and timing, not README content.

**Anti-patterns (P):** no README; a "short, badly written, or entirely missing" (Q) README;
writing the README after the code ("an absolute drag" (Q)), which misses details.

**Disagreements:**
- With the plan step 2 and step 6: (I) An RDD README describes code that does not exist yet.
  The plan says "Do not invent a fact" and "Check the commands". In RDD mode the commands
  cannot run. The plan has no mode for a README written before the code.
- With YB: TPW calls the README "a testament to your creativity and expressiveness" (Q). YB
  says "No philosophy, no prose." The two agree that the README must stay short.

### 1.4 Top ten reasons why I won't use your open source project (CL)

Items 3 to 6 and 8 to 10 are about promotion (home page, domain, Twitter, talks, submitting to
Changelog). They are out of scope for the skill. Items 1, 2 and 7 follow.

**Rules (imperatives):**
1. Have a README (#1). CL cites TPW: write it first (P).
2. "tell me plainly what the project is or why I should care" (Q) (Description).
3. "Tell me where to get the bits and how to install them" (Q) (Installation).
4. Say where to get help: "Link to the docs, mailing list, wiki, etc." (Q)
5. State contribution guidelines, "including wanted features and code standards" (Q).
6. List the humans behind the project (P).
7. Give credits, inspiration, and alternatives: say if it is a fork or inspired by another
   project (P).
8. Include tests and an examples folder. Examples "show me rather than telling me" (Q) (#2).
9. Make the license clear: "including a LICENSE file or section in the Readme" (Q) (#7).

**LINTABLE:**
| Rule | Detection sketch |
|---|---|
| R4 where to get help | A link whose URL matches `/issues\|/discussions\|discord\|gitter\|slack\|matrix\|zulip\|groups\.google\|mailing\|stackoverflow\|mailto:/`, or an H2 matching `/support\|help\|community\|contact/i`. Needs no network. |
| R8 examples folder | With `--repo`: if `examples/` or `example/` exists, the README links to it. |
| R9 license clear | With `--repo`: a `LICENSE*` or `COPYING*` file exists, or a License H2 exists. |
| R7 alternatives | Not reliable. (I) A heading regex `/alternative\|inspir\|prior art\|related\|see also\|why/i` gives a weak INFO signal only. |

**Anti-patterns (P):** a popular project page that does not say what the project is; no
install path; unclear license; a fork that hides its origin.

**Disagreements:**
- With YB: CL wants a contributor list. YB says GitHub shows it already.
- With YB: CL accepts a License section. YB calls it noise.

### 1.5 What I learned from an old GitHub project that won 3,000 Stars in a Week (FCC)

Most of the article is about promotion (communities, GitHub Trending, Topics). The README
parts follow.

**Rules (imperatives):**
1. Provide 4 kinds of documents: README ("the essence of the project"), demo ("it is ready to
   use"), examples, and tutorials (Q, list of 4).
2. Give the reason to use the project in the README. "Most visitors will simply scroll down
   about twice on the README and leave if they are not interested." (Q)
3. Write the GitHub description as "the best single line to describe your project" (Q). Do
   not write it as "a long version of the title (this is a bad idea)" (Q).
4. Study READMEs on Awesome Readme (P).

**Evidence:** the author reports stars per unique visitor of about 4% before and about 20%
after a README update. The author says there were "no features added or design refreshes" (Q).
(I) This is one project with no control group. The promotion push started at about the same
time. Treat it as weak evidence that the README matters, not as a measured effect size.

**LINTABLE:**
| Rule | Detection sketch |
|---|---|
| R2 reason in the first screens | (I) "Scroll down about twice" is about 2 screens. Use the plan's `intro-length` and `code-early` thresholds as the proxy. No new number from this source. |
| R1 demo | Before the second H2: an image, a GIF, a video link, or a link whose text matches `/demo\|playground\|try it/i`. |
| R3 tagline not a title echo | Content words of the tagline, minus stop words and generic nouns (`library`, `tool`, `app`, `project`, `framework`), are a subset of the H1 words. Flag it. |

**Anti-patterns (P):** poor documents on a working project; a description that only repeats
the title.

**Disagreements:** none with other sources on the README. (I) FCC needs the GitHub "About"
field, which the plan's lint cannot read offline (`description-match` compares the manifest
only).

### 1.6 Two open source projects with great documentation (JJ)

The article covers esbuild and Redis: README, architecture docs, changelog, and code comments.
Only the README and the split are in scope.

**Rules (imperatives):**
1. Make the README the entry point. Do "not overwhelm them with information" (Q). Point to
   other places where they can learn more (P).
2. Name the audience. The esbuild README "focuses exclusively on the end user" (Q).
3. Link the main documentation sections near the top (esbuild links "getting started") (P).
4. Add a "Why?" section. Say why to choose this tool over others. Add a visual. List the
   features, so a reader can decide if it fits (P).
5. If the README is long, keep the introduction short. Put contributor content (build,
   common build problems, OS gotchas, source layout, key files) after it (P, Redis).
6. Put architecture in a separate document that starts with a TOC, an intent, and design
   principles (P, esbuild `docs/architecture.md`).
7. Use diagrams for processes that loop or run in parallel (P).

**LINTABLE:**
| Rule | Detection sketch |
|---|---|
| R1 entry point, not everything | Plan `split-suggest` (size and H2 count). |
| R3 docs links early | (I) If the repo has a `docs/` dir or the manifest has a `homepage`, a link to it appears before the second H2. |
| R5 short intro in a long file | Plan `intro-length` holds for any file length. |

**Anti-patterns (P):** a README that overwhelms; a codebase with no record of past decisions.

**Disagreements:**
- With YB: JJ says a long README is "okay because the section that introduces Redis is
  short" (Q). YB says "as short as possible". (I) The plan's `split-suggest` is INFO, which
  fits JJ.
- With the plan: none. JJ supports the plan's `content-split.md` and the matklad split in 03
  section 5.

### 1.7 Build a Better README, TPRC 2024 (BBR) - NOT READ

What I tried and got:
- The YouTube watch page returned HTTP 200, but `playabilityStatus` was `LOGIN_REQUIRED`
  ("Sign in to confirm you're not a bot"). The page held no title, no description, and no
  caption tracks.
- The YouTube oEmbed endpoint returned the title only: "Build a Better README - Jason A.
  Crome - TPRC 2024".
- The schedule page `tprc2024.sched.com/event/1dGtK/` returned HTTP 403 to WebFetch.
- A web search found no slides or transcript.
- A direct transcript request was refused by this session's permission classifier. I did not
  retry it.

The only content-level data is a search-engine summary of the schedule entry (secondhand,
not verified against the page). It says the talk shows how to make a README stand out, with
Request Tracker and Dancer as examples. It ran 20 minutes on 2024-06-27.

**Rules, LINTABLE checks, anti-patterns, disagreements:** none. I did not invent them.

---

## 2. Ranked synthesis

Rank = number of the 6 read sources that support the theme, then strength of the wording.

| # | Theme | Sources | Plan status |
|---|---|---|---|
| 1 | Say plainly what the project is, at the top, in one short block. | YB R5, TB R2-R3, CL R2, FCC R3, JJ R1 (5/6) | Covered: `tagline`, `tagline-length`, `intro-length`. Gaps: list-shaped intro, title-echo tagline. |
| 2 | Show how to try it right away: install, then one run command or code. | YB R7, TB R1/R7, CL R3, FCC R1 (4/6) | Covered: `install`, `usage`, `code-early`. Gap: demo for apps. |
| 3 | Keep the README an entry point. Link to docs for detail. | YB R9/R11, JJ R1/R3/R6, TPW R3 (3/6) | Covered: `split-suggest`, `content-split.md`. |
| 4 | Say where to get help and how to contribute. | CL R4/R5, YB R12 (2/6), plus SR L33 | Partial: `companion-files`. No help-path check. |
| 5 | Say why this project, and name its inspiration and alternatives. | CL R7, JJ R4, FCC R2 (3/6) | Non-mechanical list only. |
| 6 | Make the license clear: a file, or a section. | CL R9, YB R15 (2/6, they disagree on the section) | Partial: `license-last`, `license-file`. No presence check. |
| 7 | Badges carry status. Keep them few and grouped. A red badge hurts. | YB R3, TB R9 (2/6) | Covered: `badge-count`, `badge-place`. |
| 8 | Call out known problems with a workaround, in their own section. | TB R8 (1/6) | Not covered. Principle only. |
| 9 | Write the README first, as the design. | TPW R1-R4, CL R1 (2/6) | Not covered. No pre-code mode. |
| 10 | Keep heading depth shallow. | YB R10, TB R5 (2/6, they disagree on H4) | Not covered. |

Rejected as defaults (I): YB's 80-char lines, logo size, no-title, and no-License rules (style
or GitHub-only); TB's "amusing cultural references" (conflicts with plain prose).

---

## 3. Plan deltas

### 3.1 PLAN.md section 6 (lint checks)

| # | Change | Level | Detail | Justification |
|---|---|---|---|---|
| A1 | Extend `tagline` | FAIL (no change) | Also fail when the first block before the first H2 (after images and badges) is a list, a quote, or a table, not a paragraph. Message: "say what it is in one paragraph". | YB R5 "one single paragraph. No bullets" (Q). CL R2, TB R2 (P). |
| A2 | New `tagline-echo` | INFO | Tagline content words, minus stop words and generic nouns, are a subset of the H1 words. Fix: say what it does or for whom. | FCC R3 "a long version of the title (this is a bad idea)" (Q). TB R3 example (Q). Thresholds are (I). |
| A3 | New `license-present` | WARN, needs `--repo` | No `LICENSE*`/`COPYING*` file in the repo root, and no License H2. Do not require a License H2 when the file exists. | CL #7 "a LICENSE file or section" (Q). YB R15 (P). Keeps the plan compatible with both. |
| A4 | New `help-path` | INFO | No link to issues, discussions, chat, mailing list, or `mailto:`, and no Support/Help/Community/Contributing H2. | CL R4 "Where to get help" (Q). YB R7 "ask us in our Telegram chat" (Q). 02 L33. |
| A5 | New `examples-link` | INFO, needs `--repo` | `examples/` or `example/` dir exists and the README does not link it. | CL #2 "An examples folder ... show me rather than telling me" (Q). |
| A6 | New `demo` | INFO, app/service type only | No image, GIF, video link, or `demo`/`playground` link before the second H2. | FCC R1 "The DEMO shows it is ready to use" (Q). TB R4 (P). 03 section 1 curator bias to visuals. Scope to app type is (I). |
| A7 | Extend `fence-lang` | INFO (no change) | Also flag indented (4-space) code blocks: they cannot carry a language tag. | YB R8 (P). TB R7 "syntax highlighted" (Q). |
| A8 | New `heading-depth` | INFO | Flag H5 and H6. Do not flag H4. | TB R5 allows H2-H4 (Q). YB R10 bans H4 (Q). The H5 cut is (I), where both agree. |
| A9 | New `dev-commands` | INFO, needs `--repo` | `discover.py` found a test command, and it appears in neither the README nor CONTRIBUTING.md. | YB R12 "how to run a single unit test" (Q). |
| A10 | No change to `one-h1`, `badge-count` (6), and no line-length check | - | YB's no-title and 80-char rules are rejected. YB's 5 is per line, not a total. | TB R5 (Q) for H1. 02 L40 (AGT turns line-length off). (I) |

### 3.2 `references/principles.md` content

| # | Principle to add | Source |
|---|---|---|
| B1 | The reader decides fast: "another 60 seconds" (YB, Q); "scroll down about twice ... and leave" (FCC, Q). Put what it is, why, and the try-it path in the first 2 screens. | YB, FCC |
| B2 | Write the intro as one plain paragraph: what it is and its key benefit over others. No bullets in the intro. | YB R5, TB R3, CL R2 |
| B3 | The README is an entry point. Show a few key use cases. Link the API docs, do not copy them. | YB R9, JJ R1/R3 |
| B4 | Add a "Why" part: why this over alternatives, plus inspiration or fork origin. | CL R7, JJ R4 |
| B5 | Put a known install or runtime problem in its own section, with the workaround. | TB R8 |
| B6 | Write contributor steps for a newcomer: tools, build, run one test, what happens to a PR. Link tool docs. Do not teach the tools. | YB R12/R13 |
| B7 | Put end-user content first. Put contributor internals after it, or in ARCHITECTURE.md. | JJ R2/R5/R6 |
| B8 | A badge is a status claim. A failing badge costs trust. | TB R9 |
| B9 | License: a LICENSE file is enough. A section is optional. | CL #7, YB R15 |
| B10 | Evidence note: FCC reports stars per visitor rose from about 4% to about 20% after a README rewrite. One project, no control. | FCC (Q numbers, I caveat) |

### 3.3 PLAN.md section 4 (playbook) and section 0

| # | Change | Source |
|---|---|---|
| C1 | Step 8 (Report): propose a one-line GitHub "About" description that is not the title restated. The lint cannot read GitHub offline. | FCC R3 |
| C2 | Step 4, new README for a project with no code yet: allow an RDD draft. Mark each command that cannot run yet as `TODO(verify)`, and list them in step 8. | TPW R1-R2. The `TODO(verify)` marker is (I). |
| C3 | Inline rule 1: add "in one paragraph, no list". | YB R5 |
| C4 | Section 0: change the Articles row to "Read (6 of 7). The 2024 talk is not read: YouTube needs sign-in, and no slides or transcript were found." Remove "The plan does not use the unread articles." | This file |
