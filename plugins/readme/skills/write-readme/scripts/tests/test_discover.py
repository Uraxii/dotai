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
            "homepage": UNKNOWN,
            "version": {"value": "2.1.0", "source": "package.json version"},
            "license": {"value": "MIT", "source": "package.json license"},
            "license_file": {"value": {"path": "LICENSE",
                                       "first_line": "MIT License"},
                             "source": "LICENSE line 1"},
            "manifests": {"value": ["package.json"], "source": "repo root"},
            "bins": [{"value": "fdiff", "source": "package.json bin"}],
            "package_managers": [{"value": "pnpm",
                                  "source": "pnpm-lock.yaml"}],
            "commands": [{"value": {"name": "test", "run": "pnpm test",
                                    "body": "node --test"},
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

    def test_rust_binary_comes_from_the_name_manifest(self) -> None:
        self.write("Cargo.toml",
                   '[package]\nname = "ripx"\nversion = "1.0.0"\n')
        self.write("src/main.rs", "fn main() {}\n")
        self.write("go.mod", "module github.com/acme/tools\n")
        self.write("cmd/stamp/main.go", "package main\n")
        facts = self.facts()
        self.assertEqual(facts["name"], {"value": "ripx",
                                         "source": "Cargo.toml package.name"})
        self.assertEqual(facts["bins"], [
            {"value": "ripx", "source": "src/main.rs"}])

    def test_make_just_and_mise_commands(self) -> None:
        self.write("Makefile", ".PHONY: test\nbuild: deps\n\tcc x.c\n"
                               "test:\n\t./run\nCC := gcc\n")
        self.write("justfile", "set shell := [\"bash\"]\nlint *args:\n\tx\n")
        self.write("mise.toml", '[tasks.ci]\nrun = "make test"\n')
        commands = [(c["value"]["run"], c["value"]["body"])
                    for c in self.facts()["commands"]]
        self.assertEqual(commands, [("mise run ci", "make test"),
                                    ("make build", "cc x.c"),
                                    ("make test", "./run"),
                                    ("just lint", "x")])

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

    def test_remote_credentials_are_not_printed(self) -> None:
        git(self.root, "init", "-q")
        git(self.root, "remote", "add", "origin",
            "https://user:TOKEN123@example.com:8443/acme/widget.git")
        result = run(str(self.root))
        self.assertNotIn("TOKEN123", result.stdout)
        self.assertEqual(json.loads(result.stdout)["repository"], {
            "value": "https://example.com:8443/acme/widget.git",
            "source": "git remote origin"})

    def test_malformed_remote_with_credentials_is_not_fatal(self) -> None:
        git(self.root, "init", "-q")
        git(self.root, "remote", "add", "origin",
            "https://user:TOKEN123@[example.com/acme/widget.git")
        result = run(str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("TOKEN123", result.stdout)

    def test_symlinks_out_of_the_repo_are_not_read(self) -> None:
        outside = self.root.parent / "secret.txt"
        outside.write_text('{"name": "SECRET", "description": "SECRET"}\n'
                           "SECRET:\n\tSECRET\n", encoding="utf-8")
        for name in ("LICENSE", "package.json", "justfile"):
            (self.root / name).symlink_to(outside)
        result = run(str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("SECRET", result.stdout)

    def test_symlinked_folder_out_of_the_repo_is_not_read(self) -> None:
        outside = self.root.parent / "elsewhere"
        outside.mkdir()
        (outside / "ci.yml").write_text("name: SECRET\n", encoding="utf-8")
        (self.root / ".github").mkdir()
        (self.root / ".github" / "workflows").symlink_to(outside)
        self.assertNotIn("SECRET", run(str(self.root)).stdout)

    def test_symlink_inside_the_repo_is_read(self) -> None:
        self.write("legal/LICENSE.txt", "MIT License\n")
        (self.root / "LICENSE").symlink_to("legal/LICENSE.txt")
        self.assertEqual(self.facts()["license_file"], {
            "value": {"path": "LICENSE", "first_line": "MIT License"},
            "source": "LICENSE line 1"})

    def test_bad_manifest_is_reported_not_fatal(self) -> None:
        self.write("package.json", "{not json")
        facts = self.facts()
        self.assertEqual(facts["name"], {"value": "project",
                                         "source": "folder name"})
        self.assertEqual(len(facts["problems"]), 1)
        self.assertTrue(facts["problems"][0].startswith(
            "package.json: cannot parse:"))

    def test_string_where_a_table_belongs_is_not_fatal(self) -> None:
        self.write("pyproject.toml", 'tool = "x"\n[project]\nname = "a"\n')
        self.write("Cargo.toml", 'badges = "x"\n[package]\nname = "a"\n')
        facts = self.facts()
        self.assertEqual(facts["name"], {
            "value": "a", "source": "pyproject.toml project.name"})
        self.assertEqual(facts["deprecated"], {"value": False,
                                               "source": "manifests"})

    def test_non_utf8_file_name_is_not_fatal(self) -> None:
        git(self.root, "init", "-q")
        (self.root / bytes([0x66, 0xff]).decode("utf-8", "surrogateescape")
         ).write_text("x = 1\n", encoding="utf-8")
        git(self.root, "add", "-A")
        self.assertEqual(self.facts()["size"], {
            "value": {"files": 1, "code_lines": 0}, "source": "git ls-files"})

    def test_repo_fsmonitor_program_does_not_run(self) -> None:
        git(self.root, "init", "-q")
        marker = self.root.parent / "fsmonitor-ran"
        hook = self.root.parent / "fsmonitor.sh"
        hook.write_text(f"#!/bin/sh\ntouch '{marker}'\n", encoding="utf-8")
        hook.chmod(0o755)
        self.write("main.py", "a\n")
        git(self.root, "add", "-A")
        git(self.root, "config", "core.fsmonitor", str(hook))
        self.assertEqual(self.facts()["size"], {
            "value": {"files": 1, "code_lines": 1}, "source": "git ls-files"})
        self.assertFalse(marker.exists())

    def test_file_walk_skips_dependency_folders(self) -> None:
        self.write("main.py", "a\nb\n")
        self.write("node_modules/dep/index.js", "x\n")
        self.write("build/out.js", "x\n")
        self.assertEqual(self.facts()["size"], {
            "value": {"files": 1, "code_lines": 2}, "source": "file walk"})

    def test_size_is_left_out_when_not_wanted(self) -> None:
        sys.path.insert(0, str(DISCOVER.parent))
        self.addCleanup(sys.path.remove, str(DISCOVER.parent))
        import discover
        self.write("main.py", "a\n")
        self.assertNotIn("size", discover.discover(self.root, with_size=False))
        self.assertIn("size", discover.discover(self.root))

    def test_setup_cfg_and_setup_py_are_read_as_text(self) -> None:
        self.write("setup.cfg", (
            "[metadata]\nname = oldpkg\ndescription = Old style package.\n"
            "license = BSD-3-Clause\nurl = https://oldpkg.dev\n\n"
            "[options.entry_points]\nconsole_scripts =\n"
            "    oldpkg = oldpkg.cli:main\n"))
        self.write("setup.py", 'from setuptools import setup\n'
                               'setup(name="oldpkg", version="1.2")\n')
        facts = self.facts()
        self.assertEqual(
            {key: facts[key] for key in ("name", "description", "license",
                                         "version", "manifests", "bins",
                                         "homepage")},
            {"name": {"value": "oldpkg", "source": "setup.cfg metadata.name"},
             "description": {"value": "Old style package.",
                             "source": "setup.cfg metadata.description"},
             "license": {"value": "BSD-3-Clause",
                         "source": "setup.cfg metadata.license"},
             "version": {"value": "1.2", "source": "setup.py version"},
             "manifests": {"value": ["setup.cfg", "setup.py"],
                           "source": "repo root"},
             "bins": [{"value": "oldpkg", "source": "setup.cfg options."
                       "entry_points.console_scripts.oldpkg"}],
             "homepage": {"value": "https://oldpkg.dev",
                          "source": "setup.cfg metadata.url"}})

    def test_name_conflict_prefers_the_folder_name(self) -> None:
        self.root = self.root.with_name("hyperfine")
        self.root.mkdir()
        self.write("pyproject.toml", '[project]\nname = "hyperfine-scripts"\n'
                                     'description = "Plots results."\n')
        self.write("Cargo.toml", '[package]\nname = "hyperfine"\n'
                                 'description = "A benchmarking tool."\n')
        facts = self.facts()
        self.assertEqual(facts["name"], {"value": "hyperfine",
                                         "source": "Cargo.toml package.name"})
        self.assertEqual(facts["description"], {
            "value": "A benchmarking tool.",
            "source": "Cargo.toml package.description"})
        self.assertEqual(facts["problems"], [
            "manifests disagree on the name: 'hyperfine-scripts' "
            "(pyproject.toml project.name), 'hyperfine' (Cargo.toml "
            "package.name); chose 'hyperfine', which matches the folder "
            "name"])

    def test_wrong_value_types_in_manifests_are_not_fatal(self) -> None:
        self.write("pyproject.toml", '[project]\nname = "a"\nclassifiers = 5\n')
        self.write("Cargo.toml", '[package]\nname = "a"\n[[bin]]\nname = 5\n')
        facts = self.facts()
        self.assertEqual(facts["deprecated"], {"value": False,
                                               "source": "manifests"})
        self.assertEqual(facts["bins"], [])

    def test_setup_py_fields_come_from_the_setup_call(self) -> None:
        self.write("setup.py", 'version = "0.0"\nfrom setuptools import setup\n'
                               'setup(name="pkg", version="1.2")\n')
        self.assertEqual(self.facts()["version"], {
            "value": "1.2", "source": "setup.py version"})

    def test_bins_and_commands_come_from_the_name_manifest(self) -> None:
        self.write("package.json", json.dumps({
            "name": "tool", "bin": {"tool": "cli.js"},
            "scripts": {"test": "node --test"}}))
        self.write("composer.json", json.dumps({
            "name": "tool", "bin": ["bin/tool-php"],
            "scripts": {"test": "phpunit"}}))
        self.write("Cargo.toml", '[package]\nname = "tool"\n'
                                 '[[bin]]\nname = "tool-rs"\n')
        facts = self.facts()
        self.assertEqual(facts["bins"], [
            {"value": "tool", "source": "package.json bin.tool"}])
        self.assertEqual([c["source"] for c in facts["commands"]],
                         ["package.json scripts.test"])

    def test_bins_come_from_other_manifests_when_the_name_one_has_none(
            self) -> None:
        self.write("package.json", json.dumps({"name": "tool"}))
        self.write("Cargo.toml", '[package]\nname = "tool"\n'
                                 '[[bin]]\nname = "tool-rs"\n')
        self.write("cmd/stamp/main.go", "package main\n")
        self.assertEqual(self.facts()["bins"], [
            {"value": "tool-rs", "source": "Cargo.toml [[bin]] name"},
            {"value": "stamp", "source": "cmd/stamp/main.go"}])

    def test_not_a_directory_is_a_usage_error(self) -> None:
        result = run(str(self.root / "missing"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("not a directory", result.stderr)


if __name__ == "__main__":
    unittest.main()
