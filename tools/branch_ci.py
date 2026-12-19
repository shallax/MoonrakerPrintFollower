# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
"""Run push CI unless an open same-repository PR already has CI for this head."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import time
from urllib.parse import urlencode


def github_list(repository, path, **params):
    query = urlencode(dict(params, per_page=100))
    output = subprocess.check_output(
        ["gh", "api", "--paginate", "--slurp", f"repos/{repository}/{path}?{query}"],
        text=True, timeout=15,
    )
    for page in json.loads(output):
        yield from page["workflow_runs"] if "workflow_runs" in page else page


def matching_pr_ci(repository, branch, head, *, retries=2):
    owner = repository.split("/", 1)[0]
    for attempt in range(retries + 1):
        pull_requests = list(github_list(repository, "pulls", state="open", head=f"{owner}:{branch}"))
        same_branch = [
            pr for pr in pull_requests
            if pr["head"]["repo"] and pr["head"]["repo"]["full_name"] == repository
            and pr["head"]["ref"] == branch
        ]
        if not same_branch:
            return None
        matching = [pr for pr in same_branch if pr["head"]["sha"] == head]
        if not matching:
            # GitHub can deliver the push before updating the PR's head.
            if attempt < retries:
                time.sleep(5)
            continue
        runs = github_list(repository, "actions/workflows/ci.yml/runs",
                           event="pull_request", branch=branch, head_sha=head)
        for run in runs:
            if (run["head_sha"] != head or run["head_branch"] != branch
                    or (run["head_repository"] or {}).get("full_name") != repository):
                continue
            if not (run["status"] in {"queued", "in_progress", "requested", "pending"}
                    or run["status"] == "completed" and run["conclusion"] in {"success", "failure"}):
                continue
            # Run associations can be empty (e.g. Dependabot). In that
            # case require an open PR for the exact repo, branch and SHA
            # that already existed when this run was created.
            associated = {pr["number"] for pr in run["pull_requests"]}
            if any((not associated or pr["number"] in associated)
                   and pr["created_at"] <= run["created_at"] for pr in matching):
                return run["html_url"]
        if attempt < retries:
            time.sleep(5)
    return None


def main():
    branch = os.environ["GITHUB_REF_NAME"]
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    repository = event["repository"]
    duplicate = None
    if branch != repository["default_branch"]:
        try:
            duplicate = matching_pr_ci(repository["full_name"], branch, os.environ["GITHUB_SHA"])
        except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError) as error:
            print(f"::warning::Could not verify matching PR CI; running full branch CI ({error})")
    if duplicate:
        print(f"PR CI already covers this branch and commit: {duplicate}")
    else:
        print("No matching PR CI; run the branch suite")
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        output.write(f"run_ci={'false' if duplicate else 'true'}\n")


if __name__ == "__main__":
    main()
