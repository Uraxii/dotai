"""Tests for discover.py, run as its users run it: a subprocess on a folder."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

DISCOVER = Path(__file__).resolve().parent.parent / "discover.py"
UNKNOWN = {"value": None, "source": None}


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, str(DISCOVER), *args],
                          capture_output=True, text=True, check=False)


def git(folder: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(folder), *args], check=True,
                   capture_output=True)


class DiscoverTest(unittest.TestCase):
    def setUp(self) -> None:
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name) / "project"
        self.root.mkdir()

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def facts(self) -> dict:
        result = run(str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_node_cli_project(self) -> None:
        self.write("package.json", json.dumps({
            "name": "@acme/fdiff", "version": "2.1.0",
            "description": "Shows changed lines.", "license": "MIT",
            "bin": "bin/fdiff.js", "scripts": {"test": "node --test"}}))
        self.write("pnpm-lock.yaml", "")
        self.write("LICENSE", "\nMIT License\n")
        self.write("bin/fdiff.js", "one\ntwo\n")
        self.write("docs/CONTRIBUTING.md", "# Contributing\n")
        self.write(".github/workflows/ci.yml", "name: CI\non: push\n")
        self.assertEqual(self.facts(), {
            "name": {"value": "@acme/fdiff", "source": "package.json name"},
            "description": {"value": "Shows changed lines.",
                            "source": "package.json description"},
            "version": {"value": "2.1.0", "source": "package.json version"},
            "license": {"value": "MIT", "source": "package.json license"},
            "license_file": {"value": {"path": "LICENSE",
                                       "first_line": "MIT License"},
                             "source": "LICENSE line 1"},
            "manifests": {"value": ["package.json"], "source": "repo root"},
            "bins": [{"value": "fdiff", "source": "package.json bin"}],
            "package_managers": [{"value": "pnpm",
                                  "source": "pnpm-lock.yaml"}],
            "commands": [{"value": {"name": "test", "run": "pnpm test"},
                          "source": "package.json scripts.test"}],
            "companion_files": [{"value": "docs/CONTRIBUTING.md",
                                 "source": "docs/CONTRIBUTING.md"}],
            "docs_dir": {"value": "docs/", "source": "docs/"},
            "ci_workflows": [{"value": {"file": ".github/workflows/ci.yml",
                                        "name": "CI"},
                              "source": ".github/workflows/ci.yml name"}],
            "repository": UNKNOWN,
            "default_branch": UNKNOWN,
            "deprecated": {"value": False, "source": "manifests"},
            "size": {"value": {"files": 6, "code_lines": 2},
                     "source": "file walk"},
            "problems": [],
        })

    def test_python_project_scripts_and_inactive_status(self) -> None:
        self.write("pyproject.toml", (
            '[project]\nname = "globwatch"\nversion = "0.3.0"\n'
            'description = "Watches files."\nlicense = {text = "Apache-2.0"}\n'
            'classifiers = ["Development Status :: 7 - Inactive"]\n'
            '[project.scripts]\nglobwatch = "globwatch.cli:main"\n'))
        self.write("uv.lock", "")
        facts = self.facts()
        self.assertEqual(facts["license"], {
            "value": "Apache-2.0", "source": "pyproject.toml project.license"})
        self.assertEqual(facts["bins"], [{
            "value": "globwatch",
            "source": "pyproject.toml project.scripts.globwatch"}])
        self.assertEqual(facts["deprecated"], {
            "value": True, "source": "pyproject.toml project.classifiers"})
        self.assertEqual(facts["package_managers"],
                         [{"value": "uv", "source": "uv.lock"}])

    def test_rust_and_go_binaries(self) -> None:
        self.write("Cargo.toml",
                   '[package]\nname = "ripx"\nversion = "1.0.0"\n')
        self.write("src/main.rs", "fn main() {}\n")
        self.write("go.mod", "module github.com/acme/tools\n")
        self.write("cmd/stamp/main.go", "package main\n")
        facts = self.facts()
        self.assertEqual(facts["name"], {"value": "ripx",
                                         "source": "Cargo.toml package.name"})
        self.assertEqual(facts["bins"], [
            {"value": "ripx", "source": "src/main.rs"},
            {"value": "stamp", "source": "cmd/stamp/main.go"}])

    def test_make_just_and_mise_commands(self) -> None:
        self.write("Makefile", ".PHONY: test\nbuild: deps\n\tcc x.c\n"
                               "test:\n\t./run\nCC := gcc\n")
        self.write("justfile", "set shell := [\"bash\"]\nlint *args:\n\tx\n")
        self.write("mise.toml", '[tasks.ci]\nrun = "make test"\n')
        commands = [c["value"]["run"] for c in self.facts()["commands"]]
        self.assertEqual(commands, ["mise run ci", "make build", "make test",
                                    "just lint"])

    def test_name_comes_from_git_remote_only_at_the_repo_top(self) -> None:
        git(self.root, "init", "-q")
        git(self.root, "remote", "add", "origin",
            "git@github.com:acme/widget.git")
        self.assertEqual(self.facts()["name"], {"value": "widget",
                                                "source": "git remote origin"})
        sub = self.root / "plugins" / "steer"
        sub.mkdir(parents=True)
        result = json.loads(run(str(sub)).stdout)
        self.assertEqual(result["name"], {"value": "steer",
                                          "source": "folder name"})

    def test_bad_manifest_is_reported_not_fatal(self) -> None:
        self.write("package.json", "{not json")
        facts = self.facts()
        self.assertEqual(facts["name"], {"value": "project",
                                         "source": "folder name"})
        self.assertEqual(len(facts["problems"]), 1)
        self.assertTrue(facts["problems"][0].startswith(
            "package.json: cannot parse:"))

    def test_not_a_directory_is_a_usage_error(self) -> None:
        result = run(str(self.root / "missing"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("not a directory", result.stderr)


if __name__ == "__main__":
    unittest.main()
