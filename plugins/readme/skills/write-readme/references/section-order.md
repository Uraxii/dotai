# Section order

Use this file to build or reorder a README outline, and to repair a
structure finding from the lint. Each heading below a check group is a lint
check id.

## Contents

- [Canonical order](#canonical-order)
- [Strict profile](#strict-profile)
- [Header block checks](#header-block-checks): one-h1, title-name, tagline,
  tagline-length, tagline-quote, tagline-echo, description-match,
  intro-length, status-notice
- [Section checks](#section-checks): section-order, empty-section,
  min-structure, heading-depth, toc, install, usage
- [Community and license checks](#community-and-license-checks): help-path,
  companion-files, license-last, license-present, license-file

## Canonical order

Status: R = always, C = when the condition holds, O = optional. Use the
canonical heading. The lint accepts each synonym in the same slot.

| # | Part | Status | Synonyms |
|---|---|---|---|
| 1 | `# Title` | R | none |
| 2 | Logo or banner (no heading, local image) | O | none |
| 3 | Badges (no heading) | O | none |
| 4 | Tagline: one plain paragraph (no heading) | R | none |
| 5 | Status line (no heading) | C: archived, deprecated, or pre-1.0 | none |
| 6 | Longer overview or demo (no heading, or an H2) | O | About, Overview, Background, Introduction |
| 7 | `## Contents` | C: long file, see [toc](#toc) | Table of Contents |
| 8 | `## Security` | C: a critical security warning | none |
| 9 | `## Features` or `## Why` | O | Background, Demo, Screenshots, Motivation |
| 10 | `## Install` | R, except docs repos | Installation, Getting Started, Quick Start, Requirements |
| 11 | `## Usage` | R, except docs repos | Examples, Quick Start |
| 12 | Extra sections | O | Configuration, Development, Deploying, Known Issues, Limitations, Roadmap, FAQ |
| 13 | `## API` | C: a library with a public API | Reference, CLI Reference |
| 14 | `## Support` | O | Getting Help, Contact, Community |
| 15 | `## Maintainers` | O | Authors |
| 16 | `## Acknowledgements` | O | Thanks, Credits, Prior Art, Related |
| 17 | `## Contributing` | O | Development (when it is only contributor steps) |
| 18 | `## License` | O, last when present | Licensing |

Put a project-specific H2 in slot 12, between Usage and API. Put a known
problem and its workaround in slot 12 as its own H2. Do not hide it in
Usage.

## Strict profile

`--profile standard-readme` follows the Standard Readme rules. Use it only
when the user asks for that standard. It changes these checks:

- `tagline-length` and `section-order` are FAIL, not WARN.
- `tagline-quote` is WARN, not INFO.
- `toc` asks for a Contents section at 100 lines, not 350.

## Header block checks

The header block is everything before the first H2.

### one-h1

Use exactly one H1, and make it the first heading. An HTML `<h1>` counts,
also when it spans lines. A title block also counts: a logo image with alt
text before the first heading, and no H1. The lint then uses the alt text
as the title. Change other H1s to H2.

### title-name

Make the H1 the package, repository, or folder name. A nested README can
use its own folder name. If the title must differ, end it with the name in
parentheses, as in `# Fast Diff (fdiff)`. Explain the difference in the
overview.

### tagline

Write one plain paragraph before the first H2. Say what the project is and
its main difference. Do not start the header with a list, a quote, or a
table. Logos and badges can come before the tagline.

### tagline-length

Keep the tagline under 120 characters. Move detail to the next paragraph.

### tagline-quote

Do not start the tagline with `>`. Write a plain paragraph. This is INFO
in the default profile, because many good READMEs quote their tagline, and
WARN in the strict profile. A quote renders
as an aside, and GitHub shows the repository description in plain text.

### tagline-echo

Do not restate the title. Say what the project does, or for whom. For
example, write "Watches files with glob patterns" under `# globwatch`, not
"Globwatch, a globwatch library".

### description-match

Make the tagline and the manifest description say the same thing. Change
the one that is wrong. Tell the user if the manifest must change.

### intro-length

Keep the prose before the first H2 at 120 words or less. Move a feature
list to a `## Features` section. Move history and motivation to `## Why`.

### status-notice

If the facts show an archived or deprecated project, write a status line
before the first H2. Name the replacement, if one exists.

## Section checks

### section-order

Put known H2s in the canonical order above. Move the section that the lint
names. Do not rename a section to pass the check.

### empty-section

Give each H2 body text. Delete an H2 that has nothing to say. Do not add
filler.

### min-structure

Use 3 or more H2s when the file has more than 60 lines. Start with Install,
Usage, and one reference or community section. When the file has H3s but no
H2, the lint reports one finding: promote each H3 one level. It then skips
`intro-length`, because no section ends the intro.

### heading-depth

Do not use H5 or H6. Make a deep subsection its own H3, or move it to
`docs/`. The lint reports one finding per file, with the count and the
first deep heading.

### toc

Add a Contents list after the header block when the file has 350 lines or
more, or 10 or more H2s. Link each H2 after the list, in order. Do not link
the title or the list itself. Update the list when you change an H2.

### install

Write an Install section, or put the install command in the first code
block. Give the shortest path first: one command for the main package
manager. Put other platforms after it.

### usage

Write a Usage section with a code block. Show the smallest real use: the
import and one call for a library, one command and its output for a CLI.
For a tooling or collection repository, run the lint with
`--type collection`: a catalog of the parts (a table, a list, or one
subheading per part) then replaces Usage. See [project-types.md](project-types.md#tooling-or-collection).

## Community and license checks

### help-path

Tell the reader where to get help. Link the issue tracker, the discussions
page, a chat room, or a mailing list. A `## Support` or `## Contributing`
section with that link passes.

### companion-files

If CONTRIBUTING.md, SECURITY.md, or CODE_OF_CONDUCT.md exists, link it from
the README. Link CONTRIBUTING.md from `## Contributing`. Link SECURITY.md
from `## Security` or `## Support`.

### license-last

Make `## License` the last H2. Move Acknowledgements and Contributing above
it.

### license-present

Add a LICENSE file, or a `## License` section. A LICENSE file alone passes.
Do not choose a license for the user. Ask, and write `TODO(ask)` until the
user answers.

### license-file

In `## License`, name the SPDX id from the manifest, and link the LICENSE
file. One line is enough, as in `MIT. See [LICENSE](LICENSE).` If the
README, the manifest, and the LICENSE file disagree, tell the user. Do not
change a license on your own.
