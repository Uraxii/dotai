#!/usr/bin/env python3
"""Run Ruff on one file, and drop the codes that the project ignores.

Usage: ruff_runner.py PATH SELECTOR...

Prints one `PATH:LINE: SELECTOR` line for each finding.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tomllib
from collections.abc import Iterator, Mapping
from pathlib import Path

# In the order that Ruff prefers them in one directory.
CONFIG_NAMES = (".ruff.toml", "ruff.toml", "pyproject.toml")
IGNORE_KEYS = ("ignore", "extend-ignore")
# The code of a syntax error, which changed between Ruff versions.
SYNTAX_ERROR_CODES = ("", "E999", "invalid-syntax")


def ruff_settings(config: Path) -> Mapping[str, object] | None:
    try:
        data = tomllib.loads(config.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if config.name == "pyproject.toml":
        return data.get("tool", {}).get("ruff")
    return data


def config_chain(path: Path) -> Iterator[Mapping[str, object]]:
    """Yield the settings nearest to the file, then each that they extend."""
    candidates = [
        directory / name for directory in path.parents for name in CONFIG_NAMES
    ]
    config = next((c for c in candidates if ruff_settings(c) is not None), None)
    seen = set()
    while config and config not in seen:
        seen.add(config)
        settings = ruff_settings(config) or {}
        yield settings
        extend = settings.get("extend")
        if not extend:
            return
        expanded = os.path.expandvars(os.path.expanduser(extend))
        config = (config.parent / expanded).resolve()


def ignored_prefixes(path: Path) -> tuple[str, ...]:
    ignored: list[str] = []
    for settings in config_chain(path):
        for table in (settings, settings.get("lint", {})):
            for key in IGNORE_KEYS:
                ignored += table.get(key, [])
    return tuple("" if code == "ALL" else code for code in ignored)


def main(path: str, *selectors: str) -> None:
    command = [
        "ruff", "check", "--no-fix", "--no-cache", "--force-exclude",
        "--extend-select", ",".join(selectors), "--output-format", "json", path,
    ]
    try:
        process = subprocess.run(command, capture_output=True, check=False)
    except FileNotFoundError:
        sys.exit(127)
    # A selector on the command line overrides an ignore in the config.
    ignored = ignored_prefixes(Path(path))
    for finding in json.loads(process.stdout):
        code = finding["code"] or ""
        if code in SYNTAX_ERROR_CODES:
            print(f"{path}:{finding['location']['row']}: invalid-syntax")
        if code.startswith(ignored):
            continue
        for selector in filter(code.startswith, selectors):
            print(f"{path}:{finding['location']['row']}: {selector}")


if __name__ == "__main__":
    main(*sys.argv[1:])
