"""Markdown content for steps. Cards read the text; the validator checks that
each file and heading exists."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, replace
from pathlib import Path

MAX_SECTION_LINES = 150   # a longer section is cut on the card
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_FENCE = re.compile(r"^\s*(```|~~~)")


@dataclass(frozen=True)
class Doc:
    """A markdown file, or one section of it. `path` is relative to the skill root."""
    path: str
    heading: str | None = None

    def section(self, heading: str) -> Doc:
        return replace(self, heading=heading)

    @property
    def label(self) -> str:
        return f"{self.path} > {self.heading}" if self.heading else self.path


class DocError(LookupError):
    """A Doc names a file or heading that does not exist."""


@dataclass(frozen=True)
class Section:
    heading: str | None
    text: str
    sha: str          # of the text; stored with an answer; a change only warns


def _headings(lines: list[str]) -> list[tuple[int, int, str]]:
    """(line index, level, text) of each ATX heading outside fenced code."""
    found, fenced = [], False
    for index, line in enumerate(lines):
        if _FENCE.match(line):
            fenced = not fenced
        match = None if fenced else _HEADING.match(line)
        if match:
            found.append((index, len(match.group(1)), match.group(2)))
    return found


def headings(path: Path) -> list[tuple[int, str]]:
    """(level, text) of every heading in the file, in order."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [(level, text) for _, level, text in _headings(lines)]


def load(doc: Doc, skill_root: Path) -> Section:
    """A section runs from its heading to the next heading of the same or a
    higher level. A Doc without a heading is the whole file."""
    file = skill_root / doc.path
    if not file.is_file():
        raise DocError(f"{doc.path}: no such file in the skill")
    lines = file.read_text(encoding="utf-8").splitlines()
    if doc.heading is not None:
        marks = _headings(lines)
        start = next((m for m in marks if m[2] == doc.heading), None)
        if start is None:
            raise DocError(f"{doc.path}: no heading `{doc.heading}`")
        later = [index for index, level, _ in marks if index > start[0] and level <= start[1]]
        lines = lines[start[0] + 1:later[0] if later else len(lines)]
    text = "\n".join(lines).strip()
    return Section(doc.heading, text, hashlib.sha256(text.encode()).hexdigest()[:16])
