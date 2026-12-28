#!/usr/bin/env python3
"""Flag Python comprehensions that should be explicit for loops.

Usage: code_quality.py PATH

CQ001: comprehension with more than one for clause.
CQ002: call that takes a call as argument inside a comprehension.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path
from typing import NamedTuple

COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
MAX_FOR_CLAUSES = 1


class Finding(NamedTuple):
    path: Path
    line: int
    rule: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.rule} {self.message}"


def has_call_argument(call: ast.Call) -> bool:
    arguments = [*call.args, *(keyword.value for keyword in call.keywords)]
    unstarred = [
        argument.value if isinstance(argument, ast.Starred) else argument
        for argument in arguments
    ]
    return any(isinstance(argument, ast.Call) for argument in unstarred)


def check_source(source: str, path: Path) -> list[Finding]:
    """Return findings for one module; raise SyntaxError if unparseable."""
    findings = []
    nested_calls: set[ast.Call] = set()
    tree = ast.parse(source.removeprefix("\ufeff"), str(path))
    for node in ast.walk(tree):
        if not isinstance(node, COMPREHENSIONS):
            continue
        clauses = len(node.generators)
        if clauses > MAX_FOR_CLAUSES:
            findings.append(Finding(
                path, node.lineno, "CQ001",
                f"comprehension has {clauses} for-clauses (limit "
                f"{MAX_FOR_CLAUSES}); rewrite as an explicit for loop",
            ))
        nested_calls.update(
            inner for inner in ast.walk(node)
            if isinstance(inner, ast.Call) and has_call_argument(inner)
        )
    for call in nested_calls:
        findings.append(Finding(
            path, call.lineno, "CQ002",
            "call takes a call as argument inside a comprehension; bind the "
            "inner result to a name in an explicit for loop",
        ))
    return sorted(findings)


if __name__ == "__main__":
    target = Path(sys.argv[1])
    print(*check_source(target.read_text(encoding="utf-8"), target), sep="\n")
