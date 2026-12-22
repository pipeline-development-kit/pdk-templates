"""Acceptance tests for WP-01: `just sync-spec` really runs scripts/sync-spec.sh.

Each test works in a temporary copy of the repository's justfile, scripts and a
spec.lock. A fake curl that fails is first on PATH, so the network is never
used, and the real vendor/spec/ is never touched.
"""

from __future__ import annotations

import hashlib
import io
import os
import shutil
import tarfile
import tempfile
import unittest
from pathlib import Path

from tests.helpers import REPO_ROOT, run

FIXTURE_RELEASE = REPO_ROOT / "tests" / "fixtures" / "spec-release"


def tree(root: Path) -> dict[str, bytes]:
    return {
        str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()
    }


class JustSyncSpecTests(unittest.TestCase):
    def setUp(self):
        self.work = Path(tempfile.mkdtemp(prefix="pdk-templates-just-sync-spec-"))
        self.addCleanup(shutil.rmtree, self.work)
        self.copy = self.work / "repo"
        self.copy.mkdir()
        shutil.copy2(REPO_ROOT / "justfile", self.copy / "justfile")
        shutil.copytree(REPO_ROOT / "scripts", self.copy / "scripts")
        stale = self.copy / "vendor" / "spec" / "stale.json"
        stale.parent.mkdir(parents=True)
        stale.write_text("{}\n", encoding="utf-8")
        bin_dir = self.work / "bin"
        bin_dir.mkdir()
        curl = bin_dir / "curl"
        curl.write_text(
            "#!/bin/sh\necho 'fake curl: no network in tests' >&2\n"
            f"touch '{self.work}/curl-called'\nexit 97\n",
            encoding="utf-8",
        )
        curl.chmod(0o755)
        self.env = dict(os.environ, PATH=f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
        self.real_vendor_before = self.real_vendor_state()

    def tearDown(self):
        self.assertFalse((self.work / "curl-called").exists(), "curl was called")
        self.assertEqual(self.real_vendor_state(), self.real_vendor_before)

    @staticmethod
    def real_vendor_state():
        vendor = REPO_ROOT / "vendor" / "spec"
        return tree(vendor) if vendor.exists() else None

    def write_lock(self, version, sha256):
        version_json = "null" if version is None else f'"{version}"'
        sha_json = "null" if sha256 is None else f'"{sha256}"'
        (self.copy / "spec.lock").write_text(
            f'{{"version": {version_json}, "sha256": {sha_json}}}\n', encoding="utf-8"
        )

    def build_tarball(self) -> Path:
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
            for top in ("schema", "conformance"):
                archive.add(FIXTURE_RELEASE / top, arcname=top)
        path = self.work / "pdk-spec-0.1.0.tar.gz"
        path.write_bytes(buffer.getvalue())
        return path

    def just_sync_spec(self, tarball: Path):
        env = dict(self.env, PDK_SPEC_TARBALL=str(tarball))
        return run(["just", "sync-spec"], cwd=self.copy, env=env)

    def test_just_sync_spec_with_unpinned_lock_prints_nothing_to_sync(self):
        self.write_lock(None, None)
        result = self.just_sync_spec(self.work / "missing.tar.gz")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "spec.lock is unpinned; nothing to sync")
        self.assertEqual(tree(self.copy / "vendor" / "spec"), {"stale.json": b"{}\n"})

    def test_just_sync_spec_with_pinned_lock_vendors_the_fixture_release(self):
        tarball = self.build_tarball()
        self.write_lock("0.1.0", hashlib.sha256(tarball.read_bytes()).hexdigest())
        result = self.just_sync_spec(tarball)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(tree(self.copy / "vendor" / "spec"), tree(FIXTURE_RELEASE))


if __name__ == "__main__":
    unittest.main()
