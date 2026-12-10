#!/usr/bin/env python3
"""Prints the facts a README needs about a project, as one JSON object.

Each fact is {"value": ..., "source": ...}: the source names the file and key
the value came from, so an agent can cite it and a user can check it. A fact
not found has value and source null. A list fact holds one fact per item.
No network. Standard library only.

Usage: discover.py [DIR]
Exit 2 when DIR is not a directory.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable
from pathlib import Path

MANIFESTS = ("package.json", "pyproject.toml", "Cargo.toml", "go.mod",
             "composer.json", "pom.xml", "mise.toml")
LOCKFILES = (
    ("package-lock.json", "npm"), ("yarn.lock", "yarn"),
    ("pnpm-lock.yaml", "pnpm"), ("bun.lock", "bun"), ("bun.lockb", "bun"),
    ("uv.lock", "uv"), ("poetry.lock", "poetry"), ("pdm.lock", "pdm"),
    ("Pipfile.lock", "pipenv"), ("Cargo.lock", "cargo"), ("go.sum", "go"),
    ("composer.lock", "composer"), ("Gemfile.lock", "bundler"),
)
JS_RUNNERS = {"npm": "npm run", "yarn": "yarn", "pnpm": "pnpm",
              "bun": "bun run"}
COMPANIONS = ("CONTRIBUTING", "SECURITY", "CODE_OF_CONDUCT", "CHANGELOG",
              "ARCHITECTURE")
COMPANION_DIRS = ("", "docs", ".github")
CODE_SUFFIXES = frozenset(
    ".py .js .mjs .cjs .ts .tsx .jsx .go .rs .java .kt .c .h .cc .cpp .hpp "
    ".cs .rb .php .swift .sh .bash .ps1 .lua .gd .scala .ex .exs .zig .m "
    ".vue .svelte .dart".split())
SKIPPED_DIRS = frozenset({".git", "node_modules", ".venv", "venv", "target",
                          "dist", "build", "__pycache__"})
MAX_COUNTED_FILE_BYTES = 5_000_000
INACTIVE_CLASSIFIER = "Development Status :: 7 - Inactive"
MAKE_TARGET = re.compile(r"^([A-Za-z0-9][\w.-]*)\s*:(?![:=])")
JUST_RECIPE = re.compile(r"^@?([A-Za-z_][\w-]*)\b[^:=\n]*:(?!=)")
JUST_KEYWORDS = frozenset({"set", "alias", "export", "import", "mod"})
GEMSPEC_FIELD = r"\.{}\s*=\s*['\"]([^'\"]+)['\"]"

Fact = dict


def fact(value: object, source: str | None) -> Fact:
    return {"value": value, "source": source}


UNKNOWN = fact(None, None)


class Manifests:
    """The parsed manifests in one directory. Bad files land in problems."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.problems: list[str] = []
        self.package = self._load("package.json", json.loads)
        self.pyproject = self._load("pyproject.toml", tomllib.loads)
        self.cargo = self._load("Cargo.toml", tomllib.loads)
        self.composer = self._load("composer.json", json.loads)
        self.mise = self._load("mise.toml", tomllib.loads)
        self.gomod = self._read("go.mod")
        gemspecs = sorted(root.glob("*.gemspec"))
        self.gemspec_name = gemspecs[0].name if gemspecs else None
        self.gemspec = self._read(self.gemspec_name) if gemspecs else None
        self.pom = self._read("pom.xml")

    def _read(self, name: str) -> str | None:
        path = self.root / name
        if not path.is_file():
            return None
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            self.problems.append(f"{name}: cannot read: {error}")
            return None

    def _load(self, name: str, parse: Callable[[str], object]) -> dict:
        text = self._read(name)
        if text is None:
            return {}
        try:
            data = parse(text)
        except (ValueError, tomllib.TOMLDecodeError) as error:
            self.problems.append(f"{name}: cannot parse: {error}")
            return {}
        return data if isinstance(data, dict) else {}

    def present(self) -> list[str]:
        found = [name for name in MANIFESTS if (self.root / name).is_file()]
        if self.gemspec_name:
            found.append(self.gemspec_name)
        return found

    def project(self) -> dict:
        project = self.pyproject.get("project")
        return project if isinstance(project, dict) else {}

    def poetry(self) -> dict:
        poetry = self.pyproject.get("tool", {}).get("poetry")
        return poetry if isinstance(poetry, dict) else {}

    def crate(self) -> dict:
        crate = self.cargo.get("package")
        return crate if isinstance(crate, dict) else {}


def first_string(candidates: list[tuple[object, str]]) -> Fact:
    for value, source in candidates:
        if isinstance(value, str) and value.strip():
            return fact(value.strip(), source)
    return UNKNOWN


def gem_field(m: Manifests, field: str) -> tuple[object, str]:
    if m.gemspec is None:
        return None, ""
    found = re.search(GEMSPEC_FIELD.format(field), m.gemspec)
    return (found.group(1) if found else None), f"{m.gemspec_name} {field}"


def go_module(m: Manifests) -> str | None:
    if m.gomod is None:
        return None
    found = re.search(r"^module\s+(\S+)", m.gomod, re.M)
    return found.group(1) if found else None


def pom_name(m: Manifests) -> str | None:
    if m.pom is None:
        return None
    try:
        project = ElementTree.fromstring(m.pom)
    except ElementTree.ParseError as error:
        m.problems.append(f"pom.xml: cannot parse: {error}")
        return None
    for child in project:
        if child.tag.rsplit("}", 1)[-1] in ("name", "artifactId"):
            return child.text
    return None


def git(root: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(["git", "-C", str(root), *args],
                                capture_output=True, text=True, check=False)
    except OSError:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def is_git_toplevel(root: Path) -> bool:
    top = git(root, "rev-parse", "--show-toplevel")
    return top is not None and Path(top).resolve() == root.resolve()


def remote_repo_name(url: str) -> str:
    return re.sub(r"\.git$", "", url.rstrip("/")).rsplit("/", 1)[-1] \
        .rsplit(":", 1)[-1]


def find_name(m: Manifests, remote: Fact, root: Path) -> Fact:
    module = go_module(m)
    found = first_string([
        (m.package.get("name"), "package.json name"),
        (m.project().get("name"), "pyproject.toml project.name"),
        (m.poetry().get("name"), "pyproject.toml tool.poetry.name"),
        (m.crate().get("name"), "Cargo.toml package.name"),
        (module.rsplit("/", 1)[-1] if module else None, "go.mod module"),
        (m.composer.get("name"), "composer.json name"),
        gem_field(m, "name"),
        (pom_name(m), "pom.xml name"),
    ])
    if found["value"] is not None:
        return found
    # A remote names the whole repository, so it names only its top folder.
    if remote["value"] and is_git_toplevel(root):
        return fact(remote_repo_name(remote["value"]), "git remote origin")
    return fact(root.resolve().name, "folder name")


def find_description(m: Manifests) -> Fact:
    return first_string([
        (m.package.get("description"), "package.json description"),
        (m.project().get("description"), "pyproject.toml project.description"),
        (m.poetry().get("description"),
         "pyproject.toml tool.poetry.description"),
        (m.crate().get("description"), "Cargo.toml package.description"),
        (m.composer.get("description"), "composer.json description"),
        gem_field(m, "summary"),
    ])


def find_version(m: Manifests) -> Fact:
    return first_string([
        (m.package.get("version"), "package.json version"),
        (m.project().get("version"), "pyproject.toml project.version"),
        (m.poetry().get("version"), "pyproject.toml tool.poetry.version"),
        (m.crate().get("version"), "Cargo.toml package.version"),
        (m.composer.get("version"), "composer.json version"),
        gem_field(m, "version"),
    ])


def license_value(value: object) -> object:
    if isinstance(value, dict):
        return value.get("type") or value.get("text")
    if isinstance(value, list) and all(isinstance(v, str) for v in value):
        return " OR ".join(value)
    return value


def find_license(m: Manifests) -> Fact:
    return first_string([
        (license_value(m.package.get("license")), "package.json license"),
        (license_value(m.project().get("license")),
         "pyproject.toml project.license"),
        (m.poetry().get("license"), "pyproject.toml tool.poetry.license"),
        (m.crate().get("license"), "Cargo.toml package.license"),
        (license_value(m.composer.get("license")), "composer.json license"),
        gem_field(m, "license"),
    ])


def find_license_file(root: Path) -> Fact:
    for path in sorted(root.iterdir()):
        if path.is_file() and re.match(r"(LICEN[CS]E|COPYING)", path.name,
                                       re.I):
            first = next((line.strip() for line in read_lines(path)
                          if line.strip()), "")
            return fact({"path": path.name, "first_line": first},
                        f"{path.name} line 1")
    return UNKNOWN


def read_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def package_bins(m: Manifests, root: Path) -> list[Fact]:
    package_bin = m.package.get("bin")
    if isinstance(package_bin, str):
        name = str(m.package.get("name", root.name)).rsplit("/", 1)[-1]
        return [fact(name, "package.json bin")]
    if isinstance(package_bin, dict):
        return [fact(k, f"package.json bin.{k}") for k in package_bin]
    return []


def python_bins(m: Manifests) -> list[Fact]:
    bins: list[Fact] = []
    for table, source in ((m.project().get("scripts"), "project.scripts"),
                          (m.poetry().get("scripts"), "tool.poetry.scripts")):
        if isinstance(table, dict):
            bins += [fact(k, f"pyproject.toml {source}.{k}") for k in table]
    return bins


def cargo_bins(m: Manifests, root: Path) -> list[Fact]:
    declared = [fact(entry["name"], "Cargo.toml [[bin]] name")
                for entry in m.cargo.get("bin", []) or []
                if isinstance(entry, dict) and "name" in entry]
    if declared or not m.crate().get("name"):
        return declared
    if (root / "src" / "main.rs").is_file():
        return [fact(m.crate()["name"], "src/main.rs")]
    return []


def find_bins(m: Manifests, root: Path) -> list[Fact]:
    bins = package_bins(m, root) + python_bins(m) + cargo_bins(m, root)
    for main in sorted(root.glob("cmd/*/main.go")):
        bins.append(fact(main.parent.name, main.relative_to(root).as_posix()))
    for entry in m.composer.get("bin", []) or []:
        if isinstance(entry, str):
            bins.append(fact(Path(entry).name, "composer.json bin"))
    return bins


def find_package_managers(root: Path) -> list[Fact]:
    return [fact(manager, lockfile) for lockfile, manager in LOCKFILES
            if (root / lockfile).is_file()]


def js_runner(managers: list[Fact]) -> str:
    for manager in managers:
        if manager["value"] in JS_RUNNERS:
            return JS_RUNNERS[manager["value"]]
    return JS_RUNNERS["npm"]


def command(name: str, run: str, source: str) -> Fact:
    return fact({"name": name, "run": run}, source)


def find_commands(m: Manifests, root: Path,
                  managers: list[Fact]) -> list[Fact]:
    commands: list[Fact] = []
    scripts = m.package.get("scripts")
    if isinstance(scripts, dict):
        runner = js_runner(managers)
        commands += [command(k, f"{runner} {k}", f"package.json scripts.{k}")
                     for k in scripts]
    scripts = m.composer.get("scripts")
    if isinstance(scripts, dict):
        commands += [command(k, f"composer run-script {k}",
                             f"composer.json scripts.{k}") for k in scripts]
    tasks = m.mise.get("tasks")
    if isinstance(tasks, dict):
        commands += [command(k, f"mise run {k}", f"mise.toml tasks.{k}")
                     for k in tasks]
    commands += line_targets(root, "Makefile", MAKE_TARGET, "make")
    commands += line_targets(root, "justfile", JUST_RECIPE, "just")
    return commands


def line_targets(root: Path, name: str, pattern: re.Pattern[str],
                 tool: str) -> list[Fact]:
    found: list[Fact] = []
    seen: set[str] = set()
    for number, line in enumerate(read_lines(root / name), 1):
        match = pattern.match(line)
        if not match or match.group(1) in seen | JUST_KEYWORDS:
            continue
        seen.add(match.group(1))
        found.append(command(match.group(1), f"{tool} {match.group(1)}",
                             f"{name} line {number}"))
    return found


def find_companions(root: Path) -> list[Fact]:
    found: list[Fact] = []
    for folder in COMPANION_DIRS:
        directory = root / folder
        if not directory.is_dir():
            continue
        for path in sorted(directory.iterdir()):
            if path.is_file() and path.name.split(".")[0].upper() in COMPANIONS:
                relative = path.relative_to(root).as_posix()
                found.append(fact(relative, relative))
    return found


def find_workflows(root: Path) -> list[Fact]:
    workflows: list[Fact] = []
    directory = root / ".github" / "workflows"
    if not directory.is_dir():
        return workflows
    for path in sorted([*directory.glob("*.yml"), *directory.glob("*.yaml")]):
        relative = path.relative_to(root).as_posix()
        names = [m.group(1).strip().strip("'\"") for line in read_lines(path)
                 if (m := re.match(r"name:\s*(.+)", line))]
        name = names[0] if names else path.stem
        workflows.append(fact({"file": relative, "name": name},
                              f"{relative} name"))
    return workflows


def project_files(root: Path) -> tuple[list[Path], str]:
    listed = git(root, "ls-files", "-z")
    if listed is not None:
        return [root / p for p in listed.split("\0") if p], "git ls-files"
    paths = [p for p in root.rglob("*") if p.is_file()
             and not SKIPPED_DIRS & set(p.relative_to(root).parts)]
    return paths, "file walk"


def find_size(root: Path) -> Fact:
    files, source = project_files(root)
    code_lines = 0
    for path in files:
        if path.suffix not in CODE_SUFFIXES or not path.is_file():
            continue
        if path.stat().st_size <= MAX_COUNTED_FILE_BYTES:
            code_lines += path.read_bytes().count(b"\n")
    return fact({"files": len(files), "code_lines": code_lines}, source)


def find_default_branch(root: Path) -> Fact:
    head = git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if head:
        return fact(head.split("/", 1)[-1], "git refs/remotes/origin/HEAD")
    branch = git(root, "branch", "--show-current")
    return fact(branch, "git current branch") if branch else UNKNOWN


def find_deprecated(m: Manifests) -> Fact:
    if m.package.get("deprecated"):
        return fact(True, "package.json deprecated")
    if INACTIVE_CLASSIFIER in (m.project().get("classifiers") or []):
        return fact(True, "pyproject.toml project.classifiers")
    status = m.cargo.get("badges", {}).get("maintenance", {}).get("status")
    if status in ("deprecated", "none"):
        return fact(True, "Cargo.toml badges.maintenance.status")
    return fact(False, "manifests")


def discover(root: Path) -> dict:
    m = Manifests(root)
    remote_url = git(root, "remote", "get-url", "origin")
    remote = fact(remote_url, "git remote origin") if remote_url else UNKNOWN
    managers = find_package_managers(root)
    docs = root / "docs"
    facts = {
        "name": find_name(m, remote, root),
        "description": find_description(m),
        "version": find_version(m),
        "license": find_license(m),
        "license_file": find_license_file(root),
        "manifests": fact(m.present(), "repo root"),
        "bins": find_bins(m, root),
        "package_managers": managers,
        "commands": find_commands(m, root, managers),
        "companion_files": find_companions(root),
        "docs_dir": fact("docs/", "docs/") if docs.is_dir() else UNKNOWN,
        "ci_workflows": find_workflows(root),
        "repository": remote,
        "default_branch": find_default_branch(root),
        "deprecated": find_deprecated(m),
        "size": find_size(root),
    }
    facts["problems"] = m.problems
    return facts


def main(argv: list[str]) -> int:
    if len(argv) > 1 or (argv and argv[0].startswith("-")):
        print("usage: discover.py [DIR]", file=sys.stderr)
        return 2
    root = Path(argv[0] if argv else ".")
    if not root.is_dir():
        print(f"discover.py: not a directory: {root}", file=sys.stderr)
        return 2
    print(json.dumps(discover(root), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
