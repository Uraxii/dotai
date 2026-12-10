# Fix round 2: review of commit dcabc48

Fix every item. Each behavior change gets a test with literal expected
output. Prove that each bug test fails before the fix.

## Bugs

B1. Regression from R3. `document.py` `HTML_HEADING` (re.S) and
    `_html_headings` match across blank lines and inline code. A line with
    `<h2>` in an inline code span and a later `</h2>` make one H2 that
    swallows whole sections. Fix: blank out inline code spans (same
    length) before the join, and stop a match at a blank line
    (`<h([1-6])\b[^>]*>((?:(?!\n[ \t]*\n).)*?)</h\1\s*>`).
B2. `finding.py` `is_docs_project()`: with `--type collection` and no
    manifest, it returns True, so `install` and `usage` return early and
    the catalog rule never runs. An explicit `--type` must win over
    inference.
B3. `discover.py`: `classifiers = 5` in `[project]` raises TypeError. Use
    `list_of(...)`. Search for other `in`/iteration on unchecked manifest
    values and guard them the same way.
B4. `document.py` `plain_text`: inline code is unwrapped before `EMPHASIS`
    runs, so ``### `__init__` `` gets the slug `init` (GitHub keeps
    `__init__`). Strip emphasis only outside code spans.

## Risks

K1. The hook runs without `--type`. A collection or docs README always
    gets `usage` or `install` FAIL from the hook. Add one sentence to the
    hook's context text and to SKILL.md step 5: such a FAIL can be wrong
    for a collection or docs project, so rerun with `--type` to confirm.
K2. `content.py` `_has_catalog` misses a catalog with one heading per
    part (pre-commit-hooks uses one `####` per hook). Count 2 or more
    sibling headings under one section as a catalog. Update
    references/project-types.md to name the three accepted catalog
    shapes.
K3. An indented `<h1>` inside an HTML block (`<div align="center">` then
    `    <h1>proj</h1>`) is ignored, so `one-h1` FAILs. Apply the same
    HTML-block exemption that `_indented_code` uses.

## Nits

N1. `discover.py` `setup_py_field` searches the whole file. Search only
    from the first `setup(`. Never import or execute setup.py.
N2. `bins` and `commands` merge every manifest. Take them first from the
    manifest that gave the name. Add the others only if that manifest has
    none, and record the source as now.
N3. Rank the remaining synonyms from references/section-order.md in
    `SECTION_RANKS`: Requirements (Install), Overview and Introduction
    (Background), Demo and Screenshots (Usage), CLI Reference (API),
    Development (Contributing). Add a test that each synonym in the
    reference table is ranked, so the two cannot drift again.
