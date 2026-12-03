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
from dataclasses import dataclass  # noqa: E402
from datetime import datetime, timedelta, timezone  # noqa: E402
from typing import Any  # noqa: E402

from flow.effects import RawExec  # noqa: E402
from flow.journal import step_name  # noqa: E402

FIRST_INSTANT = datetime(2026, 1, 1, tzinfo=timezone.utc)


@dataclass(frozen=True)
class FakeExec:
    exit: int = 0
    stdout: Any = ""          # a str, or a JSON value that is dumped
    stderr: str = ""
    timed_out: bool = False


class FakeEffects:
    """engine.Effects. exec pops the next FakeExec for the step id being run;
    sleep returns at once; now() counts seconds from a fixed instant."""

    def __init__(self, commands=None):
        self.queues = {name: list(items) for name, items in (commands or {}).items()}
        self.ran: list[list[str]] = []
        self.said: list[str] = []
        self.slept: list[float] = []
        self.ticks = 0

    def exec(self, path, argv, *, timeout, env, cwd) -> RawExec:
        queue = self.queues.get(step_name(path))
        if not queue:
            raise LookupError(f"no fake command result is left for {path}")
        fake = queue.pop(0)
        self.ran.append(list(argv))
        stdout = fake.stdout if isinstance(fake.stdout, str) else json.dumps(fake.stdout)
        return RawExec(fake.exit, stdout, fake.stderr, 0.0, fake.timed_out)

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)

    def now(self) -> datetime:
        self.ticks += 1
        return FIRST_INSTANT + timedelta(seconds=self.ticks)

    def say(self, line: str) -> None:
        self.said.append(line)


class SealedEffects(FakeEffects):
    """Any effect is an error. Used to replay a finished run."""

    def exec(self, path, argv, **_):
        raise LookupError(f"replay ran the command at {path} again")

    def sleep(self, seconds: float) -> None:
        raise LookupError("replay slept again")

    def now(self) -> datetime:
        raise LookupError("replay read the clock again")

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
        from flow import codec, engine
        self.effects = effects or FakeEffects(commands or {})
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
        self.run = journal.open_run(None, self.root, self.state)

    def paths(self) -> list[str]:
        return list(self.run.journal.entries)

    def records(self) -> list[dict]:
        file = self.run.journal.file
        lines = file.read_text().splitlines() if file.exists() else []
        return [json.loads(line) for line in lines]
