# SPDX-License-Identifier: GPL-3.0-only
"""Fixture-only tests: no test may call real GitHub release or tag endpoints."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import release_candidate as release


TAG = "v6.0.2"
COMMIT = "a" * 40
RUN = 71
ATTEMPT = 2
IDENTITY = release.candidate_identity(TAG, COMMIT, RUN, ATTEMPT)
ARTIFACT = {
    "id": 40, "name": f"release-candidate-{ATTEMPT}", "expired": False, "digest": "sha256:" + "b" * 64,
    "workflow_run": {"id": RUN, "head_sha": COMMIT},
}
QUALIFICATION = {
    "id": RUN, "workflow_id": 39, "path": f".github/workflows/{release.QUALIFY}",
    "repository": {"full_name": release.REPOSITORY}, "head_repository": {"full_name": release.REPOSITORY},
    "event": "workflow_dispatch", "head_branch": "main", "head_sha": COMMIT,
    "status": "completed", "conclusion": "success", "run_attempt": ATTEMPT,
}


def select_api(run, artifacts):
    def request(endpoint):
        if endpoint == f"actions/runs/{RUN}":
            return run
        if endpoint == f"actions/workflows/{release.QUALIFY}":
            return {"id": QUALIFICATION["workflow_id"]}
        if endpoint == f"actions/runs/{RUN}/artifacts?name=release-candidate-{ATTEMPT}":
            return {"total_count": len(artifacts), "artifacts": artifacts}
        raise AssertionError(f"Unexpected API call: {endpoint}")

    return request


class QualificationSelectionTests(unittest.TestCase):
    def test_selects_only_the_successful_trusted_current_attempt(self):
        with patch.object(release, "api", side_effect=select_api(QUALIFICATION, [ARTIFACT])):
            self.assertEqual(release.select_artifact(COMMIT, RUN, 999, 1, tag_push=False), (40, ATTEMPT))

    def test_rejects_wrong_authority_commit_ref_or_failed_run_before_looking_up_assets(self):
        for field, value in (("workflow_id", 99), ("path", ".github/workflows/ci.yml"),
                             ("head_sha", "c" * 40), ("head_branch", "feature"),
                             ("head_repository", {"full_name": "fork/repo"}), ("event", "push"),
                             ("status", "in_progress"), ("conclusion", "failure")):
            broken = {**QUALIFICATION, field: value}
            with self.subTest(field=field), \
                    patch.object(release, "api", side_effect=select_api(broken, [ARTIFACT])) as api, \
                    self.assertRaisesRegex(ValueError, "Not a successful upstream main qualification"):
                release.select_artifact(COMMIT, RUN, 999, 1, tag_push=False)
            self.assertEqual(api.call_count, 2)

    def test_blocks_expired_absent_or_mismatched_artifact(self):
        for assets in ([], [{**ARTIFACT, "expired": True}], [{**ARTIFACT, "name": "release-candidate-1"}],
                       [{**ARTIFACT, "workflow_run": {"id": RUN, "head_sha": "c" * 40}}]):
            with self.subTest(assets=assets), \
                    patch.object(release, "api", side_effect=select_api(QUALIFICATION, assets)), \
                    self.assertRaisesRegex(ValueError, "[Aa]rtifact"):
                release.select_artifact(COMMIT, RUN, 999, 1, tag_push=False)

    def test_tag_selection_uses_its_own_attempt_without_a_completed_run(self):
        with patch.object(release, "api", side_effect=select_api(None, [ARTIFACT])) as api:
            self.assertEqual(release.select_artifact(COMMIT, RUN, RUN, ATTEMPT, tag_push=True), (40, ATTEMPT))
            api.assert_called_once_with(f"actions/runs/{RUN}/artifacts?name=release-candidate-{ATTEMPT}")
            with self.assertRaisesRegex(ValueError, "must use their own qualification"):
                release.select_artifact(COMMIT, RUN, 999, ATTEMPT, tag_push=True)

    def test_source_rejects_feature_dispatch_stale_main_and_moved_tag(self):
        with patch.dict(os.environ, GITHUB_REPOSITORY=release.REPOSITORY,
                        GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/feature"):
            with self.assertRaisesRegex(ValueError, "must run on upstream main"):
                release.check_source(TAG, COMMIT)
        with patch.dict(os.environ, GITHUB_REPOSITORY=release.REPOSITORY,
                        GITHUB_EVENT_NAME="push", GITHUB_REF=f"refs/tags/{TAG}"):
            with patch.object(release, "git", side_effect=[COMMIT, "c" * 40 + " refs/heads/main"]):
                with self.assertRaisesRegex(ValueError, "must be current upstream main"):
                    release.check_source(TAG, COMMIT)
            with patch.object(release, "git", side_effect=[COMMIT, f"{COMMIT} refs/heads/main",
                                                          f"{COMMIT}\trefs/tags/{TAG}\n"
                                                          f"{'c' * 40}\trefs/tags/{TAG}^{{}}"]):
                with self.assertRaisesRegex(ValueError, "tag does not point"):
                    release.check_source(TAG, COMMIT)


class CandidatePromotionTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.directory = Path(work.name) / "candidate"
        self.directory.mkdir()
        self.root = Path(work.name)
        (self.root / "CHANGELOG.md").write_text(f"Changes\n\n## {TAG[1:]}\n\n- Qualified.\n", encoding="utf-8")
        for package in release.package_paths(TAG):
            path = self.root / "dist" / package
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(package.name.encode())
        self.pins = {}
        for name in ("optional.whl", f"runtime-source-and-notices-{TAG}.tar.gz",
                     "intel.whl", "webrtc-intel-source-and-notices.tar.gz", "manifest.json"):
            path = self.directory / name
            path.write_bytes(name.encode())
            if name != "manifest.json":
                self.pins[name] = release.fingerprint(path)
        for attr, value in (("ROOT", self.root), ("pinned_assets", lambda tag: self.pins)):
            active = patch.object(release, attr, value)
            active.start()
            self.addCleanup(active.stop)
        release.seal(self.directory, IDENTITY)

    def test_rejects_wrong_manifest_identity_or_missing_extra_tampered_asset_before_writing(self):
        archive = self.directory / release.package_paths(TAG)[0].name
        original = archive.read_bytes()
        for problem in ("commit", "attempt", "missing", "extra", "modified", "replaced_pin"):
            with self.subTest(problem=problem), patch.object(release, "api") as api, \
                    patch.object(release.subprocess, "run") as command, \
                    patch.object(release, "check_source") as check_source, self.assertRaises(ValueError):
                identity = IDENTITY.copy()
                if problem == "commit":
                    identity["commit"] = "c" * 40
                elif problem == "attempt":
                    identity["run_attempt"] += 1
                elif problem == "missing":
                    archive.unlink()
                elif problem == "extra":
                    (self.directory / "extra.bin").write_bytes(b"extra")
                elif problem == "modified":
                    archive.write_bytes(b"*" * len(original))
                else:
                    wheel = self.directory / "intel.whl"
                    wheel.write_bytes(b"changed")
                    manifest_path = self.directory / release.MANIFEST
                    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                    manifest["files"]["intel.whl"] = release.fingerprint(wheel)
                    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                release.promote(self.directory, identity)
            api.assert_not_called()
            command.assert_not_called()
            check_source.assert_not_called()
            archive.write_bytes(original)
            (self.directory / "extra.bin").unlink(missing_ok=True)

    def draft_output(self, *, draft=True):
        descriptors = release.verify_candidate(self.directory, IDENTITY)
        return [
            {"id": 10, "draft": draft, "tag_name": TAG},
            [dict(name=name, state="uploaded", size=asset["size"], digest="sha256:" + asset["sha256"])
             for name, asset in descriptors.items()],
        ]

    def test_promotes_the_staged_bytes_and_verifies_the_draft_inventory(self):
        draft, assets = self.draft_output()
        with patch.object(release, "check_source", side_effect=[None, COMMIT]), \
                patch.object(release, "api", side_effect=[[], {}, [[draft]], assets]) as api, \
                patch.object(release.subprocess, "run") as command:
            release.promote(self.directory, IDENTITY)
        kit = command.call_args.args[0]
        self.assertEqual(kit[:4], ["gh", "release", "create", TAG])
        self.assertEqual({Path(path).name for path in kit[4:kit.index("--repo")]},
                         {asset["name"] for asset in assets})
        self.assertIn("--draft", kit)
        self.assertIn("--verify-tag", kit)
        api.assert_any_call("git/refs", "-X", "POST", "-f", f"ref=refs/tags/{TAG}", "-f", f"sha={COMMIT}")

    def test_public_release_partial_draft_or_wrong_uploaded_digest_never_gets_overwritten(self):
        draft, assets = self.draft_output()
        for existing, uploaded, message in (
            ({**draft, "draft": False}, [], "published release"),
            (draft, [], "missing or extra assets"),
            (draft, [{**assets[0], "digest": "sha256:" + "c" * 64}, *assets[1:]], "digest or size mismatch"),
        ):
            with self.subTest(message=message), patch.object(release, "check_source", return_value=COMMIT), \
                    patch.object(release, "api", side_effect=[[[existing]], uploaded]) as api, \
                    patch.object(release.subprocess, "run") as command, self.assertRaisesRegex(ValueError, message):
                release.promote(self.directory, IDENTITY)
            command.assert_not_called()
            self.assertTrue(all(call.args[0].startswith("releases") for call in api.call_args_list))
