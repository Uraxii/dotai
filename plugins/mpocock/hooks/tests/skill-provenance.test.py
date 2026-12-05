"""Every mpocock skill names its license and the upstream commit it came from.

Usage: python3 plugins/mpocock/hooks/tests/skill-provenance.test.py [SKILLS_DIR]
SKILLS_DIR defaults to plugins/mpocock/skills.
"""

import re
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2] / "skills"
SOURCE = (
    r"^  source: https://github\.com/mattpocock/skills/tree/[0-9a-f]{{40}}"
    r"/skills/(engineering|productivity|misc)/{name}$"
)


def frontmatter(text: str) -> str:
    return text.split("\n---\n", 1)[0] if text.startswith("---\n") else ""


def problems(skills: Path) -> list[str]:
    found = []
    skill_mds = sorted(skills.glob("*/SKILL.md"))
    if not skill_mds:
        return [f"{skills} has no skills"]
    for skill_md in skill_mds:
        header = frontmatter(skill_md.read_text(encoding="utf-8"))
        name = skill_md.parent.name
        if not re.search(r"^license: MIT$", header, re.MULTILINE):
            found.append(f"{name}: add `license: MIT` to the frontmatter")
        if not re.search(SOURCE.format(name=re.escape(name)), header, re.MULTILINE):
            found.append(
                f"{name}: add metadata.source, the upstream skills/<bucket>/{name} "
                "path at a full commit SHA"
            )
    return found


failures = problems(Path(sys.argv[1]) if len(sys.argv) > 1 else SKILLS)
for failure in failures:
    print(f"  FAIL  {failure}")
print(f"skill-provenance: {len(failures)} failed")
sys.exit(1 if failures else 0)
