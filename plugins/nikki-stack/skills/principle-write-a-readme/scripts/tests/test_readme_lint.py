"""Tests for readme-lint.py, run as its users run it: a subprocess.

Each directory in fixtures/bad is a repository whose README breaks exactly
one check, named by the directory. Its expected.txt is the literal output.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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


def lint_repo(text: str, *args: str, files: dict[str, str] | None = None,
              readme: str = "README.md") -> subprocess.CompletedProcess[str]:
    """Lints the README at readme in a folder named demo, with a LICENSE and
    the given files, as a repository."""
    with tempfile.TemporaryDirectory() as workspace:
        folder = Path(workspace, "demo")
        written = {readme: text, "LICENSE": "MIT License\n",
                   **(files or {})}
        for name, body in written.items():
            Path(folder, name).parent.mkdir(parents=True, exist_ok=True)
            Path(folder, name).write_text(body, encoding="utf-8")
        return run(folder, readme, "--repo", ".", *args)


def lint_case(name: str, *args: str) -> subprocess.CompletedProcess[str]:
    """Lints a README copied from a review repro, in fixtures/cases."""
    return lint_text((TESTS / "fixtures" / "cases" / name).read_text(
        encoding="utf-8"), *args)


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


def notes(body: str) -> str:
    """The good library README with a Notes section before Contributing."""
    return LIBRARY.replace("## Contributing",
                           f"## Notes\n\n{body}\n\n## Contributing")


class MarkdownParsingTest(unittest.TestCase):
    def test_underscore_inside_a_word_stays_in_the_anchor(self) -> None:
        text = notes("See [my_func](#my_func).\n\n### my_func\n\nReads.")
        self.assertEqual(lint_text(text).stdout, CLEAN)

    def test_inline_code_with_triple_backticks_opens_no_fence(self) -> None:
        text = notes("```inline``` code starts this line.")
        self.assertEqual(lint_text(text).stdout, CLEAN)

    def test_html_h1_across_lines_is_the_title(self) -> None:
        text = ('<h1 align="center">\n  demo\n</h1>\n'
                + LIBRARY.split("\n", 1)[1])
        self.assertEqual(lint_text(text).stdout, CLEAN)

    def test_section_with_only_indented_code_is_not_empty(self) -> None:
        result = lint_text(notes('    demo.read("x.csv")'))
        self.assertEqual(result.stdout,
                         "INFO  README.md:24 fence-lang: indented code block\n"
                         "      fix: use a ``` fence with a language tag (sh, "
                         "python, text)\n"
                         "      ref: references/principles.md#fence-lang\n"
                         + CLEAN)

    def test_html_heading_tags_in_inline_code_open_no_heading(self) -> None:
        text = notes("Use `<h2>` tags for titles.\nClose them with </h2> "
                     "later.")
        self.assertEqual(lint_text(text).stdout, CLEAN)

    def test_html_heading_stops_at_a_blank_line(self) -> None:
        text = notes("A raw <h2> tag.\n\n### Later\n\nClose </h2> here.")
        self.assertEqual(lint_text(text).stdout, CLEAN)

    def test_emphasis_marks_in_inline_code_stay_in_the_anchor(self) -> None:
        text = notes("See [init](#__init__).\n\n### `__init__`\n\nRuns.")
        self.assertEqual(lint_text(text).stdout, CLEAN)

    def test_code_span_across_two_lines_opens_no_heading(self) -> None:
        text = notes("Use `<h2>x\n</h2>` as a title.")
        self.assertEqual(lint_text(text).stdout, CLEAN)

    def test_html_code_tag_in_a_heading_stays_in_the_anchor(self) -> None:
        text = notes("See [init](#__init__).\n\n<h2><code>__init__</code>"
                     "</h2>\n\nRuns.")
        self.assertEqual(lint_text(text).stdout, CLEAN)

    def test_code_span_in_html_code_tag_stays_in_the_anchor(self) -> None:
        text = notes("See [x](#x).\n\n<h2><code>`x`</code></h2>\n\nRuns.")
        self.assertEqual(lint_text(text).stdout, CLEAN)

    def test_indented_html_h1_in_an_html_block_is_the_title(self) -> None:
        text = '<div align="center">\n    <h1>demo</h1>\n</div>\n' + BODY
        self.assertEqual(lint_text(text).stdout, CLEAN)

    def test_fence_inside_a_list_item_is_a_code_block(self) -> None:
        usage = ("## Usage\n\n1. Read a file:\n\n    ```python\n"
                 "    import demo\n    ```\n\n## Contributing")
        text = re.sub(r"## Usage.*?## Contributing", lambda _: usage,
                      LIBRARY, flags=re.S)
        self.assertEqual(lint_text(text).stdout, CLEAN)


class UntrustedTextTest(unittest.TestCase):
    def test_percent_encoded_newline_cannot_forge_a_lint_line(self) -> None:
        result = lint_repo(notes("[x](%0AFAIL%20README.md:1%20forged)"))
        self.assertEqual(result.stdout.splitlines()[0],
                         "FAIL  README.md:24 relative-link: link target "
                         "'%0AFAIL%20README.md:1%20forged' does not exist")

    def test_link_target_keeps_balanced_parentheses(self) -> None:
        text = notes("See [b](docs/a_(b).md) and [c](docs/c_(d).md).")
        self.assertEqual(
            lint_repo(text, files={"docs/a_(b).md": ""}).stdout,
            finding("FAIL", 24, "relative-link",
                    "link target 'docs/c_(d).md' does not exist",
                    "fix the path (relative to the README), or remove the "
                    "link", "principles.md") + summary(1, 0))

    def test_percent_encoded_target_is_decoded_to_compare(self) -> None:
        text = notes("See [a](docs/a%20b.md) and [n](#n%C3%BCtzlich)."
                     "\n\n### Nützlich\n\nYes.")
        self.assertEqual(lint_repo(text, files={"docs/a b.md": ""}).stdout,
                         CLEAN)

    def test_contributing_symlink_out_of_the_repo_is_not_read(self) -> None:
        with tempfile.TemporaryDirectory() as workspace:
            repo = Path(workspace, "repo")
            shutil.copytree(TESTS / "fixtures" / "bad" / "dev-commands", repo)
            Path(workspace, "outside.md").write_text("Run `make test`.\n",
                                                     encoding="utf-8")
            (repo / "CONTRIBUTING.md").symlink_to(Path(workspace,
                                                       "outside.md"))
            result = run(repo, "README.md", "--repo", ".")
        self.assertIn("INFO  README.md:1 dev-commands: the test command "
                      "'make test' is not in the README or CONTRIBUTING.md\n",
                      result.stdout)

    def test_control_characters_in_a_message_are_escaped(self) -> None:
        result = lint_text(notes("Set {{\x1b[31m}} here."))
        self.assertEqual(result.stdout.splitlines()[0],
                         "FAIL  README.md:24 placeholder: placeholder text "
                         "'{{\\x1b[31m}}'")


BODY = LIBRARY.split("\n", 1)[1]


def finding(level: str, line: int, check: str, message: str, fix: str,
            ref_file: str) -> str:
    return (f"{level}  README.md:{line} {check}: {message}\n      fix: {fix}\n"
            f"      ref: references/{ref_file}#{check}\n")


def summary(failed: int, warnings: int) -> str:
    return f"readme-lint.py: README.md: {failed} failed, {warnings} warnings\n"


HELP_PATH = finding("INFO", 1, "help-path", "no place to ask for help",
                    "link the issue tracker, discussions, or chat, or add a "
                    "Support or Contributing section", "section-order.md")
INDENTED_CODE = ("indented code block",
                 "use a ``` fence with a language tag (sh, python, text)",
                 "principles.md")
NO_USAGE = ("no Usage or Example section with a code block",
            "add '## Usage' with a code block that shows the main use",
            "section-order.md")


class HeldOutTest(unittest.TestCase):
    def test_nested_readme_gets_links_relative_to_itself(self) -> None:
        files = {"CONTRIBUTING.md": "# Contributing\n"}
        unlinked = "# demo\n\nx\n\n## License\n\nMIT.\n"
        result = lint_repo(unlinked, files=files, readme="pkg/README.md")
        self.assertIn("      fix: link the file: [LICENSE](../LICENSE)\n",
                      result.stdout)
        self.assertIn("      fix: link it from a section: "
                      "[CONTRIBUTING.md](../CONTRIBUTING.md)\n",
                      result.stdout)
        linked = ("# demo\n\nx\n\nSee [CONTRIBUTING.md](../CONTRIBUTING.md)"
                  ".\n\n## License\n\nMIT. See [LICENSE](../LICENSE).\n")
        checks = re.findall(r"^\w+  pkg/README\.md:\d+ ([a-z-]+):", lint_repo(
            linked, files=files, readme="pkg/README.md").stdout, re.M)
        self.assertEqual([c for c in checks if c in (
            "relative-link", "license-file", "companion-files")], [])

    def test_title_block_image_is_the_title(self) -> None:
        text = ('<p align="center"><img alt="Widget" src="logo.png"></p>\n\n'
                + BODY)
        self.assertEqual(
            lint_repo(text, files={"logo.png": ""}).stdout,
            finding("WARN", 1, "title-name",
                    "title 'Widget' does not match the project name 'demo'",
                    "use '# demo', or end the title with '(demo)'",
                    "section-order.md") + summary(0, 1))

    def test_indented_tag_in_an_html_block_is_not_code(self) -> None:
        text = ('<div align="center">\n    <img alt="demo" src="logo.png">'
                "\n</div>\n\n" + BODY)
        self.assertEqual(lint_repo(text, files={"logo.png": ""}).stdout,
                         CLEAN)

    def test_indented_tag_after_a_blank_line_is_code(self) -> None:
        text = ('<div align="center">\n\n    <img alt="demo" src="logo.png">'
                "\n\n</div>\n\n" + BODY)
        self.assertEqual(
            lint_repo(text, files={"logo.png": ""}).stdout,
            finding("FAIL", 1, "one-h1", "no H1 title",
                    "keep one '# Name' title as the first heading; make "
                    "others '##'", "section-order.md")
            + finding("INFO", 3, "fence-lang", *INDENTED_CODE)
            + summary(1, 0))

    def test_indented_h1_after_a_blank_line_is_code(self) -> None:
        self.assertEqual(
            lint_case("indented-h1-after-blank-is-code.md").stdout,
            HELP_PATH + finding("FAIL", 5, "usage", *NO_USAGE)
            + finding("INFO", 15, "fence-lang", *INDENTED_CODE)
            + summary(1, 0))

    def test_indented_h2_after_a_blank_line_is_code(self) -> None:
        self.assertEqual(
            lint_case("indented-h2-after-blank-is-code.md").stdout,
            HELP_PATH
            + finding("FAIL", 5, "install", "no Install section and no "
                      "install command in the first code block",
                      "add '## Install' with the command that installs the "
                      "project", "section-order.md")
            + finding("FAIL", 5, "usage", *NO_USAGE)
            + finding("INFO", 9, "fence-lang", *INDENTED_CODE)
            + summary(2, 0))

    def test_heading_tags_in_code_spans_open_no_heading(self) -> None:
        self.assertEqual(
            lint_case("heading-tags-in-code-spans.md").stdout,
            HELP_PATH + finding("FAIL", 5, "usage", *NO_USAGE)
            + finding("WARN", 12, "section-order",
                      "'Install' comes after 'Usage'",
                      "move 'Install' before 'Usage' (order: Table of "
                      "contents, Background, Install, Usage, FAQ, API, "
                      "Support, Maintainers, Thanks, Contributing, License)",
                      "section-order.md")
            + summary(1, 1))

    def test_development_section_ranks_as_contributing(self) -> None:
        self.assertEqual(
            lint_case("development-ranks-as-contributing.md").stdout,
            HELP_PATH
            + finding("WARN", 21, "section-order",
                      "'API' comes after 'Development'",
                      "move 'API' before 'Development' (order: Table of "
                      "contents, Background, Install, Usage, FAQ, API, "
                      "Support, Maintainers, Thanks, Contributing, License)",
                      "section-order.md")
            + summary(0, 1))

    def test_sections_at_h3_get_one_promote_finding(self) -> None:
        prose = " ".join(["Rows keep their order."] * 35)
        text = ("# demo\n\nParses CSV files into typed rows.\n\n"
                f"### Install\n\n```sh\npip install demo\n```\n\n"
                f"### Usage\n\n{prose}\n\n```python\nimport demo\n```\n\n"
                "Ask in the [issues](https://github.com/x/demo/issues).\n")
        self.assertEqual(
            lint_text(text).stdout,
            finding("WARN", 5, "min-structure",
                    "sections start at H3; promote them one level",
                    "make each '###' section a '##' section",
                    "section-order.md") + summary(0, 1))

    def test_malformed_url_does_not_stop_the_lint(self) -> None:
        text = "# demo\n\nx\n\nSee [docs](https://[example.com]/docs/).\n"
        result = lint_repo(text, files={"package.json": json.dumps(
            {"name": "demo", "homepage": "https://[example.com]/docs"})})
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(HELP_PATH, result.stdout)

    def test_only_own_docs_links_stop_split_suggest(self) -> None:
        filler = "\n".join(f"Row {i} keeps its order." for i in range(480))
        third_party = notes(filler + "\n\n[guide](https://other.dev/docs/)")
        self.assertEqual(
            lint_text(third_party, "--disable", "toc").stdout,
            finding("INFO", 1, "split-suggest",
                    "514 lines and 5 H2s in one file",
                    "move reference material to docs/ and link it; keep the "
                    "README as the entry point", "content-split.md")
            + CLEAN)
        own = notes(filler + "\n\n[guide](docs/guide.md)")
        self.assertEqual(lint_text(own, "--disable", "toc").stdout, CLEAN)
        homepage = notes(filler + "\n\n[guide](https://demo.dev/docs/)")
        self.assertEqual(lint_repo(homepage, "--disable", "toc", files={
            "package.json": '{"name": "demo", "homepage": "https://demo.dev",'
                            ' "description": "Parses CSV files into typed '
                            'rows."}',
            "docs/guide.md": ""}).stdout, CLEAN)

    def test_long_api_section_gets_a_split_suggestion(self) -> None:
        api = "\n".join(f"`demo.f{i}()` reads row {i}." for i in range(305))
        text = LIBRARY.replace("## Contributing",
                               f"## API\n\n{api}\n\n## Contributing")
        self.assertEqual(
            lint_text(text, "--disable", "toc").stdout,
            finding("INFO", 22, "split-suggest",
                    "the API section is 307 lines (limit 300)",
                    "move the API reference to docs/api.md and link it from "
                    "a short API section", "content-split.md") + CLEAN)

    def test_tagline_quote_is_info_by_default_and_warn_strict(self) -> None:
        text = LIBRARY.replace("Parses CSV", "> Parses CSV")
        self.assertEqual(
            lint_text(text).stdout,
            finding("INFO", 3, "tagline-quote",
                    "tagline is a '>' blockquote",
                    "remove the '>' and write the tagline as plain text",
                    "section-order.md") + CLEAN)
        strict = lint_text(text, "--profile", "standard-readme").stdout
        self.assertEqual(strict.splitlines()[0],
                         "WARN  README.md:3 tagline-quote: tagline is a '>' "
                         "blockquote")

    def test_badge_that_starts_install_is_in_place(self) -> None:
        text = LIBRARY.replace(
            "## Install\n\n",
            "## Install\n\n[![PyPI](https://img.shields.io/pypi/v/demo)]"
            "(https://pypi.org/project/demo/)\n\n")
        self.assertEqual(lint_text(text).stdout, CLEAN)

    def test_deep_headings_get_one_finding(self) -> None:
        text = notes("##### Encoding\n\nUTF-8.\n\n###### BOM\n\nNone.")
        self.assertEqual(
            lint_text(text).stdout,
            finding("INFO", 24, "heading-depth",
                    "2 headings deeper than H4; the first is H5 'Encoding'",
                    "flatten them to H4 or less, or move the detail to docs/",
                    "section-order.md") + CLEAN)

    def test_just_before_a_time_word_is_not_marketing(self) -> None:
        text = notes("Run it just after install, just now, or just 2 times."
                     "\n\nIt just works.")
        self.assertEqual(
            lint_text(text).stdout,
            finding("INFO", 26, "marketing", "marketing word: just",
                    "delete the word, or replace it with a measured fact",
                    "principles.md") + CLEAN)

    def test_support_faq_features_and_related_are_ranked(self) -> None:
        text = LIBRARY.replace("## Install", "## Support\n\nAsk.\n\n"
                               "## Install")
        self.assertEqual(
            lint_text(text).stdout.splitlines()[0],
            "WARN  README.md:9 section-order: 'Install' comes after "
            "'Support'")
        ranked = LIBRARY.replace("## Install", "## Features\n\nFast.\n\n"
                                 "## Install").replace(
            "## Contributing", "## FAQ\n\nAsk.\n\n## Related\n\nNone."
                               "\n\n## Contributing")
        self.assertEqual(lint_text(ranked).stdout, CLEAN)

    def test_each_synonym_in_the_reference_table_is_ranked(self) -> None:
        sys.path.insert(0, str(SCRIPTS))
        self.addCleanup(sys.path.remove, str(SCRIPTS))
        from readme_lint.document import slugify
        from readme_lint.structure import SECTION_RANKS
        reference = (SKILL / "references" / "section-order.md").read_text(
            encoding="utf-8")
        ranked, extras = {}, {}
        for number, synonyms in re.findall(
                r"^\| (\d+) \|.*\| ([^|]*) \|$", reference, re.M):
            for name in synonyms.split(","):
                name = name.split(" (")[0].strip()
                if name == "none":
                    continue
                # Slot 12 holds extra sections: unranked, except FAQ.
                found = extras if number == "12" else ranked
                found[name] = next((rank for rank, keys in SECTION_RANKS
                                    if slugify(name) in keys), None)
        self.assertEqual(extras, {
            "Configuration": None, "Deploying": None, "Known Issues": None,
            "Limitations": None, "Roadmap": None, "FAQ": "FAQ"})
        self.assertEqual(ranked, {
            "About": "Background", "Overview": "Background",
            "Background": "Background", "Introduction": "Background",
            "Table of Contents": "Table of contents", "Demo": "Background",
            "Screenshots": "Background", "Motivation": "Background",
            "Installation": "Install", "Getting Started": "Install",
            "Quick Start": "Install", "Requirements": "Install",
            "Examples": "Usage", "Reference": "API",
            "CLI Reference": "API", "Getting Help": "Support",
            "Contact": "Support", "Community": "Support",
            "Authors": "Maintainers", "Thanks": "Thanks",
            "Credits": "Thanks", "Prior Art": "Thanks", "Related": "Thanks",
            "Development": "Contributing", "Licensing": "License"})

    def test_requirements_section_does_not_replace_install(self) -> None:
        text = LIBRARY.replace("## Install\n\n```sh\npip install demo\n```",
                               "## Requirements\n\nPython 3.11 or later.")
        self.assertEqual(
            lint_text(text).stdout,
            finding("FAIL", 5, "install", "no Install section and no install "
                    "command in the first code block",
                    "add '## Install' with the command that installs the "
                    "project", "section-order.md") + summary(1, 0))

    def test_non_markdown_readme_is_a_usage_error(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "README.rst").write_text("demo\n====\n")
            result = run(Path(folder), "README.rst")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stderr.splitlines()[-1],
                         "readme-lint.py: error: README.rst is not Markdown "
                         "(.rst); convert it to README.md first")


COLLECTION = """# kit

Kit bundles agent plugins for code review and docs.

## Plugins

| Plugin | What it does |
|---|---|
| [review](plugins/review/) | Reviews diffs. |
| [docs](plugins/docs/) | Writes docs. |

## Install

```sh
git clone https://example.com/kit
```

## Contributing

Ask in the [issue tracker](https://github.com/x/kit/issues).
"""


class ProjectTypeTest(unittest.TestCase):
    def test_collection_with_a_catalog_needs_no_usage(self) -> None:
        self.assertEqual(lint_text(COLLECTION, "--type", "collection").stdout,
                         CLEAN)
        listed = COLLECTION.replace(
            "| Plugin | What it does |\n|---|---|\n| [review]"
            "(plugins/review/) | Reviews diffs. |\n| [docs](plugins/docs/) "
            "| Writes docs. |",
            "- [review](plugins/review/): reviews diffs.\n"
            "- [docs](plugins/docs/): writes docs.")
        self.assertEqual(lint_text(listed, "--type", "collection").stdout,
                         CLEAN)

    def test_collection_without_a_catalog_fails_usage(self) -> None:
        bare = COLLECTION.replace("| [docs](plugins/docs/) | Writes docs. |\n",
                                  "")
        self.assertEqual(
            lint_text(bare, "--type", "collection").stdout,
            finding("FAIL", 5, "usage",
                    "no catalog of the parts (a table, a list of 2 or more "
                    "links, or 2 or more subheadings in one section) and no "
                    "Usage section with a code block",
                    "add a '## Plugins' or similar section with a table that "
                    "links each part", "section-order.md") + summary(1, 0))

    def test_explicit_collection_type_wins_over_no_manifest(self) -> None:
        bare = COLLECTION.replace(
            "| [docs](plugins/docs/) | Writes docs. |\n", "").replace(
            "# kit", "# demo")
        result = lint_repo(bare, "--type", "collection",
                           files={"plugins/review/README.md": "# review\n"})
        self.assertEqual(
            result.stdout,
            finding("FAIL", 5, "usage",
                    "no catalog of the parts (a table, a list of 2 or more "
                    "links, or 2 or more subheadings in one section) and no "
                    "Usage section with a code block",
                    "add a '## Plugins' or similar section with a table that "
                    "links each part", "section-order.md") + summary(1, 0))

    def test_one_subheading_per_part_is_a_catalog(self) -> None:
        catalog = ("| Plugin | What it does |\n|---|---|\n| [review]"
                   "(plugins/review/) | Reviews diffs. |\n| [docs]"
                   "(plugins/docs/) | Writes docs. |")
        headed = COLLECTION.replace(
            catalog, "#### review\n\nReviews diffs.\n\n#### docs\n\n"
                     "Writes docs.")
        self.assertEqual(lint_text(headed, "--type", "collection").stdout,
                         CLEAN)
        single = COLLECTION.replace(catalog, "### review\n\nReviews diffs.")
        self.assertEqual(
            lint_text(single, "--type", "collection").stdout.splitlines()[0],
            "FAIL  README.md:5 usage: no catalog of the parts (a table, a "
            "list of 2 or more links, or 2 or more subheadings in one "
            "section) and no Usage section with a code block")

    def test_subheadings_in_a_ranked_section_are_not_a_catalog(self) -> None:
        self.assertEqual(
            lint_case("install-subheadings-are-not-a-catalog.md",
                      "--type", "collection").stdout,
            HELP_PATH + finding("FAIL", 5, "usage",
                      "no catalog of the parts (a table, a list of 2 or more "
                      "links, or 2 or more subheadings in one section) and no "
                      "Usage section with a code block",
                      "add a '## Plugins' or similar section with a table "
                      "that links each part", "section-order.md")
            + summary(1, 0))
        hooks = COLLECTION.replace(
            "## Plugins\n\n| Plugin | What it does |\n|---|---|\n| [review]"
            "(plugins/review/) | Reviews diffs. |\n| [docs](plugins/docs/) "
            "| Writes docs. |",
            "## Hooks available\n\n#### `check-yaml`\n\nChecks YAML.\n\n"
            "#### `end-of-file-fixer`\n\nFixes file ends.")
        self.assertEqual(lint_text(hooks, "--type", "collection").stdout,
                         CLEAN)

    def test_other_types_still_need_usage(self) -> None:
        self.assertEqual(lint_text(COLLECTION).stdout.splitlines()[0],
                         "FAIL  README.md:5 usage: no Usage or Example "
                         "section with a code block")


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

    def test_runs_in_isolated_mode(self) -> None:
        result = subprocess.run(
            [sys.executable, "-I", str(LINT), "README.md", "--repo", "."],
            cwd=TESTS / "fixtures" / "good" / "library", capture_output=True,
            text=True, check=False)
        self.assertEqual(result.stdout, CLEAN)

    def test_non_ascii_finding_prints_on_a_legacy_code_page(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "README.md").write_text(notes("Set {{项目}} here."),
                                                 encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(LINT), "README.md"], cwd=folder,
                env={**os.environ, "PYTHONIOENCODING": "cp1252"},
                capture_output=True, check=False)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.stdout.decode("utf-8").splitlines()[0],
                         "FAIL  README.md:24 placeholder: placeholder text "
                         "'{{项目}}'")

    def test_unexpected_error_exits_2(self) -> None:
        spec = importlib.util.spec_from_file_location("readme_lint_cli", LINT)
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        readme = str(self.ANCHOR / "README.md")
        stderr = io.StringIO()
        boom = RuntimeError("boom")
        with mock.patch.object(cli, "lint", side_effect=boom), \
                contextlib.redirect_stderr(stderr):
            self.assertEqual(cli.main([readme]), 2)
        self.assertEqual(
            stderr.getvalue(),
            "readme-lint.py: internal error: RuntimeError: boom\n")


if __name__ == "__main__":
    unittest.main()
