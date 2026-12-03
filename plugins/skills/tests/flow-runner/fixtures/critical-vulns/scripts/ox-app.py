#!/usr/bin/env python3
# usage: scripts/ox-app.py verify <app-id> --repo <repo>
"""Test stub for the OX API. It knows one application and one repository."""
import sys

USAGE = "usage: scripts/ox-app.py verify <app-id> --repo <repo>"
LINKED = {"5f3a9c0de1b2a3c4d5e6f7a8": "github.com/acme/billing-api"}


def main(argv: list[str]) -> int:
    if argv == ["--help"]:
        print(USAGE)
        return 0
    if len(argv) != 4 or argv[0] != "verify" or argv[2] != "--repo":
        print(USAGE, file=sys.stderr)
        return 2
    app_id, repo = argv[1], argv[3]
    if LINKED.get(app_id) == repo:
        return 0
    print(f"FAIL  app {app_id}: not linked to {repo}\n"
          "      fix: return the application whose repository URL is this repo")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
