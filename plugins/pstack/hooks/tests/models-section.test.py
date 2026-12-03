"""The generator's restamp of a `## Models` section, which runs up to the next
`## ` heading outside a code fence, or to the end of the file.

Usage: python3 plugins/pstack/hooks/tests/models-section.test.py (Python 3.11+)
"""

import runpy
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
generator = runpy.run_path(str(REPO / "scripts/generate-plugin-manifests.py"))
START = "\n## Models\n\n"

passed = failed = 0


def expect_equal(name: str, expected: object, actual: object) -> None:
    global passed, failed
    if expected == actual:
        passed += 1
    else:
        failed += 1
        print(f"  FAIL  {name}\n    expected: {expected!r}")
        print(f"    actual:   {actual!r}")


def stamped(text: str) -> str:
    restamp, end = generator["restamp"], generator["next_section"]
    return restamp(text, START, end, "BODY", "test")


expect_equal("a heading after a blank line keeps one blank line",
             "\n## Models\n\nBODY\n\n## Next\n", stamped("\n## Models\n\nold\n\n## Next\n"))
expect_equal("a heading with no blank line before it gets one",
             "\n## Models\n\nBODY\n\n## Next\n", stamped("\n## Models\n\nold\n## Next\n"))
expect_equal("an empty section keeps its heading off the body",
             "\n## Models\n\nBODY\n\n## Next\n", stamped("\n## Models\n\n## Next\n"))
expect_equal("a `## ` line inside a fence does not end the section",
             "\n## Models\n\nBODY\n\n## Next",
             stamped("\n## Models\n\n```md\n## inside\n```\n\n## Next"))
expect_equal("a `## ` line in a ~~~ fence does not end the section",
             "\n## Models\n\nBODY\n\n## Next",
             stamped("\n## Models\n\n~~~\n```\n## inside\n~~~\n\n## Next"))
expect_equal("a last section keeps the file's trailing newline",
             "\n## Models\n\nBODY\n", stamped("\n## Models\n\nold\n"))
expect_equal("a last section with no trailing newline gets none",
             "\n## Models\n\nBODY", stamped("\n## Models\n\nold"))
try:
    stamped("# Title\n\nno models here\n")
    expect_equal("a missing start marker raises SystemExit",
                 "SystemExit", "no exception")
except SystemExit:
    expect_equal("a missing start marker raises SystemExit", True, True)

print(f"{Path(__file__).name}: {passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
