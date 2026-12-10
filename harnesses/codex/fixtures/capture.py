#!/usr/bin/env python3
"""Capture Codex hook stdin payloads from live runs against the local model stub.

Run from the repository root:

    mise exec npm:@openai/codex@0.172.0 -- python3 harnesses/codex/fixtures/capture.py

A throwaway plugin registers one recording hook per event. Each hook saves its
stdin, the shell that ran it, and the plugin root variables. The script scrubs
paths and ids, writes one fixture per event and tool kind, and prints the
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
EVENTS = {
    "SessionStart": "session-start",
    "SubagentStart": "subagent-start",
    "UserPromptSubmit": "user-prompt-submit",
    "PreToolUse": "pre-tool-use",
    "PostToolUse": "post-tool-use",
    "Stop": "stop",
}
TOOL_KINDS = {"Bash": "shell", "apply_patch": "file-edit"}
PATCH = "*** Begin Patch\n*** Add File: notes.md\n+# Notes\n*** End Patch\n"
# One run per first tool call. The model decides which tools Codex offers:
# gpt-5.5 gets apply_patch, gpt-5.1-codex gets the multi_agent_v1 namespace.
RUNS = (
    ("gpt-5.5", {"type": "function_call", "name": "exec_command",
                 "arguments": json.dumps({"cmd": "cat small.txt"})}),
    ("gpt-5.5", {"type": "custom_tool_call", "name": "apply_patch", "input": PATCH}),
    ("gpt-5.1-codex", {"type": "function_call", "name": "spawn_agent", "namespace": "multi_agent_v1",
                       "arguments": json.dumps({"message": "Reply with one word."})}),
)
PLACEHOLDER_KEYS = {
    "session_id": "<SESSION_ID>", "turn_id": "<TURN_ID>", "agent_id": "<AGENT_ID>",
    "tool_use_id": "<TOOL_USE_ID>",
}
TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}[-:]\d{2}[-:]\d{2}(?:\.\d+)?Z?")
SESSION_DAY = re.compile(r"sessions/\d{4}/\d{2}/\d{2}/")
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")


def recorder_plugin(scratch, records):
    plugin = scratch / "plugins-src" / "dotai-capture"
    (plugin / ".codex-plugin").mkdir(parents=True)
    (plugin / "hooks").mkdir()
    skill = plugin / "skills" / "dotai-capture-plugin-skill"
    skill.mkdir(parents=True)
    skill.joinpath("SKILL.md").write_text(
        "---\nname: dotai-capture-plugin-skill\ndescription: PLUGIN_SKILL_MARKER probe.\n---\nProbe.\n")
    (plugin / ".codex-plugin" / "plugin.json").write_text(json.dumps(
        {"name": "dotai-capture", "version": "0.0.0", "hooks": "./hooks/codex-hooks.json"}))
    recorder = shlex.join([sys.executable, "-I", str(Path(__file__).resolve()), "record"])
    hooks = {}
    for event in EVENTS:
        # Single quotes stop the shell from expanding ${PLUGIN_ROOT}; any path seen
        # in argv therefore comes from Codex's own text substitution.
        command = f"HOOK_SHELL=\"$0 $(shopt -q login_shell && echo login)\" {recorder} {event} {shlex.quote(str(records))} '${{PLUGIN_ROOT}}'"
        hooks[event] = [{"hooks": [{"type": "command", "command": command, "timeout": 30}]}]
    (plugin / "hooks" / "codex-hooks.json").write_text(json.dumps({"hooks": hooks}))
    return {"dotai-capture": plugin}


def record(event, records, substituted_root):
    entry = {
        "event": event,
        "stdin": json.load(sys.stdin),
        "shell": os.environ.get("HOOK_SHELL", "").strip(),
        "env": {key: os.environ.get(key) for key in
                ("PLUGIN_ROOT", "CLAUDE_PLUGIN_ROOT", "PLUGIN_DATA", "CLAUDE_PLUGIN_DATA")},
        "substituted_root": substituted_root,
    }
    with (Path(records) / f"{event}-{os.getpid()}.json").open("w") as stream:
        json.dump(entry, stream)


def stub_codex(first_item):
    plain = support.Model.codex

    def codex(self, step):
        if step != 1:
            return plain(self, step)
        item = {**first_item, "id": "fc_capture", "call_id": support.CODEX_FIXTURE_CALL,
                "status": "completed"}
        response = {"id": "resp_1", "object": "response", "model": self.server.model,
                    "status": "completed", "output": [item],
                    "usage": {"input_tokens": 10, "output_tokens": 10, "total_tokens": 20}}
        self.emit("response.created", response={**response, "output": [], "status": "in_progress"})
        self.emit("response.output_item.added", output_index=0, item=item)
        self.emit("response.output_item.done", output_index=0, item=item)
        self.emit("response.completed", response=response)
    return codex


def scrub(value, replacements):
    text = json.dumps(value)
    for raw, placeholder in sorted(replacements.items(), key=lambda pair: -len(pair[0])):
        text = text.replace(json.dumps(raw)[1:-1], placeholder)
    text = TIMESTAMP.sub("<TIMESTAMP>", SESSION_DAY.sub("sessions/<YYYY>/<MM>/<DD>/", text))
    text = UUID.sub("<UUID>", text)
    return json.loads(text)


def main():
    facts = {"cli": support.cli(["codex", "--version"], dict(os.environ), ROOT).strip(), "events": {}}
    fixtures = {}
    for model, first_item in RUNS:
        with tempfile.TemporaryDirectory(prefix="dotai-codex-capture-") as directory:
            scratch = Path(directory).resolve()
            home, cwd, records = scratch / "home", scratch / "workspace", scratch / "records"
            for path in (home / ".codex", cwd, records):
                path.mkdir(parents=True)
            (cwd / "small.txt").write_text("capture fixture\n")
            repo_skill = cwd / ".agents" / "skills" / "dotai-capture-repo-skill"
            repo_skill.mkdir(parents=True)
            repo_skill.joinpath("SKILL.md").write_text(
                "---\nname: dotai-capture-repo-skill\ndescription: REPO_SKILL_MARKER probe.\n---\nProbe.\n")
            env = {"PATH": os.environ["PATH"], "HOME": str(home), "CODEX_HOME": str(home / ".codex"),
                   "SHELL": "/bin/bash"}
            plugins = recorder_plugin(scratch, records)
            support.codex_install(plugins, scratch, env, cwd)
            support.Model.codex = stub_codex(first_item)
            requests = support.offline_run("codex", plugins, env, cwd, model, command="capture")
            facts.setdefault("skills_seen_by_model", {})[model] = {
                marker: any(marker in request for request in requests)
                for marker in ("REPO_SKILL_MARKER", "PLUGIN_SKILL_MARKER")}
            entries = [json.loads(path.read_text()) for path in sorted(records.iterdir())]
            if not entries:
                raise SystemExit(f"no hook ran for {first_item['name']}")
            for entry in entries:
                payload = entry["stdin"]
                if payload.get("tool_name", "Bash") not in TOOL_KINDS:
                    continue
                replacements = {str(cwd): "<CWD>", str(home / ".codex"): "<CODEX_HOME>",
                                str(home): "<HOME>", str(scratch): "<SCRATCH>"}
                replacements.update({payload[key]: placeholder for key, placeholder
                                     in PLACEHOLDER_KEYS.items() if isinstance(payload.get(key), str)})
                for key in ("PLUGIN_ROOT", "PLUGIN_DATA"):
                    if entry["env"].get(key):
                        replacements[entry["env"][key]] = f"<{key}>"
                clean = scrub(entry, replacements)
                name = EVENTS[entry["event"]]
                if "tool_name" in payload:
                    name += "." + TOOL_KINDS[payload["tool_name"]]
                fixtures.setdefault(name, clean["stdin"])
                facts["events"].setdefault(name, {k: v for k, v in clean.items() if k != "stdin"})
    for name, payload in sorted(fixtures.items()):
        text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
        if leak := support.leaked_path(text, "dotai-codex-capture"):
            raise SystemExit(f"unscrubbed {leak} in {name}")
        (OUT / f"{name}.json").write_text(text)
    print(json.dumps(facts, indent=2, sort_keys=True))


if __name__ == "__main__":
    if sys.argv[1:2] == ["record"]:
        record(*sys.argv[2:5])
    else:
        main()
