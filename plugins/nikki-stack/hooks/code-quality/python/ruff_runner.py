#!/usr/bin/env python3
"""Run Ruff on a pending file text with the project's own Ruff config.

Usage: ruff_runner.py check|settings, with a JSON request on stdin and a
JSON answer on stdout.

check: {"ruff", "path", "root", "codes", "content"} gives
{"findings": [{"code", "line"}] or null, "problem"}.
settings: {"path", "root", "changes": [{"path", "text"}]} gives the paths of
the changes that can change the Ruff result of the file.

When the project has a Ruff config, Ruff runs with it, and a rule that the
project ignores is never selected.
"""

from __future__ import annotations

import functools
import json
import os
import re
import subprocess
import sys
import tomllib
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import NamedTuple

DEFAULT_LINE_LENGTH = 80
# In ruff's order of precedence within one directory.
RUFF_CONFIG_NAMES = (".ruff.toml", "ruff.toml", "pyproject.toml")
RUFF_GIT_IGNORE_NAMES = (".gitignore", ".ignore")
IGNORE_KEYS = ("ignore", "extend-ignore")
SELECT_KEYS = ("select", "extend-select")
RUFF_EXTENDS_MAX = 10
EDITORCONFIG_LINE_LENGTH = re.compile(
    r"^\s*max_line_length\s*=\s*(\d+)\s*$", re.MULTILINE
)
RUFF_EXCLUDED = "Ignored path via"
RUFF_EXCLUDED_PROBLEM = (
    "skips this file under its exclude settings "
    "(the project's or ruff's defaults)"
)
RUFF_GITIGNORED_PROBLEM = "skips this file, as git ignores it"
RUFF_IGNORE_UNKNOWN = (
    "could not tell whether a .ignore file or git excludes this file"
)


class Finding(NamedTuple):
    code: str
    line: int


class RunResult(NamedTuple):
    findings: tuple[Finding, ...] | None
    problem: str


class Target(NamedTuple):
    content: str
    path: Path
    codes: frozenset[str]
    root: Path


def parents_within(path: Path, root: Path) -> Iterator[Path]:
    """Yield the file's directory, then each parent, ending at root."""
    for directory in path.parents:
        yield directory
        if directory == root:
            return


@functools.cache
def ruff_lint_tables(config: Path) -> tuple[Mapping[str, object], ...]:
    """Return the config's ruff tables, or () when it has no ruff section."""
    try:
        data = tomllib.loads(config.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ({},)
    if config.name == "pyproject.toml":
        tool = data.get("tool")
        section = tool.get("ruff") if isinstance(tool, dict) else None
        if not isinstance(section, dict):
            return ()
        data = section
    # A [lint] setting replaces the same deprecated top-level setting.
    lint = data.get("lint")
    return ({**data, **lint},) if isinstance(lint, dict) else (data,)


def ruff_config(path: Path, root: Path) -> Path | None:
    for directory in parents_within(path, root):
        for name in RUFF_CONFIG_NAMES:
            candidate = directory / name
            if candidate.is_file() and ruff_lint_tables(candidate):
                return candidate
    return None


def as_strings(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def ruff_chain(config: Path) -> Iterator[Path]:
    """The config, then each config it `extend`s, as ruff loads them."""
    seen: set[Path] = set()
    current: Path | None = config
    while current is not None and current not in seen and (
        len(seen) < RUFF_EXTENDS_MAX
    ):
        seen.add(current)
        yield current
        tables = ruff_lint_tables(current)
        extend = tables[0].get("extend") if tables else None
        # Ruff expands `~` and environment variables in `extend`.
        # Ruff joins `extend` to the path it read, through symlinks.
        current = Path(os.path.normpath(
            current.parent / os.path.expandvars(os.path.expanduser(extend))
        )) if isinstance(extend, str) else None


def ruff_tables(config: Path) -> Iterator[Mapping[str, object]]:
    for linked in ruff_chain(config):
        yield from ruff_lint_tables(linked)


def ruff_live_tables(config: Path) -> list[Mapping[str, object]]:
    """The tables whose rule selectors still count: a config that sets
    `select` resets what the configs it extends selected and ignored."""
    live: list[Mapping[str, object]] = []
    for linked in ruff_chain(config):
        tables = ruff_lint_tables(linked)
        live += tables
        if any("select" in table for table in tables):
            break
    return live


def ruff_setting(
    setting: Path, code: Path, root: Path, text: str | None
) -> bool:
    """A config in the Ruff chain of the code file, or a Ruff config at
    the current one or closer to the code, which Ruff would use instead."""
    config = ruff_config(code, root)
    if config is not None and setting in {
        linked.resolve() for linked in ruff_chain(config)
    }:
        return True
    if setting.name in RUFF_GIT_IGNORE_NAMES:
        return setting.parent in parents_within(code, root)
    if setting.parts[-3:] == (".git", "info", "exclude") or setting in {
        Path(excludes).resolve() for excludes in global_git_excludes()
    }:
        return True
    if setting.name == ".editorconfig":
        return config is None and setting == root / ".editorconfig"
    if setting.name not in RUFF_CONFIG_NAMES:
        return False
    nearer = parents_within(code, config.parent if config else root)
    if config is not None and setting.parent == config.parent and (
        RUFF_CONFIG_NAMES.index(setting.name)
        > RUFF_CONFIG_NAMES.index(config.name)
    ):
        return False
    return setting.parent in list(nearer) and declares_ruff(setting, text)


def declares_ruff(setting: Path, text: str | None) -> bool:
    """Whether a Ruff config name holds a Ruff config: a pyproject.toml
    only with a [tool.ruff] table, in its new text when the edit writes
    one. A pending text that does not parse counts."""
    if setting.name != "pyproject.toml":
        return True
    if text is None:
        return setting.is_file() and bool(ruff_lint_tables(setting))
    try:
        tool = tomllib.loads(text).get("tool")
    except ValueError:
        return True
    return isinstance(tool, dict) and isinstance(tool.get("ruff"), dict)


def selected_by(code: str, selectors: frozenset[str]) -> bool:
    return any(
        selector == "ALL" or code.startswith(selector)
        for selector in selectors
    )


def line_length(root: Path) -> int:
    try:
        text = (root / ".editorconfig").read_text(encoding="utf-8")
    except (OSError, ValueError):
        return DEFAULT_LINE_LENGTH
    match = EDITORCONFIG_LINE_LENGTH.search(text)
    return int(match.group(1)) if match else DEFAULT_LINE_LENGTH


@functools.cache
def global_git_excludes() -> tuple[str, ...]:
    """The excludes files Ruff can read: its matcher reads core.excludesFile
    from ~/.gitconfig, else from the XDG git config, not from the
    repository's own or from $GIT_CONFIG_GLOBAL. An empty or repeated
    setting gives more than one candidate."""
    config = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    default = os.path.join(config, "git", "ignore")
    values: list[str] = []
    for source in (
        os.path.expanduser("~/.gitconfig"), os.path.join(config, "git", "config"),
    ):
        try:
            values = subprocess.run(
                ["git", "config", "--file", source, "--get-all",
                 "core.excludesFile"],
                stdin=subprocess.DEVNULL, capture_output=True, text=True,
                timeout=1, check=False,
            ).stdout.splitlines()
        except (OSError, subprocess.SubprocessError):
            values = []
        if values:
            break
    candidates = [
        os.path.expanduser(value.strip()) if value.strip() else os.devnull
        for value in values
    ]
    if any(value == os.devnull for value in candidates):
        candidates.append(default)
    return tuple(dict.fromkeys(candidates)) or (default,)


def git_matches(target: Target, path: Path, *options: str) -> bool | None:
    """Whether git ignores the file, or None when git cannot tell (no
    git, no repository, or a path beyond a symlinked folder)."""
    # Ruff, like git, uses the ignore rules of the file's own repository,
    # also a nested one.
    repository = next((
        folder for folder in parents_within(path, target.root)
        if (folder / ".git").exists()
    ), target.root)
    try:
        process = subprocess.run(
            ["git", *options, "check-ignore", "-q", "--no-index",
             str(path)],
            cwd=repository, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            timeout=1, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return {0: True, 1: False}.get(process.returncode)


def respects_gitignore(code: Path, root: Path) -> bool:
    config = ruff_config(code, root)
    return next((
        table["respect-gitignore"] for table in ruff_tables(config)
        if "respect-gitignore" in table
    ), True) if config is not None else True


def ruff_ignore_skip(target: Target) -> RunResult | None:
    """Ruff skips a file that git or a `.ignore` file ignores in its own
    runs, but not one given on stdin, so the hook asks git. Tracked files
    count, as Ruff matches only the ignore rules. Git cannot match `.ignore`
    files, and a run from the root can use another `respect-gitignore`
    than the file's own config, so those cases are unknown."""
    respects = {
        respects_gitignore(target.path, target.root),
        respects_gitignore(target.root / "_.py", target.root),
    }
    if respects == {False}:
        return None
    # Ruff matches case-sensitively, whatever git's core.ignoreCase says.
    excludes = global_git_excludes()

    def answers(path: Path) -> set[bool | None]:
        # Ruff matches case-sensitively, whatever core.ignoreCase says.
        return {
            git_matches(
                target, path, "-c", f"core.excludesFile={excludes_file}",
                "-c", "core.ignoreCase=false",
            ) for excludes_file in excludes
        }

    found = answers(target.path)
    real = target.path.resolve()
    # Git does not match a path through a symlinked folder; the real path
    # can be ignored by other rules, so an ignored real path is unknown.
    if found == {None} and real != target.path:
        found |= {True} & answers(real)
    # A `.ignore` can also un-ignore what git ignores, with `!name`, and
    # git does not read a symlinked .gitignore, which Ruff follows.
    unmatched = any(
        (folder / ".ignore").is_file() or (folder / ".gitignore").is_symlink()
        for folder in {
            *parents_within(target.path, target.root),
            *parents_within(real, target.root),
        }
    )
    if respects == {True} and found == {True} and not unmatched:
        return RunResult((), RUFF_GITIGNORED_PROBLEM)
    if True in found or unmatched:
        return RunResult(None, RUFF_IGNORE_UNKNOWN)
    return None


def ruff_ignores(rule: str, tables: list[Mapping[str, object]]) -> bool:
    """Whether the config's last word on the rule is an ignore. Ruff reads
    the extended configs first; in one config the most specific selector
    wins, and an ignore wins a tie."""
    ignored = False
    for table in reversed(tables):
        covering = [
            (0 if selector == "ALL" else len(selector), key in IGNORE_KEYS)
            for key in (*SELECT_KEYS, *IGNORE_KEYS)
            for selector in as_strings(table.get(key))
            if selector == "ALL" or rule.startswith(selector)
        ]
        if covering:
            ignored = max(covering)[1]
    return ignored


def ruff_arguments(target: Target) -> list[str]:
    """Select the guideline codes the project's config does not name, so a
    code it selects or ignores, in any config it extends, is ruff's call."""
    codes = ",".join(sorted(target.codes))
    config = ruff_config(target.path, target.root)
    if config is not None:
        tables = ruff_live_tables(config)
        named = frozenset(
            selector for table in tables
            for key in (*SELECT_KEYS, *IGNORE_KEYS)
            for selector in as_strings(table.get(key))
        )
        added = sorted(
            code for code in target.codes if not selected_by(code, named)
        )
        # A selector on the command line beats the config, so a narrower
        # rule the config ends up ignoring goes on the command line too.
        narrower = sorted({
            selector for table in tables for key in IGNORE_KEYS
            for selector in as_strings(table.get(key))
            if any(selector.startswith(code) for code in added)
            and ruff_ignores(selector, tables)
        })
        # A rule the config selects again inside such an ignore is selected
        # on the command line too, where the more specific selector wins.
        added += sorted({
            selector for table in tables for key in SELECT_KEYS
            for selector in as_strings(table.get(key))
            if any(selector.startswith(code) for code in narrower)
            and selector not in narrower
            and not ruff_ignores(selector, tables)
        })
        preview = any("preview" in table for table in ruff_tables(config))
        return [
            "--verbose", "--force-exclude",
            *([] if preview else ["--preview"]),
            *(["--extend-select", ",".join(added)] if added else []),
            *(["--extend-ignore", ",".join(narrower)] if narrower else []),
        ]
    length = str(line_length(target.root))
    return [
        "--isolated", "--preview", "--line-length", length, "--select", codes,
    ]


def run_ruff(executable: str, target: Target) -> RunResult:
    skip = ruff_ignore_skip(target)
    if skip is not None:
        return skip
    # Bytes, so the source reaches Ruff without the newline changes of text
    # mode on Windows. The hook that starts this script holds the time limit.
    process = subprocess.run(
        [
            executable, "check", *ruff_arguments(target), "--output-format",
            "json", "--stdin-filename", str(target.path), "-",
        ],
        input=target.content.encode("utf-8", "surrogateescape"),
        cwd=target.root, capture_output=True, check=False,
    )
    if RUFF_EXCLUDED in process.stderr.decode("utf-8", "replace"):
        return RunResult((), RUFF_EXCLUDED_PROBLEM)
    try:
        rows = json.loads(process.stdout)
        findings = tuple(
            Finding(row["code"], int(row["location"]["row"]))
            for row in rows if selected_by(row["code"] or "", target.codes)
        )
        unparsed = any(row["code"] in (None, "invalid-syntax") for row in rows)
    except (ValueError, TypeError, KeyError):
        return RunResult(None, "output was not understood")
    if unparsed:
        return RunResult(None, f"could not parse {target.path.name}")
    return RunResult(findings, "")


def check(request: dict[str, object]) -> dict[str, object]:
    result = run_ruff(request["ruff"], Target(
        request["content"], Path(request["path"]),
        frozenset(request["codes"]), Path(request["root"]),
    ))
    found = result.findings
    return {
        "findings": None if found is None else [f._asdict() for f in found],
        "problem": result.problem,
    }


def changed_settings(request: dict[str, object]) -> list[str]:
    code, root = Path(request["path"]), Path(request["root"])
    return [
        change["path"] for change in request["changes"]
        if ruff_setting(Path(change["path"]), code, root, change["text"])
    ]


COMMANDS: dict[str, Callable[[dict[str, object]], object]] = {
    "check": check, "settings": changed_settings,
}

if __name__ == "__main__":
    json.dump(COMMANDS[sys.argv[1]](json.load(sys.stdin.buffer)), sys.stdout)
