"""Python core of hook_in_project_scratch (X4 option A).

Usage: python3 -I scratch_path.py FILE CWD   exit 0 = inside <git top>/.ai/
Same rules as in_project_allowed in steer's block_markdown_edits.sh.
"""
import os
import re
import subprocess
import sys

__all__ = ["in_project_scratch"]

DRIVE = re.compile(r"^[A-Za-z]:/")


def lexical(path: str) -> str:
    parts: list[str] = []
    for part in path.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if parts:
                parts.pop()
            continue
        parts.append(part)
    joined = "/".join(parts)
    return joined if DRIVE.match(path) else "/" + joined


def in_project_scratch(file: str, cwd: str, project_dir: str | None = None) -> bool:
    path = file.replace("\\", "/")
    if not (path.startswith("/") or DRIVE.match(path)):
        if not cwd:
            return False
        path = f"{cwd}/{path}"
    path = lexical(path)
    if os.path.islink(path):
        return False
    directory, rest = path, ""
    while not os.path.isdir(directory):
        cut = directory.rfind("/")
        if cut < 0:
            return False
        rest = directory[cut:] + rest
        directory = directory[:cut] or "/"
    git = subprocess.run(["git", "-C", directory, "rev-parse", "--show-prefix"], capture_output=True, text=True)
    if git.returncode == 0:
        relative = git.stdout.rstrip("\n") + rest.lstrip("/")
    else:
        root = project_dir or cwd
        if not root:
            return False
        root = lexical(root.replace("\\", "/")).rstrip("/")
        if not path.startswith(root + "/"):
            return False
        relative = path[len(root) + 1:]
    return relative.startswith(".ai/")


if __name__ == "__main__":
    sys.exit(0 if in_project_scratch(sys.argv[1], sys.argv[2], os.environ.get("CLAUDE_PROJECT_DIR")) else 1)
