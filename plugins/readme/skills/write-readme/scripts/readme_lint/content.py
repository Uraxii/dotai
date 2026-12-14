"""Checks on what the README says: install, usage, examples, and prose."""
from __future__ import annotations

import re
from collections.abc import Iterator

from discover import inside
from readme_lint.document import (INLINE_CODE, LIST_ITEM, plain_text,
                                  word_count)
from readme_lint.finding import (Check, Context, Finding, Level, facts_value,
                                 facts_values)
from readme_lint.structure import (INSTALL_KEYS, SECTION_RANKS,
                                   section_key)

__all__ = ["CHECKS"]

CODE_EARLY_MAX_WORDS = 250
USAGE_PREFIXES = ("usage", "example", "getting-started", "quick-start",
                  "quickstart", "how-to-use")
INSTALL_COMMAND = re.compile(
    r"\b(?:(?:npm|pnpm|yarn|bun)\s+(?:i|install|add)|npx|pipx?\s+install"
    r"|uv\s+(?:tool\s+install|pip\s+install|add)|cargo\s+(?:install|add)"
    r"|go\s+(?:install|get)|brew\s+install|gem\s+install|composer\s+require"
    r"|apt(?:-get)?\s+install|dnf\s+install|git\s+clone|docker\s+(?:run|pull)"
    r"|claude\s+plugin|/plugin\s+install|curl\b.*\|\s*(?:ba)?sh)")
CLI_HEADING = re.compile(r"cli|command")
PLACEHOLDERS = re.compile(
    r"\bTODO:|\*\*\[\?\]\*\*|Name of the project|\{\{.*?\}\}|<%=|\bFoobar\b"
    r"|your-username|your/awesome-project|yoursoftware")
OPEN_QUESTION = re.compile(r"TODO\((ask|verify)\):?\s*(.*)")
STATUS_LINE = re.compile(r"deprecat|unmaintain|archiv|no longer maintained",
                         re.I)
MARKETING = re.compile(
    r"\b(blazing(?:ly)?(?:[- ]fast)?|revolutionary|simply"
    # "just after install" and "just 2 steps" say when or how many.
    r"|just(?!\s+(?:(?:after|before|now)\b|\d))|easy|easily"
    r"|effortless(?:ly)?|seamless(?:ly)?|lightning[- ]fast|world-class"
    r"|cutting-edge|game-changing)\b", re.I)
FIX_OPEN_QUESTION = {
    "ask": "ask the user, then replace the TODO(ask) marker",
    "verify": "run the command, then replace the TODO(verify) marker with "
              "the checked text",
}
TEST_COMMAND = re.compile(r"(?:^|[:_-])test")
CATALOG_MIN_ITEMS = 2
TABLE_HEAD_ROWS = 2
RANKED_KEYS = frozenset().union(*(keys for _, keys in SECTION_RANKS))


def _code_free(text: str) -> str:
    return INLINE_CODE.sub("", text)


def install(ctx: Context) -> Iterator[Finding]:
    if ctx.is_docs_project():
        return
    if any(section_key(h) in INSTALL_KEYS for h in ctx.doc.headings
           if h.level > 1):
        return
    fences = ctx.doc.fences
    if fences and INSTALL_COMMAND.search(fences[0].body):
        return
    yield Finding(Level.FAIL, ctx.doc.first_h2_line() if ctx.doc.h2s() else 1,
                  "no Install section and no install command in the first "
                  "code block",
                  "add '## Install' with the command that installs the "
                  "project")


def _has_catalog(ctx: Context) -> bool:
    """A table with 2 or more rows, a list of 2 or more links in a row, or a
    section with 2 or more subheadings at its top subheading level. Install,
    Usage, and the other ranked sections hold steps, not parts."""
    for section in ctx.doc.headings:
        if section.level > 1 and section_key(section) not in RANKED_KEYS:
            end = ctx.doc.section_end(section)
            levels = [h.level for h in ctx.doc.headings
                      if section.line < h.line <= end]
            if levels and levels.count(min(levels)) >= CATALOG_MIN_ITEMS:
                return True
    tables = items = 0
    for _, text in ctx.doc.prose:
        stripped = text.strip()
        tables = tables + 1 if stripped.startswith("|") else 0
        items = items + 1 if LIST_ITEM.match(text) and "](" in text else 0
        if tables >= TABLE_HEAD_ROWS + CATALOG_MIN_ITEMS \
                or items >= CATALOG_MIN_ITEMS:
            return True
    return False


def usage(ctx: Context) -> Iterator[Finding]:
    if ctx.is_docs_project():
        return
    collection = ctx.project_type == "collection"
    if collection and _has_catalog(ctx):
        return
    for heading in ctx.doc.headings:
        if heading.level > 1 and section_key(heading).startswith(
                USAGE_PREFIXES):
            if ctx.doc.fences_between(heading.line,
                                      ctx.doc.section_end(heading)):
                return
    line = ctx.doc.first_h2_line() if ctx.doc.h2s() else 1
    if collection:
        yield Finding(Level.FAIL, line,
                      f"no catalog of the parts (a table, a list of "
                      f"{CATALOG_MIN_ITEMS} or more links, or "
                      f"{CATALOG_MIN_ITEMS} or more subheadings in one "
                      "section) and no Usage section with a code block",
                      "add a '## Plugins' or similar section with a table "
                      "that links each part")
        return
    yield Finding(Level.FAIL, line,
                  "no Usage or Example section with a code block",
                  "add '## Usage' with a code block that shows the main use")


def code_early(ctx: Context) -> Iterator[Finding]:
    starts = [f.start for f in ctx.doc.fences] + list(ctx.doc.indented_code)
    if not starts:
        return
    first = min(starts)
    words = 0
    for _, text in ctx.doc.prose_between(1, first):
        if not text.lstrip().startswith("|"):
            words += word_count(_code_free(text))
    if words > CODE_EARLY_MAX_WORDS:
        yield Finding(Level.WARN, first,
                      f"{words} words of prose before the first code block "
                      f"(limit {CODE_EARLY_MAX_WORDS})",
                      "show a code example sooner; cut or move the prose "
                      "above it")


def cli_section(ctx: Context) -> Iterator[Finding]:
    bins = [b for b in facts_values(ctx, "bins") if isinstance(b, str)]
    if not bins:
        return
    keys = [section_key(h) for h in ctx.doc.headings]
    if any(CLI_HEADING.search(key) for key in keys):
        return
    invoked = re.compile(
        r"(?m)^\s*\$?\s*(?:" + "|".join(map(re.escape, bins)) + r")\b")
    if any("--help" in f.body or invoked.search(f.body)
           for f in ctx.doc.fences):
        return
    yield Finding(Level.WARN, ctx.doc.first_h2_line() if ctx.doc.h2s() else 1,
                  f"the project ships the command '{bins[0]}' but the README "
                  "does not show it",
                  f"add a '### CLI' section with a '{bins[0]} --help' or a "
                  "usage example")


def placeholder(ctx: Context) -> Iterator[Finding]:
    for number, text in ctx.doc.prose:
        prose = _code_free(text)
        found = PLACEHOLDERS.search(prose)
        if found:
            yield Finding(Level.FAIL, number,
                          f"placeholder text '{found.group(0)}'",
                          "replace the placeholder with the real value")
        question = OPEN_QUESTION.search(text)
        if question:
            kind, text = question.group(1), question.group(2).strip()
            yield Finding(Level.WARN, number,
                          f"open question: TODO({kind}) {text}".rstrip(),
                          FIX_OPEN_QUESTION[kind])


def fence_lang(ctx: Context) -> Iterator[Finding]:
    fix = "use a ``` fence with a language tag (sh, python, text)"
    findings = [Finding(Level.INFO, f.start, "code block has no language tag",
                        fix) for f in ctx.doc.fences if not f.lang]
    findings += [Finding(Level.INFO, n, "indented code block", fix)
                 for n in ctx.doc.indented_code]
    yield from sorted(findings, key=lambda f: f.line)


def status_notice(ctx: Context) -> Iterator[Finding]:
    if facts_value(ctx, "deprecated") is not True:
        return
    intro = ctx.doc.prose_between(1, ctx.doc.first_h2_line() - 1)
    if any(STATUS_LINE.search(text) for _, text in intro):
        return
    yield Finding(Level.WARN, 1,
                  "the manifest marks the project deprecated, but the intro "
                  "does not say so",
                  "add a status line under the title: 'Deprecated: use X "
                  "instead.'")


def marketing(ctx: Context) -> Iterator[Finding]:
    for number, text in ctx.doc.prose:
        words = MARKETING.findall(plain_text(_code_free(text)))
        if words:
            listed = ", ".join(dict.fromkeys(w.lower() for w in words))
            yield Finding(Level.INFO, number, f"marketing word: {listed}",
                          "delete the word, or replace it with a measured "
                          "fact")


def _mentions(text: str, run: str, name: str) -> bool:
    if run in text:
        return True
    tool = run.split()[0]
    return any(tool in line and re.search(rf"\b{re.escape(name)}\b", line)
               for line in text.splitlines())


def dev_commands(ctx: Context) -> Iterator[Finding]:
    tests = [c for c in facts_values(ctx, "commands")
             if TEST_COMMAND.search(c["name"])]
    if not tests:
        return
    texts = ["\n".join(ctx.doc.lines)]
    for companion in facts_values(ctx, "companion_files"):
        if companion.rsplit("/", 1)[-1].upper().startswith("CONTRIBUTING"):
            path = ctx.repo / companion
            if not inside(ctx.repo, path):
                continue
            try:
                texts.append(path.read_text(
                    encoding="utf-8", errors="replace"))
            except OSError:
                continue
    text = "\n".join(texts)
    if any(_mentions(text, c["run"], c["name"]) for c in tests):
        return
    yield Finding(Level.INFO, 1,
                  f"the test command '{tests[0]['run']}' is not in the README "
                  "or CONTRIBUTING.md",
                  "add a Development or Contributing section that shows how "
                  "to run the tests")


CHECKS = (
    Check("install", install),
    Check("usage", usage),
    Check("code-early", code_early),
    Check("cli-section", cli_section, needs_repo=True),
    Check("placeholder", placeholder),
    Check("fence-lang", fence_lang),
    Check("status-notice", status_notice, needs_repo=True),
    Check("marketing", marketing),
    Check("dev-commands", dev_commands, needs_repo=True),
)
