# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import branch_ci


REPO = "owner/project"
BRANCH = "feature/check"
SHA = "current-sha"
RUN = "https://github.com/owner/project/actions/runs/42"


def pull(sha=SHA, repository=REPO):
    return {"number": 3, "created_at": "2026-01-01T09:00:00Z",
            "head": {"ref": BRANCH, "repo": {"full_name": repository}, "sha": sha}}


def workflow_run(**overrides):
    return {"head_sha": SHA, "head_repository": {"full_name": REPO}, "head_branch": BRANCH,
            "status": "in_progress", "conclusion": None, "pull_requests": [], "html_url": RUN,
            "created_at": "2026-01-02T09:00:00Z", **overrides}


class BranchCI(unittest.TestCase):
    def test_skips_only_when_current_pr_ci_exists(self):
        # GitHub's PR metadata may lag behind the push, and Dependabot
        # CI runs can have an empty list of pull-request associations.
        with patch.object(branch_ci, "github_list", side_effect=(
                [pull("previous-sha")], [pull()], [workflow_run()],
        )) as query, patch.object(branch_ci.time, "sleep"):
            self.assertEqual(branch_ci.matching_pr_ci(REPO, BRANCH, SHA, retries=1), RUN)
        query.assert_called_with(REPO, "actions/workflows/ci.yml/runs",
                                 event="pull_request", branch=BRANCH, head_sha=SHA)

    def test_runs_branch_ci_for_forks_missing_and_nonqualifying_pr_runs(self):
        for pulls, runs in (
            ([], []),
            ([pull(repository="fork/project")], [workflow_run()]),
            ([pull("older-sha")], [workflow_run()]),
            ([pull()], []),
            ([pull()], [workflow_run(pull_requests=[{"number": 5}])]),
            ([pull()], [workflow_run(created_at="2025-01-01T09:00:00Z")]),
            ([pull()], [workflow_run(status="completed", conclusion="cancelled")]),
            ([pull()], [workflow_run(head_repository={"full_name": "fork/project"})]),
        ):
            with self.subTest(pulls=pulls, runs=runs), patch.object(
                    branch_ci, "github_list", side_effect=(pulls, runs)):
                self.assertIsNone(branch_ci.matching_pr_ci(REPO, BRANCH, SHA, retries=0))

    def test_default_branch_and_api_failure_run_full_ci(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            event = root / "event.json"
            event.write_text(json.dumps({"repository": {"full_name": REPO, "default_branch": "main"}}),
                             encoding="utf-8")
            output = root / "output"
            for branch in ("main", BRANCH):
                with self.subTest(branch=branch), patch.dict(os.environ, {
                        "GITHUB_REF_NAME": branch, "GITHUB_EVENT_PATH": str(event),
                        "GITHUB_OUTPUT": str(output), "GITHUB_SHA": SHA,
                }), patch.object(branch_ci, "github_list", side_effect=subprocess.TimeoutExpired("gh", 15)) as query:
                    branch_ci.main()
                if branch == "main":
                    query.assert_not_called()
                else:
                    query.assert_called_once()
            self.assertEqual(output.read_text(encoding="utf-8").splitlines(), ["run_ci=true", "run_ci=true"])
