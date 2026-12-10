#!/usr/bin/env python3
"""Capture GitHub Copilot CLI hook stdin payloads from live runs against the local model stub.

Run from the repository root:

    mise exec npm:@github/copilot@1.0.116 -- python3 harnesses/copilot/fixtures/capture.py

A throwaway plugin registers one recording hook per event, once in Copilot's own
camelCase format and once in the Claude-compatible PascalCase format. Each hook
saves its stdin, the shell that ran it, and the plugin root variables. The script
scrubs paths and ids, writes one fixture per event and tool kind, and prints the
observed facts as JSON.
"""

import json
import os
from pathlib import Path
import re
import shlex
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "smoke"))
import support  # noqa: E402

OUT = Path(__file__).resolve().parent
FORMATS = {
    "copilot": {"sessionStart": "session-start", "subagentStart": "subagent-start",
                "preToolUse": "pre-tool-use", "agentStop": "stop"},
    "claude-format": {"SessionStart": "session-start", "PreToolUse": "pre-tool-use"},
}
TOOL_KINDS = {"bash": "shell", "Bash": "shell", "view": "read", "Read": "read", "edit": "file-edit",
              "apply_patch": "file-edit.apply-patch", "task": "subagent", "Agent": "subagent"}
PATCH = "*** Begin Patch\n*** Update File: small.txt\n@@\n-capture fixture\n+capture fixture edited\n*** End Patch\n"
SUBAGENT = {"description": "Probe subagent", "prompt": "Reply done.", "agent_type": "explore",
            "name": "probe", "mode": "sync"}
# One run per first tool call. The model slug decides the tool set: Claude slugs get
# edit/create, gpt-5.4 gets the freeform apply_patch tool instead.
RUNS = (
    ("copilot", "claude-fable-5", "function", "bash", {"command": "cat small.txt", "description": "Capture"}),
    ("copilot", "claude-fable-5", "function", "view", {"path": "<CWD>/small.txt"}),
    ("copilot", "claude-fable-5", "function", "edit",
     {"path": "<CWD>/small.txt", "old_str": "capture fixture", "new_str": "capture fixture edited"}),
    ("copilot", "claude-fable-5", "function", "task", SUBAGENT),
    ("copilot", "gpt-5.4", "custom", "apply_patch", PATCH),
    ("claude-format", "claude-fable-5", "function", "bash", {"command": "cat small.txt", "description": "Capture"}),
    ("claude-format", "claude-fable-5", "function", "view", {"path": "<CWD>/small.txt"}),
    ("claude-format", "claude-fable-5", "function", "task", SUBAGENT),
)
SKILL_DIRS = {"repo": (".github/skills", ".claude/skills", ".agents/skills"),
              "user": (".copilot/skills", ".agents/skills")}
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
ISO = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z")


def skill(base, name):
    path = base / name
    path.mkdir(parents=True)
    path.joinpath("SKILL.md").write_text(f"---\nname: {name}\ndescription: {name.upper()} probe.\n---\nProbe.\n")
    return name.upper()


def recorder_plugin(scratch, records, fmt):
    plugin = scratch / "dotai-capture"
    (plugin / "agents").mkdir(parents=True)
    markers = {"plugin": skill(plugin / "skills", "dotai-capture-plugin-skill")}
    (plugin / "agents" / "dotai-capture-probe.agent.md").write_text(
        "---\nname: dotai-capture-probe\ndescription: Plugin agent probe.\n---\nProbe.\n")
    recorder = shlex.join([sys.executable, "-I", str(Path(__file__).resolve()), "record"])
    hooks = {}
    for event in FORMATS[fmt]:
        # Single quotes stop the shell from expanding the variable; a path in argv
        # therefore comes from Copilot's own text substitution.
        command = f'HOOK_SHELL="$0" {recorder} {event} {shlex.quote(str(records))} \'${{PLUGIN_ROOT}}\''
        if fmt == "copilot":
            hooks[event] = [{"type": "command", "bash": command, "timeoutSec": 30}]
        else:
            hooks[event] = [{"matcher": "*", "hooks": [{"type": "command", "command": command}]}]
    # No "hooks" key in plugin.json: this also proves the default <plugin>/hooks.json lookup.
    (plugin / "hooks.json").write_text(json.dumps({"version": 1, "hooks": hooks}))
    (plugin / "plugin.json").write_text(json.dumps({"name": "dotai-capture", "version": "0.0.0"}))
    return {"dotai-capture": plugin}, markers


def record(event, records, substituted_root):
    entry = {
        "event": event,
        "stdin": json.load(sys.stdin),
        "shell": os.environ.get("HOOK_SHELL", ""),
        "env": {key: os.environ.get(key) for key in
                ("PLUGIN_ROOT", "COPILOT_PLUGIN_ROOT", "CLAUDE_PLUGIN_ROOT", "COPILOT_PLUGIN_DATA",
                 "CLAUDE_PLUGIN_DATA", "COPILOT_PROJECT_DIR", "CLAUDE_PROJECT_DIR", "COPILOT_HOOK_DIR")},
        "substituted_root": substituted_root,
    }
    with (Path(records) / f"{event}-{os.getpid()}.json").open("w") as stream:
        json.dump(entry, stream)


def stub_copilot(kind, name, args):
    def copilot(self, step):
        first = step == 1
        if not first:
            delta = {"content": support.DONE}
        elif kind == "custom":
            delta = {"tool_calls": [{"index": 0, "id": "call_capture", "type": "custom",
                                     "custom": {"name": name, "input": args}}]}
        else:
            delta = {"tool_calls": [{"index": 0, "id": "call_capture", "type": "function",
                                     "function": {"name": name, "arguments": json.dumps(args)}}]}
        for chunk_delta, finish in ((delta, None), ({}, "tool_calls" if first else "stop")):
            chunk = {"id": f"chatcmpl-{step}", "object": "chat.completion.chunk", "model": self.server.model,
                     "choices": [{"delta": chunk_delta, "index": 0, "finish_reason": finish}]}
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")
    return copilot


def allow_all_tools(cli):
    def wrapped(args, env, cwd, **kwargs):
        if args[0] == "copilot":
            args = args[:-2] + ["--allow-all-tools"] + args[-2:]
        return cli(args, env, cwd, **kwargs)
    return wrapped


def scrub(value, replacements):
    text = json.dumps(value)
    for raw, placeholder in sorted(replacements.items(), key=lambda pair: -len(pair[0])):
        text = text.replace(json.dumps(raw)[1:-1], placeholder)
    text = UUID.sub("<UUID>", ISO.sub("<TIMESTAMP>", text))
    text = re.sub(r'"timestamp": \d{13}', '"timestamp": 1700000000000', text)
    return json.loads(text)


def tool_names(request):
    return sorted(tool.get("function", tool.get("custom", {})).get("name") for tool in request.get("tools", []))


def main():
    facts = {"cli": support.cli(["copilot", "--version"], dict(os.environ), ROOT).splitlines()[0],
             "events": {}, "tools_by_model": {}, "skills_seen": {}}
    fixtures = {}
    support.cli = allow_all_tools(support.cli)
    for fmt, model, kind, name, args in RUNS:
        with tempfile.TemporaryDirectory(prefix="dotai-copilot-capture-") as directory:
            scratch = Path(directory).resolve()
            home, cwd, records = scratch / "home", scratch / "workspace", scratch / "records"
            for path in (home, cwd, records):
                path.mkdir(parents=True)
            (cwd / "small.txt").write_text("capture fixture\n")
            plugins, markers = recorder_plugin(scratch, records, fmt)
            for scope, dirs in SKILL_DIRS.items():
                for rel in dirs:
                    base = (cwd if scope == "repo" else home) / rel
                    markers[f"{scope}:{rel}"] = skill(base, f"dotai-{scope}-{rel.strip('.').replace('/', '-')}")
            if isinstance(args, dict):
                args = json.loads(json.dumps(args).replace("<CWD>", str(cwd)))
            support.Model.copilot = stub_copilot(kind, name, args)
            env = {"PATH": os.environ["PATH"], "HOME": str(home)}
            requests = [json.loads(r) for r in support.offline_run("copilot", plugins, env, cwd, model)]
            blob = json.dumps(requests[0])
            facts["tools_by_model"][model] = tool_names(requests[0])
            facts["skills_seen"][model] = {key: marker in blob for key, marker in markers.items()}
            task = next(t for t in requests[0]["tools"] if t.get("function", {}).get("name") == "task")
            facts["plugin_agent_in_task_enum"] = "dotai-capture:dotai-capture-probe" in json.dumps(task) \
                or "dotai-capture-probe" in json.dumps(task)
            entries = [json.loads(path.read_text()) for path in sorted(records.iterdir())]
            if not entries:
                raise SystemExit(f"no hook ran for {name}")
            for entry in entries:
                payload = entry["stdin"]
                tool = payload.get("toolName", payload.get("tool_name"))
                if payload.get("agentId") and entry["event"] == "agentStop":
                    continue  # agentStop also fires when a subagent ends; keep the main agent's.
                replacements = {str(cwd): "<CWD>", str(home): "<HOME>", str(scratch): "<SCRATCH>"}
                for key in ("PLUGIN_ROOT", "COPILOT_PLUGIN_DATA"):
                    if entry["env"].get(key):
                        replacements[entry["env"][key]] = f"<{key}>"
                clean = scrub(entry, replacements)
                fixture = FORMATS[fmt][entry["event"]]
                if tool:
                    fixture += "." + TOOL_KINDS[tool]
                if fmt != "copilot":
                    fixture += ".claude-format"
                fixtures.setdefault(fixture, clean["stdin"])
                facts["events"].setdefault(fixture, {k: v for k, v in clean.items() if k != "stdin"})
    for fixture, payload in sorted(fixtures.items()):
        text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
        if leak := support.leaked_path(text, "dotai-copilot-capture"):
            raise SystemExit(f"unscrubbed {leak} in {fixture}")
        (OUT / f"{fixture}.json").write_text(text)
    print(json.dumps(facts, indent=2, sort_keys=True))


if __name__ == "__main__":
    if sys.argv[1:2] == ["record"]:
        record(*sys.argv[2:5])
    else:
        main()
