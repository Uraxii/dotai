"""Phase P prototype: write hook manifests from plugin.spec.json (gate X1).

Usage:
  python3 generate_hook_manifests.py --out DIR      write generated manifests
  python3 generate_hook_manifests.py --diff         list differences from plugins/

Reads only specs/*.plugin.spec.json, harnesses/<id>/harness.json, and
harness-overlay.json. No branch names a plugin.
"""
import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

__all__ = ["Profile", "build_manifests", "diff_values"]

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
TOOL_EVENTS = {"pre-tool-use", "post-tool-use", "post-tool-use-failure"}


@dataclass(frozen=True)
class Profile:
    harness: str
    hooks: dict
    overlay: dict

    @property
    def root_var(self) -> str:
        return self.hooks["root_vars"]["bash"][0]

    @property
    def timeout_field(self) -> str:
        return self.hooks.get("timeout_field", "timeout")


def load_profile(harness: str) -> Profile:
    profile = json.loads((REPO / "harnesses" / harness / "harness.json").read_text())
    overlay = json.loads((HERE / "harness-overlay.json").read_text())[harness]
    return Profile(harness, profile["hooks"], overlay)


def expand_args(args: list[str], harness: str) -> str:
    return "".join(" " + arg.replace("{harness}", harness) for arg in args)


def context_json(profile: Profile, event_name: str, text: str) -> str:
    envelope = profile.hooks["envelopes"]["context"]
    document: dict = {}
    for dotted, value in [*envelope.get("with", {}).items(), (envelope["path"], text)]:
        node = document
        *parents, leaf = dotted.split(".")
        for key in parents:
            node = node.setdefault(key, {})
        node[leaf] = event_name if value == "<event>" else value
    return json.dumps(document, separators=(",", ":"), ensure_ascii=False)


def bash_command(profile: Profile, plugin: str, run: dict, event_name: str) -> str:
    if "exec" in run:
        return run["exec"]
    if "context_text" in run:
        payload = context_json(profile, event_name, run["context_text"])
        if "'" in payload:
            raise ValueError("context_text must not hold a single quote")
        return f"printf '%s\\n' '{payload}'"
    script, args = run["script"], expand_args(run.get("args", []), profile.harness)
    if profile.hooks.get("root_vars", {}).get("text_substitution"):
        return f'bash "${{{profile.root_var}}}/hooks/{script}"{args}'
    # No text substitution: search the root variables at run time.
    roots = " ".join(f'"${{{var}:-}}"' for var in profile.hooks["root_vars"]["bash"])
    return (
        f'for root in {roots}; do if [ -n "$root" ] && [ -f "$root/hooks/{script}" ]; '
        f'then exec bash "$root/hooks/{script}"{args}; fi; done; '
        f"echo '{plugin}: plugin root not found' >&2"
    )


def windows_command(profile: Profile, hook: dict) -> str | None:
    run = hook["run"]
    template = profile.overlay["bash_only_on_windows"]
    if "script" not in run or template is None:
        return None
    if set(hook["shells"]) != {"bash"}:
        raise NotImplementedError(f"{profile.harness}: PowerShell launch form not prototyped")
    return template.format(
        root=profile.root_var, script=run["script"], args=expand_args(run.get("args", []), profile.harness)
    )


def matcher(profile: Profile, hook: dict) -> str | None:
    if hook["event"] in TOOL_EVENTS and "tools" in hook:
        parts = [profile.hooks["tool_matchers"].get(tool) for tool in hook["tools"]]
        if None in parts:
            raise ValueError(f"{hook['name']}: {profile.harness} has no matcher for {hook['tools']}")
        return "|".join(parts)
    if hook["event"] == "session-start" and "source" in hook and profile.overlay["source_matcher"]:
        return "|".join(hook["source"])
    return None


def entry(profile: Profile, plugin: str, hook: dict) -> dict:
    event_name = profile.hooks["events"][hook["event"]]
    command = bash_command(profile, plugin, hook["run"], event_name)
    windows = windows_command(profile, hook)
    match = matcher(profile, hook)
    status_field = profile.overlay["status_message_field"]
    if profile.overlay["entry_shape"] == "flat":
        item: dict = {"type": "command"}
        if match is not None:
            item["matcher"] = match
        item["bash"] = command
        if windows is not None:
            item[profile.hooks["windows"]["field"]] = windows
        if "timeout" in hook:
            item[profile.timeout_field] = hook["timeout"]
        return item
    inner: dict = {"type": "command", "command": command}
    if windows is not None:
        inner[profile.hooks["windows"]["field"]] = windows
    if "timeout" in hook:
        inner[profile.timeout_field] = hook["timeout"]
    if "status_message" in hook and status_field:
        inner[status_field] = hook["status_message"]
    group: dict = {} if match is None else {"matcher": match}
    group["hooks"] = [inner]
    return group


def build_manifests(spec: dict) -> dict[str, dict]:
    manifests: dict[str, dict] = {}
    for hook in spec["hooks"]:
        for harness in hook["harnesses"]:
            profile = load_profile(harness)
            event_name = profile.hooks["events"][hook["event"]]
            events = manifests.setdefault(profile.hooks["manifest"], {"profile": profile, "events": {}})["events"]
            events.setdefault(event_name, []).append(entry(profile, spec["plugin"], hook))
    documents = {}
    for path, built in manifests.items():
        overlay = built["profile"].overlay
        root = overlay["manifest_root"]
        documents[path] = {**overlay["manifest_extra"], root: built["events"]} if root else built["events"]
    return documents


def diff_values(old, new, path: str = "") -> list[str]:
    if isinstance(old, dict) and isinstance(new, dict):
        lines = []
        for key in [*old, *[k for k in new if k not in old]]:
            if key not in new:
                lines.append(f"{path}/{key}: only in current ({json.dumps(old[key])[:120]})")
            elif key not in old:
                lines.append(f"{path}/{key}: only in generated ({json.dumps(new[key])[:120]})")
            else:
                lines += diff_values(old[key], new[key], f"{path}/{key}")
        if list(k for k in old if k in new) != list(k for k in new if k in old):
            lines.append(f"{path}: key order differs")
        return lines
    if isinstance(old, list) and isinstance(new, list):
        lines = [] if len(old) == len(new) else [f"{path}: length {len(old)} -> {len(new)}"]
        for index, (a, b) in enumerate(zip(old, new)):
            lines += diff_values(a, b, f"{path}/{index}")
        return lines
    return [] if old == new else [f"{path}: {json.dumps(old)} -> {json.dumps(new)}"]


def render(document: dict) -> str:
    return json.dumps(document, indent=2, ensure_ascii=False) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    parser.add_argument("--diff", action="store_true")
    options = parser.parse_args()
    total = 0
    for spec_path in sorted((HERE / "specs").glob("*.plugin.spec.json")):
        spec = json.loads(spec_path.read_text())
        plugin_dir = REPO / "plugins" / spec["plugin"]
        for relative, document in build_manifests(spec).items():
            text = render(document)
            if options.out:
                target = options.out / spec["plugin"] / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text)
            if options.diff:
                current_path = plugin_dir / relative
                current = json.loads(current_path.read_text())
                lines = diff_values(current, document)
                byte_equal = current_path.read_text() == text
                print(f"## {spec['plugin']}/{relative}: {len(lines)} differences, byte-equal={byte_equal}")
                for line in lines:
                    print(f"  {line}")
                total += len(lines)
    if options.diff:
        print(f"TOTAL {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
