"""Split PowerShell hook start cost: wall vs CPU, per added step (X3 limiter).

Usage: python3 pwsh_cost_split.py PWSH [RUNS]
Each row adds one step a hook takes. CPU close to wall means the start is
CPU-bound (runtime start and JIT), not I/O.
"""
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path

__all__ = ["STEPS"]

PROTO = Path(__file__).resolve().parent.parent
MS_PER_SEC = 1000
DEFAULT_RUNS = 11
STEPS = [
    ("exit 0", "exit 0"),
    ("Join-Path (module autoload)", "$null = Join-Path a b"),
    ("ConvertFrom-Json (module autoload)", "$null = '{}' | ConvertFrom-Json"),
    ("Import-Module HookIO.psm1", f"Import-Module '{PROTO / 'primitives/HookIO.psm1'}'"),
]


def measure(pwsh: str, command: str, runs: int) -> tuple[float, float]:
    walls, cpus = [], []
    for _ in range(runs):
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        start = time.perf_counter()
        subprocess.run([pwsh, "-NoProfile", "-NonInteractive", "-Command", command], check=True, capture_output=True)
        walls.append((time.perf_counter() - start) * MS_PER_SEC)
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        cpus.append((after.ru_utime + after.ru_stime - before.ru_utime - before.ru_stime) * MS_PER_SEC)
    return statistics.median(walls), statistics.median(cpus)


def main() -> int:
    pwsh = sys.argv[1]
    runs = int(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_RUNS
    print(f"{'step':<38} {'wall ms':>8} {'cpu ms':>8}   (median of {runs})")
    for label, command in STEPS:
        wall, cpu = measure(pwsh, command, runs)
        print(f"{label:<38} {wall:8.0f} {cpu:8.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
