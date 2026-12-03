"""Shared paths for the flow-runner tests. Importing it puts the master copy
of the runner on sys.path as the package `flow`."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "skills" / "skill-quality" / "scripts"
RUNNER = SCRIPTS / "flow"
FIXTURE = HERE / "fixtures" / "critical-vulns"

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
