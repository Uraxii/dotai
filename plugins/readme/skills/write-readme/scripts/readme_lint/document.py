"""A README parsed into the parts the checks read: headings, code blocks,
links, and prose lines. Line numbers count from 1.

shortcut: regex parsing of the shapes READMEs use, with no nested-container
or lazy-continuation rules; move to a CommonMark parser if a check needs them.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

__all__ = ["BADGE", "Document", "Fence", "Heading", "Link", "parse",
           "plain_text", "slugify", "word_count"]

# A backtick fence has no backtick in its info string (CommonMark 4.5).
FENCE_OPEN = re.compile(r"^( *)(`{3,}(?=[^`]*$)|~{3,})\s*([^`\s]*)")
FENCE_MAX_INDENT = 3
ATX = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$")
SETEXT = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")
# A heading tag pair inside one paragraph: the match stops at a blank line.
HTML_HEADING = re.compile(
    r"<h([1-6])\b[^>]*>((?:(?!\n[ \t]*\n).)*?)</h\1\s*>", re.I | re.S)
HTML_ID = re.compile(r"<[a-z][^>]*\b(?:id|name)\s*=\s*[\"']([^\"']+)[\"']",
                     re.I)
INLINE_CODE = re.compile(r"(`+)(.+?)\1", re.S)
HTML_CODE = re.compile(r"<code\b[^>]*>(.*?)</code\s*>", re.I | re.S)
BLANK_LINE = re.compile(r"(\n[ \t]*\n)")
# A target can hold one level of balanced parentheses: docs/a_(b).md.
INLINE_LINK = re.compile(
    r"(!?)\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\(\s*"
    r"<?((?:[^\s()<>]|\([^\s()<>]*\))*)>?"
    r"(?:\s+[\"'(][^)]*[\"')])?\s*\)")
REFERENCE_LINK = re.compile(r"(!?)\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\[([^\]]*)\]")
REFERENCE_DEF = re.compile(r"^ {0,3}\[([^\]]+)\]:\s*<?(\S+?)>?(?:\s+.*)?$")
HTML_IMG = re.compile(r"<img\b([^>]*)>", re.I)
HTML_A = re.compile(r"<a\b[^>]*\bhref\s*=\s*[\"']([^\"']*)[\"']", re.I)
HTML_ATTR = r"\b{}\s*=\s*(?:\"([^\"]*)\"|'([^']*)')"
HTML_TAG = re.compile(r"</?[A-Za-z][^>]*>")
COMMENT_OPEN, COMMENT_CLOSE = "<!--", "-->"
INDENTED_CODE = re.compile(r"^(?: {4}|\t)\s*\S")
LIST_ITEM = re.compile(r"^ {0,3}(?:[-*+]|\d{1,9}[.)])(?:\s|$)")
LIST_CONTENT = re.compile(r"^ *(?:[-*+]|\d{1,9}[.)])(?: +|$)")
# Underscores inside a word, as in my_func, are text, not emphasis.
EMPHASIS = re.compile(r"[*~]+|(?<!\w)_+|_+(?!\w)")
WORD = re.compile(r"[^\W_][\w'’.-]*")
SLUG_DROP = re.compile(r"[^\w\- ]")
BADGE = re.compile(r"shields\.io|badgen|badge|codecov\.io|coveralls\.io"
                   r"|travis-ci", re.I)
HTML_BLOCK_TAG = re.compile(r"^\s*</?[A-Za-z]")
H1, H2, H3 = 1, 2, 3


@dataclass(frozen=True)
class Heading:
    level: int
    text: str
    line: int
    slug: str
    end: int


@dataclass(frozen=True)
class Fence:
    start: int
    end: int
    lang: str
    body: str


@dataclass(frozen=True)
class Link:
    """target is the raw text: decode it only to compare, never to print."""
    target: str
    text: str
    line: int
    image: bool


@dataclass(frozen=True)
class Document:
    lines: tuple[str, ...]
    headings: tuple[Heading, ...]
    fences: tuple[Fence, ...]
    indented_code: tuple[int, ...]
    links: tuple[Link, ...]
    prose: tuple[tuple[int, str], ...]
    html_ids: frozenset[str]

    def h2s(self) -> list[Heading]:
        return [h for h in self.headings if h.level == H2]

    def first_h2_line(self) -> int:
        h2s = self.h2s()
        return h2s[0].line if h2s else len(self.lines) + 1

    def section_end(self, heading: Heading) -> int:
        """The last line of the heading's section, subsections included."""
        later = [h.line for h in self.headings
                 if h.line > heading.line and h.level <= heading.level]
        return (min(later) - 1) if later else len(self.lines)

    def prose_between(self, start: int, end: int) -> list[tuple[int, str]]:
        return [(n, text) for n, text in self.prose if start <= n <= end]

    def fences_between(self, start: int, end: int) -> list[Fence]:
        return [f for f in self.fences if start <= f.start <= end]

    def anchors(self) -> set[str]:
        return {h.slug for h in self.headings} | self.html_ids


def slugify(text: str) -> str:
    """GitHub's heading anchor, without the duplicate suffix."""
    return SLUG_DROP.sub("", plain_text(text).lower()).replace(" ", "-")


def plain_text(markdown: str) -> str:
    """Rendered text: images and tags dropped, links reduced to their text."""
    # Code spans and <code> tags become \0N\0 markers, so emphasis, link,
    # and tag rules skip them.
    spans: list[str] = []

    def hold(code: str) -> str:
        spans.append(code)
        return f"\0{len(spans) - 1}\0"

    text = INLINE_CODE.sub(lambda m: hold(m.group(2)),
                           markdown.replace("\0", ""))
    text = HTML_CODE.sub(lambda m: hold(m.group(1)), text)
    previous = None
    while previous != text:
        previous = text
        text = INLINE_LINK.sub(lambda m: "" if m.group(1) else m.group(2),
                               text)
        text = REFERENCE_LINK.sub(
            lambda m: "" if m.group(1) else m.group(2), text)
    text = EMPHASIS.sub("", HTML_TAG.sub("", text))
    return re.sub(r"\0(\d+)\0", lambda m: spans[int(m.group(1))],
                  text).strip()


def word_count(markdown: str) -> int:
    return len(WORD.findall(plain_text(markdown)))


def parse(text: str) -> Document:
    lines = tuple(text.splitlines())
    fences, fenced = _fences(lines)
    hidden = fenced | _comment_lines(lines, fenced)
    headings = _headings(lines, hidden)
    skip = hidden | _setext_marks(lines, headings)
    for heading in headings:
        skip.update(range(heading.line, heading.end + 1))
    indented_starts, indented = _indented_code(lines, skip)
    skip |= indented
    prose = tuple((n, lines[n - 1]) for n in range(1, len(lines) + 1)
                  if n not in skip)
    html_ids: set[str] = set()
    for _, line in prose:
        html_ids.update(m.group(1).lower() for m in HTML_ID.finditer(line))
    return Document(lines=lines, headings=headings, fences=fences,
                    indented_code=indented_starts, links=_links(prose),
                    prose=prose, html_ids=frozenset(html_ids))


def _setext_marks(lines: tuple[str, ...],
                  headings: tuple[Heading, ...]) -> set[int]:
    marks: set[int] = set()
    for heading in headings:
        below = heading.line + 1
        if below <= len(lines) and SETEXT.match(lines[below - 1]) \
                and not ATX.match(lines[heading.line - 1]):
            marks.add(below)
    return marks


def _fences(lines: tuple[str, ...]) -> tuple[tuple[Fence, ...], set[int]]:
    fences: list[Fence] = []
    covered: set[int] = set()
    number = 1
    list_indent = None
    while number <= len(lines):
        line = lines[number - 1]
        list_indent = _list_indent(line, list_indent)
        max_indent = FENCE_MAX_INDENT + (list_indent or 0)
        opened = FENCE_OPEN.match(line)
        if not opened or len(opened.group(1)) > max_indent:
            number += 1
            continue
        marker = opened.group(2)
        close = re.compile(rf"^ {{0,{max_indent}}}"
                           rf"{marker[0]}{{{len(marker)},}}\s*$")
        end = next((n for n in range(number + 1, len(lines) + 1)
                    if close.match(lines[n - 1])), len(lines))
        body = "\n".join(lines[number:end - 1])
        fences.append(Fence(number, end, opened.group(3), body))
        covered.update(range(number, end + 1))
        number = end + 1
    return tuple(fences), covered


def _list_indent(line: str, current: int | None) -> int | None:
    """The content indent of the list the line is in, or None outside lists.
    A line at the left margin that is not a list item ends the list."""
    item = LIST_CONTENT.match(line)
    if item and (current is not None or LIST_ITEM.match(line)):
        return len(item.group(0))
    if line.strip() and not line[0].isspace():
        return None
    return current


def _comment_lines(lines: tuple[str, ...], fenced: set[int]) -> set[int]:
    """Lines of HTML comments that start a line."""
    hidden: set[int] = set()
    inside = False
    for number, line in enumerate(lines, 1):
        if number in fenced:
            continue
        if line.lstrip().startswith(COMMENT_OPEN):
            hidden.add(number)
            inside = COMMENT_CLOSE not in line.split(COMMENT_OPEN, 1)[1]
        elif inside:
            hidden.add(number)
            inside = COMMENT_CLOSE not in line
    return hidden


def _headings(lines: tuple[str, ...],
              hidden: set[int]) -> tuple[Heading, ...]:
    found: list[tuple[int, str, int, int]] = []
    for number, line in enumerate(lines, 1):
        if number in hidden or INDENTED_CODE.match(line):
            continue
        atx = ATX.match(line)
        if atx:
            found.append((len(atx.group(1)), atx.group(2) or "", number,
                          number))
        elif _is_setext_title(lines, number, hidden):
            level = H1 if lines[number].strip().startswith("=") else H2
            found.append((level, line.strip(), number, number))
    found += _html_headings(lines, hidden)
    return tuple(_with_slugs(sorted(found, key=lambda h: h[2])))


def _html_headings(lines: tuple[str, ...],
                   hidden: set[int]) -> list[tuple[int, str, int, int]]:
    """<h1>..</h1> headings, which can span lines, at their first line."""
    text = "\n".join("" if n in hidden else line
                     for n, line in enumerate(lines, 1))
    # Tags inside inline code are text: search a copy with code blanked.
    # A code span can cross a line break, but not a blank line.
    searched = "".join(part if BLANK_LINE.fullmatch(part) else
                       _blank_code(part) for part in BLANK_LINE.split(text))
    html_block = _html_block_lines(lines, hidden)
    found: list[tuple[int, str, int, int]] = []
    for html in HTML_HEADING.finditer(searched):
        number = text.count("\n", 0, html.start()) + 1
        if not INDENTED_CODE.match(lines[number - 1]) or number in html_block:
            end = number + html.group(0).count("\n")
            inner = text[html.start(2):html.end(2)]
            found.append((int(html.group(1)), " ".join(inner.split()),
                          number, end))
    return found


def _blank_code(text: str) -> str:
    """The text with each inline code span blanked, at the same length and
    with the same line breaks."""
    return INLINE_CODE.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


def _html_block_lines(lines: tuple[str, ...], skip: set[int]) -> set[int]:
    """Lines inside an HTML block: one that opens with a tag at 0-3 spaces of
    indent and runs to the next blank line. An indented tag line in it, as in
    a centered <div> header, is HTML, not code."""
    inside: set[int] = set()
    is_open = False
    for number, line in enumerate(lines, 1):
        if number in skip or not line.strip():
            is_open = False
        elif is_open or (HTML_BLOCK_TAG.match(line)
                         and not INDENTED_CODE.match(line)):
            is_open = True
            inside.add(number)
    return inside


def _is_setext_title(lines: tuple[str, ...], number: int,
                     hidden: set[int]) -> bool:
    line = lines[number - 1]
    if number >= len(lines) or number + 1 in hidden or not line.strip():
        return False
    if not SETEXT.match(lines[number]) or SETEXT.match(line):
        return False
    stripped = line.lstrip()
    return not (stripped.startswith(("<", ">", "|", "!["))
                or LIST_ITEM.match(line))


def _with_slugs(found: list[tuple[int, str, int, int]]) -> list[Heading]:
    seen: dict[str, int] = {}
    headings: list[Heading] = []
    for level, text, number, end in found:
        base = slugify(text)
        count = seen.get(base, 0)
        seen[base] = count + 1
        slug = f"{base}-{count}" if count else base
        headings.append(Heading(level, plain_text(text), number, slug, end))
    return headings


def _indented_code(lines: tuple[str, ...],
                   skip: set[int]) -> tuple[tuple[int, ...], set[int]]:
    """Indented code blocks outside lists: their first lines, and all lines."""
    starts: list[int] = []
    covered: set[int] = set()
    html_block = _html_block_lines(lines, skip)
    in_list = in_code = False
    previous_blank = True
    for number, line in enumerate(lines, 1):
        blank = not line.strip()
        if number in skip:
            in_code, previous_blank = False, blank
            continue
        if LIST_ITEM.match(line):
            in_list = True
        elif not blank and not line[0].isspace():
            in_list = False
        if INDENTED_CODE.match(line) and not in_list \
                and number not in html_block and (in_code or previous_blank):
            if not in_code:
                starts.append(number)
            in_code = True
            covered.add(number)
        elif not blank:
            in_code = False
        previous_blank = blank
    return tuple(starts), covered


def _links(prose: tuple[tuple[int, str], ...]) -> tuple[Link, ...]:
    definitions: dict[str, str] = {}
    for _, line in prose:
        defined = REFERENCE_DEF.match(line)
        if defined:
            definitions[defined.group(1).lower()] = defined.group(2)
    links: list[Link] = []
    for number, line in prose:
        code_free = INLINE_CODE.sub("", line)
        links += _line_links(number, code_free, definitions)
    return tuple(dict.fromkeys(links))


def _line_links(number: int, line: str,
                definitions: dict[str, str]) -> list[Link]:
    links = _markdown_links(number, line, definitions)
    for m in HTML_IMG.finditer(line):
        src, alt = _attr(m.group(1), "src"), _attr(m.group(1), "alt")
        links.append(Link(src or "", alt or "", number, True))
    for m in HTML_A.finditer(line):
        links.append(Link(m.group(1), "", number, False))
    return links


def _markdown_links(number: int, text: str,
                    definitions: dict[str, str]) -> list[Link]:
    """Inline and reference links, and the images nested in their text."""
    links: list[Link] = []
    for m in INLINE_LINK.finditer(text):
        links.append(Link(m.group(3), m.group(2), number,
                          bool(m.group(1))))
        links += _markdown_links(number, m.group(2), definitions)
    for m in REFERENCE_LINK.finditer(text):
        target = definitions.get((m.group(3) or m.group(2)).lower())
        if target is not None:
            links.append(Link(target, m.group(2), number,
                              bool(m.group(1))))
        links += _markdown_links(number, m.group(2), definitions)
    return links


def _attr(attributes: str, name: str) -> str | None:
    found = re.search(HTML_ATTR.format(name), attributes, re.I)
    if not found:
        return None
    return found.group(1) if found.group(1) is not None else found.group(2)
