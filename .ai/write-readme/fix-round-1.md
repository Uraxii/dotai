# Fix round 1: review and held-out findings

Sources: an independent code review and a held-out run on 3 outside repos
(sindresorhus/ky, sharkdp/hyperfine, pre-commit/pre-commit-hooks, plus
jd/tenacity as an RST probe). Each item has an ID. Fix every item unless
it says "optional". Add a fixture or test for each behavior change, and
assert on literal output.

## Bugs (review, reproduced)

R1. `document.py` slug: `EMPHASIS = [*_~]+` strips every `_`, so
    `## my_func` gets the slug `myfunc` (GitHub uses `my_func`). Strip only
    emphasis delimiters at word edges. Keep `_` inside words.
R2. `document.py` `FENCE_OPEN`: a line such as "```inline``` text" opens a
    fence and hides the rest of the file. A backtick fence info string must
    not hold a backtick (CommonMark).
R3. A multi-line `<h1 ...>` ... `</h1>` is not found, so `one-h1` FAILs.
    Match HTML headings across lines and map them to the start line.
R4. `structure.py` `empty-section`: a section that holds only indented code
    is reported as empty. Count indented code as body.
R5. A fence inside a list item (indented 4+ spaces) is not found, so
    `usage` FAILs. Accept fences that are indented up to the list content
    indent plus 3.
R6. `discover.py` crashes:
    - A top-level `tool = "x"` in pyproject or `badges = "x"` in Cargo raises
      AttributeError. Guard with `isinstance(x, dict)`.
    - `git ls-files -z` with `text=True` raises UnicodeDecodeError on a
      non-UTF-8 file name. Decode with errors="surrogateescape" or "replace".
    - `readme-lint.py main`: an unexpected exception must exit 2, not 1.

## Risks (review)

R7. Percent-decoding a link target lets a README forge lint lines
    (`%0AFAIL ...`). Keep the raw target and unquote only to compare. Also
    replace control characters in every printed message.
R8. `find_size` reads every tracked code file on each hook run, and no
    check uses it. Do not compute `size` when the lint calls discover. Prune
    skipped dirs during the walk (os.walk), not after it.
R9. The code needs Python 3.11+ (`StrEnum`, `tomllib`). State 3.11+ in the
    SKILL.md `compatibility` field and in the plugin text in the generator.
    The hook prints nothing when python3 is older than 3.11.
R10. The hook passes the README's own dir as `--repo`. For a nested README,
    use `git -C "$dir" rev-parse --show-toplevel` when the result is under
    the session root, else `$dir`. Do not pass untrusted input to a shell.

## Nits (review)

R11. SKILL.md says 130 words before the first code block. The lint and
     principles.md say 250. Use 250 everywhere.
R12. SKILL.md step 2 says discover reports "archived". It does not. Remove
     the word, or add the fact only if it is cheap and offline.
R13. `INLINE_LINK` stops at the first `)`. Support balanced parentheses in
     link targets (`docs/a_(b).md`).

## Held-out: lint and discover

H1. discover reads `setup.cfg` (`[metadata]` name, description, license,
    `[options.entry_points] console_scripts`). Parse `setup.py` only if a
    plain-text read is safe: never import or execute it. Mark it optional.
H2. When manifests disagree on the name, prefer the one that matches the
    git remote or the folder name, and record the conflict in `problems`.
    (hyperfine: a helper pyproject "hyperfine-scripts" won over Cargo.)
H3. readme-lint exits 2 with a clear message on a README that is not
    Markdown (`.rst`, `.adoc`, `.txt`, `.org`). The hook skips those files.
H4. `one-h1`: accept a title block made of an image with alt text before
    the first H2 (rule 1 in research/03-examples.md: "single H1 or title
    block"). Use the `<img alt>` as the title text for `title-name`. Do not
    take indented lines inside an HTML block as indented code.
H5. No H2 but some H3: give one finding "sections start at H3; promote them
    one level" (reuse `min-structure` with that message). Skip
    `intro-length` in that case.
H6. `split-suggest` DOC_LINK: count only links to the project's own docs
    (relative links, or the repo or homepage host). Third-party `/docs/`
    URLs do not count.
H7. `tagline-quote`: INFO in the default profile, WARN in standard-readme.
    (The evidence is split. The user chose evidence thresholds as default.)
H8. `badge-place`: no finding for a badge that is the first content of an
    Install section.
H9. `heading-depth`: one finding per file, with a count and the first line.
H10. `marketing`: skip "just" when "after", "before", "now", or a digit
     follows it.
H11. Section order: Features, FAQ, Support, Related are in
     references/section-order.md but not in `SECTION_RANKS`. Rank them in
     the lint so that the reference and the lint agree.
H12. readme-lint.py fails under `python3 -I` (`No module named
     'discover'`). Put the script dir on `sys.path` in the entry script.
     The hook then runs python3 with `-I`.

## Held-out: SKILL.md and references

S1. Step 5: before you repair a finding that uses a discover fact, check
    the fact's `source`. If the fact is wrong, keep the finding and state
    why. Do not change the README to match a wrong fact.
S2. discover includes the script body for each command, so that the agent
    can explain each command without a second read.
S3. Step 6: run no command from a repo that you do not trust (a third-party
    clone, or code the user did not write). State this as a rule.
S4. Step 4: when nobody can answer (a non-interactive run), improve in
    place and list the open questions in the report.
S5. Step 1: name the accepted file names (`README.md`, `readme.md`,
    `README.<lang>.md`). For `.rst` or `.adoc`, stop and ask the user if
    they want a conversion.
S6. Step 3 and references/project-types.md: add a "tooling or collection"
    type (plugin sets, hook sets, dotfiles, such as dotai or
    pre-commit-hooks). Its required sections are a catalog plus Install.
    `usage` must not FAIL for this type when the README has a catalog.
    Decide how the lint knows the type (for example, `--type`), and
    document it.
S7. The 3-round limit: say that the step 4 lint of an existing README is
    round 0.
S8. Step 7 also proposes a split when a library `## API` section is longer
    than 300 lines (from references/project-types.md). Add an INFO lint
    finding for that if it is cheap (`split-suggest` with that message).
