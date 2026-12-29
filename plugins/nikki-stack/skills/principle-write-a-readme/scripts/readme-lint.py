#!/usr/bin/env python3
"""Lints a README.md against evidence-based structure and content rules.

Usage:
    readme-lint.py README.md [--repo DIR] [--profile default|standard-readme]
                   [--type docs|collection] [--json] [--disable a,b]

--repo turns on the checks that read repository files and facts.
--profile standard-readme applies the strict Standard Readme thresholds.
--type names a project type that the facts cannot show: docs needs no
Install or Usage; collection (plugin sets, hook sets, dotfiles) needs a
catalog of its parts in place of Usage.
Exit 0 when no FAIL, 1 on a FAIL, 2 on a usage or internal error.
No network.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# python3 -I leaves the script's folder off sys.path; the modules live there.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from discover import discover  # noqa: E402

from readme_lint import CHECK_IDS, lint, ref  # noqa: E402
from readme_lint.finding import Level  # noqa: E402

PROFILES = ("default", "standard-readme")
PROJECT_TYPES = ("docs", "collection")
NOT_MARKDOWN = frozenset({".rst", ".adoc", ".asciidoc", ".txt", ".org"})
# C0 and C1 controls: a README must not start a new line or a terminal
# escape in the lint output.
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def printable(text: str) -> str:
    return CONTROL.sub(lambda m: f"\\x{ord(m.group(0)):02x}", text)


def check_list(value: str) -> frozenset[str]:
    ids = frozenset(v for v in value.split(",") if v)
    unknown = ids - CHECK_IDS
    if unknown:
        raise argparse.ArgumentTypeError(
            f"unknown check(s): {', '.join(sorted(unknown))}. "
            f"Known checks: {', '.join(sorted(CHECK_IDS))}")
    return ids


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="readme-lint.py",
                                     allow_abbrev=False)
    parser.add_argument("readme", metavar="README")
    parser.add_argument("--repo", metavar="DIR",
                        help="repository root; turns on the file checks")
    parser.add_argument("--profile", choices=PROFILES, default="default")
    parser.add_argument("--type", choices=PROJECT_TYPES,
                        help="project type, when the facts cannot show it")
    parser.add_argument("--json", action="store_true",
                        help="print findings as JSON")
    parser.add_argument("--disable", type=check_list, action="append",
                        default=[], metavar="IDS",
                        help="comma-separated check ids to skip")
    args = parser.parse_args(argv)
    suffix = Path(args.readme).suffix.lower()
    if suffix in NOT_MARKDOWN:
        parser.error(f"{args.readme} is not Markdown ({suffix}); convert it "
                     "to README.md first")
    try:
        args.text = Path(args.readme).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        parser.error(f"cannot read {args.readme}: {error}")
    if args.repo is not None and not Path(args.repo).is_dir():
        parser.error(f"--repo is not a directory: {args.repo}")
    return args


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    try:
        return report(args)
    except Exception as error:  # noqa: BLE001 - exit 1 means a FAIL finding
        print(f"readme-lint.py: internal error: {type(error).__name__}: "
              f"{error}", file=sys.stderr)
        return 2


def report(args: argparse.Namespace) -> int:
    repo = Path(args.repo) if args.repo is not None else None
    facts = discover(repo, with_size=False) if repo is not None else {}
    found = lint(args.text, Path(args.readme), repo, facts,
                 args.profile == "standard-readme",
                 frozenset().union(*args.disable), args.type)
    failed = sum(1 for _, f in found if f.level is Level.FAIL)
    warnings = sum(1 for _, f in found if f.level is Level.WARN)
    if args.json:
        print(json.dumps({
            "path": args.readme, "failed": failed, "warnings": warnings,
            "findings": [{"level": f.level.value, "line": f.line,
                          "check": c.id, "message": f.message, "fix": f.fix,
                          "ref": ref(c)} for c, f in found]}, indent=2))
    else:
        readme = printable(args.readme)
        for check, finding in found:
            print(f"{finding.level.value}  {readme}:{finding.line} "
                  f"{check.id}: {printable(finding.message)}\n"
                  f"      fix: {printable(finding.fix)}\n"
                  f"      ref: {ref(check)}")
        print(f"readme-lint.py: {readme}: {failed} failed, "
              f"{warnings} warnings")
    return 1 if failed else 0


if __name__ == "__main__":
    # A legacy Windows code page cannot encode every README character.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
