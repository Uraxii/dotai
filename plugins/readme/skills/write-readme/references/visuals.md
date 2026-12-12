# Visuals

Use this file when the README gets images, badges, or a terminal demo.

## Contents

- [Badges](#badges): badge-count, badge-place
- [Images](#images): alt-text
- [Terminal demos](#terminal-demos)

## Badges

A badge is a status claim. Keep only badges that tell the reader something
true now: version, CI result, coverage, license, or downloads. A failing CI
badge costs trust, so fix the build or remove the badge. Do not add a badge
for a fact that the README already states.

Get badge URLs from the facts: the package name for a registry badge, and
the workflow file name for a CI badge. Do not invent a badge URL.

### badge-count

Use 6 badges or fewer. Delete decoration first: social counts, "made with"
badges, and badges that repeat another badge.

### badge-place

Put badges before the first H2, after the title or logo. Do not give them a
heading. Put badges of the same kind on one line: CI and quality first,
then package and license. A package version badge can also be the first
line of `## Install`, next to the command that installs that version.

## Images

- Store images in the repository, for example under `docs/` or `assets/`.
  Use a relative path, so that the image works in a clone and on forks.
- Set a `height` or `width` on a logo, so that it does not fill the screen.
- For an app, show one screenshot of the main screen near the top.
- For a CLI or library with no screen, a code block with its real output
  takes the place of a screenshot.

### alt-text

Give each content image alt text that says what the image shows, not that
it is an image. Write "Terminal: the diff command shows two changed lines",
not "screenshot" or "image". A badge can use its label as alt text. An
empty alt text fails. A generic alt text warns.

## Terminal demos

Use a recorded demo for a CLI when the output changes over time, for
example a progress bar or an interactive prompt. Otherwise, use a `console`
block with one command and its real output.

To make a demo that you can generate again, write a `vhs` tape file. Commit
the tape next to the GIF, so that the next author can render it again when
the CLI changes. `vhs` needs `ttyd` and `ffmpeg`. Do not install them
without the user's approval.

```text
Output docs/demo.gif
Set Width 900
Set Height 400
Type "fdiff old.txt new.txt"
Enter
Sleep 2s
```

Render it with `vhs docs/demo.tape`. Then add the GIF with alt text that
says what the command does.
