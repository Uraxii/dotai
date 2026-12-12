"""README lint checks. One module per check group; lint() runs them all."""
from __future__ import annotations

from pathlib import Path

from readme_lint import content, links, structure, visuals
from readme_lint.document import parse
from readme_lint.finding import Check, Context, Finding

__all__ = ["CHECKS", "CHECK_IDS", "lint", "ref"]

CHECKS: tuple[Check, ...] = (structure.CHECKS + content.CHECKS
                             + links.CHECKS + visuals.CHECKS)
CHECK_IDS = frozenset(check.id for check in CHECKS)

# Each reference file has a heading named after each of its check ids.
REFERENCE_FILES = {
    "section-order.md": (
        "one-h1", "title-name", "tagline", "tagline-length", "tagline-quote",
        "tagline-echo", "description-match", "intro-length", "status-notice",
        "section-order", "empty-section", "min-structure", "heading-depth",
        "toc", "install", "usage", "help-path", "companion-files",
        "license-last", "license-present", "license-file"),
    "principles.md": ("code-early", "placeholder", "fence-lang", "marketing",
                      "examples-link", "anchor", "relative-link"),
    "visuals.md": ("alt-text", "badge-count", "badge-place"),
    "project-types.md": ("cli-section",),
    "content-split.md": ("split-suggest", "dev-commands"),
}
REFERENCES: dict[str, str] = {}
for _name, _ids in REFERENCE_FILES.items():
    REFERENCES.update((i, f"references/{_name}#{i}") for i in _ids)
if REFERENCES.keys() != CHECK_IDS:
    raise RuntimeError("each check id needs exactly one reference: "
                       f"{sorted(REFERENCES.keys() ^ CHECK_IDS)}")


def ref(check: Check) -> str:
    return REFERENCES[check.id]


def lint(text: str, readme: Path, repo: Path | None, facts: dict,
         strict: bool, disabled: frozenset[str],
         project_type: str | None = None) -> list[tuple[Check, Finding]]:
    """Every finding, ordered by line and then by check."""
    ctx = Context(parse(text), readme, repo, facts, strict, project_type)
    found: list[tuple[Check, Finding]] = []
    for check in CHECKS:
        if check.id in disabled or (check.needs_repo and repo is None):
            continue
        found += [(check, finding) for finding in check.run(ctx)]
    order = {check.id: i for i, check in enumerate(CHECKS)}
    return sorted(found, key=lambda pair: (pair[1].line, order[pair[0].id]))
