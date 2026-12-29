"""Checks on images, badges, and navigation in long files."""
from __future__ import annotations

import re
from collections.abc import Iterator
from urllib.parse import urlsplit

from readme_lint.document import BADGE, LIST_ITEM, Link
from readme_lint.finding import Check, Context, Finding, Level, facts_value
from readme_lint.links import fragment, is_local
from readme_lint.structure import API_KEYS, INSTALL_KEYS, section_key

__all__ = ["CHECKS"]

GENERIC_ALT = frozenset({"image", "img", "screenshot", "screen shot",
                         "picture", "photo", "alt", "alt text", "untitled",
                         "gif", "png"})
MAX_BADGES = 6
TOC_LINES = 350
TOC_H2S = 10
STRICT_TOC_LINES = 100
TOC_KEYS = frozenset({"table-of-contents", "contents", "toc"})
TOC_MIN_LINKS = 3
SPLIT_LINES = 500
SPLIT_H2S = 20
API_MAX_LINES = 300
DOC_LINK = re.compile(r"(?:^|/)docs?/|/wiki|readthedocs|://docs\.|\.md$",
                      re.I)
SCP_REMOTE = re.compile(r"^[\w.-]+@([^:/]+):(.+)$")


def _badges(ctx: Context) -> list[Link]:
    return [link for link in ctx.doc.links
            if link.image and BADGE.search(link.target)]


def alt_text(ctx: Context) -> Iterator[Finding]:
    for link in ctx.doc.links:
        if not link.image or BADGE.search(link.target):
            continue
        alt = link.text.strip()
        if not alt:
            yield Finding(Level.FAIL, link.line,
                          f"image '{link.target}' has no alt text",
                          "describe what the image shows: ![CLI listing "
                          "three tasks](demo.png)")
        elif alt.lower() in GENERIC_ALT:
            yield Finding(Level.WARN, link.line,
                          f"image '{link.target}' has generic alt text "
                          f"'{alt}'",
                          "describe what the image shows")


def badge_count(ctx: Context) -> Iterator[Finding]:
    badges = _badges(ctx)
    if len(badges) > MAX_BADGES:
        yield Finding(Level.WARN, badges[0].line,
                      f"{len(badges)} badges (limit {MAX_BADGES})",
                      "keep badges that carry status: version, CI, "
                      "coverage, license")


def _install_first_lines(ctx: Context) -> set[int]:
    """The first content line of each Install section: a package badge
    there shows the version the command installs."""
    firsts: set[int] = set()
    for heading in ctx.doc.headings:
        if heading.level > 1 and section_key(heading) in INSTALL_KEYS:
            end = ctx.doc.section_end(heading)
            text = [n for n, t in ctx.doc.prose_between(heading.end + 1, end)
                    if t.strip()]
            firsts.update(text[:1])
    return firsts


def badge_place(ctx: Context) -> Iterator[Finding]:
    first_h2 = ctx.doc.first_h2_line()
    allowed = _install_first_lines(ctx)
    lines = sorted({b.line for b in _badges(ctx)
                    if b.line > first_h2 and b.line not in allowed})
    for line in lines:
        yield Finding(Level.WARN, line, "badge after the first H2",
                      "move badges to the header, under the title")


def _toc_anchors(ctx: Context) -> tuple[int, set[str]] | None:
    """The TOC's first line and the anchors it links, if the file has one."""
    for heading in ctx.doc.h2s():
        if section_key(heading) in TOC_KEYS:
            end = ctx.doc.section_end(heading)
            return heading.line, {fragment(link.target)
                                  for link in ctx.doc.links
                                  if heading.line <= link.line <= end
                                  and link.target.startswith("#")}
    run: list[int] = []
    for number, text in ctx.doc.prose:
        if LIST_ITEM.match(text.lstrip()) and "](#" in text:
            run = run + [number] if run and run[-1] == number - 1 else [number]
            if len(run) >= TOC_MIN_LINKS:
                return run[0], _run_anchors(ctx, run[0])
    return None


def _run_anchors(ctx: Context, start: int) -> set[str]:
    anchors: set[str] = set()
    number = start
    lines = {n for n, _ in ctx.doc.prose}
    while number in lines and "](#" in ctx.doc.lines[number - 1]:
        anchors.update(fragment(link.target) for link in ctx.doc.links
                       if link.line == number and link.target.startswith("#"))
        number += 1
    return anchors


def toc(ctx: Context) -> Iterator[Finding]:
    found = _toc_anchors(ctx)
    lines, h2s = len(ctx.doc.lines), ctx.doc.h2s()
    if ctx.strict:
        needed = lines > STRICT_TOC_LINES
        rule = f"over {STRICT_TOC_LINES} lines"
    else:
        needed = lines >= TOC_LINES or len(h2s) >= TOC_H2S
        rule = f"{TOC_LINES} lines or {TOC_H2S} H2s"
    if found is None:
        if needed:
            yield Finding(Level.WARN, 1,
                          f"no table of contents ({lines} lines, "
                          f"{len(h2s)} H2s; rule: {rule})",
                          "add a list of links to each H2 after the intro")
        return
    start, anchors = found
    missing = [h.text for h in h2s if h.line > start and h.slug not in anchors
               and section_key(h) not in TOC_KEYS]
    if missing:
        yield Finding(Level.WARN, start,
                      "table of contents misses: " + ", ".join(missing),
                      "add a link to each H2 to the table of contents")


def _web_prefix(url: str) -> str:
    """host/path of a URL or an scp-style git remote, lowercased, without the
    scheme, the user, or a .git suffix. "" for a URL urlsplit rejects."""
    scp = SCP_REMOTE.match(url)
    if scp:
        host, path = scp.group(1), scp.group(2)
    else:
        try:
            parts = urlsplit(url)
            host, path = parts.hostname or "", parts.path
        except ValueError:
            return ""
    path = re.sub(r"\.git$", "", path.strip("/"))
    return f"{host}/{path}".lower().rstrip("/")


def _own_prefixes(ctx: Context) -> list[str]:
    """Where the project's own docs live online: its repository and the host
    of its homepage."""
    prefixes = []
    for key in ("repository", "homepage"):
        value = facts_value(ctx, key)
        if isinstance(value, str) and value:
            prefix = _web_prefix(value)
            prefixes.append(prefix.split("/", 1)[0] if key == "homepage"
                            else prefix)
    return [p for p in prefixes if p.strip("/")]


def _is_own_doc(target: str, prefixes: list[str]) -> bool:
    if not DOC_LINK.search(target):
        return False
    if is_local(target):
        return "readme" not in target.lower()
    link = _web_prefix(target)
    return any(link == p or link.startswith(p + "/")
               or link.split("/", 1)[0].endswith("." + p) for p in prefixes)


def split_suggest(ctx: Context) -> Iterator[Finding]:
    lines, h2s = len(ctx.doc.lines), len(ctx.doc.h2s())
    prefixes = _own_prefixes(ctx)
    doc_links = [link for link in ctx.doc.links if not link.image
                 and _is_own_doc(link.target, prefixes)]
    if (lines > SPLIT_LINES and not doc_links) or h2s > SPLIT_H2S:
        yield Finding(Level.INFO, 1,
                      f"{lines} lines and {h2s} H2s in one file",
                      "move reference material to docs/ and link it; keep "
                      "the README as the entry point")
    for heading in ctx.doc.h2s():
        length = ctx.doc.section_end(heading) - heading.line
        if section_key(heading) in API_KEYS and length > API_MAX_LINES:
            yield Finding(Level.INFO, heading.line,
                          f"the API section is {length} lines "
                          f"(limit {API_MAX_LINES})",
                          "move the API reference to docs/api.md and link "
                          "it from a short API section")


CHECKS = (
    Check("alt-text", alt_text),
    Check("badge-count", badge_count),
    Check("badge-place", badge_place),
    Check("toc", toc),
    Check("split-suggest", split_suggest),
)
