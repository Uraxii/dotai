"""Checks on links: anchors, local files, the license, and where to get help."""
from __future__ import annotations

import os.path
import re
from collections.abc import Iterator
from difflib import SequenceMatcher
from pathlib import Path, PurePath
from urllib.parse import unquote

from readme_lint.finding import (Check, Context, Finding, Level, facts_value,
                                 facts_values)
from readme_lint.structure import is_license, section_key, tagline

__all__ = ["CHECKS", "fragment", "is_local"]

SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
LICENSE_FILE = re.compile(r"^(LICEN[CS]E|COPYING)", re.I)
LINKED_COMPANIONS = ("CONTRIBUTING", "SECURITY", "CODE_OF_CONDUCT")
DESCRIPTION_MIN_RATIO = 0.9
SPDX_ID = re.compile(r"^[A-Za-z0-9.+-]+$")
SPDX_ALIASES = {
    "apache-2.0": ("apache 2.0", "apache license 2.0",
                   "apache license, version 2.0", "apache-2"),
    "gpl-3.0": ("gplv3", "gpl 3", "gnu general public license v3"),
    "gpl-2.0": ("gplv2", "gpl 2", "gnu general public license v2"),
    "bsd-3-clause": ("bsd 3-clause", "bsd-3"),
    "bsd-2-clause": ("bsd 2-clause", "bsd-2"),
    "mpl-2.0": ("mozilla public license 2.0", "mpl 2.0"),
}
HELP_LINK = re.compile(
    r"/issues|/discussions|discord|gitter|slack\.com|matrix\.to|zulip"
    r"|groups\.google|mailing|lists\.|^mailto:", re.I)
HELP_HEADINGS = ("support", "help", "getting-help", "community", "contact",
                 "contributing", "questions")


def is_local(target: str) -> bool:
    return bool(target) and not target.startswith(("#", "//")) \
        and not SCHEME.match(target)


def fragment(target: str) -> str:
    """The anchor a '#...' target names, decoded and lowercased."""
    return unquote(target[1:]).lower()


def _path(target: str) -> str:
    return re.split(r"[#?]", target, maxsplit=1)[0]


def _stem(target: str) -> str:
    return _path(target).rstrip("/").rsplit("/", 1)[-1].split(".")[0].upper()


def anchor(ctx: Context) -> Iterator[Finding]:
    anchors = ctx.doc.anchors()
    for link in ctx.doc.links:
        name = fragment(link.target)
        if link.target.startswith("#") and name and name not in anchors:
            yield Finding(Level.FAIL, link.line,
                          f"link '{link.target}' matches no heading",
                          "point the link at an existing heading's anchor, "
                          "or fix the heading")


def relative_link(ctx: Context) -> Iterator[Finding]:
    root = ctx.repo.resolve()
    for link in ctx.doc.links:
        path = unquote(_path(link.target))
        if not is_local(link.target) or not path:
            continue
        base = root if path.startswith("/") else ctx.readme.resolve().parent
        if _outside_or_exists(root, base / path.lstrip("/")):
            continue
        kind = "image" if link.image else "link"
        yield Finding(Level.FAIL, link.line,
                      f"{kind} target '{link.target}' does not exist",
                      "fix the path (relative to the README), or remove "
                      "the link")


def _outside_or_exists(root: Path, path: Path) -> bool:
    # GitHub resolves '../../issues' to repository pages outside the tree.
    # os.path.exists, not Path.exists: before Python 3.14 a name too long for
    # the OS raises from Path.exists.
    try:
        resolved = path.resolve()
    except (OSError, ValueError):
        return False
    return not resolved.is_relative_to(root) or os.path.exists(resolved)


def _link_to(ctx: Context, repo_path: str) -> str:
    """A link target for a repo-relative path, relative to the README."""
    return PurePath(os.path.relpath(ctx.repo.resolve() / repo_path,
                                    ctx.readme.resolve().parent)).as_posix()


def _license_section(ctx: Context) -> tuple[int, int] | None:
    for heading in ctx.doc.h2s():
        if is_license(heading):
            return heading.line, ctx.doc.section_end(heading)
    return None


def _names_license(text: str, license_id: str) -> bool:
    text = text.lower()
    for part in re.split(r"\s+(?:OR|AND|WITH)\s+|[()]", license_id):
        spdx = part.strip().lower()
        if spdx and spdx not in text and not any(
                alias in text for alias in SPDX_ALIASES.get(spdx, ())):
            return False
    return True


def license_file(ctx: Context) -> Iterator[Finding]:
    section = _license_section(ctx)
    if section is None:
        return
    start, end = section
    links = [link for link in ctx.doc.links if start <= link.line <= end]
    file_fact = facts_value(ctx, "license_file")
    stems = [_stem(link.target) for link in links if is_local(link.target)]
    if file_fact and not any(LICENSE_FILE.match(stem) for stem in stems):
        yield Finding(Level.WARN, start,
                      f"License section does not link {file_fact['path']}",
                      f"link the file: [{file_fact['path']}]"
                      f"({_link_to(ctx, file_fact['path'])})")
    license_id = facts_value(ctx, "license")
    text = "\n".join(t for _, t in ctx.doc.prose_between(start, end))
    if isinstance(license_id, str) and SPDX_ID.match(
            license_id.replace(" ", "")) and not _names_license(text,
                                                                license_id):
        yield Finding(Level.WARN, start,
                      f"License section does not name '{license_id}' from "
                      f"{ctx.facts['license']['source']}",
                      f"name the license as the manifest does: {license_id}")


def license_present(ctx: Context) -> Iterator[Finding]:
    if facts_value(ctx, "license_file") or _license_section(ctx):
        return
    yield Finding(Level.WARN, 1, "no LICENSE file and no License section",
                  "add a LICENSE file, and name it in a '## License' section")


def companion_files(ctx: Context) -> Iterator[Finding]:
    linked = {_stem(link.target) for link in ctx.doc.links
              if not link.target.startswith("#")}
    for companion in facts_values(ctx, "companion_files"):
        stem = _stem(companion)
        if stem in LINKED_COMPANIONS and stem not in linked:
            yield Finding(Level.WARN, 1, f"{companion} is not linked",
                          f"link it from a section: [{companion}]"
                          f"({_link_to(ctx, companion)})")


def _normal(text: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", text.lower()))


def description_match(ctx: Context) -> Iterator[Finding]:
    description = facts_value(ctx, "description")
    found = tagline(ctx)
    if not isinstance(description, str) or not found:
        return
    wanted, actual = _normal(description), _normal(found.text)
    if wanted in actual or SequenceMatcher(
            None, wanted, actual).ratio() >= DESCRIPTION_MIN_RATIO:
        return
    yield Finding(Level.INFO, found.line,
                  "tagline differs from the manifest description "
                  f"'{description}'",
                  f"make them agree; edit {ctx.facts['description']['source']}"
                  " or the tagline")


def help_path(ctx: Context) -> Iterator[Finding]:
    if any(HELP_LINK.search(link.target) for link in ctx.doc.links):
        return
    keys = [section_key(h) for h in ctx.doc.headings]
    if any(key.startswith(HELP_HEADINGS) for key in keys):
        return
    yield Finding(Level.INFO, 1, "no place to ask for help",
                  "link the issue tracker, discussions, or chat, or add a "
                  "Support or Contributing section")


def examples_link(ctx: Context) -> Iterator[Finding]:
    if not (ctx.repo / "examples").is_dir():
        return
    paths = [_path(link.target) for link in ctx.doc.links]
    if any("examples" in Path(path).parts for path in paths):
        return
    yield Finding(Level.INFO, 1, "the examples/ directory is not linked",
                  "link it from Usage: [examples](examples/)")


CHECKS = (
    Check("anchor", anchor),
    Check("relative-link", relative_link, needs_repo=True),
    Check("license-file", license_file, needs_repo=True),
    Check("license-present", license_present, needs_repo=True),
    Check("companion-files", companion_files, needs_repo=True),
    Check("description-match", description_match,
          needs_repo=True),
    Check("help-path", help_path),
    Check("examples-link", examples_link, needs_repo=True),
)
