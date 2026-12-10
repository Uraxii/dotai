#!/usr/bin/env python3
"""Check one harness folder, or all of them, against the plan's H checks.

Every check reads only `harnesses/<id>/harness.json` fields and files in the
repository. No check branches on a harness id. The tier in `harness.json`
selects which checks apply.

Output: one `PASS`, `FAIL` or `SKIP` line per check, and a `fix:` line under
each `FAIL`. Exit 0 when no check fails, 1 when one fails, 2 on bad usage.

shortcut: phase P prototype. SKIP marks a check whose inputs (schemas,
generator, plugin.spec.json, contract runner) do not exist yet; phase 4 must
turn each SKIP into a real check.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_ID = "_template"
PLACEHOLDER = "TODO(add-harness)"
TIERS = ("skills", "hooks", "agents", "extension")
ALL_TIERS = frozenset(TIERS)
HOOKED_TIERS = frozenset({"hooks", "agents"})
GUIDE_SECTIONS = (
    "Summary", "Install", "Skills", "Hooks", "Windows", "Tools", "Testing",
    "Quirks", "Sources",
)
PROFILE_FIELDS = (
    "id", "name", "tier", "cli", "install", "skills", "hooks", "tools",
    "ci", "sources",
)
TIER_FIELDS = {
    "hooks": ("/hooks/events", "/hooks/manifest"),
    "agents": ("/hooks/events", "/hooks/manifest", "/agents"),
    "extension": ("/extension",),
}
# shortcut: scripts/smoke holds the tests until phase 4 moves them.
SMOKE_DIRS = ("harnesses/{id}/smoke", "scripts/smoke")
CI_WORKFLOW = ".github/workflows/ci.yml"
MANIFEST_META_KEYS = frozenset({"version", "description"})


@dataclass(frozen=True)
class Harness:
    id: str
    folder: Path
    root: Path
    profile: dict

    @property
    def tier(self) -> str:
        return self.profile.get("tier", "")

    @property
    def hooks(self) -> dict:
        return self.profile.get("hooks") or {}

    @property
    def test_stem(self) -> str:
        return "test_" + self.id.replace("-", "_")


@dataclass(frozen=True)
class Result:
    status: str  # PASS, FAIL or SKIP
    problems: tuple[str, ...] = ()
    fix: str = ""
    reason: str = ""


def _result(problems: list[str], fix: str) -> Result:
    if problems:
        return Result("FAIL", tuple(problems), fix)
    return Result("PASS")


def _load_profile_checker() -> Callable[[str, dict], list]:
    path = Path(__file__).with_name("check-harness-profiles.py")
    spec = importlib.util.spec_from_file_location("profiles", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.check_profile


def _pointer(document: object, pointer: str) -> object:
    node = document
    for key in pointer.split("/")[1:]:
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    return node


def _strings(node: object) -> Iterator[str]:
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for child in node.values():
            yield from _strings(child)
    elif isinstance(node, list):
        for child in node:
            yield from _strings(child)


def _loaded_plugin_manifest(h: Harness, plugin: Path) -> Path | None:
    """Return the plugin manifest this harness reads, or None if none."""
    skills = h.profile.get("skills") or {}
    search = [skills.get("plugin_manifest"), *(skills.get("plugin_manifest_search") or [])]
    for name in filter(None, search):
        if (plugin / name).is_file():
            return plugin / name
    return None


def _hook_files(h: Harness, plugin: Path, manifest: Path) -> list[Path]:
    """Explicit manifest field first, then the default files, then /hooks/manifest.

    shortcut: harness.json does not say whether the field merges with the
    default files or replaces them; this assumes it replaces them.
    """
    field = h.hooks.get("manifest_field") or "hooks"
    named = json.loads(manifest.read_text()).get(field)
    if isinstance(named, str):
        return [plugin / named]
    defaults = list(_strings(h.hooks.get("default_manifest")))
    names = defaults or list(filter(None, [h.hooks.get("manifest")]))
    return [plugin / name for name in names if (plugin / name).is_file()]


def _plugin_hook_files(h: Harness) -> Iterator[tuple[str, Path]]:
    """Yield (plugin, hook file) for every hook file this harness loads."""
    for plugin in sorted(h.root.glob("plugins/*/")):
        manifest = _loaded_plugin_manifest(h, plugin)
        if manifest is None:
            continue
        for path in _hook_files(h, plugin, manifest):
            if path.is_file():
                yield plugin.name, path


def check_placeholders(h: Harness) -> Result:
    problems = []
    for path in sorted(h.folder.rglob("*")):
        if not path.is_file():
            continue
        lines = path.read_text(errors="replace").splitlines()
        hits = [n for n, line in enumerate(lines, 1) if PLACEHOLDER in line]
        if hits:
            where = path.relative_to(h.root)
            problems.append(f"{where}: {PLACEHOLDER} on lines {hits}")
    fix = f"replace each {PLACEHOLDER} marker with a sourced value"
    return _result(problems, fix)


def check_profile(h: Harness) -> Result:
    found = _load_profile_checker()(h.id, h.profile)
    problems = [str(problem) for problem in found]
    for key in PROFILE_FIELDS:
        if key not in h.profile:
            problems.append(f"/{key}: required field is missing")
    if h.profile.get("id") != h.id:
        actual = h.profile.get("id")
        problems.append(f"/id: {actual!r} does not equal the folder {h.id!r}")
    if h.tier not in TIERS:
        problems.append(f"/tier: {h.tier!r} is not one of {', '.join(TIERS)}")
    for pointer in TIER_FIELDS.get(h.tier, ()):
        if not _pointer(h.profile, pointer):
            problems.append(f"{pointer}: tier {h.tier!r} needs this field")
    return _result(problems, "edit harness.json; see harnesses/codex/")


def check_guide_sections(h: Harness) -> Result:
    guide = h.folder / "GUIDE.md"
    if not guide.is_file():
        fix = f"copy harnesses/{TEMPLATE_ID}/GUIDE.md"
        return Result("FAIL", ("GUIDE.md is missing",), fix)
    text = guide.read_text()
    headings = re.findall(r"^## (.+?)\s*$", text, re.MULTILINE)
    problems = []
    for section in GUIDE_SECTIONS:
        if section not in headings:
            problems.append(f"GUIDE.md: section '## {section}' is missing")
    order = [s for s in headings if s in GUIDE_SECTIONS]
    if not problems and order != list(GUIDE_SECTIONS):
        problems.append(f"GUIDE.md: sections are out of order: {order}")
    fix = "add the section; order: " + ", ".join(GUIDE_SECTIONS)
    return _result(problems, fix)


def check_sources(h: Harness) -> Result:
    refs = (h.profile.get("sources") or {}).get("refs") or {}
    problems = [] if refs else ["/sources/refs: no source is listed"]
    for ref_id, ref in refs.items():
        if not any(ref.get(key) for key in ("url", "path", "run")):
            problems.append(f"/sources/refs/{ref_id}: needs url, path or run")
        if not any(ref.get(key) for key in ("checked", "date")):
            problems.append(
                f"/sources/refs/{ref_id}: needs checked or date (YYYY-MM-DD)"
            )
    fix = "give each ref a url, path or run, and the date you checked it"
    return _result(problems, fix)


def check_events_mapped(h: Harness) -> Result:
    claude_format = h.hooks.get("claude_format_events") or {}
    known = {*(h.hooks.get("events") or {}).values(), *claude_format.values()}
    problems = []
    for _plugin, path in _plugin_hook_files(h):
        data = json.loads(path.read_text())
        table = data.get("hooks", data) if isinstance(data, dict) else {}
        events = table if isinstance(table, dict) else {}
        for event in events:
            if event in known or event in MANIFEST_META_KEYS:
                continue
            where = path.relative_to(h.root)
            problems.append(f"{where}: event {event!r} is not in /hooks/events")
    fix = "map the event in /hooks/events, or remove it from the manifest"
    return _result(problems, fix)


def check_fixtures(h: Harness) -> Result:
    fixtures = h.folder / "fixtures"
    problems = []
    for event in sorted(h.hooks.get("events") or {}):
        exact = sorted(fixtures.glob(f"{event}.json"))
        found = exact + sorted(fixtures.glob(f"{event}.*.json"))
        if not found:
            problems.append(f"fixtures/{event}.json: no fixture for {event!r}")
        for path in found:
            try:
                json.loads(path.read_text())
            except json.JSONDecodeError as error:
                problems.append(f"fixtures/{path.name}: not JSON: {error}")
    fix = "capture one payload per mapped event (see fixtures/README.md)"
    return _result(problems, fix)


def _smoke_test_names(h: Harness) -> set[str]:
    names = set()
    for pattern in SMOKE_DIRS:
        folder = h.root / pattern.format(id=h.id)
        names.update(path.stem for path in folder.glob(f"{h.test_stem}_*.py"))
    return names


def check_smoke_exists(h: Harness) -> Result:
    names = _smoke_test_names(h)
    stem = h.test_stem
    problems = []
    if f"{stem}_skills_load" not in names:
        problems.append(f"smoke/{stem}_skills_load.py is missing")
    if h.tier in HOOKED_TIERS:
        hooked = sorted({plugin for plugin, _path in _plugin_hook_files(h)})
        for plugin in hooked:
            prefix = f"{stem}_{plugin.replace('-', '_')}"
            if not any(name.startswith(prefix) for name in names):
                problems.append(f"smoke/{prefix}_*.py is missing")
    if h.tier == "agents" and f"{stem}_agent_file" not in names:
        problems.append(f"smoke/{stem}_agent_file.py is missing")
    fix = (
        f"copy harnesses/{TEMPLATE_ID}/smoke/test_ID_skills_load.py"
        " to harnesses/<id>/smoke/ and replace ID"
    )
    return _result(problems, fix)


def _ci_matrix(root: Path) -> set[str]:
    workflow = (root / CI_WORKFLOW).read_text()
    match = re.search(r"harness:\s*\[([^\]]*)\]", workflow)
    if not match:
        return set()
    return {item.strip() for item in match.group(1).split(",")}


def check_readme_and_ci(h: Harness) -> Result:
    problems = []
    readme = (h.root / "README.md").read_text()
    commands = [s for s in _strings(h.profile.get("install")) if s.strip()]
    if not any(command in readme for command in commands):
        problems.append("README.md: no /install command from harness.json")
    ci = h.profile.get("ci") or {}
    if ci.get("smoke") is True and h.id not in _ci_matrix(h.root):
        problems.append(f"{CI_WORKFLOW}: smoke matrix does not list {h.id!r}")
    if ci.get("smoke") is not True and not ci.get("reason"):
        problems.append(
            "/ci: set smoke true and list the id in the CI matrix,"
            " or set smoke false and give a reason"
        )
    fix = "add an install block to README.md and set /ci in harness.json"
    return _result(problems, fix)


def skip(reason: str) -> Callable[[Harness], Result]:
    return lambda _harness: Result("SKIP", reason=reason)


Check = tuple[str, str, frozenset[str], Callable[[Harness], Result]]
CHECKS: tuple[Check, ...] = (
    ("H0", "no placeholder left", ALL_TIERS, check_placeholders),
    ("H1", "harness.json fields", ALL_TIERS, check_profile),
    ("H2", "GUIDE.md sections", ALL_TIERS, check_guide_sections),
    ("H3", "sources have a location and a date", ALL_TIERS, check_sources),
    ("H4", "generated tool tables list the harness", ALL_TIERS,
     skip("no tool-table generator yet, phase 4")),
    ("H5", "manifest events map to /hooks/events", HOOKED_TIERS,
     check_events_mapped),
    ("H6", "one fixture per mapped event", HOOKED_TIERS, check_fixtures),
    ("H7", "generated manifests are current", HOOKED_TIERS,
     skip("no manifest generator --check yet, phase 2")),
    ("H8", "contract tests pass", HOOKED_TIERS,
     skip("no hook-contract-tests.py yet, phase 1")),
    ("H9", "smoke tests exist", ALL_TIERS, check_smoke_exists),
    ("H10", "smoke tests pass", ALL_TIERS,
     skip("needs the CLI and credentials; run the smoke task by hand")),
    ("H11", "README install row and CI smoke entry", ALL_TIERS,
     check_readme_and_ci),
)

Row = tuple[str, str, Result]


def check_harness(root: Path, harness_id: str) -> list[Row]:
    folder = root / "harnesses" / harness_id
    path = folder / "harness.json"
    if not path.is_file():
        missing = Result("FAIL", (f"harnesses/{harness_id}/harness.json is missing",),
                         f"copy harnesses/{TEMPLATE_ID}/")
        return [("H1", "harness.json fields", missing)]
    try:
        profile = json.loads(path.read_text())
    except json.JSONDecodeError as error:
        broken = Result("FAIL", (f"harness.json is not JSON: {error}",),
                        "fix the JSON syntax")
        return [("H1", "harness.json fields", broken)]
    harness = Harness(harness_id, folder, root, profile)
    known_tier = harness.tier in ALL_TIERS
    return [
        (check_id, name, check(harness))
        for check_id, name, tiers, check in CHECKS
        if harness.tier in tiers or not known_tier
    ]


def print_rows(harness_id: str, rows: list[Row]) -> bool:
    """Print the rows; return True when one of them failed."""
    failed = False
    for check_id, name, result in rows:
        note = f" ({result.reason})" if result.reason else ""
        print(f"{result.status} {harness_id} {check_id} {name}{note}")
        for problem in result.problems:
            print(f"  {problem}")
        if result.status == "FAIL":
            print(f"  fix: {result.fix}")
            failed = True
    return failed


def _expect(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"self-test failed: {message}")


def _self_test() -> None:
    nowhere = Path("/nonexistent")
    bad = Harness("bad", nowhere, nowhere, {"id": "other", "tier": "hooks"})
    problems = check_profile(bad).problems
    _expect("/id: 'other' does not equal the folder 'bad'" in problems,
            f"id mismatch not reported: {problems}")
    _expect("/hooks/events: tier 'hooks' needs this field" in problems,
            f"tier field not reported: {problems}")
    ref = {"url": "https://example.com"}
    undated = Harness("x", nowhere, nowhere, {"sources": {"refs": {"doc": ref}}})
    expected = ("/sources/refs/doc: needs checked or date (YYYY-MM-DD)",)
    _expect(check_sources(undated).problems == expected,
            "undated ref not reported")
    print("self-test ok")


def _all_ids(root: Path) -> list[str]:
    folders = (path.parent.name for path in root.glob("harnesses/*/harness.json"))
    return sorted(name for name in folders if name != TEMPLATE_ID)


def main(arguments: list[str] | None = None, root: Path = REPOSITORY_ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("harness", nargs="?", help="folder name in harnesses/")
    parser.add_argument("--all", action="store_true",
                        help="check every harness folder except _template")
    parser.add_argument("--self-test", action="store_true",
                        help="check the checker")
    options = parser.parse_args(arguments)
    if options.self_test:
        _self_test()
        return 0
    if options.all == bool(options.harness):
        parser.error("give one harness id, or --all")
    ids = _all_ids(root) if options.all else [options.harness]
    failed = [i for i in ids if print_rows(i, check_harness(root, i))]
    summary = f"{len(ids) - len(failed)} of {len(ids)} harnesses pass."
    if failed:
        summary += f" Failed: {', '.join(failed)}."
    print(summary)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
