"""Checks on the title, the intro before the first H2, and the H2 sections."""
from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass

from readme_lint.document import (BADGE, H1, H3, LIST_ITEM, REFERENCE_DEF,
                                  Heading, plain_text, slugify, word_count)
from readme_lint.finding import Check, Context, Finding, Level, facts_value

__all__ = ["API_KEYS", "CHECKS", "INSTALL_KEYS", "IntroBlock", "intro_blocks",
           "section_key", "tagline", "title"]

TAGLINE_MAX_CHARS = 120
INTRO_MAX_WORDS = 120
MIN_STRUCTURE_LINES = 60
MIN_H2_COUNT = 3
ECHO_MAX_EXTRA_WORDS = 3
DEEPEST_USEFUL_HEADING = 4
NAME_NOISE = re.compile(r"[-_\s.]")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9`*\[])")
TITLE_ALIAS = re.compile(r"\(([^()]+)\)\s*$")

INSTALL_KEYS = frozenset({"install", "installation", "installing", "setup",
                          "getting-started", "quick-start", "quickstart"})
API_KEYS = frozenset({"api", "api-reference", "reference", "cli-reference"})
# Canonical H2 order (Standard Readme, L20, and references/section-order.md).
# Unlisted sections are unranked.
SECTION_RANKS: tuple[tuple[str, frozenset[str]], ...] = (
    ("Table of contents", frozenset({"table-of-contents", "contents", "toc"})),
    ("Background", frozenset({"background", "about", "motivation", "why",
                              "features", "overview", "introduction",
                              "demo", "screenshots"})),
    # A Requirements section ranks with Install but does not replace it.
    ("Install", INSTALL_KEYS | {"requirements"}),
    ("Usage", frozenset({"usage", "example", "examples", "how-to-use"})),
    ("FAQ", frozenset({"faq"})),
    ("API", API_KEYS),
    ("Support", frozenset({"support", "getting-help", "contact",
                           "community"})),
    ("Maintainers", frozenset({"maintainer", "maintainers", "authors",
                               "author"})),
    ("Thanks", frozenset({"thanks", "credits", "acknowledgements",
                          "acknowledgments", "related", "prior-art"})),
    ("Contributing", frozenset({"contributing", "contribute",
                                "development"})),
    ("License", frozenset({"license", "licence", "licensing"})),
)
# Standard Readme puts Security right after the TOC; most READMEs do not.
STRICT_SECURITY = ("Security", frozenset({"security"}))


@dataclass(frozen=True)
class IntroBlock:
    kind: str
    line: int
    text: str


def section_key(heading: Heading) -> str:
    return slugify(heading.text).strip("-")


def is_license(heading: Heading) -> bool:
    return section_key(heading).startswith(("license", "licence", "licens"))


def intro_blocks(ctx: Context) -> list[IntroBlock]:
    """Blocks of text between the H1 and the first H2, in order. Blocks with
    no text (badges, images, bare tags, link definitions) are left out."""
    h1s = [h.line for h in ctx.doc.headings if h.level == H1]
    start = h1s[0] + 1 if h1s else 1
    lines = ctx.doc.prose_between(start, ctx.doc.first_h2_line() - 1)
    groups: list[list[tuple[int, str]]] = []
    for number, text in lines:
        if not text.strip() or REFERENCE_DEF.match(text):
            continue
        if groups and groups[-1][-1][0] == number - 1:
            groups[-1].append((number, text))
        else:
            groups.append([(number, text)])
    blocks = [_block(group) for group in groups]
    return [b for b in blocks if b.text]


def _block(group: list[tuple[int, str]]) -> IntroBlock:
    first = group[0][1].lstrip()
    if first.startswith(">"):
        kind = "quote"
    elif LIST_ITEM.match(group[0][1]):
        kind = "list"
    elif first.startswith("|"):
        kind = "table"
    else:
        kind = "paragraph"
    raw = " ".join(re.sub(r"^\s*>\s?", "", text) for _, text in group)
    return IntroBlock(kind, group[0][0], plain_text(raw))


def tagline(ctx: Context) -> IntroBlock | None:
    blocks = intro_blocks(ctx)
    if not blocks or blocks[0].kind in ("list", "table"):
        return None
    return blocks[0]


def title(ctx: Context) -> Heading | None:
    """The H1, or else a title block: an image with alt text, not a badge,
    before the first heading. The alt text is the title."""
    h1s = [h for h in ctx.doc.headings if h.level == H1]
    if h1s:
        return h1s[0]
    first = ctx.doc.headings[0].line if ctx.doc.headings \
        else len(ctx.doc.lines) + 1
    for link in ctx.doc.links:
        alt = link.text.strip()
        if link.image and link.line < first and alt \
                and not BADGE.search(link.target):
            return Heading(H1, alt, link.line, slugify(alt), link.line)
    return None


def one_h1(ctx: Context) -> Iterator[Finding]:
    fix = "keep one '# Name' title as the first heading; make others '##'"
    headings = ctx.doc.headings
    h1s = [h for h in headings if h.level == H1]
    if not h1s:
        if title(ctx) is None:
            yield Finding(Level.FAIL, 1, "no H1 title", fix)
    elif headings[0].level != H1:
        yield Finding(Level.FAIL, headings[0].line,
                      "the first heading is not the H1 title", fix)
    for extra in h1s[1:]:
        yield Finding(Level.FAIL, extra.line,
                      f"second H1 '{extra.text}'", fix)


def _squash(name: str) -> str:
    return NAME_NOISE.sub("", name.lower())


def title_name(ctx: Context) -> Iterator[Finding]:
    heading = title(ctx)
    name = facts_value(ctx, "name")
    if heading is None or not isinstance(name, str):
        return
    # A nested README is titled after its own folder, not the repository.
    names = {_squash(name), _squash(name.rsplit("/", 1)[-1]),
             _squash(ctx.repo.resolve().name),
             _squash(ctx.readme.resolve().parent.name)}
    text = heading.text
    alias = TITLE_ALIAS.search(text)
    if _squash(text) in names or (alias and _squash(alias.group(1)) in names):
        return
    yield Finding(Level.WARN, heading.line,
                  f"title '{text}' does not match the project name '{name}'",
                  f"use '# {name}', or end the title with '({name})'")


def tagline_present(ctx: Context) -> Iterator[Finding]:
    blocks = intro_blocks(ctx)
    line = blocks[0].line if blocks else 1
    fix = ("add one plain sentence under the title that says what the "
           "project is")
    if not blocks:
        yield Finding(Level.FAIL, line,
                      "no paragraph before the first H2 says what this is",
                      fix)
    elif blocks[0].kind in ("list", "table"):
        yield Finding(Level.FAIL, line,
                      f"the intro starts with a {blocks[0].kind}, "
                      "not a paragraph", fix)


def tagline_length(ctx: Context) -> Iterator[Finding]:
    """Default: the first sentence. Strict: the whole first paragraph."""
    found = tagline(ctx)
    if not found:
        return
    text = found.text if ctx.strict else SENTENCE_END.split(found.text)[0]
    if len(text) >= TAGLINE_MAX_CHARS:
        level = Level.FAIL if ctx.strict else Level.WARN
        part = "tagline" if ctx.strict else "first sentence of the tagline"
        yield Finding(level, found.line,
                      f"{part} is {len(text)} characters "
                      f"(limit {TAGLINE_MAX_CHARS - 1})",
                      f"say what the project is in one sentence under "
                      f"{TAGLINE_MAX_CHARS} characters; move detail to the "
                      "next paragraph")


def tagline_quote(ctx: Context) -> Iterator[Finding]:
    found = tagline(ctx)
    if found and found.kind == "quote":
        yield Finding(Level.WARN if ctx.strict else Level.INFO, found.line,
                      "tagline is a '>' blockquote",
                      "remove the '>' and write the tagline as plain text")


def _words(text: str) -> set[str]:
    return {w.lower() for w in re.findall(r"[^\W_]+", text)}


def tagline_echo(ctx: Context) -> Iterator[Finding]:
    found, heading = tagline(ctx), title(ctx)
    if not found or not heading:
        return
    name, words = _words(heading.text), _words(found.text)
    if name <= words and len(words - name) <= ECHO_MAX_EXTRA_WORDS:
        yield Finding(Level.INFO, found.line,
                      "tagline only restates the title",
                      "say what the project does and how it differs")


def _starts_at_h3(ctx: Context) -> Heading | None:
    """The first H3, when the file has H3s but no H2."""
    if ctx.doc.h2s():
        return None
    return next((h for h in ctx.doc.headings if h.level == H3), None)


def intro_length(ctx: Context) -> Iterator[Finding]:
    if _starts_at_h3(ctx):
        return
    blocks = [b for b in intro_blocks(ctx) if b.kind != "list"]
    words = sum(word_count(b.text) for b in blocks)
    if words > INTRO_MAX_WORDS:
        yield Finding(Level.WARN, blocks[0].line,
                      f"intro before the first H2 is {words} words "
                      f"(limit {INTRO_MAX_WORDS})",
                      "keep the tagline and one short paragraph; move the "
                      "rest into a section")


def _ranks(ctx: Context) -> list[tuple[str, frozenset[str]]]:
    if not ctx.strict:
        return list(SECTION_RANKS)
    return [SECTION_RANKS[0], STRICT_SECURITY, *SECTION_RANKS[1:]]


def section_order(ctx: Context) -> Iterator[Finding]:
    ranks = _ranks(ctx)
    highest: tuple[int, str] | None = None
    for heading in ctx.doc.h2s():
        key = section_key(heading)
        rank = next((i for i, (_, keys) in enumerate(ranks) if key in keys),
                    None)
        if rank is None:
            continue
        if highest and rank < highest[0]:
            yield Finding(Level.FAIL if ctx.strict else Level.WARN,
                          heading.line,
                          f"'{heading.text}' comes after '{highest[1]}'",
                          f"move '{heading.text}' before '{highest[1]}' "
                          "(order: " + ", ".join(n for n, _ in ranks) + ")")
        elif not highest or rank > highest[0]:
            highest = (rank, heading.text)


def license_last(ctx: Context) -> Iterator[Finding]:
    h2s = ctx.doc.h2s()
    for heading in h2s[:-1]:
        if is_license(heading):
            yield Finding(Level.FAIL, heading.line,
                          "License is not the last H2",
                          "move the License section to the end")


def empty_section(ctx: Context) -> Iterator[Finding]:
    for heading in ctx.doc.h2s():
        end = ctx.doc.section_end(heading)
        has_text = any(t.strip() for _, t in
                       ctx.doc.prose_between(heading.line + 1, end))
        has_code = ctx.doc.fences_between(heading.line, end) or any(
            heading.line < n <= end for n in ctx.doc.indented_code)
        if not has_text and not has_code:
            yield Finding(Level.FAIL, heading.line,
                          f"section '{heading.text}' is empty",
                          "write the section, or delete the heading")


def min_structure(ctx: Context) -> Iterator[Finding]:
    first_h3 = _starts_at_h3(ctx)
    if first_h3:
        yield Finding(Level.WARN, first_h3.line,
                      "sections start at H3; promote them one level",
                      "make each '###' section a '##' section")
        return
    count = len(ctx.doc.h2s())
    if len(ctx.doc.lines) > MIN_STRUCTURE_LINES and count < MIN_H2_COUNT:
        yield Finding(Level.WARN, 1,
                      f"{len(ctx.doc.lines)} lines but only {count} H2 "
                      "sections",
                      f"split the text into at least {MIN_H2_COUNT} H2 "
                      "sections (Install, Usage, License)")


def heading_depth(ctx: Context) -> Iterator[Finding]:
    deep = [h for h in ctx.doc.headings if h.level > DEEPEST_USEFUL_HEADING]
    if deep:
        first = deep[0]
        count = (f"{len(deep)} headings" if len(deep) > 1 else "1 heading")
        yield Finding(Level.INFO, first.line,
                      f"{count} deeper than H{DEEPEST_USEFUL_HEADING}; the "
                      f"first is H{first.level} '{first.text}'",
                      f"flatten them to H{DEEPEST_USEFUL_HEADING} or less, or "
                      "move the detail to docs/")


CHECKS = (
    Check("one-h1", one_h1),
    Check("title-name", title_name, needs_repo=True),
    Check("tagline", tagline_present),
    Check("tagline-length", tagline_length),
    Check("tagline-quote", tagline_quote),
    Check("tagline-echo", tagline_echo),
    Check("intro-length", intro_length),
    Check("section-order", section_order),
    Check("license-last", license_last),
    Check("empty-section", empty_section),
    Check("min-structure", min_structure),
    Check("heading-depth", heading_depth),
)
