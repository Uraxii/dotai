#!/usr/bin/env python3
"""Prove which Copilot CLI hook output envelopes reach the model, against the local model stub.

Run from the repository root:

    mise exec npm:@github/copilot@1.0.116 -- python3 harnesses/copilot/fixtures/envelopes.py

A throwaway plugin prints a marker through each envelope: sessionStart and
subagentStart context, a preToolUse deny for bash and one for view (matcher
check), and one agentStop block. The script prints how many model requests
carried each marker. The plugin.json has no "hooks" key, so a hit also proves
the default <plugin>/hooks.json lookup.
"""

import json
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts" / "smoke"))
import support  # noqa: E402

SUBAGENT = {"description": "Probe subagent", "prompt": "Reply done.", "agent_type": "explore",
            "name": "probe", "mode": "sync"}
RUNS = (("bash", {"command": "cat small.txt", "description": "Envelope probe"}), ("task", SUBAGENT))
MARKERS = ("MARK_SESSION_CONTEXT", "MARK_SUBAGENT_CONTEXT", "MARK_DENY_BASH", "MARK_DENY_VIEW",
           "MARK_STOP_REASON")


def printer(output, matcher=None):
    hook = {"type": "command", "bash": f"cat >/dev/null; printf '%s' '{json.dumps(output)}'"}
    return {**hook, "matcher": matcher} if matcher else hook


def envelope_plugin(scratch):
    plugin = scratch / "dotai-envelope"
    plugin.mkdir()
    stop = {"type": "command", "bash": (
        "grep -q '\"stop_hook_active\":true' && exit 0; "
        "printf '%s' '{\"decision\":\"block\",\"reason\":\"MARK_STOP_REASON\"}'")}
    hooks = {
        "sessionStart": [printer({"additionalContext": "MARK_SESSION_CONTEXT"})],
        "subagentStart": [printer({"additionalContext": "MARK_SUBAGENT_CONTEXT"})],
        "preToolUse": [
            printer({"permissionDecision": "deny", "permissionDecisionReason": "MARK_DENY_BASH"}, "bash"),
            printer({"permissionDecision": "deny", "permissionDecisionReason": "MARK_DENY_VIEW"}, "view"),
        ],
        "agentStop": [stop],
    }
    (plugin / "hooks.json").write_text(json.dumps({"version": 1, "hooks": hooks}))
    (plugin / "plugin.json").write_text(json.dumps({"name": "dotai-envelope", "version": "0.0.0"}))
    return {"dotai-envelope": plugin}


def stub_copilot(name, args):
    def copilot(self, step):
        first = step == 1
        delta = ({"tool_calls": [{"index": 0, "id": "call_envelope", "type": "function",
                                  "function": {"name": name, "arguments": json.dumps(args)}}]}
                 if first else {"content": support.DONE})
        for chunk_delta, finish in ((delta, None), ({}, "tool_calls" if first else "stop")):
            chunk = {"id": f"chatcmpl-{step}", "object": "chat.completion.chunk", "model": self.server.model,
                     "choices": [{"delta": chunk_delta, "index": 0, "finish_reason": finish}]}
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")
    return copilot


def main():
    plain_cli = support.cli
    support.cli = lambda args, env, cwd, **kw: plain_cli(args[:-2] + ["--allow-all-tools"] + args[-2:], env, cwd, **kw)
    results = {}
    for name, args in RUNS:
        with tempfile.TemporaryDirectory(prefix="dotai-copilot-envelope-") as directory:
            scratch = Path(directory).resolve()
            home, cwd = scratch / "home", scratch / "workspace"
            home.mkdir()
            cwd.mkdir()
            (cwd / "small.txt").write_text("envelope fixture\n")
            support.Model.copilot = stub_copilot(name, args)
            requests = support.offline_run("copilot", envelope_plugin(scratch),
                                           {"PATH": os.environ["PATH"], "HOME": str(home)}, cwd, "claude-fable-5")
            results[name] = {"requests": len(requests),
                             **{marker: sum(marker in request for request in requests) for marker in MARKERS}}
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
