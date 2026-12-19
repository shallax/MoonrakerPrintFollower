# SPDX-License-Identifier: GPL-3.0-only
"""Seal, select and promote the byte-exact output of release qualification."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from mpf.monitor.camera.WebRtcWheels import intel_release  # noqa: E402
from tools.stage_runtime_companion import SOURCE_TAG, companion_asset  # noqa: E402
from tools.stage_runtime_mirror import inventory, verify  # noqa: E402
from tools.stage_webrtc_intel_release import REPOSITORY, intel_assets  # noqa: E402

QUALIFY = "release-qualify.yml"
MANIFEST = "release-candidate.json"
NOTES = "release-notes.md"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def api(endpoint, *args):
    return json.loads(subprocess.check_output(
        ["gh", "api", f"repos/{REPOSITORY}/{endpoint}", *args], text=True,
    ))


def positive_id(value):
    require(re.fullmatch(r"[1-9][0-9]*", str(value)), f"Invalid GitHub ID: {value!r}")
    return int(value)


def check_source(tag, commit):
    require(os.environ["GITHUB_REPOSITORY"] == REPOSITORY, "Only the upstream repository may release")
    require(re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag), "Expected a vX.Y.Z release tag")
    require(re.fullmatch(r"[a-f0-9]{40}", commit), "Expected a full lowercase release commit SHA")
    event, ref = os.environ["GITHUB_EVENT_NAME"], os.environ["GITHUB_REF"]
    require((event == "workflow_dispatch" and ref == "refs/heads/main") or
            (event == "push" and ref == f"refs/tags/{tag}"),
            "Release must run on upstream main or its version tag")
    require(git("rev-parse", "HEAD") == commit, "Checked-out source differs from the requested commit")
    require(git("ls-remote", "origin", "refs/heads/main").split() ==
            [commit, "refs/heads/main"], "Release commit must be current upstream main")
    tagged = remote_tag_commit(tag)
    if tagged is not None or event == "push":
        require(tagged == commit, "Remote version tag does not point to the release commit")
    for path, key in (("package.json", "package_version"), ("mpf/plugin.json", "version")):
        data = json.loads((ROOT / path).read_text(encoding="utf-8"))
        require(data[key] == tag[1:], f"{path} version does not match {tag}")
    return tagged


def remote_tag_commit(tag):
    ref = f"refs/tags/{tag}"
    remote = git("ls-remote", "origin", ref, f"{ref}^{{}}")
    refs = {name: sha for sha, name in (line.split() for line in remote.splitlines())}
    return refs.get(f"{ref}^{{}}", refs.get(ref))


def package_paths(tag):
    version = tag[1:]
    return (
        Path(f"MoonrakerPrintFollower-{tag}.curapackage"),
        Path(f"MoonrakerPrintFollower-{tag}-source.zip"),
        Path(f"library/moonraker_toolpath-{version}-py3-none-any.whl"),
    )


def pinned_assets(tag):
    return {item["name"]: {key: item[key] for key in ("size", "sha256")}
            for item in inventory(offline=True) + [companion_asset(tag)] + intel_assets(intel_release())}


def notes(tag):
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    marker = f"\n## {tag[1:]}\n"
    require(marker in text, f"CHANGELOG.md has no section for {tag[1:]}")
    section = text.split(marker, 1)[1].split("\n## ", 1)[0].strip()
    require(section, f"CHANGELOG.md has empty notes for {tag[1:]}")
    base = f"https://github.com/{REPOSITORY}/releases/download/{tag}"
    companion = f"runtime-source-and-notices-{tag}.tar.gz"
    return (
        f"{section}\n\nOptional runtime source, build material and third-party notices: "
        f"[{companion}]({base}/{companion}). "
        f"The unchanged archive retains its original {SOURCE_TAG} directory provenance.\n\n"
        "Intel macOS WebRTC [wheel sources, notices and build provenance]"
        f"({base}/webrtc-intel-source-and-notices.tar.gz).\n"
    )


def fingerprint(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size > 0,
            f"Missing or invalid candidate file: {path.name}")
    digest, size = hashlib.sha256(), 0
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            size += len(block)
            digest.update(block)
    return {"size": size, "sha256": digest.hexdigest()}


def candidate_identity(tag, commit, run, attempt):
    return dict(schema=1, repository=REPOSITORY, tag=tag, commit=commit,
                run_id=positive_id(run), run_attempt=positive_id(attempt))


def verify_candidate(directory, identity):
    manifest_path = directory / MANIFEST
    require(manifest_path.is_file() and not manifest_path.is_symlink(), "Candidate manifest missing")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    require(manifest.keys() == identity.keys() | {"files"} and
            all(manifest[key] == value for key, value in identity.items()),
            "Candidate manifest does not match the selected release and qualification attempt")
    tag = identity["tag"]
    pins = pinned_assets(tag)
    names = {path.name for path in package_paths(tag)} | pins.keys() | {NOTES, "manifest.json"}
    records = manifest["files"]
    require(records.keys() == names and {path.name for path in directory.iterdir()} == names | {MANIFEST},
            "Candidate has missing or unexpected files")
    for name in sorted(names):
        require(records[name].keys() == {"size", "sha256"} and
                type(records[name]["size"]) is int and records[name]["size"] > 0 and
                re.fullmatch(r"[a-f0-9]{64}", records[name]["sha256"]),
                f"Invalid manifest entry for {name}")
        require(name not in pins or records[name] == pins[name], f"Candidate changes pinned bytes: {name}")
        require(verify(directory / name, records[name]), f"Candidate size or digest mismatch: {name}")
    require((directory / NOTES).read_text(encoding="utf-8") == notes(tag),
            "Candidate notes differ from the qualified changelog")
    return {name: records[name] for name in names - {NOTES}} | {MANIFEST: fingerprint(manifest_path)}


def seal(directory, identity):
    tag = identity["tag"]
    for path in package_paths(tag):
        source = ROOT / "dist" / path
        require(source.is_file() and not source.is_symlink(), f"Missing tested package: {path}")
        shutil.copyfile(source, directory / path.name)
    (directory / NOTES).write_text(notes(tag), encoding="utf-8")
    files = {path.name: fingerprint(path) for path in sorted(directory.iterdir())}
    (directory / MANIFEST).write_text(
        json.dumps({**identity, "files": files}, indent=2, sort_keys=True) + "\n", encoding="utf-8",
    )
    verify_candidate(directory, identity)


def select_artifact(commit, run_id, current_run, current_attempt, *, tag_push):
    run_id = positive_id(run_id)
    if tag_push:
        require(run_id == positive_id(current_run), "Tag releases must use their own qualification")
        # This run is still in progress; the caller's dependency on
        # qualify-tag success is the verdict. The artifact is attempt-scoped.
        attempt = positive_id(current_attempt)
    else:
        run = api(f"actions/runs/{run_id}")
        workflow = api(f"actions/workflows/{QUALIFY}")
        require(run["id"] == run_id and run["workflow_id"] == workflow["id"] and
                run["path"] == f".github/workflows/{QUALIFY}" and
                run["repository"]["full_name"] == REPOSITORY and
                run["head_repository"]["full_name"] == REPOSITORY and
                run["event"] == "workflow_dispatch" and run["head_branch"] == "main" and
                run["head_sha"] == commit and run["status"] == "completed" and
                run["conclusion"] == "success",
                "Not a successful upstream main qualification run for the release commit")
        attempt = positive_id(run["run_attempt"])
    name = f"release-candidate-{attempt}"
    listing = api(f"actions/runs/{run_id}/artifacts?name={name}")
    matches = listing["artifacts"]
    require(listing["total_count"] == len(matches) == 1 and matches[0]["name"] == name and
            matches[0]["expired"] is False and re.fullmatch(r"sha256:[a-f0-9]{64}", matches[0]["digest"] or ""),
            "Qualified artifact is missing, expired or unsealed; run full qualification again")
    artifact = matches[0]
    require(artifact["workflow_run"]["id"] == run_id and artifact["workflow_run"]["head_sha"] == commit,
            "Artifact does not belong to the selected run and commit")
    return positive_id(artifact["id"]), attempt


def verify_draft(release, assets):
    require(release["draft"] is True, "Refusing to replace assets on a published release")
    release_id = positive_id(release["id"])
    stored = api(f"releases/{release_id}/assets?per_page=100")
    require(len(stored) == len(assets) and {record["name"] for record in stored} == assets.keys(),
            "Draft has missing or extra assets; inspect it before removing and retrying")
    for record in stored:
        asset = assets[record["name"]]
        require(record["state"] == "uploaded" and record["size"] == asset["size"] and
                record["digest"] == "sha256:" + asset["sha256"],
                f"Draft asset digest or size mismatch: {record['name']}")


def promote(directory, identity):
    tag, commit = identity["tag"], identity["commit"]
    assets = verify_candidate(directory, identity)
    tagged = check_source(tag, commit)
    pages = api("releases?per_page=100", "--paginate", "--slurp")
    existing = [release for page in pages for release in page if release["tag_name"] == tag]
    require(len(existing) <= 1, "Multiple releases match this tag; inspect them before retrying")
    if existing:
        verify_draft(existing[0], assets)
        require(tagged == commit, "Existing draft has no verified version tag")
        print(f"Existing draft for {tag} already matches; nothing changed.")
        return
    if tagged is None:
        # GITHUB_TOKEN writes do not trigger another tag-push workflow.
        api("git/refs", "-X", "POST", "-f", f"ref=refs/tags/{tag}", "-f", f"sha={commit}")
    check_source(tag, commit)
    subprocess.run(
        ["gh", "release", "create", tag, *(str(directory / name) for name in sorted(assets)),
         "--repo", REPOSITORY, "--draft", "--verify-tag", "--title", f"Moonraker Print Follower {tag}",
         "--notes-file", str(directory / NOTES)],
        check=True,
    )
    drafts = api("releases?per_page=100", "--paginate", "--slurp")
    created = [release for page in drafts for release in page if release["tag_name"] == tag]
    require(len(created) == 1, f"Could not uniquely identify the new draft for {tag}")
    verify_draft(created[0], assets)
    print(f"Verified all {len(assets)} uploaded assets on the {tag} draft.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check-source", "select", "seal", "promote"):
        command = commands.add_parser(name)
        if name in ("seal", "promote"):
            command.add_argument("directory", type=Path)
    args = parser.parse_args()
    tag = os.environ["RELEASE_TAG"]
    tag_push = os.environ["GITHUB_EVENT_NAME"] == "push"
    # HEAD is the peeled commit even for annotated version tags.
    commit = git("rev-parse", "HEAD") if tag_push else os.environ["RELEASE_COMMIT"]
    current_run, current_attempt = os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"]
    if args.command == "check-source":
        check_source(tag, commit)
    elif args.command == "select":
        check_source(tag, commit)
        artifact, attempt = select_artifact(commit, os.environ["QUALIFICATION_RUN"], current_run,
                                            current_attempt, tag_push=tag_push)
        with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
            print(f"artifact={artifact}\nattempt={attempt}", file=output)
    elif args.command == "seal":
        seal(args.directory, candidate_identity(tag, commit, current_run, current_attempt))
    else:
        promote(args.directory, candidate_identity(tag, commit, os.environ["QUALIFICATION_RUN"],
                                                   os.environ["QUALIFICATION_ATTEMPT"]))


if __name__ == "__main__":
    main()
