"""Wall time per hook call, bash vs Python vs PowerShell 7 (gates X3, X4).

Usage: python3 hook_start_time.py PWSH [RUNS]
Runs every side RUNS times, interleaved (A, B, C, A, B, C, ...). Each run
checks its output, so a crash or an empty result counts as an error, not a
fast run. Prints median, p90, min, max in ms, and the error count.
"""
import importlib.util
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

__all__ = ["Side"]

HERE = Path(__file__).resolve().parent
PROTO = HERE.parent
REPO = PROTO.parents[2]
MS_PER_SEC = 1000
DEFAULT_RUNS = 30
LARGE_FILE_LINES = 400
P90 = 0.9


@dataclass
class Side:
    name: str
    command: list[str]
    expect: str
    stdin: str = ""
    expect_exit: int = 0
    times_ms: list[float] = field(default_factory=list)
    errors: int = 0


def setup(tmp: Path) -> dict[str, Path]:
    pstack = tmp / "pstack"
    shutil.copytree(REPO / "plugins/pstack/hooks", pstack / "hooks")
    shunt = tmp / "shunt"
    shutil.copytree(REPO / "plugins/shunt/hooks", shunt / "hooks")
    shutil.copy(PROTO / "ports/shunt/check-file-size.ps1", shunt / "hooks")
    (shunt / "hooks/lib").mkdir()
    shutil.copy(PROTO / "primitives/HookIO.psm1", shunt / "hooks/lib")
    loader = importlib.util.spec_from_file_location("contract_tests", PROTO / "contract_tests.py")
    contract_tests = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(contract_tests)
    (shunt / "hooks/lib/harness-data.json").write_text(contract_tests.harness_data())
    big = tmp / "big.txt"
    big.write_text("line\n" * LARGE_FILE_LINES)
    repo = tmp / "repo"
    (repo / ".ai").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    return {"pstack": pstack, "shunt": shunt, "big": big, "repo": repo}


def sides(pwsh: str, paths: dict[str, Path]) -> list[Side]:
    ps = [pwsh, "-NoProfile", "-NonInteractive", "-File"]
    read_input = '{"cwd": "%s", "tool_name": "Read", "tool_input": {"file_path": "%s"}}' % (paths["big"].parent, paths["big"])
    scratch = PROTO / "scratch-path"
    repo = str(paths["repo"])
    return [
        Side("pwsh bare start (-Command exit)", [pwsh, "-NoProfile", "-NonInteractive", "-Command", "exit 0"], ""),
        Side("pwsh session-start.ps1 (pstack)", [*ps, str(paths["pstack"] / "hooks/session-start.ps1")], "You have pstack"),
        Side("bash session-start.sh codex (pstack)", ["sh", str(paths["pstack"] / "hooks/session-start.sh"), "codex"], "You have pstack"),
        Side("pwsh check-file-size.ps1 deny (HookIO)", [*ps, str(paths["shunt"] / "hooks/check-file-size.ps1"), "--harness", "claude"], "400-line", read_input),
        Side("bash check-file-size deny", ["bash", str(paths["shunt"] / "hooks/check-file-size"), "--harness", "claude"], "400-line", read_input),
        Side("scratch path: bash (steer code)", ["bash", str(scratch / "scratch_path.sh"), str(REPO / "plugins/steer/hooks/block_markdown_edits.sh"), ".ai/x.md", repo], ""),
        Side("scratch path: python3 -I", [sys.executable, "-I", str(scratch / "scratch_path.py"), ".ai/x.md", repo], ""),
        Side("scratch path: pwsh HookIO", [*ps, str(scratch / "Test-ScratchPath.ps1"), ".ai/x.md", repo], ""),
    ]


def run_once(side: Side, env: dict[str, str]) -> None:
    start = time.perf_counter()
    done = subprocess.run(side.command, input=side.stdin, capture_output=True, text=True, env=env)
    elapsed = (time.perf_counter() - start) * MS_PER_SEC
    if done.returncode != side.expect_exit or side.expect not in done.stdout:
        side.errors += 1
        return
    side.times_ms.append(elapsed)


def main() -> int:
    pwsh = sys.argv[1]
    runs = int(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_RUNS
    print(f"uptime: {os.popen('uptime').read().strip()}; nproc: {os.cpu_count()}; runs per side: {runs}")
    with tempfile.TemporaryDirectory(prefix="bench-") as name:
        tmp = Path(name)
        paths = setup(tmp)
        env = {"PATH": os.environ["PATH"], "HOME": str(tmp), "CODEX_HOME": str(tmp / "codex"),
               "CLAUDE_PLUGIN_ROOT": str(paths["pstack"]), "LANG": "C.UTF-8"}
        all_sides = sides(pwsh, paths)
        for _ in range(runs):
            for side in all_sides:
                run_once(side, env)
    print(f"{'side':<42} {'median':>7} {'p90':>7} {'min':>7} {'max':>7} {'ok':>4} {'err':>4}")
    for side in all_sides:
        t = sorted(side.times_ms)
        if not t:
            print(f"{side.name:<42} no successful runs, errors {side.errors}")
            continue
        p90 = t[min(len(t) - 1, int(len(t) * P90))]
        print(f"{side.name:<42} {statistics.median(t):7.0f} {p90:7.0f} {t[0]:7.0f} {t[-1]:7.0f} {len(t):4d} {side.errors:4d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
