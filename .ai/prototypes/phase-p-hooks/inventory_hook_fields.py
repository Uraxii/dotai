"""List every field used in every committed hook manifest (gate X6 evidence).

Usage: python3 inventory_hook_fields.py [repo-root]
Prints one line per field shape: <shape> <plugins that use it>.
Event names and matcher keys are folded to <event>, so shapes compare across
harnesses.
"""
import collections
import json
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
files = sorted(set(root.glob("plugins/*/hooks/*hooks*.json")) | set(root.glob("plugins/*/hooks.json")))
shapes = collections.defaultdict(set)


def walk(node, path, plugin, under_events):
    if isinstance(node, dict):
        for key, value in node.items():
            label = "<event>" if under_events else key
            walk(value, f"{path}/{label}", plugin, key == "hooks" and isinstance(value, dict))
    elif isinstance(node, list):
        for item in node:
            walk(item, f"{path}/[]", plugin, False)
    else:
        shapes[path].add(plugin)


for file in files:
    data = json.loads(file.read_text())
    plugin = file.relative_to(root).parts[1]
    # Devin hooks.json has events at the top level.
    top_is_events = "hooks" not in data and "version" not in data
    if top_is_events:
        for value in data.values():
            walk(value, f"{file.name}:/<event>", plugin, False)
    else:
        walk(data, f"{file.name}:", plugin, False)

for shape in sorted(shapes):
    print(f"{shape}\t{','.join(sorted(shapes[shape]))}")
print(f"# {len(files)} files", file=sys.stderr)
