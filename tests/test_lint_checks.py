"""Acceptance tests for WP-01: the JSON and YAML well-formedness lint gates.

These stand in for clippy, rustfmt and eslint, which have nothing to check in
pdk-templates until templates land (WP22).
"""

from __future__ import annotations

import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import LINT_FIXTURES, REPO_ROOT, run, run_script


class LintTreeMixin:
    def make_tree(self, files: dict[str, str]) -> Path:
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        for rel, content in files.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return root

    def copy_fixture(self, name: str, dest: str) -> Path:
        return self.make_tree({dest: (LINT_FIXTURES / name).read_text(encoding="utf-8")})


class CheckJsonTests(LintTreeMixin, unittest.TestCase):
    def test_check_json_accepts_well_formed_tree(self):
        root = self.copy_fixture("good.json", "nested/good.json")
        result = run_script("check_json.py", root)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_check_json_rejects_syntax_error_with_path_line_and_column(self):
        root = self.copy_fixture("malformed.json", "bad.json")
        result = run_script("check_json.py", root)
        self.assertEqual(result.returncode, 1)
        self.assertRegex(result.stderr, r"bad\.json:4:1: Expecting value")

    def test_check_json_rejects_duplicate_keys(self):
        root = self.copy_fixture("duplicate.json", "dup.json")
        result = run_script("check_json.py", root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("dup.json", result.stderr)
        self.assertIn("duplicate key 'a'", result.stderr)

    def test_check_json_skips_vendored_and_tool_directories(self):
        bad = (LINT_FIXTURES / "malformed.json").read_text(encoding="utf-8")
        root = self.make_tree(
            {
                "vendor/spec/bad.json": bad,
                "node_modules/x/bad.json": bad,
                ".git/bad.json": bad,
                "tests/fixtures/lint/bad.json": bad,
                "ok.json": "{}\n",
            }
        )
        result = run_script("check_json.py", root)
        self.assertEqual(result.returncode, 0, result.stderr)


class CheckYamlTests(LintTreeMixin, unittest.TestCase):
    def test_check_yaml_accepts_well_formed_tree_with_both_extensions(self):
        good = (LINT_FIXTURES / "good.yml").read_text(encoding="utf-8")
        root = self.make_tree({"a.yml": good, "sub/b.yaml": good})
        result = run_script("check_yaml.py", root)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_check_yaml_rejects_malformed_yaml_with_path_and_line(self):
        root = self.copy_fixture("malformed.yml", "bad.yml")
        result = run_script("check_yaml.py", root)
        self.assertEqual(result.returncode, 1)
        self.assertRegex(result.stderr, r"bad\.yml:\d+:\d+: ")

    def test_check_yaml_rejects_duplicate_keys(self):
        root = self.copy_fixture("duplicate.yaml", "dup.yaml")
        result = run_script("check_yaml.py", root)
        self.assertEqual(result.returncode, 1)
        self.assertRegex(result.stderr, r"dup\.yaml:3:\d+: duplicate key 'name'")

    def test_check_yaml_skips_vendored_and_tool_directories(self):
        bad = (LINT_FIXTURES / "malformed.yml").read_text(encoding="utf-8")
        root = self.make_tree(
            {
                "vendor/spec/bad.yml": bad,
                "node_modules/x/bad.yaml": bad,
                "tests/fixtures/lint/bad.yml": bad,
                "ok.yml": "a: 1\n",
            }
        )
        result = run_script("check_yaml.py", root)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_check_yaml_fails_with_clear_message_when_pyyaml_missing(self):
        root = self.make_tree({"ok.yml": "a: 1\n"})
        script = REPO_ROOT / "scripts" / "check_yaml.py"
        shim = (
            "import runpy, sys; sys.modules['yaml'] = None; "
            f"sys.argv = [{str(script)!r}, {str(root)!r}]; "
            f"runpy.run_path({str(script)!r}, run_name='__main__')"
        )
        result = run([sys.executable, "-I", "-c", shim])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("PyYAML is not installed; run `just bootstrap`", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


class RepositoryIsLintCleanTests(unittest.TestCase):
    def test_repository_json_is_well_formed(self):
        result = run_script("check_json.py", REPO_ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_repository_yaml_is_well_formed(self):
        result = run_script("check_yaml.py", REPO_ROOT)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
