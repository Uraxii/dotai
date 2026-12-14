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

import configparser
import json
import os
import re
import subprocess
import sys
import tomllib
import xml.etree.ElementTree as ElementTree
from collections.abc import Callable
from pathlib import Path

MANIFESTS = ("package.json", "pyproject.toml", "setup.cfg", "setup.py",
             "Cargo.toml", "go.mod", "composer.json", "pom.xml", "mise.toml")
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
# setup.py is read as text, never run: only a literal keyword argument counts.
SETUP_PY_FIELD = r"\b{}\s*=\s*['\"]([^'\"]+)['\"]"
ENTRY_POINT = re.compile(r"^\s*([\w.-]+)\s*=", re.M)
HOMEPAGE_KEYS = ("homepage", "home", "documentation")
# The userinfo of a URL remote can hold a token. A regex, not urlsplit: a
# malformed remote must not crash discover or keep its token.
URL_USERINFO = re.compile(r"^([A-Za-z][A-Za-z0-9+.-]*://)[^/]*@")
BODY_MAX_LINES = 20

Fact = dict


def table(data: object, *keys: str) -> dict:
    """The TOML or JSON table at the key path, or {} when any step is not a
    table: a manifest can put a string where a table belongs."""
    for key in keys:
        data = data.get(key) if isinstance(data, dict) else None
    return data if isinstance(data, dict) else {}


def list_of(value: object) -> list:
    return value if isinstance(value, list) else []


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
        self.setup_cfg = self._load("setup.cfg", parse_cfg)
        self.setup_py = self._read("setup.py")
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
        if not path.is_file() or not inside(self.root, path):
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
        except (ValueError, configparser.Error) as error:
            self.problems.append(f"{name}: cannot parse: {error}")
            return {}
        return data if isinstance(data, dict) else {}

    def present(self) -> list[str]:
        found = [name for name in MANIFESTS if (self.root / name).is_file()]
        if self.gemspec_name:
            found.append(self.gemspec_name)
        return found

    def project(self) -> dict:
        return table(self.pyproject, "project")

    def poetry(self) -> dict:
        return table(self.pyproject, "tool", "poetry")

    def crate(self) -> dict:
        return table(self.cargo, "package")

    def metadata(self) -> dict:
        return table(self.setup_cfg, "metadata")


def inside(root: Path, path: Path) -> bool:
    """Whether path, after symlinks, is inside root. Every read of a repo
    file checks this, so a symlink cannot print a file from outside."""
    try:
        return path.resolve().is_relative_to(root.resolve())
    except (OSError, RuntimeError):  # RuntimeError: a symlink loop
        return False


def parse_cfg(text: str) -> dict:
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(text)
    return {name: dict(parser[name]) for name in parser.sections()}


def first_string(candidates: list[tuple[object, str]],
                 prefer: str = "") -> Fact:
    """The first non-empty string. Candidates from the file named prefer, the
    manifest that gave the name, go first."""
    candidates = sorted(candidates,
                        key=lambda c: c[1].split(" ")[0] != prefer)
    for value, source in candidates:
        if isinstance(value, str) and value.strip():
            return fact(value.strip(), source)
    return UNKNOWN


def gem_field(m: Manifests, field: str) -> tuple[object, str]:
    if m.gemspec is None:
        return None, ""
    found = re.search(GEMSPEC_FIELD.format(field), m.gemspec)
    return (found.group(1) if found else None), f"{m.gemspec_name} {field}"


def setup_py_field(m: Manifests, field: str) -> tuple[object, str]:
    if m.setup_py is None or "setup(" not in m.setup_py:
        return None, ""
    call = m.setup_py[m.setup_py.index("setup("):]
    found = re.search(SETUP_PY_FIELD.format(field), call)
    return (found.group(1) if found else None), f"setup.py {field}"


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
        # surrogateescape: a file name need not be UTF-8.
        # core.fsmonitor=false: a repo-local fsmonitor is a program git runs.
        result = subprocess.run(["git", "-C", str(root),
                                 "-c", "core.fsmonitor=false", *args],
                                capture_output=True, text=True,
                                errors="surrogateescape", check=False)
    except OSError:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def is_git_toplevel(root: Path) -> bool:
    top = git(root, "rev-parse", "--show-toplevel")
    return top is not None and Path(top).resolve() == root.resolve()


def remote_repo_name(url: str) -> str:
    return re.sub(r"\.git$", "", url.rstrip("/")).rsplit("/", 1)[-1] \
        .rsplit(":", 1)[-1]


def name_candidates(m: Manifests) -> list[Fact]:
    module = go_module(m)
    candidates = [
        (m.package.get("name"), "package.json name"),
        (m.project().get("name"), "pyproject.toml project.name"),
        (m.poetry().get("name"), "pyproject.toml tool.poetry.name"),
        (m.metadata().get("name"), "setup.cfg metadata.name"),
        setup_py_field(m, "name"),
        (m.crate().get("name"), "Cargo.toml package.name"),
        (module.rsplit("/", 1)[-1] if module else None, "go.mod module"),
        (m.composer.get("name"), "composer.json name"),
        gem_field(m, "name"),
        (pom_name(m), "pom.xml name"),
    ]
    return [fact(value.strip(), source) for value, source in candidates
            if isinstance(value, str) and value.strip()]


def squash(name: str) -> str:
    return re.sub(r"[-_\s.]", "", name.rsplit("/", 1)[-1].lower())


def pick_name(found: list[Fact], wanted: list[tuple[str, str]],
              problems: list[str]) -> Fact:
    """The first name, or, when the manifests disagree, the first that
    matches a wanted name (the git remote, then the folder)."""
    if len({squash(f["value"]) for f in found}) < 2:
        return found[0]
    chosen, why = found[0], "the first manifest"
    for label, name in wanted:
        match = next((f for f in found if squash(f["value"]) == squash(name)),
                     None)
        if match:
            chosen, why = match, f"which matches the {label}"
            break
    listing = ", ".join(f"'{f['value']}' ({f['source']})" for f in found)
    problems.append(f"manifests disagree on the name: {listing}; chose "
                    f"'{chosen['value']}', {why}")
    return chosen


def find_name(m: Manifests, remote: Fact, root: Path) -> Fact:
    # A remote names the whole repository, so it names only its top folder.
    remote_name = (remote_repo_name(remote["value"])
                   if remote["value"] and is_git_toplevel(root) else None)
    folder = root.resolve().name
    found = name_candidates(m)
    if found:
        wanted = [("git remote", remote_name)] if remote_name else []
        return pick_name(found, [*wanted, ("folder name", folder)],
                         m.problems)
    if remote_name:
        return fact(remote_name, "git remote origin")
    return fact(folder, "folder name")


def find_description(m: Manifests, prefer: str) -> Fact:
    return first_string(prefer=prefer, candidates=[
        (m.package.get("description"), "package.json description"),
        (m.project().get("description"), "pyproject.toml project.description"),
        (m.poetry().get("description"),
         "pyproject.toml tool.poetry.description"),
        (m.metadata().get("description"), "setup.cfg metadata.description"),
        setup_py_field(m, "description"),
        (m.crate().get("description"), "Cargo.toml package.description"),
        (m.composer.get("description"), "composer.json description"),
        gem_field(m, "summary"),
    ])


def find_version(m: Manifests, prefer: str) -> Fact:
    return first_string(prefer=prefer, candidates=[
        (m.package.get("version"), "package.json version"),
        (m.project().get("version"), "pyproject.toml project.version"),
        (m.poetry().get("version"), "pyproject.toml tool.poetry.version"),
        (m.metadata().get("version"), "setup.cfg metadata.version"),
        setup_py_field(m, "version"),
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


def find_license(m: Manifests, prefer: str) -> Fact:
    return first_string(prefer=prefer, candidates=[
        (license_value(m.package.get("license")), "package.json license"),
        (license_value(m.project().get("license")),
         "pyproject.toml project.license"),
        (m.poetry().get("license"), "pyproject.toml tool.poetry.license"),
        (m.metadata().get("license"), "setup.cfg metadata.license"),
        setup_py_field(m, "license"),
        (m.crate().get("license"), "Cargo.toml package.license"),
        (license_value(m.composer.get("license")), "composer.json license"),
        gem_field(m, "license"),
    ])


def find_homepage(m: Manifests) -> Fact:
    urls = table(m.project(), "urls")
    urls = {k.lower(): (v, f"pyproject.toml project.urls.{k}")
            for k, v in urls.items()}
    return first_string([
        (m.package.get("homepage"), "package.json homepage"),
        *(urls.get(key, (None, "")) for key in HOMEPAGE_KEYS),
        (m.poetry().get("homepage"), "pyproject.toml tool.poetry.homepage"),
        (m.metadata().get("url"), "setup.cfg metadata.url"),
        setup_py_field(m, "url"),
        (m.crate().get("homepage"), "Cargo.toml package.homepage"),
        (m.crate().get("documentation"), "Cargo.toml package.documentation"),
        (m.composer.get("homepage"), "composer.json homepage"),
        gem_field(m, "homepage"),
    ])


def find_license_file(root: Path) -> Fact:
    for path in sorted(root.iterdir()):
        if path.is_file() and re.match(r"(LICEN[CS]E|COPYING)", path.name,
                                       re.I):
            first = next((line.strip() for line in read_lines(root, path)
                          if line.strip()), "")
            return fact({"path": path.name, "first_line": first},
                        f"{path.name} line 1")
    return UNKNOWN


def read_lines(root: Path, path: Path) -> list[str]:
    if not inside(root, path):
        return []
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


def pyproject_bins(m: Manifests) -> list[Fact]:
    bins: list[Fact] = []
    for scripts, source in ((m.project().get("scripts"), "project.scripts"),
                            (m.poetry().get("scripts"),
                             "tool.poetry.scripts")):
        if isinstance(scripts, dict):
            bins += [fact(k, f"pyproject.toml {source}.{k}") for k in scripts]
    return bins


def setup_cfg_bins(m: Manifests) -> list[Fact]:
    console = table(m.setup_cfg, "options.entry_points").get(
        "console_scripts", "")
    return [fact(name, "setup.cfg options.entry_points.console_scripts."
                       + name) for name in ENTRY_POINT.findall(console)]


def cargo_bins(m: Manifests, root: Path) -> list[Fact]:
    declared = [fact(entry["name"], "Cargo.toml [[bin]] name")
                for entry in list_of(m.cargo.get("bin"))
                if isinstance(entry, dict)
                and isinstance(entry.get("name"), str)]
    if declared or not m.crate().get("name"):
        return declared
    if (root / "src" / "main.rs").is_file():
        return [fact(m.crate()["name"], "src/main.rs")]
    return []


def from_name_manifest(groups: dict[str, list[Fact]],
                       manifest: str) -> list[Fact]:
    """The facts from the manifest that gave the name, or, when it has none,
    the facts from every manifest."""
    return groups.get(manifest) or [f for facts in groups.values()
                                    for f in facts]


def find_bins(m: Manifests, root: Path, manifest: str) -> list[Fact]:
    return from_name_manifest({
        "package.json": package_bins(m, root),
        "pyproject.toml": pyproject_bins(m),
        "setup.cfg": setup_cfg_bins(m),
        "Cargo.toml": cargo_bins(m, root),
        "go.mod": [fact(main.parent.name, main.relative_to(root).as_posix())
                   for main in sorted(root.glob("cmd/*/main.go"))],
        "composer.json": [fact(Path(entry).name, "composer.json bin")
                          for entry in list_of(m.composer.get("bin"))
                          if isinstance(entry, str)],
    }, manifest)


def find_package_managers(root: Path) -> list[Fact]:
    return [fact(manager, lockfile) for lockfile, manager in LOCKFILES
            if (root / lockfile).is_file()]


def js_runner(managers: list[Fact]) -> str:
    for manager in managers:
        if manager["value"] in JS_RUNNERS:
            return JS_RUNNERS[manager["value"]]
    return JS_RUNNERS["npm"]


def command(name: str, run: str, source: str, body: object) -> Fact:
    """A command, with the script it runs so that an agent can explain it
    without a second read."""
    return fact({"name": name, "run": run, "body": script_text(body)}, source)


def script_text(body: object) -> str:
    if isinstance(body, dict):
        body = body.get("run", "")
    if isinstance(body, list):
        body = "\n".join(str(line) for line in body)
    lines = str(body).splitlines()
    text = "\n".join(lines[:BODY_MAX_LINES])
    return text + ("\n..." if len(lines) > BODY_MAX_LINES else "")


def find_commands(m: Manifests, root: Path, managers: list[Fact],
                  manifest: str) -> list[Fact]:
    runner = js_runner(managers)
    commands = from_name_manifest({
        "package.json": [command(k, f"{runner} {k}",
                                 f"package.json scripts.{k}", v)
                         for k, v in table(m.package, "scripts").items()],
        "composer.json": [command(k, f"composer run-script {k}",
                                  f"composer.json scripts.{k}", v)
                          for k, v in table(m.composer, "scripts").items()],
    }, manifest)
    tasks = m.mise.get("tasks")
    if isinstance(tasks, dict):
        commands += [command(k, f"mise run {k}", f"mise.toml tasks.{k}", v)
                     for k, v in tasks.items()]
    commands += line_targets(root, "Makefile", MAKE_TARGET, "make")
    commands += line_targets(root, "justfile", JUST_RECIPE, "just")
    return commands


def line_targets(root: Path, name: str, pattern: re.Pattern[str],
                 tool: str) -> list[Fact]:
    found: list[Fact] = []
    seen: set[str] = set()
    lines = read_lines(root, root / name)
    for number, line in enumerate(lines, 1):
        match = pattern.match(line)
        if not match or match.group(1) in seen | JUST_KEYWORDS:
            continue
        seen.add(match.group(1))
        found.append(command(match.group(1), f"{tool} {match.group(1)}",
                             f"{name} line {number}",
                             recipe(lines[number:])))
    return found


def recipe(lines: list[str]) -> list[str]:
    """The indented lines that follow a Make target or a just recipe."""
    body: list[str] = []
    for line in lines:
        if not line[:1].isspace() or not line.strip():
            break
        body.append(line.strip())
    return body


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
        names = [m.group(1).strip().strip("'\"")
                 for line in read_lines(root, path)
                 if (m := re.match(r"name:\s*(.+)", line))]
        name = names[0] if names else path.stem
        workflows.append(fact({"file": relative, "name": name},
                              f"{relative} name"))
    return workflows


def project_files(root: Path) -> tuple[list[Path], str]:
    listed = git(root, "ls-files", "-z")
    if listed is not None:
        return [root / p for p in listed.split("\0") if p], "git ls-files"
    paths: list[Path] = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIPPED_DIRS]
        paths += [Path(folder, name) for name in files]
    return paths, "file walk"


def find_size(root: Path) -> Fact:
    files, source = project_files(root)
    code_lines = 0
    for path in files:
        if path.suffix not in CODE_SUFFIXES or not path.is_file() \
                or not inside(root, path):
            continue
        try:
            if path.stat().st_size <= MAX_COUNTED_FILE_BYTES:
                code_lines += path.read_bytes().count(b"\n")
        except OSError:
            continue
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
    if INACTIVE_CLASSIFIER in list_of(m.project().get("classifiers")):
        return fact(True, "pyproject.toml project.classifiers")
    status = table(m.cargo, "badges", "maintenance").get("status")
    if status in ("deprecated", "none"):
        return fact(True, "Cargo.toml badges.maintenance.status")
    return fact(False, "manifests")


def discover(root: Path, with_size: bool = True) -> dict:
    """The facts about root. with_size=False skips the size fact, which reads
    every code file; the lint does not use it."""
    m = Manifests(root)
    remote_url = git(root, "remote", "get-url", "origin")
    remote_url = remote_url and URL_USERINFO.sub(r"\1", remote_url)
    remote = fact(remote_url, "git remote origin") if remote_url else UNKNOWN
    managers = find_package_managers(root)
    docs = root / "docs"
    name = find_name(m, remote, root)
    manifest = (name["source"] or "").split(" ")[0]
    facts = {
        "name": name,
        "description": find_description(m, manifest),
        "homepage": find_homepage(m),
        "version": find_version(m, manifest),
        "license": find_license(m, manifest),
        "license_file": find_license_file(root),
        "manifests": fact(m.present(), "repo root"),
        "bins": find_bins(m, root, manifest),
        "package_managers": managers,
        "commands": find_commands(m, root, managers, manifest),
        "companion_files": find_companions(root),
        "docs_dir": fact("docs/", "docs/") if docs.is_dir() else UNKNOWN,
        "ci_workflows": find_workflows(root),
        "repository": remote,
        "default_branch": find_default_branch(root),
        "deprecated": find_deprecated(m),
    }
    if with_size:
        facts["size"] = find_size(root)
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
