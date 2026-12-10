#!/usr/bin/env python3
"""Smoke: the harness installs one dotai plugin and its skills reach disk.

Copy to `harnesses/<id>/smoke/test_<id>_skills_load.py` (hyphens in the id
become underscores) and delete the TODO(add-harness) line below. The test reads
the install command and skill folders from `harness.json`, so it needs no
per-harness code. It skips when the CLI binary is not on PATH.
"""

import json
import os
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

# TODO(add-harness): rename this file, then delete this line.
HARNESS = Path(__file__).resolve().parents[1]
REPOSITORY = HARNESS.parents[1]
PLUGIN = "asd-ste100"
INSTALL_TIMEOUT_SEC = 120


class SkillsLoad(unittest.TestCase):
    def test_plugin_skill_reaches_a_skill_folder(self):
        profile = json.loads((HARNESS / "harness.json").read_text())
        binary = profile["cli"]["binary"]
        if shutil.which(binary) is None:
            self.skipTest(f"{binary} is not on PATH")
        command = profile["install"]["plugin"].replace("<plugin>", PLUGIN)
        with tempfile.TemporaryDirectory() as scratch:
            env = {**os.environ, "HOME": scratch}
            subprocess.run(
                shlex.split(command), cwd=scratch, env=env, check=True,
                timeout=INSTALL_TIMEOUT_SEC,
            )
            folders = profile["skills"]["repo_dirs"] + profile["skills"]["user_dirs"]
            roots = [Path(scratch, folder.replace("~/", "")) for folder in folders]
            found = [root for root in roots if any(root.glob("*/SKILL.md"))]
            self.assertTrue(found, f"no SKILL.md under {roots}")


if __name__ == "__main__":
    unittest.main()
