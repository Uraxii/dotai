# usage: python3 <skill>/scripts/flow <command> [args]   (see: flow --help)
"""Bootstrap. `python3 scripts/flow` runs this file as a script, not as a
package, so it puts `scripts/` on sys.path and hands over to `flow.cli`."""
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    found = ".".join(str(part) for part in sys.version_info[:3])
    print(f"flow: needs Python 3.11 or later, found {found}", file=sys.stderr)
    raise SystemExit(2)

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from flow.cli import main  # noqa: E402

raise SystemExit(main(sys.argv[1:]))
