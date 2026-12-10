"""Phase P prototype contract runner (gate X2).

Usage: python3 contract_tests.py [--pwsh PATH] [cases/<plugin>/<script>.cases.json ...]

For each case x harness x shell it copies the plugin to a temp root, adds the
.ps1 port and hooks/lib/ (HookIO.psm1, harness-data.json), loads the harness
fixture, runs the hook, and reads stdout through that harness's envelope.
It prints one row per run, then the bash/ps-7 parity count.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

__all__ = ["Run", "run_case"]

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
OVERLAY = json.loads((HERE / "harness-overlay.json").read_text())
HOOK_TIMEOUT_SEC = 30


@dataclass
class Run:
    case: str
    harness: str
    shell: str
    exit_code: int
    stdout: str
    stderr: str
    verdict: str


def profile(harness: str) -> dict:
    return json.loads((REPO / "harnesses" / harness / "harness.json").read_text())["hooks"]


def harness_data() -> str:
    data = {}
    for harness in ("claude", "codex", "copilot", "devin"):
        hooks = profile(harness)
        data[harness] = {"events": hooks["events"], "envelopes": hooks["envelopes"]}
    return json.dumps(data, indent=2)


def plugin_copy(plugin: str, tmp: Path) -> Path:
    root = tmp / "plugin"
    shutil.copytree(REPO / "plugins" / plugin, root, ignore=shutil.ignore_patterns("node_modules", "evals"))
    for port in (HERE / "ports" / plugin).glob("*.ps1") if (HERE / "ports" / plugin).is_dir() else []:
        shutil.copy(port, root / "hooks" / port.name)
    lib = root / "hooks" / "lib"
    lib.mkdir(exist_ok=True)
    shutil.copy(HERE / "primitives" / "HookIO.psm1", lib / "HookIO.psm1")
    (lib / "harness-data.json").write_text(harness_data())
    return root


def fixture_text(harness: str, case: dict, tmp: Path) -> str:
    name = case["fixture"]
    path = REPO / "harnesses" / harness / "fixtures" / f"{name}.json"
    if not path.is_file():
        return ""
    text = path.read_text()
    workspace = tmp / "workspace"
    text = text.replace("<scratch>/workspace", str(workspace)).replace("<CWD>", str(workspace))
    text = text.replace("<scratch>", str(tmp))
    for pattern, replacement in case.get("rewrite", {}).items():
        text = re.sub(pattern, replacement, text)
    return text


def substitute(value: str, tmp: Path, harness: str) -> str:
    return value.replace("{tmp}", str(tmp)).replace("{harness}", harness)


def context_of(harness: str, stdout: str, event: str) -> str | None:
    hooks = profile(harness)
    try:
        document = json.loads(stdout)
    except ValueError:
        plain = OVERLAY[harness].get("plain_text_context_events", [])
        return stdout if event in plain and stdout.strip() else None
    return dotted(document, hooks["envelopes"]["context"]["path"])


def deny_of(harness: str, stdout: str) -> str | None:
    try:
        document = json.loads(stdout)
    except ValueError:
        return None
    envelope = profile(harness)["envelopes"]["deny"]
    for key, value in envelope.get("with", {}).items():
        if dotted(document, key) != value:
            return None
    return dotted(document, envelope["path"])


def dotted(document, path: str):
    for key in path.split("."):
        if not isinstance(document, dict) or key not in document:
            return None
        document = document[key]
    return document


def judge(case: dict, harness: str, run: Run) -> str:
    expect = case["expect"]
    event = profile(harness)["events"].get(case["event"], case["event"])
    problems = []
    if run.exit_code != expect.get("exit", 0):
        problems.append(f"exit {run.exit_code}")
    if expect.get("silent") and run.stdout.strip():
        problems.append("stdout not empty")
    if "context_contains" in expect:
        context = context_of(harness, run.stdout, event)
        if context is None or expect["context_contains"] not in context:
            problems.append("no context match")
    if "deny_contains" in expect:
        reason = deny_of(harness, run.stdout)
        if reason is None or expect["deny_contains"] not in reason:
            problems.append("no deny match")
    return "PASS" if not problems else "FAIL: " + ", ".join(problems)


def command_for(shell: str, script: Path, args: list[str], pwsh: str) -> list[str]:
    if shell == "bash":
        return ["bash", str(script), *args]
    ps1 = script.with_suffix(".ps1") if script.suffix else script.parent / f"{script.name}.ps1"
    return [pwsh, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(ps1), *args]


def run_case(spec: dict, case: dict, harness: str, shell: str, pwsh: str) -> Run:
    with tempfile.TemporaryDirectory(prefix="contract-") as name:
        tmp = Path(name)
        (tmp / "workspace").mkdir()
        (tmp / "home").mkdir()
        root = plugin_copy(spec["plugin"], tmp)
        for relative, content in case.get("files", {}).items():
            target = Path(substitute(relative, tmp, harness))
            target.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, str):
                target.write_bytes(content.encode("utf-8"))
            elif "hex" in content:
                target.write_bytes(bytes.fromhex(content["hex"]))
            else:
                target.write_text("line\n" * content["lines"])
        env = {"PATH": os.environ["PATH"], "HOME": str(tmp / "home"), "LANG": "C.UTF-8"}
        for var in profile(harness)["root_vars"]["bash"]:
            env[var] = str(root)
        for key, value in case.get("env", {}).items():
            env[key] = substitute(value, tmp, harness)
        args = [substitute(arg, tmp, harness) for arg in case.get("args", spec.get("args", []))]
        script = root / "hooks" / spec["script"]
        completed = subprocess.run(
            command_for(shell, script, args, pwsh),
            input=fixture_text(harness, case, tmp), capture_output=True, text=True,
            env=env, cwd=tmp / "workspace", timeout=HOOK_TIMEOUT_SEC,
        )
        run = Run(case["name"], harness, shell, completed.returncode,
                  completed.stdout.replace(str(tmp), "<tmp>"), completed.stderr.strip()[-200:], "")
        run.verdict = judge(case, harness, run)
        return run


def normalized(stdout: str) -> str:
    try:
        return json.dumps(json.loads(stdout), sort_keys=True)
    except ValueError:
        return stdout


def same_output(left: Run, right: Run) -> bool:
    return left.exit_code == right.exit_code and normalized(left.stdout) == normalized(right.stdout)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pwsh", default=shutil.which("pwsh") or "pwsh")
    parser.add_argument("files", nargs="*", type=Path)
    options = parser.parse_args()
    files = options.files or sorted((HERE / "cases").rglob("*.cases.json"))
    runs: list[Run] = []
    for path in files:
        spec = json.loads(path.read_text())
        for case in spec["cases"]:
            for harness in case["harnesses"]:
                for shell in case.get("shells", spec["shells"]):
                    run = run_case(spec, case, harness, shell, options.pwsh)
                    runs.append(run)
                    detail = f"  stderr={run.stderr!r}" if run.verdict != "PASS" else ""
                    print(f"{run.verdict:<24} {spec['plugin']}/{spec['script']} | {run.case} | {harness} | {shell}{detail}")
    pairs = {}
    for run in runs:
        pairs.setdefault((run.case, run.harness), {})[run.shell] = run
    both = [p for p in pairs.values() if "bash" in p and "ps-7" in p]
    same = [p for p in both if same_output(p["bash"], p["ps-7"])]
    failed = [r for r in runs if r.verdict != "PASS"]
    print(f"RUNS {len(runs)} PASS {len(runs) - len(failed)} FAIL {len(failed)}")
    print(f"PARITY bash==ps-7 on stdout+exit: {len(same)}/{len(both)}")
    for pair in both:
        if pair not in same:
            print(f"  differs: {pair['bash'].case} | {pair['bash'].harness}")
            print(f"    bash: {pair['bash'].stdout[:160]!r}")
            print(f"    ps-7: {pair['ps-7'].stdout[:160]!r}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
