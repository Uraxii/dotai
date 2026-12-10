#!/usr/bin/env bash
# Live check: Pi loads the pstack skills from `pi install <plugins/pstack>`, and
# whether the pstack extension (plugins/pstack/pi/index.ts) loads with them.
# Runs offline against a local OpenAI-compatible stub that records the request.
# Usage: mise exec npm:@earendil-works/pi-coding-agent@1.8.0 -- bash harnesses/pi/fixtures/skills-load.sh
set -euo pipefail
repo=$(cd "$(dirname "$0")/../../.." && pwd)
pkg=$repo/plugins/pstack
scratch=$(mktemp -d)
trap 'if [[ -n ${stub:-} ]]; then kill "$stub" 2>/dev/null || true; fi; rm -rf "$scratch"' EXIT
export HOME=$scratch/home PI_CODING_AGENT_DIR=$scratch/agent
mkdir -p "$HOME" "$PI_CODING_AGENT_DIR" "$scratch/work"
port=$(python3 -I -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')

cat > "$scratch/stub.py" <<'PY'
import json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        with open(sys.argv[2], "a") as f: f.write(body.decode() + "\n")
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.end_headers()
        base = {"id": "c1", "object": "chat.completion.chunk", "created": 0, "model": "stub"}
        for choice in ({"delta": {"role": "assistant", "content": "STUB_OK"}, "finish_reason": None}, {"delta": {}, "finish_reason": "stop"}):
            self.wfile.write(b"data: " + json.dumps({**base, "choices": [{"index": 0, **choice}]}).encode() + b"\n\n")
        self.wfile.write(b"data: [DONE]\n\n")
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
PY
cat > "$PI_CODING_AGENT_DIR/models.json" <<JSON
{"providers":{"stub":{"baseUrl":"http://127.0.0.1:$port/v1","api":"openai-completions","apiKey":"dummy",
 "models":[{"id":"stub","cost":{"input":0,"output":0,"cacheRead":0,"cacheWrite":0}}]}}}
JSON
python3 -I "$scratch/stub.py" "$port" "$scratch/requests.jsonl" & stub=$!
for _ in {1..50}; do
  if (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then break; fi
  sleep 0.1
done
(exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null || { echo "stub did not start on port $port" >&2; exit 1; }

pi --version
pi install "$pkg"
pi list

summarize() {
  python3 -I - "$scratch/requests.jsonl" "$1" "$(ls "$pkg"/skills/*/SKILL.md | wc -l)" <<'PY'
import json, sys
path, label, expected = sys.argv[1], sys.argv[2], int(sys.argv[3])
body = json.loads(open(path).read().splitlines()[-1])
system = next(m["content"] for m in body["messages"] if m["role"] in ("system", "developer"))
system = system if isinstance(system, str) else json.dumps(system)
tools = [t["function"]["name"] for t in body.get("tools", [])]
skills = system.count("<skill>")
print(json.dumps({"run": label, "skills_in_prompt": skills, "skill_dirs": expected, "tools": tools,
                  "extension_loaded": "agent" in tools and "<pstack-session-start>" in system}))
assert skills == expected, f"{label}: {skills} skills in prompt, {expected} SKILL.md dirs"
PY
}

cd "$scratch/work"
pi --offline --no-session --model stub/stub -p "hello" </dev/null
summarize "pi install only"
pi --offline --no-session --model stub/stub -e "$pkg/pi/index.ts" -p "hello" </dev/null
summarize "pi install + -e pi/index.ts"
