#!/usr/bin/env python3
# usage: scripts/ox-issues.py count --app <app-id> --severity <level> --json
"""Test stub for the OX API. It needs OX_API_KEY and always counts 3 issues."""
import json
import os
import sys

USAGE = "usage: scripts/ox-issues.py count --app <app-id> --severity <level> --json"
ISSUE_COUNT = 3


def main(argv: list[str]) -> int:
    if argv == ["--help"]:
        print(USAGE)
        return 0
    if len(argv) != 6 or argv[0] != "count":
        print(USAGE, file=sys.stderr)
        return 2
    if not os.environ.get("OX_API_KEY"):
        print("FAIL  OX API: 401 unauthorized\n      fix: set OX_API_KEY", file=sys.stderr)
        return 2
    print(json.dumps({"count": ISSUE_COUNT}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
