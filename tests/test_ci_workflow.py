"""Acceptance tests for WP-01: the bootstrap CI workflow."""

from __future__ import annotations

import re
import unittest

from tests.helpers import REPO_ROOT

WORKFLOW = REPO_ROOT / ".github" / "workflows" / "ci.yml"

PINNED_USES = re.compile(
    r"^\s*(?:-\s+)?uses:\s+[\w.-]+/[\w./-]+@[0-9a-f]{40}\s+#\s+v\d+(?:\.\d+){0,2}\s*$"
)


def load_workflow() -> dict:
    import yaml  # PyYAML, installed by `just bootstrap`

    with WORKFLOW.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


class CiWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(WORKFLOW.is_file(), f"{WORKFLOW} is missing")
        self.text = WORKFLOW.read_text(encoding="utf-8")
        self.workflow = load_workflow()

    def triggers(self) -> dict:
        # YAML 1.1 reads a bare `on` key as boolean True.
        return self.workflow.get("on", self.workflow.get(True))

    def test_workflow_has_single_job_with_id_ci(self):
        self.assertEqual(list(self.workflow["jobs"]), ["ci"])

    def test_workflow_triggers_on_pull_request_and_push_to_main(self):
        on = self.triggers()
        self.assertIn("pull_request", on)
        self.assertEqual(on["push"]["branches"], ["main"])

    def test_ci_job_runs_just_bootstrap_then_just_ci(self):
        steps = self.workflow["jobs"]["ci"]["steps"]
        runs = [step["run"].strip() for step in steps if "run" in step]
        self.assertEqual(runs, ["just bootstrap", "just ci"])

    def test_ci_job_steps_are_exactly_checkout_python_just_bootstrap_ci(self):
        job = self.workflow["jobs"]["ci"]
        self.assertEqual(set(job), {"runs-on", "timeout-minutes", "steps"})
        expected = [
            ("uses", "actions/checkout@", {"uses", "with"}),
            ("uses", "actions/setup-python@", {"name", "uses", "with"}),
            ("uses", "taiki-e/install-action@", {"name", "uses", "with"}),
            ("run", "just bootstrap", {"name", "run"}),
            ("run", "just ci", {"name", "run"}),
        ]
        steps = job["steps"]
        self.assertEqual(len(steps), len(expected), "unexpected number of steps")
        for step, (key, value, keys) in zip(steps, expected):
            with self.subTest(step=step.get("name", step.get("uses"))):
                self.assertEqual(set(step), keys)
                if key == "uses":
                    self.assertTrue(step["uses"].startswith(value), step["uses"])
                else:
                    self.assertEqual(step["run"], value)
        self.assertEqual(steps[0]["with"], {"persist-credentials": False})

    def test_workflow_has_no_conditions_or_ignored_failures(self):
        for line in self.text.splitlines():
            with self.subTest(line=line.strip()):
                self.assertNotRegex(line, r"^\s*(?:-\s+)?(?:if|continue-on-error):")

    def test_tool_install_steps_pin_exact_versions(self):
        steps = self.workflow["jobs"]["ci"]["steps"]
        exact = r"^\d+\.\d+\.\d+$"
        python = [s for s in steps if s.get("uses", "").startswith("actions/setup-python@")]
        self.assertEqual(len(python), 1, "expected one setup-python step")
        self.assertRegex(str(python[0]["with"]["python-version"]), exact)
        installers = [s for s in steps if s.get("uses", "").startswith("taiki-e/install-action@")]
        self.assertEqual(len(installers), 1, "expected one install-action step")
        tools = [t.strip() for t in installers[0]["with"]["tool"].split(",")]
        self.assertIn("just", [t.split("@")[0] for t in tools])
        for tool in tools:
            with self.subTest(tool=tool):
                self.assertRegex(tool, r"^[\w-]+@\d+\.\d+\.\d+$")

    def test_every_third_party_action_is_pinned_to_full_commit_sha_with_version_comment(
        self,
    ):
        uses_lines = [line for line in self.text.splitlines() if re.search(r"\buses:", line)]
        self.assertGreater(len(uses_lines), 0)
        for line in uses_lines:
            with self.subTest(line=line.strip()):
                self.assertRegex(line, PINNED_USES)


if __name__ == "__main__":
    unittest.main()
