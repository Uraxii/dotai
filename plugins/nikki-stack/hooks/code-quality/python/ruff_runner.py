#!/usr/bin/env python3
"""Run Ruff on one file, and drop the codes that the project ignores.

Usage: ruff_runner.py PATH SELECTOR...

Prints one `PATH:LINE: SELECTOR` line for each finding.
"""

from __future__ import annotations

import json
import os
import string
import subprocess
import sys
import tomllib
from collections.abc import Iterator, Mapping
from pathlib import Path

# In the order that Ruff prefers them in one directory.
CONFIG_NAMES = (".ruff.toml", "ruff.toml", "pyproject.toml")
IGNORE_KEYS = ("ignore", "extend-ignore")
# The selectors that cover the codes of more than one linter.
GROUP_SELECTORS = ("C", "PL", "T")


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


def ignored_selectors(path: Path) -> list[str]:
    ignored: list[str] = []
    for settings in config_chain(path):
        for table in (settings, settings.get("lint", {})):
            for key in IGNORE_KEYS:
                ignored += table.get(key, [])
    return ignored


def is_ignored(code: str, selector: str) -> bool:
    """`E` ignores E722, and not ERA001, which is of a different linter."""
    if selector == "ALL":
        return True
    linter = code.rstrip(string.digits)
    whole = len(selector) >= len(linter) or selector in GROUP_SELECTORS
    return whole and code.startswith(selector)


def main(path: str, *selectors: str) -> None:
    process = subprocess.run(
        [
            "ruff", "check", "--no-fix", "--no-cache", "--force-exclude",
            # One code that Ruff does not know stops the run, so it gets `ALL`.
            "--extend-select", "ALL", "--output-format", "json",
            path,
        ],
        capture_output=True, check=False,
    )
    # A selector on the command line overrides an ignore in the config.
    ignored = ignored_selectors(Path(path))
    for finding in json.loads(process.stdout):
        code = finding["code"] or ""
        if any(is_ignored(code, selector) for selector in ignored):
            continue
        for selector in filter(code.startswith, selectors):
            print(f"{path}:{finding['location']['row']}: {selector}")


if __name__ == "__main__":
    main(*sys.argv[1:])
