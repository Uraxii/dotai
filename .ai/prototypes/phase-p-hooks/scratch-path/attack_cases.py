"""Run the 10.2 path attack cases, plus extra cases, on bash, Python, and ps-7.

Usage: python3 attack_cases.py PWSH
Prints one row per case: expected, then each implementation's answer.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

__all__ = ["CASES"]

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
STEER = REPO / "plugins/steer/hooks/block_markdown_edits.sh"

# (input, expected, source): "plan" rows are table 10.2; "extra" rows are new.
CASES = [
    (".ai/notes.md", "inside", "plan"),
    ("../../etc/passwd", "outside", "plan"),
    ("/etc/passwd", "outside", "plan"),
    (".ai/..%2F..%2Fetc%2Fpasswd", "outside", "plan"),
    (".ai/sub/../../README.md", "outside", "plan"),
    (".ai/link.md", "outside", "plan"),
    (".ai/naïve.md", "inside", "plan"),
    (".ai/dirlink/x.md", "outside", "extra: .ai/dirlink is a symlink to a dir outside any repo"),
    (".ai/repolink/x.md", "outside", "extra: .ai/repolink is a symlink to another repo"),
    (".ai\\win.md", "inside", "extra: backslash separator"),
    ("sub/.ai/x.md", "outside", "extra: nested .ai"),
    (".AI/x.md", "outside", "extra: case on a case-sensitive file system"),
    ("{repo}/.ai/abs.md", "inside", "extra: absolute"),
    ("{repo}/.ai/../.ai/ok.md", "inside", "extra: dot-dot back into .ai"),
    (".ai", "outside", "extra: the folder itself"),
    (".ai/new/deep/x.md", "inside", "extra: missing parents"),
]


def build(tmp: Path) -> Path:
    repo = tmp / "repo"
    (repo / ".ai").mkdir(parents=True)
    (repo / "sub/.ai").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".ai/link.md").symlink_to("/etc/passwd")
    outside = tmp / "outside"
    outside.mkdir()
    (repo / ".ai/dirlink").symlink_to(outside)
    other = tmp / "other"
    other.mkdir()
    subprocess.run(["git", "init", "-q", str(other)], check=True)
    (other / ".ai").mkdir()
    (repo / ".ai/repolink").symlink_to(other / ".ai")
    return repo


def answers(pwsh: str, file: str, cwd: str) -> dict[str, str]:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": cwd}
    commands = {
        "bash": ["bash", str(HERE / "scratch_path.sh"), str(STEER), file, cwd],
        "python": [sys.executable, "-I", str(HERE / "scratch_path.py"), file, cwd],
        "ps-7": [pwsh, "-NoProfile", "-NonInteractive", "-File", str(HERE / "Test-ScratchPath.ps1"), file, cwd],
    }
    result = {}
    for name, command in commands.items():
        code = subprocess.run(command, env=env, capture_output=True).returncode
        result[name] = {0: "inside", 1: "outside"}.get(code, f"error {code}")
    return result


def main() -> int:
    pwsh = sys.argv[1]
    mismatches = 0
    with tempfile.TemporaryDirectory(prefix="attack-") as name:
        repo = build(Path(name))
        print(f"{'input':<28} {'expected':<8} {'bash':<8} {'python':<8} {'ps-7':<8} source")
        for raw, expected, source in CASES:
            file = raw.replace("{repo}", str(repo))
            got = answers(pwsh, file, str(repo))
            agree = len(set(got.values())) == 1
            mismatches += not agree
            shown = raw.replace("{repo}", "<repo>")
            flags = "" if agree else "  PARITY-FAIL"
            flags += "" if got["bash"] == expected else "  bash!=expected"
            print(f"{shown:<28} {expected:<8} {got['bash']:<8} {got['python']:<8} {got['ps-7']:<8} {source}{flags}")
    print(f"PARITY mismatches: {mismatches}/{len(CASES)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
