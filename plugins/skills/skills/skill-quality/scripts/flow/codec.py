"""One parser for every place a value crosses into a run: `--set k=v`, an
answer, a Command's stdout, a journal value read back on replay. Also the
`{name}` placeholder filler and the canonical JSON used for fingerprints.
No other module converts types."""
from __future__ import annotations

import dataclasses
import json
import re
import types
import typing
from collections.abc import Mapping
from datetime import date, datetime
from pathlib import Path
from typing import Any, Literal, TypeVar, Union

T = TypeVar("T")
JsonValue = Any  # what json.loads returns
_PLACEHOLDER = re.compile(r"\{([a-z_][a-z0-9_]*)\}")
_TRUE, _FALSE = "true", "false"
MAX_SHOWN_CHARS = 200     # a wrong value quoted in an error message
MARKER = re.compile(r"\[redacted:([A-Za-z_][A-Za-z0-9_]*)\]")   # a secret's place in stored text


class CodecError(ValueError):
    """`where` is a dotted field path (`app_id`, `items[2].name`)."""

    def __init__(self, where: str, expected: str, got: Any):
        self.where, self.expected, self.got = where, expected, got
        super().__init__(self.message())

    def message(self, redact: typing.Callable[[str], str] = str) -> str:
        """`redact` runs on the wrong value before it is cut, so no cut can
        split a secret."""
        prefix = f"{self.where}: " if self.where else ""
        return f"{prefix}expected {self.expected}, got {_show(self.got, redact)}"

    def finding(self, redact: typing.Callable[[str], str] = str) -> str:
        """Two lines in the script-contract shape."""
        return (f"FAIL  {self.message(redact)}\n"
                "      fix: answer again with a value of that shape")


def clip(text: str, limit: int) -> str:
    """`text`, or its first `limit` characters and a count of the rest."""
    cut = len(text) - limit
    return text if cut <= 0 else f"{text[:limit]}... {cut} chars cut"


def _show(value: Any, redact: typing.Callable[[str], str] = str) -> str:
    try:
        text = json.dumps(value)
    except TypeError:
        text = repr(value)
    return clip(redact(text), MAX_SHOWN_CHARS)


def Branded(base: type[T], *, pattern: str) -> type[T]:
    """A subclass of `base` (str or int) that carries `pattern`. `parse` checks
    it wherever a value enters, so a wrong value never reaches a script."""
    if base not in (str, int):
        raise TypeError("Branded takes str or int")
    return type(f"Branded{base.__name__.title()}", (base,),
                {"__pattern__": pattern, "__base_type__": base})


def parse(tp: Any, raw: JsonValue, where: str = "", *, text: bool = False) -> Any:
    """JSON value -> typed value. Recursive on dataclass fields and list items.
    `text=True` also converts a string leaf (`k=v` input) to the declared type.
    Unknown dataclass keys are an error: an answer must not smuggle extra data."""
    if tp is None or tp is Any:
        return raw
    if text and isinstance(raw, str) and tp is not str:
        raw = _from_text(tp, raw, where)
    origin = typing.get_origin(tp)
    if origin is Literal:
        return _expect(raw in typing.get_args(tp), where, describe(tp), raw)
    if origin in (Union, types.UnionType):
        return _parse_union(tp, raw, where, text)
    if origin in (list, tuple):
        _expect(isinstance(raw, list), where, describe(tp), raw)
        item = typing.get_args(tp)[0]
        return origin(parse(item, v, f"{where}[{n}]", text=text) for n, v in enumerate(raw))
    if origin is dict:
        _expect(isinstance(raw, dict), where, describe(tp), raw)
        item = typing.get_args(tp)[1]
        return {k: parse(item, v, _join(where, k), text=text) for k, v in raw.items()}
    if dataclasses.is_dataclass(tp):
        return _parse_dataclass(tp, raw, where, text)
    return _parse_scalar(tp, raw, where)


def _expect(ok: bool, where: str, expected: str, raw: Any) -> Any:
    if not ok:
        raise CodecError(where, expected, raw)
    return raw


def _join(where: str, key: str) -> str:
    return f"{where}.{key}" if where else key


def _parse_union(tp: Any, raw: JsonValue, where: str, text: bool) -> Any:
    for arm in typing.get_args(tp):
        if arm is type(None):
            if raw is None:
                return None
            continue
        try:
            return parse(arm, raw, where, text=text)
        except CodecError:
            continue
    raise CodecError(where, describe(tp), raw)


def _parse_dataclass(tp: Any, raw: JsonValue, where: str, text: bool) -> Any:
    _expect(isinstance(raw, dict), where, describe(tp), raw)
    hints = typing.get_type_hints(tp)
    fields = {f.name: f for f in dataclasses.fields(tp)}
    for key in raw:
        if key not in fields:
            raise CodecError(_join(where, key), f"one of {', '.join(fields)}", "an unknown key")
    values = {}
    for name, spec in fields.items():
        if name in raw:
            values[name] = parse(hints[name], raw[name], _join(where, name), text=text)
        elif spec.default is dataclasses.MISSING and spec.default_factory is dataclasses.MISSING:
            raise CodecError(_join(where, name), describe(hints[name]), "nothing")
    return tp(**values)


def _parse_scalar(tp: Any, raw: JsonValue, where: str) -> Any:
    pattern = getattr(tp, "__pattern__", None)
    if pattern is not None:
        base = tp.__base_type__
        ok = type(raw) is base or (isinstance(raw, base) and not isinstance(raw, bool))
        _expect(ok and re.search(pattern, str(raw)) is not None, where, describe(tp), raw)
        return tp(raw)
    if tp is float:
        ok = isinstance(raw, (int, float)) and not isinstance(raw, bool)
        return float(_expect(ok, where, "float", raw))
    if tp in (str, int, bool):
        return _expect(type(raw) is tp or (tp is str and isinstance(raw, str)), where,
                       tp.__name__, raw)
    if tp is Path:
        return Path(_expect(isinstance(raw, str), where, "path", raw))
    if tp in (datetime, date):
        return _parse_time(tp, raw, where)
    raise TypeError(f"flow codec does not support the type {tp!r}")


def _parse_time(tp: Any, raw: JsonValue, where: str) -> Any:
    expected = describe(tp)
    _expect(isinstance(raw, str), where, expected, raw)
    try:
        value = tp.fromisoformat(raw)
    except ValueError:
        raise CodecError(where, expected, raw) from None
    if tp is datetime:
        _expect(value.tzinfo is not None, where, expected, raw)
    return value


def _from_text(tp: Any, text: str, where: str) -> JsonValue:
    """One `k=v` string -> the JSON value that `parse` expects for `tp`."""
    origin = typing.get_origin(tp)
    if origin in (list, tuple):
        return [part for part in text.split(",") if part]
    if origin is Literal:
        by_text = {str(option): option for option in typing.get_args(tp)}
        return by_text.get(text, text)
    if origin in (Union, types.UnionType):
        arms = [a for a in typing.get_args(tp) if a is not type(None)]
        return _from_text(arms[0], text, where) if len(arms) == 1 else text
    if dataclasses.is_dataclass(tp) or origin is dict:
        raise CodecError(where, f"{describe(tp)} given with --json", text)
    base = getattr(tp, "__base_type__", tp)
    if base is bool:
        return {_TRUE: True, _FALSE: False}.get(text, text)
    if base in (int, float):
        try:
            return base(text)
        except ValueError:
            return text
    return text


def dump(value: Any) -> JsonValue:
    """Typed value -> JSON value. parse(type(v), dump(v)) == v for every
    supported type."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: dump(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, Mapping):
        return {str(k): dump(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [dump(v) for v in value]
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, bool) or value is None:
        return value
    for base in (str, int, float):
        if isinstance(value, base):
            return base(value)
    raise TypeError(f"flow codec cannot store a {type(value).__name__}")


def canonical(value: Any) -> str:
    """Stable JSON text for a fingerprint: sorted keys, dataclasses as objects,
    a type as its description, a callable left out by the caller."""
    def fallback(obj: Any) -> Any:
        if isinstance(obj, type) or typing.get_origin(obj) is not None:
            return describe(obj)
        if dataclasses.is_dataclass(obj):
            return {f.name: getattr(obj, f.name) for f in dataclasses.fields(obj)}
        if isinstance(obj, Mapping):
            return dict(obj)
        return dump(obj)
    return json.dumps(value, sort_keys=True, default=fallback, separators=(",", ":"))


def describe(tp: Any) -> str:
    """Card text for a type: `{app_id: str matching ^[0-9a-f]{24}$, name: str,
    matched_on: repo_url|repo_name}`. None -> `nothing`."""
    if tp is None or tp is type(None):
        return "nothing"
    if tp is Any:
        return "any JSON value"
    origin = typing.get_origin(tp)
    if origin is Literal:
        return "|".join(str(option) for option in typing.get_args(tp))
    if origin in (Union, types.UnionType):
        return " or ".join(describe(arm) for arm in typing.get_args(tp))
    if origin in (list, tuple):
        return f"list of {describe(typing.get_args(tp)[0])}"
    if origin is dict:
        return f"object of {describe(typing.get_args(tp)[1])}"
    if dataclasses.is_dataclass(tp):
        hints = typing.get_type_hints(tp)
        return "{" + ", ".join(f"{name}: {describe(hint)}" for name, hint in hints.items()) + "}"
    if getattr(tp, "__pattern__", None) is not None:
        return f"{tp.__base_type__.__name__} matching {tp.__pattern__}"
    if tp is datetime:
        return "ISO 8601 date and time with a time zone"
    if tp is date:
        return "ISO 8601 date"
    return "path" if tp is Path else tp.__name__


def placeholders(text: str) -> list[str]:
    """Names in `{name}` form. Only a bare identifier counts, so JSON and code
    samples inside markdown stay literal."""
    return _PLACEHOLDER.findall(text)


def fill(text: str, values: Mapping[str, Any], *, strict: bool = True) -> str:
    """Replace each placeholder with str(value). A missing name raises
    KeyError; `strict=False` leaves it as written (markdown text)."""
    def value(match: re.Match[str]) -> str:
        name = match.group(1)
        return str(values[name]) if strict or name in values else match.group(0)
    return _PLACEHOLDER.sub(value, text)


def redactor(secrets: Mapping[str, str]) -> typing.Callable[[str], str]:
    """Text filter that replaces each secret value with `[redacted:NAME]`. A
    marker that is in the text already stays as it is, so the filter can run
    again over redacted text and never nests a marker. A value is also found
    in its two JSON-escaped forms, because command output often holds JSON
    text. The filter is for one string value or for output text. It must not
    run over a whole JSON document: use `map_strings` for that. Run it before
    any cut, so no cut can split a secret."""
    names: dict[str, str] = {}
    for name, value in secrets.items():
        if value:
            for form in (value, json.dumps(value)[1:-1],
                         json.dumps(value, ensure_ascii=False)[1:-1]):
                names.setdefault(form, name)
    if not names:
        return str
    longest_first = sorted(names, key=len, reverse=True)
    found = re.compile("|".join([MARKER.pattern, *map(re.escape, longest_first)]))

    def marker(match: re.Match[str]) -> str:
        text = match.group()
        return f"[redacted:{names[text]}]" if text in names else text
    return lambda text: found.sub(marker, text)


def map_strings(value: JsonValue, change: typing.Callable[[str], str]) -> JsonValue:
    """A copy of a payload JSON value with `change` applied to each string
    value, to redact or to restore secrets. Keys stay as they are, so a
    payload keeps its shape whatever the secret is."""
    if isinstance(value, str):
        return change(value)
    if isinstance(value, dict):
        return {key: map_strings(item, change) for key, item in value.items()}
    if isinstance(value, list):
        return [map_strings(item, change) for item in value]
    return value
