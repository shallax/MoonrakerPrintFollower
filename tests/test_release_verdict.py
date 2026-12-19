# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
# Licensed under GNU GPLv3 (version 3 only); see LICENSE.
#
# Selected Git history (newest first; oldest and latest two content changes):
# 2026-10-20 — Require automatic companion staging and digest verification in the tag workflow.
# 2026-10-06 Add custom toolheads and lighting for v5.2.0
# 2026-10-04 Require release gate success before publication

"""Tag publication requires completed checks, including the Cura matrix."""
from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "tools" / "release_verdict.py"
CI = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
RELEASE = (ROOT / ".github" / "workflows" / "release.yml").read_text(
    encoding="utf-8")
QUALIFY = (ROOT / ".github" / "workflows" / "release-qualify.yml").read_text(
    encoding="utf-8")


def job_block(workflow: str, name: str) -> str:
    match = re.search(rf"(?ms)^  {re.escape(name)}:\n(.*?)(?=^  [\w-]+:\n|\Z)",
                      workflow)
    if match is None:
        raise AssertionError(f"{name} job is missing")
    return match.group(1)


class ReleaseVerdictTests(unittest.TestCase):
    def run_verdict(self, package: str, scan: str, gate: str, cad: str = "success"):
        env = os.environ.copy()
        env.update(MPF_RELEASE_PACKAGE_RESULT=package,
                   MPF_RELEASE_SCAN_RESULT=scan,
                   MPF_RELEASE_GATE_RESULT=gate, MPF_RELEASE_CAD_RESULT=cad)
        return subprocess.run([sys.executable, str(SCRIPT)], cwd=ROOT,
                              env=env, capture_output=True, text=True,
                              check=False)

    def test_all_release_checks_must_succeed(self):
        result = self.run_verdict("success", "success", "success")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_skipped_failed_or_missing_checks_block_publication(self):
        for states in (("success", "skipped", "skipped"),
                       ("success", "failure", "skipped"),
                       ("success", "success", "failure"),
                       ("", "success", "success"),
                       ("success", "success", "success", "failure"),
                       ("success", "success", "success", "skipped")):
            with self.subTest(states=states):
                result = self.run_verdict(*states)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Release checks incomplete", result.stdout)

    def test_tag_workflow_wires_a_fail_closed_verdict(self):
        scan = job_block(CI, "artifact-scan")
        self.assertIn("!cancelled()", scan)
        self.assertIn("needs.ci-package.result == 'success'", scan)
        cad = job_block(CI, "cad-runtime-smoke")
        self.assertIn("needs: lint", cad)
        self.assertIn("!cancelled() && (inputs.tag_release || needs.lint.result == 'success')", cad)
        verdict = job_block(CI, "release-verdict")
        self.assertIn("needs: [ci-package, artifact-scan, gate, cad-runtime-smoke]", verdict)
        self.assertIn("!cancelled() && inputs.tag_release", verdict)
        self.assertIn("run: python tools/release_verdict.py", verdict)
        self.assertIn("needs: ci", job_block(QUALIFY, "stage"))
        self.assertIn("needs.qualify-tag.result == 'success'", job_block(RELEASE, "select"))

    def test_qualification_has_no_publication_and_promotion_does_not_build(self):
        stage = job_block(QUALIFY, "stage")
        publish = job_block(RELEASE, "publish")
        self.assertIn('python tools/stage_runtime_companion.py "$RUNNER_TEMP/release-candidate" "$RELEASE_TAG"', stage)
        self.assertIn("tools/release_candidate.py seal", stage)
        self.assertNotIn("contents: write", QUALIFY)
        self.assertNotIn("packages: write", QUALIFY)
        self.assertIn("needs: select", publish)
        self.assertIn("artifact-ids: ${{ needs.select.outputs.artifact }}", publish)
        self.assertIn("tools/release_candidate.py promote", publish)
        self.assertNotIn("stage_runtime_", publish)
        self.assertNotIn("make package", publish)


if __name__ == "__main__":
    unittest.main()
