# Principles

Use this file to give a reason for each review finding, and to repair the
content findings that route here. Each heading under
[Content checks](#content-checks) is a lint check id.

## Contents

- [The reader](#the-reader)
- [The intro](#the-intro)
- [The body](#the-body)
- [Community and license](#community-and-license)
- [Prose](#prose)
- [Content checks](#content-checks): code-early, placeholder, fence-lang,
  marketing, examples-link, anchor, relative-link

## The reader

- **The reader decides fast.** Many visitors read about two screens, then
  leave. Put what the project is, why to use it, and how to try it in those
  two screens.
- **Show before you tell.** A short code block with its output says more
  than a paragraph. Put the first code block or demo early.
- **Write for the user first.** Put end-user content first. Put
  contributor internals after it, or in ARCHITECTURE.md.
- **A README can change results.** One project reports that stars per
  visitor rose from about 4% to about 20% after a README rewrite, with no
  feature change. This is one project with no control. Use it to explain
  why the README matters, not as a measured effect.

## The intro

- **Write the intro as one plain paragraph.** Say what the project is and
  its main benefit over other choices. Do not use a list in the intro.
- **Name the category and the difference.** "A file watcher with glob
  patterns" is better than "A modern tool for developers".
- **Do not restate the title.** A tagline that only repeats the name tells
  the reader nothing.

## The body

- **The README is an entry point.** Show a few key uses. Link the API docs.
  Do not copy the API docs into the README.
- **Say why.** Say why to use this project and not an alternative. Name the
  project that inspired it, or the project that it forks.
- **State the limits.** Say what the project does not do. An honest
  Limitations section builds trust.
- **Put a known problem in its own section.** If an install or runtime
  problem is known, give it an H2 with the workaround.
- **Make each command possible to copy and run.** Show the output where it
  helps. Write one line that says what each command does.

## Community and license

- **Write contributor steps for a newcomer.** List the tools, the build
  command, how to run one test, and what happens to a pull request. Link
  each tool's own docs. Do not teach the tools.
- **Say where to get help.** Link the issue tracker or the chat room.
- **A badge is a status claim.** A failing badge costs trust. See
  [visuals.md](visuals.md).
- **A LICENSE file is enough.** A License section is optional. When it
  exists, it is the last H2.

## Prose

- Write short sentences in active voice. Use one term for one thing.
- Do not use marketing adjectives or words that judge difficulty for the
  reader.
- Do not leave placeholder text. Write `TODO(ask)` for a fact that only the
  user knows, and `TODO(verify)` for a command that cannot run yet.
- Keep the author's voice when you improve a README. Change only the text
  that a finding names, or that the user asks you to change.

## Content checks

### code-early

Keep 250 words of prose or less before the first code block. Move the
first usage example up, or move feature text below it.

### placeholder

Replace template text: `TODO:`, `**[?]**`, "Name of the project",
`{{ ... }}`, `<%=`, "Foobar", "your-username". Use the facts. If the facts
do not hold the value, write `TODO(ask)` and ask the user. The lint reports
each `TODO(ask)` as a WARN with the open questions.

### fence-lang

Give each fenced code block a language tag: `sh`, `console`, `python`,
`text`, and so on. Change an indented code block to a fenced block, because
an indented block cannot carry a tag.

### marketing

Delete words that sell or that judge difficulty: "blazing", "revolutionary",
"simply", "just", "easy". Replace a claim with a fact, such as a benchmark
number with its source, or delete the claim.

### examples-link

The repository has an `examples/` folder, but the README does not link it.
Link it from Usage, so that the reader can find more examples.

### anchor

An in-page `#anchor` link does not match a heading. GitHub makes the anchor
from the heading: lower case, punctuation removed, spaces changed to `-`,
and `-1`, `-2` added to repeated headings. Fix the link, or the heading.

### relative-link

A relative link or image path does not exist in the repository. Fix the
path, add the file, or remove the link. Check the case of each letter,
because GitHub paths are case-sensitive.
