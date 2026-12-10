"""Tests for readme-lint.py, run as its users run it: a subprocess.

Each directory in fixtures/bad is a repository whose README breaks exactly
one check, named by the directory. Its expected.txt is the literal output.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS = Path(__file__).resolve().parent
SCRIPTS = TESTS.parent
SKILL = SCRIPTS.parent
LINT = SCRIPTS / "readme-lint.py"
GOOD = sorted((TESTS / "fixtures" / "good").iterdir())
BAD = sorted((TESTS / "fixtures" / "bad").iterdir())
CLEAN = "readme-lint.py: README.md: 0 failed, 0 warnings\n"
FINDING = re.compile(r"^(FAIL|WARN|INFO)  README\.md:\d+ ([a-z0-9-]+):", re.M)


def run(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(LINT), *args], cwd=cwd,
                          capture_output=True, text=True, check=False)


def lint_text(text: str, *args: str) -> subprocess.CompletedProcess[str]:
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "README.md").write_text(text, encoding="utf-8")
        return run(Path(folder), "README.md", *args)


def slug(heading: str) -> str:
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


class FixtureTest(unittest.TestCase):
    def test_good_readme_per_project_type_has_no_findings(self) -> None:
        for fixture in GOOD:
            with self.subTest(fixture.name):
                result = run(fixture, "README.md", "--repo", ".")
                self.assertEqual(result.stdout, CLEAN)
                self.assertEqual(result.returncode, 0)

    def test_bad_readme_prints_expected_output(self) -> None:
        for fixture in BAD:
            with self.subTest(fixture.name):
                expected = (fixture / "expected.txt").read_text()
                result = run(fixture, "README.md", "--repo", ".")
                self.assertEqual(result.stdout, expected)
                failed = expected.startswith("FAIL") or "\nFAIL" in expected
                self.assertEqual(result.returncode, 1 if failed else 0)

    def test_bad_readme_reports_only_its_own_check(self) -> None:
        for fixture in BAD:
            with self.subTest(fixture.name):
                result = run(fixture, "README.md", "--repo", ".")
                ids = {m.group(2) for m in FINDING.finditer(result.stdout)}
                self.assertEqual(ids, {fixture.name})

    def test_every_check_has_a_bad_fixture(self) -> None:
        result = run(TESTS, "README.md", "--disable", "?")
        known = result.stderr.split("Known checks: ")[1].strip().split(", ")
        self.assertEqual(sorted(f.name for f in BAD), known)

    def test_each_ref_names_a_heading_in_its_reference(self) -> None:
        for fixture in BAD:
            result = run(fixture, "README.md", "--repo", ".", "--json")
            for finding in json.loads(result.stdout)["findings"]:
                path, anchor = finding["ref"].split("#")
                with self.subTest(finding["check"]):
                    self.assertEqual(anchor, finding["check"])
                    text = (SKILL / path).read_text(encoding="utf-8")
                    headings = {slug(h) for h in
                                re.findall(r"^#+ (.+)$", text, re.M)}
                    self.assertIn(anchor, headings)


LIBRARY = (TESTS / "fixtures" / "good" / "library" / "README.md").read_text()


class ProfileTest(unittest.TestCase):
    def test_strict_profile_fails_long_tagline_paragraph(self) -> None:
        text = LIBRARY.replace(
            "Parses CSV files into typed rows.",
            "Parses CSV files into typed rows. It reads each line once, "
            "keeps no state between rows, and never loads the whole file "
            "into memory.")
        self.assertEqual(lint_text(text).stdout, CLEAN)
        result = lint_text(text, "--profile", "standard-readme")
        self.assertEqual(result.stdout.splitlines()[0],
                         "FAIL  README.md:3 tagline-length: tagline is 131 "
                         "characters (limit 119)")
        self.assertEqual(result.returncode, 1)

    def test_strict_profile_fails_section_order(self) -> None:
        fixture = TESTS / "fixtures" / "bad" / "section-order"
        result = run(fixture, "README.md", "--profile", "standard-readme")
        self.assertEqual(result.stdout.splitlines()[0],
                         "FAIL  README.md:14 section-order: 'Install' comes "
                         "after 'Usage'")
        self.assertEqual(result.returncode, 1)

    def test_strict_profile_ranks_security_before_install(self) -> None:
        text = LIBRARY.replace("## Contributing",
                               "## Security\n\nReport issues privately.\n\n"
                               "## Contributing")
        self.assertEqual(lint_text(text).stdout, CLEAN)
        result = lint_text(text, "--profile", "standard-readme")
        self.assertEqual(result.stdout.splitlines()[0],
                         "FAIL  README.md:22 section-order: 'Security' comes "
                         "after 'Usage'")

    def test_toc_threshold_is_350_lines_by_default_and_100_strict(
            self) -> None:
        filler = "\n".join(f"print({i})" for i in range(90))
        text = LIBRARY.replace('print(rows[0].name)', filler)
        self.assertEqual(lint_text(text).stdout, CLEAN)
        strict = lint_text(text, "--profile", "standard-readme").stdout
        self.assertEqual(strict.splitlines()[0],
                         "WARN  README.md:1 toc: no table of contents (118 "
                         "lines, 4 H2s; rule: over 100 lines)")
        longer = LIBRARY.replace('print(rows[0].name)',
                                 "\n".join([filler] * 4))
        self.assertEqual(lint_text(longer).stdout.splitlines()[0],
                         "WARN  README.md:1 toc: no table of contents (388 "
                         "lines, 4 H2s; rule: 350 lines or 10 H2s)")


class ParsingTest(unittest.TestCase):
    def test_html_header_with_linked_badges_is_a_valid_intro(self) -> None:
        header = (
            '<h1 align="center">demo</h1>\n\n<p align="center">\n'
            '  <a href="https://ci.example.com"><img alt="CI" '
            'src="https://img.shields.io/badge/ci-passing-green"></a>\n'
            '</p>\n\n[![PyPI][pypi]][pypi-link]\n\n'
            "Parses CSV files into typed rows.\n\n"
            "[pypi]: https://img.shields.io/pypi/v/demo\n"
            "[pypi-link]: https://pypi.org/project/demo/\n")
        text = header + LIBRARY.split("\n", 3)[3]
        self.assertEqual(lint_text(text).stdout, CLEAN)

    def test_duplicate_headings_get_numbered_anchors(self) -> None:
        text = LIBRARY.replace(
            "## Contributing",
            "## Notes\n\nSee [the second notes](#notes-1).\n\n"
            "## Notes\n\nRows are tuples.\n\n## Contributing")
        self.assertEqual(lint_text(text).stdout, CLEAN)

    def test_hash_lines_in_code_blocks_are_not_headings(self) -> None:
        text = LIBRARY.replace("import demo", "# read one file\nimport demo")
        self.assertEqual(lint_text(text).stdout, CLEAN)


class CommandLineTest(unittest.TestCase):
    ANCHOR = TESTS / "fixtures" / "bad" / "anchor"

    def test_json_output(self) -> None:
        result = run(self.ANCHOR, "README.md", "--json")
        self.assertEqual(json.loads(result.stdout), {
            "path": "README.md", "failed": 1, "warnings": 0,
            "findings": [{
                "level": "FAIL", "line": 24, "check": "anchor",
                "message": "link '#licence' matches no heading",
                "fix": "point the link at an existing heading's anchor, "
                       "or fix the heading",
                "ref": "references/principles.md#anchor"}]})
        self.assertEqual(result.returncode, 1)

    def test_disable_skips_a_check(self) -> None:
        result = run(self.ANCHOR, "README.md", "--disable", "anchor,toc")
        self.assertEqual(result.stdout, CLEAN)
        self.assertEqual(result.returncode, 0)

    def test_without_repo_the_repo_checks_do_not_run(self) -> None:
        fixture = TESTS / "fixtures" / "bad" / "license-present"
        self.assertEqual(run(fixture, "README.md").stdout, CLEAN)

    def test_unknown_check_is_a_usage_error(self) -> None:
        result = run(self.ANCHOR, "README.md", "--disable", "nope")
        self.assertEqual(result.returncode, 2)
        self.assertIn("unknown check(s): nope", result.stderr)

    def test_missing_readme_is_a_usage_error(self) -> None:
        result = run(self.ANCHOR, "MISSING.md")
        self.assertEqual(result.returncode, 2)
        self.assertIn("cannot read MISSING.md", result.stderr)


if __name__ == "__main__":
    unittest.main()
