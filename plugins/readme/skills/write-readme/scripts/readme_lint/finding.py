"""What a check reads (Context), what it reports (Finding), and how it is
registered (Check)."""
from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from readme_lint.document import Document

__all__ = ["Check", "Context", "Finding", "Level", "facts_value",
           "facts_values"]


class Level(StrEnum):
    FAIL = "FAIL"
    WARN = "WARN"
    INFO = "INFO"


@dataclass(frozen=True)
class Finding:
    level: Level
    line: int
    message: str
    fix: str


@dataclass(frozen=True)
class Context:
    doc: Document
    readme: Path
    repo: Path | None
    facts: dict
    strict: bool
    # The --type the user gave: "docs", "collection", or None to infer.
    project_type: str | None = None

    def is_docs_project(self) -> bool:
        """A repo with no manifest is documentation: it installs nothing.
        An explicit --type wins over that inference."""
        if self.project_type is not None:
            return self.project_type == "docs"
        return self.repo is not None and not facts_value(self, "manifests")


@dataclass(frozen=True)
class Check:
    id: str
    run: Callable[[Context], Iterable[Finding]]
    needs_repo: bool = False


def facts_value(ctx: Context, key: str) -> object:
    entry = ctx.facts.get(key)
    return entry.get("value") if isinstance(entry, dict) else None


def facts_values(ctx: Context, key: str) -> list:
    entries = ctx.facts.get(key)
    if not isinstance(entries, list):
        return []
    return [entry["value"] for entry in entries]
