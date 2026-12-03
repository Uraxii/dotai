"""Find and import a flow file. Flows are trusted skill code: this imports them."""
from __future__ import annotations

import ast
import importlib.machinery
import importlib.util
import sys
from types import CodeType
from pathlib import Path

from .model import Flow

STEP_METHODS = ("run", "do", "collect", "decide", "ask", "sleep", "now", "note")


class FlowNotFound(LookupError):
    pass


class _FromSource(importlib.machinery.SourceFileLoader):
    """Compiles the source on every load. A cached .pyc could run code that
    the source hash in the run header did not cover."""

    def get_code(self, fullname: str) -> CodeType:
        return self.source_to_code(self.get_data(self.path), self.path)


def flow_ids(skill_root: Path) -> dict[str, Path]:
    """{flow id: file} for each class in flows/*.py that sets `id = "<text>"`.
    Read with ast, so nothing is imported."""
    found: dict[str, Path] = {}
    for file in sorted((skill_root / "flows").glob("*.py")):
        try:
            tree = ast.parse(file.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                found.update({flow_id: file for flow_id in _class_ids(node)})
    return found


def _class_ids(node: ast.ClassDef) -> list[str]:
    return [stmt.value.value for stmt in node.body
            if isinstance(stmt, ast.Assign) and isinstance(stmt.value, ast.Constant)
            and isinstance(stmt.value.value, str)
            and any(isinstance(t, ast.Name) and t.id == "id" for t in stmt.targets)]


def find_flow(skill_root: Path, name: str) -> Path:
    """`name` is a flow id, or a path to a flow file."""
    as_file = Path(name)
    if as_file.suffix == ".py" and as_file.is_file():
        if as_file.resolve().parent != skill_root / "flows":
            raise FlowNotFound(f"{name} is not in {skill_root / 'flows'}")
        return as_file.resolve()
    ids = flow_ids(skill_root)
    if name not in ids:
        known = ", ".join(sorted(ids)) or "none"
        raise FlowNotFound(f"no flow `{name}` in {skill_root / 'flows'} (flows: {known})")
    return ids[name]


def load_flow(file: Path, skill_root: Path) -> type[Flow]:
    """Import the file with the skill root on sys.path (for `from flows.x
    import ...`) and return its one Flow subclass."""
    if str(skill_root) not in sys.path:
        sys.path.insert(0, str(skill_root))
    name = f"_flow_{file.stem}"
    spec = importlib.util.spec_from_loader(name, _FromSource(name, str(file)))
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    classes = [value for value in vars(module).values()
               if isinstance(value, type) and issubclass(value, Flow)
               and value.__module__ == name]
    if len(classes) != 1:
        raise FlowNotFound(f"{file}: expected one Flow subclass, found {len(classes)}")
    return classes[0]


def step_calls(tree: ast.AST) -> list[ast.Call]:
    """Each `self.<step method>(...)` call, in source order."""
    calls = [node for node in ast.walk(tree)
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
             and isinstance(node.func.value, ast.Name) and node.func.value.id == "self"
             and node.func.attr in STEP_METHODS]
    return sorted(calls, key=lambda call: (call.lineno, call.col_offset))


def literal_id(call: ast.Call) -> str | None:
    first = call.args[0] if call.args else None
    return first.value if isinstance(first, ast.Constant) and isinstance(first.value, str) else None


def site_ids(file: Path) -> list[str]:
    """Step ids in source order. A card's `step N of M` is an index into it."""
    tree = ast.parse(file.read_text(encoding="utf-8"))
    return [step_id for call in step_calls(tree) if (step_id := literal_id(call))]
