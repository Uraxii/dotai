"""`flow show`: the static tree of a flow. Scopes are expanded in place, and
each step is labeled with its markdown section or its script."""
from __future__ import annotations

import ast

from . import loader, validate
from .model import Asked, Command, Flow
from .validate import FlowSource

_BLOCKS = (("body", None), ("orelse", "else:"), ("finalbody", "finally:"))


def _label(call: ast.Call, flow: type[Flow]) -> str:
    _, spec = validate.spec_of(call, flow)
    doc = getattr(spec, "doc", None)
    if doc is not None:
        return f": {doc.label}"
    if isinstance(spec, Command):
        return f": {spec.argv[0]}"
    return f": {spec.question}" if isinstance(spec, Asked) else ""


def _calls(node: ast.AST) -> list[ast.Call]:
    found = [n for n in ast.walk(node) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
             and n.func.value.id == "self"]
    return sorted(found, key=lambda call: (call.lineno, call.col_offset))


def _call_lines(node: ast.AST, src: FlowSource, flow: type[Flow], pad: str,
                open_scopes: tuple[str, ...]) -> list[str]:
    lines: list[str] = []
    scopes = {fn.name: (scope_id, fn) for scope_id, fn in src.scopes().items()}
    for call in _calls(node):
        method = call.func.attr   # type: ignore[attr-defined]
        if method in scopes and method not in open_scopes:
            scope_id, function = scopes[method]
            retry = getattr(getattr(flow, method).__flow_scope__, "retry", None)
            lines.append(f"{pad}scope {scope_id}" + (f" (retry {retry.retries})" if retry else ""))
            lines += _block(function.body, src, flow, pad + "  ", (*open_scopes, method))
        elif call in src.calls:
            lines.append(f"{pad}{method} {loader.literal_id(call)}{_label(call, flow)}")
        elif method in ("done", "failed"):
            lines.append(f"{pad}{method}")
    return lines


def _block(stmts: list[ast.stmt], src: FlowSource, flow: type[Flow], pad: str,
           open_scopes: tuple[str, ...]) -> list[str]:
    lines: list[str] = []
    for stmt in stmts:
        if not hasattr(stmt, "body"):
            lines += _call_lines(stmt, src, flow, pad, open_scopes)
            continue
        head = ast.unparse(stmt).splitlines()[0]
        for field in ("test", "iter", "subject"):
            lines += _call_lines(getattr(stmt, field, ast.Pass()), src, flow, pad, open_scopes)
        lines.append(f"{pad}{head}")
        parts = [(getattr(stmt, name, []), title) for name, title in _BLOCKS]
        parts[1:1] = [(h.body, ast.unparse(h).splitlines()[0])
                      for h in getattr(stmt, "handlers", [])]
        parts += [(case.body, f"case {ast.unparse(case.pattern)}:")
                  for case in getattr(stmt, "cases", [])]
        for body, title in parts:
            if body and isinstance(body[0], ast.stmt):
                lines += [f"{pad}{title}"] if title else []
                lines += _block(body, src, flow, pad + "  ", open_scopes)
    return lines


def tree(src: FlowSource, flow: type[Flow]) -> str:
    main = src.functions["main"]
    return "\n".join([f"{flow.id}  {src.name}", *_block(main.body, src, flow, "  ", ())])
