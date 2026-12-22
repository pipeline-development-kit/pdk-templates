"""Acceptance tests for WP-01: the justfile exposes the standard recipes."""

from __future__ import annotations

import unittest

from tests.helpers import REPO_ROOT, just_dump, recipe_body_text, recipe_dependencies, run

STANDARD_RECIPES = {
    "bootstrap",
    "test",
    "test-all",
    "golden",
    "e2e",
    "mutants",
    "lint",
    "ci",
    "sync-spec",
}

PLACEHOLDER_RECIPES = ["golden", "e2e", "mutants"]


class JustfileTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue((REPO_ROOT / "justfile").is_file(), "justfile is missing")
        self.recipes = just_dump()["recipes"]

    def test_justfile_defines_every_standard_recipe(self):
        missing = STANDARD_RECIPES - set(self.recipes)
        self.assertEqual(missing, set(), f"missing recipes: {sorted(missing)}")

    def test_placeholder_recipes_print_nothing_to_do_and_exit_zero(self):
        for name in PLACEHOLDER_RECIPES:
            with self.subTest(recipe=name):
                result = run(["just", name])
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(
                    result.stdout.strip(), f"{name}: nothing to do in pdk-templates yet"
                )

    def test_ci_recipe_runs_lint_then_test_in_order(self):
        recipe = self.recipes["ci"]
        self.assertEqual(recipe_dependencies(recipe), ["lint", "test"])
        self.assertEqual(recipe_body_text(recipe).strip(), "")

    def test_ci_does_not_depend_on_bootstrap(self):
        self.assertNotIn("bootstrap", recipe_dependencies(self.recipes["ci"]))

    def test_ci_never_reaches_bootstrap_transitively(self):
        closure, pending = [], ["ci"]
        while pending:
            name = pending.pop()
            if name in closure:
                continue
            closure.append(name)
            pending.extend(recipe_dependencies(self.recipes[name]))
        self.assertNotIn("bootstrap", closure)
        for name in closure:
            with self.subTest(recipe=name):
                self.assertNotIn("bootstrap", recipe_body_text(self.recipes[name]))

    def test_gate_recipe_bodies_are_exact_and_cannot_swallow_failures(self):
        expected = {
            "bootstrap": "python3 -m pip install -r requirements-dev.txt",
            "lint": "python3 scripts/check_json.py .\npython3 scripts/check_yaml.py .",
            "test": "python3 -m unittest discover -s tests -t .\nsh tests/sync_spec_test.sh",
            "test-all": "",
            "ci": "",
            "sync-spec": "sh scripts/sync-spec.sh",
        }
        for name, body in expected.items():
            with self.subTest(recipe=name):
                self.assertEqual(recipe_body_text(self.recipes[name]), body)
        self.assertEqual(recipe_dependencies(self.recipes["lint"]), [])
        self.assertEqual(recipe_dependencies(self.recipes["test"]), [])
        self.assertEqual(recipe_dependencies(self.recipes["test-all"]), ["test"])
        self.assertEqual(recipe_dependencies(self.recipes["sync-spec"]), [])

    def test_bootstrap_installs_pinned_dev_requirements(self):
        body = recipe_body_text(self.recipes["bootstrap"])
        self.assertIn("python3 -m pip install -r requirements-dev.txt", body)

    def test_test_all_runs_everything_test_runs(self):
        self.assertIn("test", recipe_dependencies(self.recipes["test-all"]))

    def test_test_recipe_runs_python_and_sync_spec_shell_tests(self):
        body = recipe_body_text(self.recipes["test"])
        self.assertIn("python3 -m unittest discover -s tests -t .", body)
        self.assertIn("sh tests/sync_spec_test.sh", body)

    def test_lint_recipe_checks_json_and_yaml_across_the_repository(self):
        body = recipe_body_text(self.recipes["lint"])
        self.assertIn("python3 scripts/check_json.py .", body)
        self.assertIn("python3 scripts/check_yaml.py .", body)

    def test_sync_spec_recipe_calls_the_script(self):
        body = recipe_body_text(self.recipes["sync-spec"])
        self.assertIn("sh scripts/sync-spec.sh", body)


if __name__ == "__main__":
    unittest.main()
