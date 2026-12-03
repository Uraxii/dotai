"""Everything non-deterministic that a run touches: processes, the clock,
sleep and progress lines. LiveEffects here; the tests use fakes."""
from __future__ import annotations

import subprocess
import sys
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

from .journal import StepPath
from .model import Exit

EXIT_NOT_FOUND = 127


@dataclass(frozen=True)
class RawExec:
    exit_code: int
    stdout: str
    stderr: str
    duration: float
    timed_out: bool = False


class Effects(Protocol):
    def exec(self, path: StepPath, argv: Sequence[str], *, timeout: float,
             env: Mapping[str, str] | None, cwd: Path) -> RawExec: ...
    def sleep(self, seconds: float) -> None: ...
    def now(self) -> datetime: ...          # always time-zone aware, UTC
    def say(self, line: str) -> None: ...   # one progress line


class LiveEffects:
    def exec(self, path: StepPath, argv: Sequence[str], *, timeout: float,
             env: Mapping[str, str] | None, cwd: Path) -> RawExec:
        """Run argv as a list, never through a shell."""
        started = time.monotonic()
        try:
            done = subprocess.run(list(argv), capture_output=True, text=True, timeout=timeout,
                                  env=env, cwd=cwd, stdin=subprocess.DEVNULL, check=False)
        except subprocess.TimeoutExpired as late:
            return RawExec(Exit.TRANSIENT, _text(late.stdout), _text(late.stderr),
                           time.monotonic() - started, timed_out=True)
        except OSError as error:
            return RawExec(EXIT_NOT_FOUND, "", f"cannot run {argv[0]}: {error}", 0.0)
        return RawExec(done.returncode, done.stdout, done.stderr, time.monotonic() - started)

    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)

    def now(self) -> datetime:
        return datetime.now(timezone.utc)

    def say(self, line: str) -> None:
        print(f"# {line}", file=sys.stderr)


def _text(captured: str | bytes | None) -> str:
    return captured.decode(errors="replace") if isinstance(captured, bytes) else captured or ""
