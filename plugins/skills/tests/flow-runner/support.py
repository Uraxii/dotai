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

import json  # noqa: E402
import tempfile  # noqa: E402
import textwrap  # noqa: E402

PRELUDE = "from dataclasses import dataclass\nfrom flow import *\n\n"
PLAYBOOK = "# Playbook\n\n## Work\n\nDo the work for {repo}.\n\n## Other\n\nOther text.\n"


class Skill:
    """A temp runbook with one flow file, driven through the engine with fakes."""

    def __init__(self, test, source: str, playbook: str = PLAYBOOK, load: bool = True):
        from flow import loader
        tmp = tempfile.TemporaryDirectory()
        test.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "skill"
        self.state = Path(tmp.name).resolve() / ".flow"
        (self.root / "flows").mkdir(parents=True)
        (self.root / "playbooks").mkdir()
        self.file = self.root / "flows" / "main.py"
        self.file.write_text(PRELUDE + textwrap.dedent(source))
        (self.root / "playbooks" / "p.md").write_text(playbook)
        self.flow = loader.load_flow(self.file, self.root) if load else None

    def start(self, inputs=None, commands=None, effects=None):
        from flow import codec, engine, testing
        self.effects = effects or testing.FakeEffects(commands or {})
        parsed = codec.parse(self.flow.inputs, inputs or {})
        self.run = engine.start(self.flow, self.file, parsed, self.root, self.state, self.effects)
        return self.replay()

    def replay(self, **options):
        from flow import engine
        return engine.replay(self.run, self.effects, **options)

    def answer(self, name: str, raw, **options):
        from flow import engine
        return engine.answer(self.run, name, raw, self.effects, **options)

    def reopen(self):
        from flow import journal
        with journal.opened(None, self.root, self.state, write=True) as run:
            self.run = run

    def paths(self) -> list[str]:
        return list(self.run.journal.entries)

    def records(self) -> list[dict]:
        return [json.loads(line) for line in self.run.journal.file.read_text().splitlines()]
