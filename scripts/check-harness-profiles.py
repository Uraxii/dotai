#!/usr/bin/env python3
"""Check every `harnesses/*/harness.json` against one shared vocabulary.

A profile fails when a key is outside VOCABULARY, a value is the literal
string "unverified", a `sources.fields`, `sources.notes` or
`sources.unverified` pointer does not start with `/` or does not resolve,
a field's ref ids are not a non-empty list of known ids, or a leaf has no source and is not under an `unverified` pointer.

shortcut: phase 0 checker; phase 1 replaces it with a JSON Schema.

Run `--self-test` to check the checker against a known-bad profile.
"""

from __future__ import annotations

import argparse
import itertools
import json
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

__all__ = ["VOCABULARY", "Problem", "check_profile", "main"]

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]

# A frozenset lists the keys an object at that pointer may hold. ANY marks
# an open map: ref ids, pointers, agent names, dotted JSON paths.
ANY = None

EVENTS = frozenset({
    "session-start", "session-end", "subagent-start", "subagent-stop",
    "user-prompt-submit", "pre-tool-use", "post-tool-use", "stop",
    "permission-request", "pre-compact", "post-compact", "post-compaction",
    "pre-llm-call", "before-agent-start", "agent-start",
    "agent-before-settle", "agent-settled",
})
TOOL_MATCHERS = frozenset({"file-edit", "file-write", "shell", "read", "search"})
TOOLS = frozenset({
    "shell", "windows-shell", "read-file", "edit-file", "write-file",
    "create-file", "patch", "glob", "search", "list", "subagent", "ask-user",
    "task-list", "skill-load", "skill-list", "web-fetch", "web-search",
    "schedule",
})
ENVELOPE = frozenset({"path", "with", "events", "alt"})
DIRS_CONFIG = frozenset({"file", "key"})

VOCABULARY: dict[str, frozenset[str] | None] = {
    "": frozenset({
        "$schema", "id", "name", "tier", "kind", "cli", "install", "skills",
        "agents", "extension", "hooks", "tools", "telemetry", "ci",
        "sources",
    }),
    "/cli": frozenset({"package", "version", "binary", "node", "repo_pin"}),
    "/install": frozenset({
        "marketplace", "plugin", "one_skill", "list_only", "local",
        "local_symlink", "config_paths", "extension", "project_flag",
        "remote", "skills_sh", "cli", "cli_unix", "cli_windows", "windows",
    }),
    "/skills": frozenset({
        "plugin_manifest", "plugin_manifest_search", "plugin_dir",
        "source_layouts", "repo_dirs", "repo_dirs_walk", "user_dirs",
        "user_dirs_windows", "extra_dirs_config", "per_agent_dirs",
        "agent_dirs_checked", "install_mode", "lockfile", "id_from",
        "symlinks_followed", "frontmatter_required", "frontmatter_honored",
        "frontmatter_ignored", "frontmatter_flagged", "force_load",
        "skill_tool", "permission_action", "hub_scan",
    }),
    "/skills/extra_dirs_config": DIRS_CONFIG,
    "/skills/agent_dirs_checked": ANY,
    "/skills/agent_dirs_checked/*": frozenset({"repo", "user"}),
    "/skills/install_mode": frozenset({"default", "flag_copy", "windows"}),
    "/skills/frontmatter_flagged": ANY,
    "/agents": frozenset({"plugin_dir", "format", "file_suffix"}),
    "/extension": frozenset({
        "entry", "api", "api_package", "language", "host_provided",
        "discovery", "config_key", "loaded_by_install", "events",
        "registers", "hook_domains",
    }),
    "/extension/discovery": frozenset({
        "package_dir", "package_manifest_key", "user_dir", "repo_dir",
    }),
    "/extension/events": EVENTS,
    "/extension/registers": frozenset({"tools", "commands", "flags"}),
    "/extension/hook_domains": ANY,
    "/hooks": frozenset({
        "command_hooks", "plugin_wired", "manifest", "manifest_field",
        "default_manifest", "wiring", "root_vars", "data_vars",
        "project_dir_vars", "config_home", "events", "all_events",
        "claude_format_events", "matcher", "tool_matchers",
        "claude_format_tool_matchers", "stdin", "envelopes",
        "block_exit_code", "exit_code_meaning", "default_timeout_sec",
        "max_timeout_sec", "timeout_field", "stop_block_limit", "consent",
        "trust_bypass_flag", "unix_runner", "exec_form_field", "windows",
    }),
    "/hooks/wiring": DIRS_CONFIG,
    "/hooks/root_vars": frozenset({"bash", "powershell", "text_substitution"}),
    "/hooks/config_home": frozenset({"var", "default", "windows_default", "flag"}),
    "/hooks/events": EVENTS,
    "/hooks/claude_format_events": EVENTS,
    "/hooks/matcher": frozenset({"syntax", "events"}),
    "/hooks/tool_matchers": TOOL_MATCHERS,
    "/hooks/claude_format_tool_matchers": TOOL_MATCHERS | {"subagent"},
    "/hooks/stdin": frozenset({"keys"}),
    "/hooks/envelopes": frozenset({"context", "deny", "stop", "notice"}),
    "/hooks/envelopes/*": ENVELOPE,
    "/hooks/envelopes/*/with": ANY,
    "/hooks/envelopes/*/alt": ENVELOPE,
    "/hooks/envelopes/*/alt/with": ANY,
    "/hooks/consent": frozenset({"allowlist", "non_tty_accept"}),
    "/hooks/windows": frozenset({"field", "fallback_field", "runner", "can_start"}),
    "/tools": TOOLS,
    "/telemetry": frozenset({"opt_out_env", "side_effect"}),
    "/ci": frozenset({"smoke", "reason"}),
    "/sources": frozenset({"refs", "fields", "notes", "unverified"}),
    "/sources/refs": ANY,
    "/sources/refs/*": frozenset({
        "kind", "url", "path", "commit", "run", "cli", "os", "date",
        "checked", "result",
    }),
    "/sources/fields": ANY,
    "/sources/notes": ANY,
}
UNSOURCED_LEAVES = frozenset({"/$schema", "/id", "/name"})
UNVERIFIED_HINT = (
    'value is the string "unverified"; set null or the best value'
    " and list the pointer in /sources/unverified"
)
UNSOURCED_HINT = "leaf has no source and is not under a /sources/unverified pointer"
POINTER_HINT = "must start with /"
IDS_HINT = (
    "ref ids must be a non-empty list of strings;"
    " list an unsourced pointer in /sources/unverified"
)


@dataclass(frozen=True)
class Problem:
    profile: str
    pointer: str
    message: str

    def __str__(self) -> str:
        return f"{self.profile}: {self.pointer or '/'}: {self.message}"


def _escape(key: str) -> str:
    return key.replace("~", "~0").replace("/", "~1")


def _is_pointer(pointer: object) -> bool:
    """The root pointer "" would cover every leaf, so it is not allowed."""
    return isinstance(pointer, str) and pointer.startswith("/")


def _is_id_list(ids: object) -> bool:
    return bool(ids) and isinstance(ids, list) and all(isinstance(i, str) for i in ids)


def _resolves(document: object, pointer: str) -> bool:
    node = document
    for raw in pointer.split("/")[1:]:
        key = raw.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and key in node:
            node = node[key]
        elif isinstance(node, list) and key.isdigit() and int(key) < len(node):
            node = node[int(key)]
        else:
            return False
    return True


def _pattern_matches(pattern: str, pointer: str) -> bool:
    wanted, segments = pattern.split("/"), pointer.split("/")
    pairs = zip(wanted, segments)
    return len(wanted) == len(segments) and all(w in ("*", s) for w, s in pairs)


def _walk(node: object, pointer: str = "") -> Iterator[tuple[str, object]]:
    """Yield every node; a list is one leaf, so one pointer sources it."""
    yield pointer, node
    if isinstance(node, dict):
        for key, child in node.items():
            yield from _walk(child, f"{pointer}/{_escape(key)}")


def _vocabulary_problems(node: object, pointer: str = "") -> Iterator[tuple[str, str]]:
    """Report each unknown key once; its subtree is not checked further."""
    if node == "unverified":
        yield pointer, UNVERIFIED_HINT
    if isinstance(node, list):
        for index, child in enumerate(node):
            yield from _vocabulary_problems(child, f"{pointer}/{index}")
    if not isinstance(node, dict):
        return
    matches = [k for p, k in VOCABULARY.items() if _pattern_matches(p, pointer)]
    if not matches:
        yield pointer, "object has no entry in VOCABULARY"
        return
    for key, child in node.items():
        here = f"{pointer}/{_escape(key)}"
        if matches[0] is not ANY and key not in matches[0]:
            yield here, f"key {key!r} is not in the shared vocabulary"
        else:
            yield from _vocabulary_problems(child, here)


def _source_problems(profile: dict) -> Iterator[tuple[str, str]]:
    sources = profile.get("sources", {})
    refs = sources.get("refs", {})
    for pointer, ids in sources.get("fields", {}).items():
        here = f"/sources/fields/{_escape(pointer)}"
        if not _is_pointer(pointer):
            yield here, f"pointer {pointer!r} {POINTER_HINT}"
        elif not _resolves(profile, pointer):
            yield here, f"pointer {pointer} does not resolve"
        if not _is_id_list(ids):
            yield here, IDS_HINT
            continue
        for ref in ids:
            if ref not in refs:
                yield here, f"unknown ref id {ref!r}"
    listed = itertools.chain(sources.get("notes", {}), sources.get("unverified", []))
    for pointer in listed:
        if not _is_pointer(pointer):
            yield "/sources", f"pointer {pointer!r} {POINTER_HINT}"
        elif not _resolves(profile, pointer):
            yield "/sources", f"pointer {pointer} does not resolve"


def _coverage_problems(profile: dict) -> Iterator[tuple[str, str]]:
    sources = profile.get("sources", {})
    fields = sources.get("fields", {})
    sourced = {p for p, ids in fields.items() if _is_id_list(ids)}
    sourced.update(sources.get("unverified", []))
    sourced = {p for p in sourced if _is_pointer(p)}
    facts = {k: v for k, v in profile.items() if k != "sources"}
    for pointer, node in _walk(facts):
        is_leaf = not isinstance(node, dict) or not node
        if not pointer or not is_leaf or pointer in UNSOURCED_LEAVES:
            continue
        if not any(pointer == p or pointer.startswith(p + "/") for p in sourced):
            yield pointer, UNSOURCED_HINT


def check_profile(name: str, profile: dict) -> list[Problem]:
    found = itertools.chain(
        _vocabulary_problems(profile),
        _source_problems(profile),
        _coverage_problems(profile),
    )
    return [Problem(name, pointer, message) for pointer, message in found]


def _self_test() -> None:
    ref = {"kind": "doc", "url": "https://example.com", "checked": "2026-12-09"}
    bad = {
        "id": "bad",
        "tier": "hooks",
        "cli": {"package": "npm:x", "version": "unverified", "color": "red"},
        "sources": {
            "refs": {"doc": ref},
            "fields": {
                "/tier": ["doc", "nope"],
                "/cli/package": ["doc"],
                "/gone": ["doc"],
                "": ["doc"],
                "id": ["doc"],
                "/name": "doc",
                "/kind": [],
            },
            "unverified": ["", "tier"],
        },
        "name": "Bad",
        "kind": "cli",
    }
    expected = [
        "bad: /sources/fields/: pointer '' must start with /",
        "bad: /sources/fields/id: pointer 'id' must start with /",
        f"bad: /sources/fields/~1name: {IDS_HINT}",
        f"bad: /sources/fields/~1kind: {IDS_HINT}",
        "bad: /sources: pointer '' must start with /",
        "bad: /sources: pointer 'tier' must start with /",
        f"bad: /kind: {UNSOURCED_HINT}",
        f"bad: /cli/version: {UNVERIFIED_HINT}",
        "bad: /cli/color: key 'color' is not in the shared vocabulary",
        "bad: /sources/fields/~1tier: unknown ref id 'nope'",
        "bad: /sources/fields/~1gone: pointer /gone does not resolve",
        f"bad: /cli/version: {UNSOURCED_HINT}",
        f"bad: /cli/color: {UNSOURCED_HINT}",
    ]
    got = [str(p) for p in check_profile("bad", bad)]
    if sorted(got) != sorted(expected):
        raise SystemExit(f"self-test failed on the bad profile:\n{got}")
    good = {
        "id": "good",
        "tier": "hooks",
        "cli": {"package": "npm:x", "version": None},
        "sources": {
            "refs": {"doc": ref},
            "fields": {"/tier": ["doc"], "/cli/package": ["doc"]},
            "unverified": ["/cli/version"],
        },
    }
    got = [str(p) for p in check_profile("good", good)]
    if got:
        raise SystemExit(f"self-test failed on the good profile:\n{got}")
    print("self-test ok")


def main(arguments: list[str] | None = None, root: Path = REPOSITORY_ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="check the checker against a known-bad profile",
    )
    options = parser.parse_args(arguments)
    if options.self_test:
        _self_test()
        return 0
    problems: list[Problem] = []
    paths = sorted(root.glob("harnesses/*/harness.json"))
    for path in paths:
        profile = json.loads(path.read_text())
        problems.extend(check_profile(path.parent.name, profile))
    for problem in problems:
        print(problem, file=sys.stderr)
    if problems:
        print(f"{len(problems)} problems in {len(paths)} profiles.", file=sys.stderr)
        return 1
    print(f"{len(paths)} harness profiles pass.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
