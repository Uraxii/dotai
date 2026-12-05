#!/usr/bin/env python3
"""Copy Matt Pocock's skills into plugins/mpocock from an upstream checkout.

Every skill in the engineering, productivity and misc buckets is copied
with its reference files. The in-progress (beta) and deprecated buckets are
skipped. Each SKILL.md keeps its upstream frontmatter and gains the dotai
fields: compatibility (from COMPATIBILITY below), license, and metadata with
version, author, homepage, and a source URL pinned to the upstream commit.
Upstream's agents/openai.yaml is not copied; disable-model-invocation in
SKILL.md already carries the same policy.

The checkout must be a clean git work tree; only tracked files are copied.
Every skill is checked before any file is written, so a failed sync leaves
plugins/mpocock untouched.

Skills in KEEP_LOCAL are dotai rewrites and are left alone. LOCAL_EDITS
replaces upstream text that dotai changes on purpose; the sync stops if the
upstream text has moved, so review the edit and update it.

Usage:

    git clone https://github.com/mattpocock/skills /tmp/mattpocock-skills
    scripts/sync-mpocock-upstream.py /tmp/mattpocock-skills

Rerun it after an upstream change and review the diff. A sync keeps each
skill's metadata.version; bump the version of every skill that changed, then
run scripts/generate-plugin-manifests.py.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path
from typing import NamedTuple

PLUGIN_ROOT = Path(__file__).resolve().parents[1] / "plugins" / "mpocock"
UPSTREAM_URL = "https://github.com/mattpocock/skills"
BUCKETS = ("engineering", "productivity", "misc")
KEEP_LOCAL = {"handoff"}
SKIPPED_FILES = {Path("agents/openai.yaml")}
# Written by scripts/generate-plugin-manifests.py, so a sync keeps it.
GENERATED_FILES = {Path("README.md")}
FRONTMATTER_WIDTH = 80
DEFAULT_VERSION = "1.0.0"
DOTAI_METADATA_KEYS = ("version", "author", "homepage", "source")

TRACKER = "issue tracker that setup-matt-pocock-skills configures"
COMPATIBILITY = {
    "code-review": (
        "Needs git and a harness that can run subagents. The spec review reads "
        f"the originating issue from the {TRACKER}."
    ),
    "implement": f"Reads the spec or tickets from the {TRACKER}.",
    "implement-spec": (
        f"Needs a harness that can run subagents, and the {TRACKER}."
    ),
    "improve-codebase-architecture": (
        "Needs a harness that can run subagents, and a browser to view the "
        "HTML report."
    ),
    "research": (
        "Needs a harness that can run a background agent, and network access "
        "to the primary sources."
    ),
    "setup-matt-pocock-skills": (
        "Needs git. A GitHub tracker needs the gh CLI and a GitLab tracker "
        "the glab CLI."
    ),
    "to-spec": f"Publishes to the {TRACKER}.",
    "to-tickets": f"Publishes to the {TRACKER}.",
    "triage": f"Needs the {TRACKER}, with its triage labels.",
    "wayfinder": (
        "Needs an issue tracker: GitHub with the gh CLI, GitLab with the glab "
        "CLI, or local markdown files in .scratch/ (the fallback). Research "
        "tickets need a harness that can run subagents. Run it by hand; the "
        "model does not load it."
    ),
    "wizard": "Needs bash. A wizard that stores CI secrets needs the gh CLI.",
    "teach": "Needs a browser to read the HTML lessons it writes.",
    "git-guardrails-claude-code": (
        "Needs Claude Code, whose settings get the hook, and jq for the hook "
        "script."
    ),
    "migrate-to-shoehorn": (
        "Needs a TypeScript project and npm to install "
        "@total-typescript/shoehorn."
    ),
    "scaffold-exercises": "Needs git and pnpm with ai-hero-cli.",
    "setup-pre-commit": (
        "Needs git and a Node.js package manager (npm, pnpm, yarn, or bun)."
    ),
}

# dotai reads the tracker from project instructions and ships the tracker docs
# as references, instead of sending the user to an installer.
WAYFINDER_TRACKER = (
    "The issue tracker should have been provided to you. If not, tell the user to run "
    "`/setup-matt-pocock-skills`. Consult the tracker doc's \"Wayfinding operations\" "
    "section for how _this_ repo expresses them. If no tracker has been provided, "
    "default to the local-markdown tracker.",
    "Use the issue tracker the user's or project's instructions name, and follow the "
    "**Wayfinding operations** section of its reference: "
    "[GitHub](references/issue-tracker-github.md), "
    "[GitLab](references/issue-tracker-gitlab.md), or "
    "[local markdown](references/issue-tracker-local.md). If none is named, use local "
    "markdown. For another tracker, express these with that tracker's own features.",
)
LOCAL_EDITS = {"wayfinder": [WAYFINDER_TRACKER]}


class BorrowedFile(NamedTuple):
    """A file a skill takes from another upstream skill."""

    skill: str
    file: str
    to: Path


BORROWED_FILES = {
    "wayfinder": [
        BorrowedFile(
            "setup-matt-pocock-skills",
            f"issue-tracker-{tracker}.md",
            Path(f"references/issue-tracker-{tracker}.md"),
        )
        for tracker in ("github", "gitlab", "local")
    ],
}


class SkillPlan(NamedTuple):
    """One skill's final state: the files to copy and the SKILL.md text."""

    name: str
    copies: list[tuple[Path, Path]]
    skill_md: str


def git(upstream: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(upstream), *arguments], capture_output=True, text=True
    )
    if result.returncode != 0:
        raise SystemExit(f"{upstream} is not a git checkout: {result.stderr.strip()}")
    return result.stdout


def upstream_skills(tracked: set[Path]) -> dict[str, Path]:
    """Each skill's directory, relative to the checkout, by skill name."""
    skills: dict[str, Path] = {}
    for path in sorted(tracked):
        if len(path.parts) != 4 or path.parts[0] != "skills" or path.name != "SKILL.md":
            continue
        bucket, name = path.parts[1:3]
        if bucket not in BUCKETS:
            continue
        if name in skills:
            raise SystemExit(f"two upstream skills are named {name}")
        skills[name] = path.parent
    return skills


def split_frontmatter(text: str, label: str) -> tuple[list[str], str]:
    lines = text.split("\n")
    if lines[0] != "---" or "---" not in lines[1:]:
        raise SystemExit(f"{label} has no frontmatter")
    end = lines.index("---", 1)
    return lines[1:end], "\n".join(lines[end + 1:])


def checked_in_version(name: str) -> str:
    """The skill's current version, so a sync keeps it; bump it after a sync."""
    skill_md = PLUGIN_ROOT / "skills" / name / "SKILL.md"
    if skill_md.is_file():
        fields, _ = split_frontmatter(skill_md.read_text(encoding="utf-8"), str(skill_md))
        for line in fields:
            if line.startswith("  version: "):
                return line.split(": ", 1)[1].strip()
    return DEFAULT_VERSION


def folded(key: str, value: str) -> list[str]:
    if len(f"{key}: {value}") <= FRONTMATTER_WIDTH:
        return [f"{key}: {value}"]
    return [f"{key}: >", *textwrap.wrap(
        value, FRONTMATTER_WIDTH, initial_indent="  ", subsequent_indent="  "
    )]


def with_dotai_frontmatter(
    text: str, name: str, version: str, source: str, label: str
) -> str:
    fields, body = split_frontmatter(text, label)
    upstream_metadata: list[str] = []
    kept: list[str] = []
    in_metadata = False
    for line in fields:
        if line.startswith("metadata:"):
            if line.removeprefix("metadata:").strip():
                raise SystemExit(f"{label} sets metadata inline; merge it by hand")
            in_metadata = True
        elif in_metadata and line[:1] in (" ", "\t"):
            key = line.strip().split(":", 1)[0]
            if line[2:3] != " " and key in DOTAI_METADATA_KEYS:
                raise SystemExit(f"{label} now sets metadata.{key}; merge it by hand")
            upstream_metadata.append(line)
        else:
            in_metadata = False
            if line.split(":", 1)[0] in ("license", "compatibility"):
                raise SystemExit(f"{label} now sets {line.split(':', 1)[0]}; merge it by hand")
            kept.append(line)
    compatibility = (
        folded("compatibility", COMPATIBILITY[name]) if name in COMPATIBILITY else []
    )
    return "\n".join([
        "---",
        *kept,
        *compatibility,
        "license: MIT",
        "metadata:",
        f"  version: {version}",
        "  author: Matt Pocock",
        "  homepage: https://github.com/Uraxii/dotai",
        f"  source: {source}",
        *upstream_metadata,
        "---",
    ]) + "\n" + body


def with_local_edits(text: str, name: str) -> str:
    for old, new in LOCAL_EDITS.get(name, []):
        if text.count(old) != 1:
            raise SystemExit(
                f"upstream {name} no longer has the text a local edit replaces: {old[:60]!r}"
            )
        text = text.replace(old, new)
    return text


def plan_skill(
    name: str, skills: dict[str, Path], tracked: set[Path], revision: str, upstream: Path
) -> SkillPlan:
    skill_dir = skills[name]
    copies = [
        (upstream / path, path.relative_to(skill_dir))
        for path in sorted(tracked)
        if path.is_relative_to(skill_dir) and path.relative_to(skill_dir) not in SKIPPED_FILES
    ]
    for borrowed in BORROWED_FILES.get(name, []):
        lender = skills.get(borrowed.skill)
        source = lender / borrowed.file if lender else None
        if source not in tracked:
            raise SystemExit(
                f"{name} borrows {borrowed.file} from upstream {borrowed.skill}, "
                "which no longer has it"
            )
        copies.append((upstream / source, borrowed.to))
    label = f"upstream {skill_dir.as_posix()}/SKILL.md"
    text = with_local_edits((upstream / skill_dir / "SKILL.md").read_text(encoding="utf-8"), name)
    url = f"{UPSTREAM_URL}/tree/{revision}/{skill_dir.as_posix()}"
    skill_md = with_dotai_frontmatter(text, name, checked_in_version(name), url, label)
    return SkillPlan(name, copies, skill_md)


def write_skill(plan: SkillPlan) -> None:
    target = PLUGIN_ROOT / "skills" / plan.name
    if target.is_dir():
        for path in sorted(target.rglob("*"), reverse=True):
            if path.relative_to(target) in GENERATED_FILES:
                continue
            path.rmdir() if path.is_dir() else path.unlink()
    for source, relative in plan.copies:
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
    (target / "SKILL.md").write_text(plan.skill_md, encoding="utf-8")
    print(f"synced plugins/mpocock/skills/{plan.name}")


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("upstream", type=Path, help="mattpocock/skills checkout")
    options = parser.parse_args(arguments)
    upstream = options.upstream.resolve()
    revision = git(upstream, "rev-parse", "HEAD").strip()
    if dirty := git(upstream, "status", "--porcelain"):
        raise SystemExit(
            f"{upstream} has uncommitted changes; commit or stash them:\n{dirty.rstrip()}"
        )
    tracked = {Path(path) for path in git(upstream, "ls-files", "-z").split("\0") if path}
    skills = upstream_skills(tracked)
    if unknown := set(COMPATIBILITY) - set(skills):
        raise SystemExit(f"COMPATIBILITY names skills upstream no longer has: {sorted(unknown)}")
    plans = [
        plan_skill(name, skills, tracked, revision, upstream)
        for name in skills
        if name not in KEEP_LOCAL
    ]
    for plan in plans:
        write_skill(plan)
    local_only = {path.name for path in (PLUGIN_ROOT / "skills").iterdir()} - set(skills)
    for name in sorted(local_only):
        print(f"note: plugins/mpocock/skills/{name} has no upstream skill; review it")
    return 0


if __name__ == "__main__":
    sys.exit(main())
