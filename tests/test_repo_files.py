"""Acceptance tests for WP-01: repository files (licence, lock, requirements, README)."""

from __future__ import annotations

import hashlib
import json
import unittest

from tests.helpers import REPO_ROOT, run

# sha256 of pdk-cli's scripts/sync-spec.sh (pdk-cli main, commit 6729eda). This repository's
# copy must stay byte-identical; change pdk-cli first, then update this pin.
CANONICAL_SYNC_SPEC_SHA256 = "0b85078b6df51e6d9217218825893426880502be9e19e851c16bd6898b8a6699"


# sha256 of the Apache License 2.0 text as committed (same file as pdk-cli's LICENSE).
LICENSE_SHA256 = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"


class RepoFilesTests(unittest.TestCase):
    def read(self, rel: str) -> str:
        path = REPO_ROOT / rel
        self.assertTrue(path.is_file(), f"{rel} is missing")
        return path.read_text(encoding="utf-8")

    def test_license_is_apache_2_0(self):
        text = self.read("LICENSE")
        self.assertIn("Apache License", text)
        self.assertIn("Version 2.0, January 2004", text)
        self.assertIn("TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION", text)
        self.assertIn("END OF TERMS AND CONDITIONS", text)

    def test_license_is_pinned_by_sha256(self):
        data = (REPO_ROOT / "LICENSE").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), LICENSE_SHA256)

    def test_spec_lock_is_committed_unpinned(self):
        lock = json.loads(self.read("spec.lock"))
        self.assertEqual(lock, {"version": None, "sha256": None})

    def test_requirements_dev_pins_pyyaml_exactly(self):
        lines = [
            line.strip()
            for line in self.read("requirements-dev.txt").splitlines()
            if line.strip() and not line.strip().startswith("#")
        ]
        self.assertEqual(lines, ["PyYAML==6.0.3"])

    def test_sync_spec_script_is_byte_identical_to_pdk_cli_copy(self):
        data = (REPO_ROOT / "scripts" / "sync-spec.sh").read_bytes()
        self.assertEqual(hashlib.sha256(data).hexdigest(), CANONICAL_SYNC_SPEC_SHA256)

    def test_readme_describes_intended_layout_and_sync_spec_origin(self):
        text = self.read("README.md")
        for phrase in [
            "templates/",
            "examples/",
            "nightly",
            "WP-26",
            "scripts/sync-spec.sh is a byte-identical copy of pdk-cli's; change it there first.",
            "just sync-spec",
        ]:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)

    def test_vendored_spec_files_are_not_gitignored(self):
        result = run(["git", "check-ignore", "-q", "vendor/spec/schema/ir/v1.schema.json"])
        self.assertEqual(result.returncode, 1, "vendor/spec/ must be committed, not ignored")


if __name__ == "__main__":
    unittest.main()
