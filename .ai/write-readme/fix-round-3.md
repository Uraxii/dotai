# Fix round 3: review of commit dd4da47

Repro cases: /tmp/claude-0/s/300860518174/scratchpad/rev2/cases/ (k3a.md,
k3b.md, k2.md, n3.md, b1.md) and the evil repo at
/tmp/claude-0/s/300860518174/scratchpad/rev2/evil (untrusted: run only
discover/lint on it, with python3 -I). Copy each case into a test fixture
with literal expected output. Prove that each test fails before the fix.

## Security

Q4. `discover.py` `git(root, "ls-files", "-z")` runs the program in a
    repo-local `core.fsmonitor`. Pass `-c core.fsmonitor=false` in the
    shared `git()` helper so that every git call gets it. Add a test with a
    scratch repo whose fsmonitor writes a marker file, and assert that the
    file does not exist.

## Bugs

K3. `document.py` `_html_headings` (and the same exemption in
    `_indented_code`): an indented line is HTML only when it continues an
    HTML block. That block must open with a tag line at 0-3 spaces of
    indent, with no blank line in between. After a blank line, a line with
    4+ spaces is code, even if it starts with `<h1>`. Fix both functions
    with one shared rule. Tests: k3a (no one-h1 FAIL), k3b (no
    empty-section), and the K3 round 2 case (a `<div>` then an indented
    `<h1>`) still CLEAN.
K2. `content.py` `_has_catalog`: sibling subheadings count as a catalog
    only in a section whose key is not in `SECTION_RANKS` (not Install,
    Usage, FAQ, Contributing, and so on). Test: k2 gives a `usage` FAIL
    with `--type collection`. pre-commit-hooks ("## Hooks available")
    still passes.
N3. "Development" has two meanings in references/section-order.md (slot 12
    extra and slot 17 Contributing). Remove it from slot 12, so that it
    means Contributing only. Fix the synonym drift test so that slot 12 is
    no longer a blind spot: each slot-12 name must not be ranked. Test: n3.

## Nits

N4. `_blank_code` blanks code spans one line at a time. Run it per
    paragraph (the joined text split on blank lines) so that a code span
    that runs over two lines is blanked.
N5. `plain_text`: keep the inner text of `<code>...</code>` through the
    same NUL-marker scheme, so `<h2><code>__init__</code></h2>` gets the
    slug `__init__`.
