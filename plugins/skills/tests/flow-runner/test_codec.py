import json
import unittest
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Literal

import support  # noqa: F401
from flow import codec

AppId = codec.Branded(str, pattern=r"^[0-9a-f]{24}$")


@dataclass(frozen=True)
class OxApp:
    app_id: AppId
    name: str
    matched_on: Literal["repo_url", "repo_name"]


@dataclass(frozen=True)
class Report:
    apps: list[OxApp]
    count: int = 0
    note: str | None = None


GOOD = {"app_id": "5f3a9c0de1b2a3c4d5e6f7a8", "name": "billing-api", "matched_on": "repo_url"}


class ParseTest(unittest.TestCase):
    def test_dataclass_round_trip(self):
        app = codec.parse(OxApp, GOOD)
        self.assertEqual(app, OxApp(AppId("5f3a9c0de1b2a3c4d5e6f7a8"), "billing-api", "repo_url"))
        self.assertEqual(codec.dump(app), GOOD)

    def test_nested_list_default_and_optional(self):
        report = codec.parse(Report, {"apps": [GOOD], "note": None})
        self.assertEqual(report.count, 0)
        self.assertEqual(report.apps[0].name, "billing-api")

    def test_branded_pattern_failure_names_field_and_value(self):
        with self.assertRaises(codec.CodecError) as caught:
            codec.parse(OxApp, GOOD | {"app_id": "billing"})
        self.assertEqual(
            caught.exception.finding(),
            'FAIL  app_id: expected str matching ^[0-9a-f]{24}$, got "billing"\n'
            "      fix: answer again with a value of that shape")

    def test_error_path_inside_a_list(self):
        with self.assertRaises(codec.CodecError) as caught:
            codec.parse(Report, {"apps": [GOOD, GOOD | {"matched_on": "guess"}]})
        self.assertEqual(str(caught.exception),
                         'apps[1].matched_on: expected repo_url|repo_name, got "guess"')

    def test_unknown_key_and_missing_key(self):
        with self.assertRaises(codec.CodecError) as caught:
            codec.parse(OxApp, GOOD | {"extra": 1})
        self.assertEqual(str(caught.exception),
                         'extra: expected one of app_id, name, matched_on, got "an unknown key"')
        with self.assertRaises(codec.CodecError) as caught:
            codec.parse(OxApp, {"name": "x", "matched_on": "repo_url"})
        self.assertEqual(str(caught.exception),
                         'app_id: expected str matching ^[0-9a-f]{24}$, got "nothing"')

    def test_bool_is_not_an_int(self):
        with self.assertRaises(codec.CodecError) as caught:
            codec.parse(int, True, "count")
        self.assertEqual(str(caught.exception), "count: expected int, got true")

    def test_datetime_needs_a_time_zone(self):
        self.assertEqual(codec.parse(datetime, "2026-12-03T10:00:00+00:00"),
                         datetime(2026, 12, 3, 10, tzinfo=timezone.utc))
        with self.assertRaises(codec.CodecError) as caught:
            codec.parse(datetime, "2026-12-03T10:00:00", "when")
        self.assertEqual(
            str(caught.exception),
            'when: expected ISO 8601 date and time with a time zone, got "2026-12-03T10:00:00"')

    def test_text_mode_converts_k_v_strings(self):
        @dataclass(frozen=True)
        class Inputs:
            repo: str
            depth: int
            dry: bool
            tags: list[str]
            since: date
            out: Path
            mode: Literal["fast", "full"]

        got = codec.parse(Inputs, {"repo": "acme/api", "depth": "3", "dry": "true",
                                   "tags": "a,b", "since": "2026-12-03", "out": "x/y",
                                   "mode": "full"}, text=True)
        self.assertEqual(got, Inputs("acme/api", 3, True, ["a", "b"], date(2026, 12, 3),
                                     Path("x/y"), "full"))

    def test_text_mode_reports_a_bad_number(self):
        with self.assertRaises(codec.CodecError) as caught:
            codec.parse(int, "three", "depth", text=True)
        self.assertEqual(str(caught.exception), 'depth: expected int, got "three"')


class TextTest(unittest.TestCase):
    def test_describe_matches_the_card_shape(self):
        self.assertEqual(
            codec.describe(OxApp),
            "{app_id: str matching ^[0-9a-f]{24}$, name: str, matched_on: repo_url|repo_name}")
        self.assertEqual(codec.describe(None), "nothing")
        self.assertEqual(codec.describe(list[int]), "list of int")

    def test_placeholders_ignore_json_braces(self):
        text = 'run {app_id} with {"key": 1} and {repo}'
        self.assertEqual(codec.placeholders(text), ["app_id", "repo"])
        self.assertEqual(codec.fill(text, {"app_id": "a1", "repo": "r"}),
                         'run a1 with {"key": 1} and r')

    def test_canonical_sorts_keys_and_expands_dataclasses(self):
        left = codec.canonical({"b": 1, "a": codec.parse(OxApp, GOOD), "t": OxApp})
        self.assertEqual(
            left,
            '{"a":{"app_id":"5f3a9c0de1b2a3c4d5e6f7a8","matched_on":"repo_url",'
            '"name":"billing-api"},"b":1,"t":"{app_id: str matching ^[0-9a-f]{24}$, '
            'name: str, matched_on: repo_url|repo_name}"}')

    def test_redactor_replaces_plain_and_json_escaped_values(self):
        clean = codec.redactor({"OX_API_KEY": 'p"w', "EMPTY": ""})
        self.assertEqual(clean('token p"w and "p\\"w"'),
                         'token [redacted:OX_API_KEY] and "[redacted:OX_API_KEY]"')

    def test_redactor_replaces_both_json_escaped_forms(self):
        secret = 'p"w\\\u00e9-secret'
        clean = codec.redactor({"KEY": secret})
        for text in (json.dumps(secret), json.dumps(secret, ensure_ascii=False)):
            self.assertEqual(clean(text), '"[redacted:KEY]"')

    def test_redactor_never_redacts_inside_its_own_marker(self):
        clean = codec.redactor({"KEY_A": "abcdefgh", "KEY_B": "redacted"})
        self.assertEqual(clean("abcdefgh and redacted"), "[redacted:KEY_A] and [redacted:KEY_B]")

    def test_redactor_leaves_a_marker_in_redacted_text_as_it_is(self):
        clean = codec.redactor({"KEY": "t"})
        self.assertEqual(clean(clean("a t")), "a [redacted:KEY]")

    def test_map_strings_changes_string_values_and_keeps_keys(self):
        clean = codec.redactor({"KEY": "path"})
        self.assertEqual(codec.map_strings({"path": ["a path", 1, {"path": "path"}]}, clean),
                         {"path": ["a [redacted:KEY]", 1, {"path": "[redacted:KEY]"}]})


if __name__ == "__main__":
    unittest.main()
