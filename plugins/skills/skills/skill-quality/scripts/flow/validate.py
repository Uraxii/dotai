"""`flow validate`: a lint for authors, not a sandbox.

Two phases. Phase 1 reads the source with `ast` and never imports it. Phase 2
runs only when phase 1 has no FAIL: it imports the flow and checks the real
spec objects, so no rule has to evaluate Python by hand.

Replay is deterministic only when the flow is a pure function of journaled
values. The rules ban the sources they can see (imports, `while`, `for` over
a set). A set that reaches a `for` through a variable is not seen.
"""
from __future__ import annotations

import ast
import builtins
import dataclasses
import re
import sys
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from . import __all__ as FLOW_NAMES
from . import codec, docs, loader
from .model import Ask, Asked, Collect, Command, Decide, Do, Flow

ALLOWED_IMPORTS = ("flow", "dataclasses", "enum", "typing")
BANNED_CALLS = ("eval", "exec", "open", "__import__")
PROCESS_ENDERS = ("SystemExit", "KeyboardInterrupt", "exit", "quit")
STEP_ID = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")
ATTEMPT_ID = re.compile(r"attempt-\d+")
SPEC_OF = {"run": Command, "do": Do, "collect": Collect, "decide": Decide, "ask": Ask}
UNORDERED_VIEWS = ("keys", "values", "items")


@dataclass(frozen=True)
class Finding:
    level: Literal["FAIL", "WARN"]
    where: str          # flows/critical_vulns.py:24
    message: str
    fix: str

    def render(self) -> str:
        return f"{self.level}  {self.where}: {self.message}\n      fix: {self.fix}"


@dataclass(frozen=True)
class FlowSource:
    file: Path
    name: str                              # path from the skill root, for findings
    skill_root: Path
    tree: ast.Module
    flow_class: ast.ClassDef
    calls: tuple[ast.Call, ...]            # step calls in source order
    functions: dict[str, ast.FunctionDef]  # every function and method by name

    def at(self, node: ast.AST | int, message: str, fix: str,
           level: Literal["FAIL", "WARN"] = "FAIL") -> Finding:
        line = node if isinstance(node, int) else getattr(node, "lineno", 1)
        return Finding(level, f"{self.name}:{line}", message, fix)

    def scopes(self) -> dict[str, ast.FunctionDef]:
        """@step methods by scope id."""
        found = {}
        for function in self.functions.values():
            for decorator in function.decorator_list:
                call = decorator if isinstance(decorator, ast.Call) else None
                target = call.func if call else decorator
                if isinstance(target, ast.Name) and target.id == "step":
                    explicit = [k.value.value for k in (call.keywords if call else [])
                                if k.arg == "id" and isinstance(k.value, ast.Constant)]
                    found[(explicit or [function.name.replace("_", "-")])[0]] = function
        return found


def read(file: Path, skill_root: Path) -> FlowSource | list[Finding]:
    """Parse and index one flow file."""
    name = str(file.relative_to(skill_root)) if file.is_relative_to(skill_root) else str(file)
    try:
        tree = ast.parse(file.read_text(encoding="utf-8"))
    except SyntaxError as error:
        return [Finding("FAIL", f"{name}:{error.lineno}", f"syntax error: {error.msg}",
                        "correct the Python syntax")]
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef)
               and any(isinstance(base, ast.Name) and base.id == "Flow" for base in node.bases)]
    if len(classes) != 1:
        return [Finding("FAIL", f"{name}:1", f"expected one Flow subclass, found {len(classes)}",
                        "define one `class <Name>(Flow)` in each flow file")]
    functions = {node.name: node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
    return FlowSource(file, name, skill_root, tree, classes[0],
                      tuple(loader.step_calls(tree)), functions)


# --- phase 1: ast rules -----------------------------------------------------

AstRule = Callable[[FlowSource], Iterable[Finding]]


def rule_imports(src: FlowSource) -> Iterator[Finding]:
    fix = "import only from `flow`, the skill's `flows/`, dataclasses, enum and typing"
    for node in ast.walk(src.tree):
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = [node.module or "."]
        elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
              and node.func.id in BANNED_CALLS):
            yield src.at(node, f"call to `{node.func.id}`", "use a Command step for this work")
            continue
        else:
            continue
        for module in modules:
            if module not in ALLOWED_IMPORTS and module.split(".")[0] != "flows":
                yield src.at(node, f"import of `{module}`", fix)


def _callees(function: ast.FunctionDef, known: dict[str, ast.FunctionDef]) -> set[str]:
    names = set()
    for node in ast.walk(function):
        if not isinstance(node, ast.Call):
            continue
        target = node.func
        if isinstance(target, ast.Name):
            names.add(target.id)
        elif isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) \
                and target.value.id == "self":
            names.add(target.attr)
    return names & set(known)


def rule_no_while_or_recursion(src: FlowSource) -> Iterator[Finding]:
    for node in ast.walk(src.tree):
        if isinstance(node, ast.While):
            yield src.at(node, "`while` loop",
                         "use `for` over a list or range(N), or `retry=Retry(...)` on a step")
    graph = {name: _callees(fn, src.functions) for name, fn in src.functions.items()}

    def reaches(start: str, name: str, seen: set[str]) -> bool:
        return any(nxt == start or (nxt not in seen and reaches(start, nxt, seen | {nxt}))
                   for nxt in graph[name])
    for name, function in src.functions.items():
        if reaches(name, name, {name}):
            yield src.at(function, f"`{name}` calls itself, directly or through another function",
                         "remove the recursion; loop with `for` or `retry=`")


def _method(call: ast.Call) -> str:
    return call.func.attr   # type: ignore[attr-defined]


def rule_step_ids(src: FlowSource) -> Iterator[Finding]:
    seen: dict[str, int] = {scope_id: fn.lineno for scope_id, fn in src.scopes().items()}
    for call in src.calls:
        step_id = loader.literal_id(call)
        if step_id is None:
            yield src.at(call, f"the step id of self.{_method(call)}(...) is not a string literal",
                         "write the id as a literal, for example \"find-app\"")
        elif not STEP_ID.fullmatch(step_id) or ATTEMPT_ID.fullmatch(step_id):
            yield src.at(call, f"step id \"{step_id}\" is not a usable id",
                         "use lower-case words joined by `-`; `attempt-<n>` is reserved")
        elif step_id in seen:
            yield src.at(call, f"step id \"{step_id}\" is already used on line {seen[step_id]}",
                         "give each step and each @step scope its own id")
        else:
            seen[step_id] = call.lineno


def _unordered(node: ast.expr) -> bool:
    """An expression that is visibly a set or a dict view."""
    if isinstance(node, (ast.Set, ast.SetComp)):
        return True
    if not isinstance(node, ast.Call):
        return False
    target = node.func
    return (isinstance(target, ast.Name) and target.id in ("set", "frozenset")) or (
        isinstance(target, ast.Attribute) and target.attr in UNORDERED_VIEWS)


def _int_literal(node: ast.expr | None) -> bool:
    return isinstance(node, ast.Constant) and type(node.value) is int


def _finite(node: ast.expr) -> bool:
    if isinstance(node, (ast.List, ast.Tuple, ast.Name, ast.Attribute)):
        return True
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == "range" and bool(node.args) and all(map(_int_literal, node.args)))


def rule_for_and_retry(src: FlowSource) -> Iterator[Finding]:
    for node in ast.walk(src.tree):
        iterables = ([node.iter] if isinstance(node, ast.For)
                     else [g.iter for g in getattr(node, "generators", [])])
        for iterable in iterables:
            if _unordered(iterable):
                yield src.at(iterable, "loop over a set or a dict view; its order can change "
                             "between replays", "loop over a list, or over sorted(...) of it")
            elif isinstance(node, ast.For) and not _finite(iterable):
                yield src.at(iterable, "`for` over something that is not a list or range(N)",
                             "loop over a list literal, a list variable, or range(<number>)")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id == "Retry":
            given = [k.value for k in node.keywords if k.arg == "retries"] + node.args[1:2]
            if any(not _int_literal(value) for value in given):
                yield src.at(node, "Retry `retries` is not a literal number",
                             "write the number, for example Retry(retries=2)")


def _leaves_finally(stmts: list[ast.stmt], in_loop: bool = False) -> Iterator[ast.stmt]:
    """`return` anywhere, and `break` or `continue` that leave the block."""
    for stmt in stmts:
        if isinstance(stmt, ast.Return) or (
                isinstance(stmt, (ast.Break, ast.Continue)) and not in_loop):
            yield stmt
        if isinstance(stmt, (ast.FunctionDef, ast.ClassDef)):
            continue
        loop = in_loop or isinstance(stmt, (ast.For, ast.While))
        for field in ("body", "orelse", "finalbody"):
            yield from _leaves_finally(getattr(stmt, field, []), loop)
        for handler in getattr(stmt, "handlers", []):
            yield from _leaves_finally(handler.body, loop)


def rule_no_catch_all(src: FlowSource) -> Iterator[Finding]:
    """Each of these can swallow the signal that stops a replay."""
    for node in ast.walk(src.tree):
        if isinstance(node, ast.ExceptHandler):
            caught = [node.type] if not isinstance(node.type, ast.Tuple) else node.type.elts
            names = [c.id for c in caught if isinstance(c, ast.Name)]
            if node.type is None or "BaseException" in names:
                what = "bare `except:`" if node.type is None else "`except BaseException`"
                yield src.at(node, f"{what} can catch the runner's stop signal",
                             "catch FlowError or one of its subclasses")
        for stmt in _leaves_finally(getattr(node, "finalbody", [])):
            word = type(stmt).__name__.lower()
            yield src.at(stmt, f"`{word}` inside `finally` can drop the runner's stop signal",
                         f"move the `{word}` out of the `finally` block")


def rule_no_process_exit(src: FlowSource) -> Iterator[Finding]:
    for node in ast.walk(src.tree):
        if isinstance(node, ast.Name) and node.id in PROCESS_ENDERS:
            yield src.at(node, f"`{node.id}` stops the runner and leaves no record of the run",
                         "end the run with `self.failed(Failure(...))`")


def _is_self_call(node: ast.AST | None, method: str) -> bool:
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == method and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "self")


def _ends(stmts: list[ast.stmt]) -> bool:
    """True when the last statement always ends the run or raises."""
    last = stmts[-1] if stmts else None
    if isinstance(last, ast.Return):
        return _is_self_call(last.value, "done")
    if isinstance(last, ast.Raise):
        return True
    if isinstance(last, ast.Expr):
        return _is_self_call(last.value, "failed")
    if isinstance(last, ast.If):
        return _ends(last.body) and _ends(last.orelse)
    if isinstance(last, ast.Match):
        wildcard = any(isinstance(case.pattern, ast.MatchAs) and case.pattern.pattern is None
                       for case in last.cases)
        return wildcard and all(_ends(case.body) for case in last.cases)
    if isinstance(last, ast.Try):
        return _ends(last.finalbody) or (
            _ends(last.body) and all(_ends(handler.body) for handler in last.handlers))
    return False


def rule_ends_in_done_or_failed(src: FlowSource) -> Iterator[Finding]:
    main = next((node for node in src.flow_class.body
                 if isinstance(node, ast.FunctionDef) and node.name == "main"), None)
    if main is None:
        yield src.at(src.flow_class, "the flow has no main() method",
                     "add `def main(self, i: <Inputs>) -> <Output>`")
        return
    for node in ast.walk(main):
        if isinstance(node, ast.Return) and not _is_self_call(node.value, "done"):
            yield src.at(node, "main() returns without done()",
                         "write `return self.done(<output>)`, or call self.failed(...)")
    if not _ends(main.body):
        yield src.at(main, "a path through main() does not end in done() or failed()",
                     "end every branch with `return self.done(...)` or `self.failed(...)`")


def _bound(node: ast.AST | None) -> set[str]:
    """Names that a statement, a target or a pattern binds."""
    if node is None:
        return set()
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        return {node.name}
    names = set()
    for part in ast.walk(node):
        if isinstance(part, ast.Name) and not isinstance(part.ctx, ast.Load):
            names.add(part.id)
        elif isinstance(part, ast.alias):
            names.add((part.asname or part.name).split(".")[0])
        elif isinstance(part, (ast.MatchAs, ast.MatchStar, ast.ExceptHandler)) and part.name:
            names.add(part.name)
        elif isinstance(part, ast.MatchMapping) and part.rest:
            names.add(part.rest)
    return names


class _Assigned(ast.NodeVisitor):
    """Forward walk of one function with the set of names that are assigned
    on every path so far. Reports a name that is read outside that set."""

    def __init__(self, known: set[str]):
        self.names = set(known)
        self.unset: list[ast.Name] = []

    def _expr(self, node: ast.AST | None) -> None:
        if node is None:
            return
        local = {n.id for n in ast.walk(node)
                 if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
        local |= {a.arg for n in ast.walk(node) if isinstance(n, ast.Lambda)
                  for a in n.args.args + n.args.kwonlyargs}
        self.unset += [n for n in ast.walk(node) if isinstance(n, ast.Name)
                       and isinstance(n.ctx, ast.Load) and n.id not in self.names | local]

    def _bind(self, target: ast.AST | None) -> None:
        self.names |= _bound(target)

    def _branch(self, stmts: list[ast.stmt], extra: ast.AST | None = None) -> set[str] | None:
        """Names after the block; None when the block always leaves."""
        before, self.names = self.names, set(self.names)
        self._bind(extra)
        self.block(stmts)
        after, self.names = self.names, before
        leaves = stmts and isinstance(stmts[-1], (ast.Return, ast.Raise, ast.Break, ast.Continue))
        return None if leaves else after

    def _join(self, branches: list[set[str] | None]) -> None:
        open_ends = [names for names in branches if names is not None]
        if open_ends:
            self.names = set.intersection(*open_ends)

    def block(self, stmts: list[ast.stmt]) -> None:
        for stmt in stmts:
            self.visit(stmt)

    def visit_If(self, node: ast.If) -> None:
        self._expr(node.test)
        self._join([self._branch(node.body), self._branch(node.orelse)])

    def visit_For(self, node: ast.For) -> None:
        self._expr(node.iter)
        self._branch(node.body, node.target)
        self._branch(node.orelse)

    def visit_Try(self, node: ast.Try) -> None:
        handlers = [self._branch(h.body, h) for h in node.handlers]
        self._join([self._branch(node.body + node.orelse), *handlers])
        self.block(node.finalbody)

    def visit_Match(self, node: ast.Match) -> None:
        self._expr(node.subject)
        self._join([self._branch(case.body, case.pattern) for case in node.cases]
                   + [set(self.names)])

    def visit_With(self, node: ast.With) -> None:
        for item in node.items:
            self._expr(item.context_expr)
            self._bind(item.optional_vars)
        self.block(node.body)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._bind(node)

    def generic_visit(self, node: ast.AST) -> None:
        """A simple statement: read its values, then bind its targets."""
        targets = [*getattr(node, "targets", []), getattr(node, "target", None)]
        for child in ast.iter_child_nodes(node):
            if child not in targets or isinstance(node, ast.AugAssign):
                self._expr(child)
        self._bind(node)


def rule_assigned_before_use(src: FlowSource) -> Iterator[Finding]:
    """WARN, not FAIL: this is the one rule that needs dataflow."""
    module = set(dir(builtins)).union(*(_bound(stmt) for stmt in src.tree.body))
    if "*" in module:
        module |= set(FLOW_NAMES)
    for function in src.functions.values():
        args = function.args
        params = {a.arg for a in args.posonlyargs + args.args + args.kwonlyargs}
        params |= {a.arg for a in (args.vararg, args.kwarg) if a}
        walk = _Assigned(module | params)
        walk.block(function.body)
        for name in walk.unset:
            yield src.at(name, f"`{name.id}` may be read before a step sets it",
                         f"set `{name.id}` on every path before this line", "WARN")


AST_RULES: tuple[AstRule, ...] = (
    rule_imports, rule_no_while_or_recursion, rule_step_ids, rule_for_and_retry,
    rule_no_catch_all, rule_no_process_exit, rule_ends_in_done_or_failed,
    rule_assigned_before_use,
)


# --- phase 2: rules on the imported flow ------------------------------------

ObjectRule = Callable[[FlowSource, type[Flow]], Iterable[Finding]]


def spec_of(call: ast.Call, flow: type[Flow]) -> tuple[str, Any]:
    """(name, object) that a step call's second argument refers to."""
    ref = call.args[1] if len(call.args) > 1 else None
    if isinstance(ref, ast.Attribute) and isinstance(ref.value, ast.Name) \
            and ref.value.id == "self":
        return ref.attr, getattr(flow, ref.attr, None)
    if isinstance(ref, ast.Name):
        return ref.id, vars(sys.modules[flow.__module__]).get(ref.id)
    return "", None


def _spec_calls(src: FlowSource, flow: type[Flow]) -> Iterator[tuple[ast.Call, str, Any]]:
    for call in src.calls:
        if _method(call) in SPEC_OF:
            yield call, *spec_of(call, flow)


def rule_spec_refs(src: FlowSource, flow: type[Flow]) -> Iterator[Finding]:
    for call, name, spec in _spec_calls(src, flow):
        method = _method(call)
        wanted = SPEC_OF[method]
        if not isinstance(spec, wanted):
            got = f"`{name}` is a {type(spec).__name__}" if name else "its spec is not a name"
            yield src.at(call, f"self.{method}(...) needs a {wanted.__name__}, but {got}",
                         f"pass a {wanted.__name__} that is a class attribute or a module name")


def _specs(flow: type[Flow]) -> dict[str, Any]:
    module = vars(sys.modules[flow.__module__])
    named = {**module, **{k: v for cls in reversed(flow.__mro__) for k, v in vars(cls).items()}}
    return {name: spec for name, spec in named.items() if isinstance(spec, (Asked, Command))}


def _line_of(src: FlowSource, name: str) -> int:
    for node in ast.walk(src.tree):
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == name for t in node.targets):
            return node.lineno
    return src.flow_class.lineno


def rule_docs(src: FlowSource, flow: type[Flow]) -> Iterator[Finding]:
    used: dict[str, set[str | None]] = {}
    for name, spec in _specs(flow).items():
        for doc in [d for d in (getattr(spec, "doc", None), *getattr(spec, "context", ())) if d]:
            used.setdefault(doc.path, set()).add(doc.heading)
            try:
                docs.load(doc, src.skill_root)
            except docs.DocError as error:
                yield src.at(_line_of(src, name), f"`{name}`: {error}",
                             "correct the path or the heading, or add the section")
    for path, wanted in sorted(used.items()):
        file = src.skill_root / path
        if None in wanted or not file.is_file() or not path.startswith("playbooks/"):
            continue
        for level, heading in docs.headings(file):
            if level > 1 and heading not in wanted:
                yield Finding("WARN", path, f"no step uses the section `{heading}`",
                              "use it in a step, or delete it")


def _needs(spec: Any, skill_root: Path) -> tuple[set[str], set[str]]:
    """Placeholder names a spec must get, and names its markdown may want."""
    hard: list[str] = []
    for text in (*getattr(spec, "argv", ()), *(getattr(spec, "env", None) or {}).values(),
                 *(getattr(spec, "args", None) or {}).values(), getattr(spec, "question", "")):
        hard += codec.placeholders(text)
    hard += list(getattr(spec, "facts", ()))
    soft: list[str] = []
    for doc in [d for d in (getattr(spec, "doc", None), *getattr(spec, "context", ())) if d]:
        try:
            soft += codec.placeholders(docs.load(doc, skill_root).text)
        except docs.DocError:
            pass
    return set(hard), set(soft) - set(hard)


def rule_placeholders(src: FlowSource, flow: type[Flow]) -> Iterator[Finding]:
    for call, name, spec in _spec_calls(src, flow):
        given = {k.arg for k in call.keywords}
        if None in given or not isinstance(spec, (Asked, Command)):
            continue
        method, step_id = _method(call), loader.literal_id(call)
        hard, soft = _needs(spec, src.skill_root)
        for level, missing in (("FAIL", hard - given), ("WARN", soft - given)):
            for placeholder in sorted(missing):
                yield src.at(call, f"placeholder {{{placeholder}}} in `{name}` has no value at "
                             f"step \"{step_id}\"",
                             f"pass {placeholder}=... to self.{method}(\"{step_id}\", ...)",
                             level)   # type: ignore[arg-type]


def rule_spec_shape(src: FlowSource, flow: type[Flow]) -> Iterator[Finding]:
    for name, spec in _specs(flow).items():
        line = _line_of(src, name)
        if isinstance(spec, Decide) and len(spec.options) < 2:
            yield src.at(line, f"Decide `{name}` has fewer than 2 options",
                         "give 2 or more options, or remove the step")
        if isinstance(spec, Collect) and (not spec.use or spec.returns is None):
            yield src.at(line, f"Collect `{name}` needs `use` and `returns`",
                         "name the tools in `use` and the type in `returns`")
    for attribute in ("inputs", "output"):
        if not dataclasses.is_dataclass(getattr(flow, attribute, None)):
            yield src.at(src.flow_class, f"`{attribute}` is not a dataclass",
                         f"set `{attribute} = <a dataclass>` on the flow class")
    if not isinstance(getattr(flow, "id", None), str):
        yield src.at(src.flow_class, "the flow has no `id`", "set `id = \"<flow-id>\"`")


OBJECT_RULES: tuple[ObjectRule, ...] = (
    rule_spec_refs, rule_docs, rule_placeholders, rule_spec_shape,
)


def _line(finding: Finding) -> tuple[str, int]:
    file, _, line = finding.where.partition(":")
    return file, int(line or 0)


def validate(file: Path, skill_root: Path) -> list[Finding]:
    """Phase 1, then phase 2 when phase 1 has no FAIL. Sorted by line."""
    src = read(file, skill_root)
    if not isinstance(src, FlowSource):
        return src
    findings = [finding for rule in AST_RULES for finding in rule(src)]
    if not any(finding.level == "FAIL" for finding in findings):
        try:
            flow = loader.load_flow(file, skill_root)
        except Exception as error:   # any import error is the author's to fix
            findings.append(src.at(1, f"cannot import the flow: {type(error).__name__}: {error}",
                                   "correct the error, then validate again"))
        else:
            findings += [finding for rule in OBJECT_RULES for finding in rule(src, flow)]
    return sorted(findings, key=_line)
