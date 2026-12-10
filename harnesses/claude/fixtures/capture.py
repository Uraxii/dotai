#!/usr/bin/env python3
"""Capture real Claude Code hook stdin payloads into this folder.

Runs one `claude -p` turn against the model stub in scripts/smoke/support.py. A
temporary plugin registers a hook on every event dotai uses; the hook saves its
stdin. The stub then calls each tool the dotai matchers name, so every
PreToolUse and PostToolUse payload is real. Paths and ids are scrubbed to
stable placeholders before the fixtures are written.

Usage: python3 -I harnesses/claude/fixtures/capture.py
Env:   DOTAI_SMOKE_CLAUDE_PACKAGE  CLI package (default: the mise.toml pin)
       DOTAI_CAPTURE_CLAUDE_BIN    directory with a prebuilt `claude`, to skip the install
"""
import json
import os
import re
import shutil
import sys
import tempfile
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "SubagentStart",
          "Stop", "SessionEnd")
SUBAGENT_MARK = "SUBAGENT_PROBE"
ROOT_VARS = ("CLAUDE_PLUGIN_ROOT", "CLAUDE_PLUGIN_DATA", "CLAUDE_PROJECT_DIR", "CLAUDE_ENV_FILE",
             "CLAUDE_CONFIG_DIR", "PLUGIN_ROOT")
# fixture file: (hook_event_name, tool_name, which occurrence)
FIXTURES = {
    "session-start.json": ("SessionStart", None, 0),
    "user-prompt-submit.json": ("UserPromptSubmit", None, 0),
    "pre-tool-use.read.json": ("PreToolUse", "Read", 0),
    "pre-tool-use.file-edit.write.json": ("PreToolUse", "Write", 0),
    "pre-tool-use.file-edit.edit.json": ("PreToolUse", "Edit", 0),
    "pre-tool-use.shell.json": ("PreToolUse", "Bash", 0),
    "pre-tool-use.search.grep.json": ("PreToolUse", "Grep", 0),
    "pre-tool-use.search.glob.json": ("PreToolUse", "Glob", 0),
    "post-tool-use.read.json": ("PostToolUse", "Read", 0),
    "post-tool-use.file-edit.write.json": ("PostToolUse", "Write", 0),
    "post-tool-use.file-edit.edit.json": ("PostToolUse", "Edit", 0),
    "subagent-start.json": ("SubagentStart", None, 0),
    "stop.json": ("Stop", None, -1),
    "session-end.json": ("SessionEnd", None, 0),
}


def tee(out: Path, form: str) -> None:
    record = {"payload": json.load(sys.stdin), "form": form,
              "shell": os.environ.get("HOOK_SHELL", "").strip() or None,
              "env": {k: k in os.environ for k in ROOT_VARS}}
    out.mkdir(parents=True, exist_ok=True)
    # monotonic_ns orders records by arrival; the pid keeps parallel hooks from colliding.
    (out / f"{time.monotonic_ns():020d}-{os.getpid()}.json").write_text(json.dumps(record))


def stub_model() -> type:
    sys.path.insert(0, str(REPO / "scripts/smoke"))
    from support import DONE, Model

    class ScriptedModel(Model):
        """Main agent: one tool call per turn from server.plan, then DONE. Subagent: DONE."""

        def claude(self, step: int) -> None:
            body = self.server.requests[-1]
            tools = {t.get("name") for t in body.get("tools", [])}
            self.server.tool_names.append(sorted(n for n in tools if n))
            messages = body.get("messages", [])
            subagent = messages and SUBAGENT_MARK in json.dumps(messages[0]["content"])
            plan = [] if subagent else [(n, i) for n, i in self.server.plan if n in tools]
            turn = sum(m["role"] == "assistant" for m in messages)
            call = plan[turn] if turn < len(plan) else None
            self.emit("message_start", message={
                "id": f"msg_{step}", "type": "message", "role": "assistant", "model": self.server.model,
                "content": [], "stop_reason": None, "stop_sequence": None,
                "usage": {"input_tokens": 10, "output_tokens": 0},
            })
            if call:
                block = {"type": "tool_use", "id": f"toolu_capture_{turn + 1}", "name": call[0], "input": {}}
                delta = {"type": "input_json_delta", "partial_json": json.dumps(call[1])}
            else:
                block = {"type": "text", "text": ""}
                delta = {"type": "text_delta", "text": DONE}
            self.emit("content_block_start", index=0, content_block=block)
            self.emit("content_block_delta", index=0, delta=delta)
            self.emit("content_block_stop", index=0)
            self.emit("message_delta", delta={
                "stop_reason": "tool_use" if call else "end_turn", "stop_sequence": None,
            }, usage={"output_tokens": 10})
            self.emit("message_stop")

    return ScriptedModel


def capture_plugin(root: Path, raw: Path) -> None:
    (root / ".claude-plugin").mkdir(parents=True)
    (root / "hooks").mkdir()
    (root / ".claude-plugin/plugin.json").write_text(json.dumps({"name": "dotai-capture", "version": "0.0.0"}))
    script = str(Path(__file__).resolve())
    shell_form = {"type": "command", "timeout": 10,
                  "command": f'HOOK_SHELL="$0" python3 -I "{script}" tee "{raw}" shell'}
    hooks = {event: [{"hooks": [shell_form]}] for event in EVENTS}
    # Exec form (command + args, no shell), the form plugins/codebase-memory uses.
    hooks["SessionStart"][0]["hooks"].append(
        {"type": "command", "command": "python3", "args": ["-I", script, "tee", str(raw), "exec"]})
    (root / "hooks/hooks.json").write_text(json.dumps({"hooks": hooks}, indent=2))


def scrub(payload: dict, scratch: Path, cwd: Path) -> dict:
    text = json.dumps(payload)
    project_key = re.sub(r"[^A-Za-z0-9]", "-", str(cwd))
    for old, new in ((str(scratch), "<scratch>"), (project_key, "<project-key>"),
                     (tempfile.gettempdir() + f"/claude-{os.getuid()}", "<claude-tmp>")):
        text = text.replace(old, new)
    ids = {}
    for pattern, label in ((r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", "uuid"),
                           (r"\ba[0-9a-f]{16}\b", "agent-id")):
        for match in re.findall(pattern, text):
            ids.setdefault(match, f"<{label}-{sum(v.startswith(f'<{label}') for v in ids.values()) + 1}>")
    for old, new in ids.items():
        text = text.replace(old, new)
    data = json.loads(text)

    def zero_times(node: object) -> object:
        if isinstance(node, dict):
            return {k: 0 if k in ("duration_ms", "durationMs") else zero_times(v) for k, v in node.items()}
        if isinstance(node, list):
            return [zero_times(v) for v in node]
        return node
    return zero_times(data)


def main() -> None:
    sys.path.insert(0, str(REPO / "scripts/smoke"))
    from support import cli, install_claude, leaked_path

    package = os.environ.get("DOTAI_SMOKE_CLAUDE_PACKAGE", "@anthropic-ai/claude-code@2.1.332")
    with tempfile.TemporaryDirectory(prefix="dotai-capture-") as tmp:
        scratch = Path(tmp)
        home, cwd, raw = scratch / "home", scratch / "workspace", scratch / "raw"
        home.mkdir(); cwd.mkdir()
        (cwd / "notes.txt").write_text("capture fixture\n")
        capture_plugin(scratch / "dotai-capture", raw)
        # support.install_claude passes only PATH and HOME to npm, so behind a proxy pass a prebuilt bin dir.
        bindir = os.environ.get("DOTAI_CAPTURE_CLAUDE_BIN") or install_claude(package)
        env = {"PATH": bindir + os.pathsep + os.environ["PATH"], "HOME": str(home)}
        plan = [
            ("Read", {"file_path": str(cwd / "notes.txt")}),
            ("Write", {"file_path": str(cwd / "draft.txt"), "content": "draft\n"}),
            ("Edit", {"file_path": str(cwd / "draft.txt"), "old_string": "draft", "new_string": "final"}),
            ("Bash", {"command": "cat notes.txt", "description": "Print the fixture"}),
            ("Grep", {"pattern": "capture", "path": str(cwd)}),
            ("Glob", {"pattern": "*.txt", "path": str(cwd)}),
            ("Agent", {"description": "Probe subagent", "prompt": f"{SUBAGENT_MARK} reply done.",
                       "subagent_type": "general-purpose"}),
        ]
        with ThreadingHTTPServer(("127.0.0.1", 0), stub_model()) as stub:
            stub.harness, stub.model, stub.requests, stub.plan, stub.tool_names = (
                "claude", "claude-fable-5", [], plan, [])
            Thread(target=stub.serve_forever, daemon=True).start()
            run_env = {**env, "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{stub.server_port}",
                       "ANTHROPIC_API_KEY": "local-stub", "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"}
            cli(["claude", "-p", "--model", stub.model, "--setting-sources", "user",
                 "--allowedTools", "Read,Write,Edit,Bash(cat notes.txt),Grep,Glob,Agent",
                 "--plugin-dir", str(scratch / "dotai-capture"), "--",
                 "Exercise the temporary test fixture and reply."], run_env, cwd, timeout=180)
            stub.shutdown()
        records = [json.loads(p.read_text()) for p in sorted(raw.iterdir())]
        payloads = [r["payload"] for r in records if r["form"] == "shell"]
        missing = []
        for name, (event, tool, which) in FIXTURES.items():
            hits = [p for p in payloads if p["hook_event_name"] == event and p.get("tool_name") == tool]
            if not hits:
                missing.append(name)
                continue
            text = json.dumps(scrub(hits[which], scratch, cwd), indent=2) + "\n"
            if leak := leaked_path(text, "dotai-capture-"):
                sys.exit(f"unscrubbed {leak} in {name}")
            (HERE / name).write_text(text)
        print(json.dumps({
            "version": cli(["claude", "--version"], env, cwd).strip(),
            "tools_in_first_request": stub.tool_names[0] if stub.tool_names else [],
            "events_seen": [p["hook_event_name"] + ("." + p["tool_name"] if p.get("tool_name") else "")
                            for p in payloads],
            "hook_shells": sorted({str(r["shell"]) for r in records}),
            "exec_form_ran": [r["payload"]["hook_event_name"] for r in records if r["form"] == "exec"],
            "env_present": {k: all(r["env"][k] for r in records) for k in ROOT_VARS},
            "missing": missing,
        }, indent=2))
        if missing:
            sys.exit(f"no payload captured for: {', '.join(missing)}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["tee"]:
        tee(Path(sys.argv[2]), sys.argv[3])
    else:
        main()
