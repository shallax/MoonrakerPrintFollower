# SPDX-License-Identifier: GPL-3.0-only
"""Stage the byte-pinned Intel wheel and its source/notice companion."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.error import HTTPError


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mpf.monitor.camera.WebRtcWheels import intel_asset, intel_release  # noqa: E402
from tools.stage_runtime_mirror import stage, verify  # noqa: E402


REPOSITORY = "shallax/MoonrakerPrintFollower"
WORKFLOW = ".github/workflows/webrtc-intel.yml"


def intel_assets(release):
    return [intel_asset(release, kind) for kind in ("wheel", "companion")]


def fetch_build(release, directory):
    run_id = str(release["build_run"])
    output = subprocess.check_output(
        ["gh", "api", f"repos/{REPOSITORY}/actions/runs/{run_id}"], text=True,
    )
    run = json.loads(output)
    if run["head_sha"] != release["build_sha"] or run["path"] != WORKFLOW \
            or run["head_repository"]["full_name"] != REPOSITORY \
            or run["event"] not in ("push", "workflow_dispatch") or run["conclusion"] != "success":
        raise ValueError("The pinned build is not successful native Intel workflow output.")
    subprocess.run(
        ["gh", "run", "download", run_id, "--repo", REPOSITORY,
         "--name", "webrtc-intel-release", "--dir", str(directory)], check=True,
    )


def stage_intel(directory, release):
    assets = intel_assets(release)
    for asset in assets:
        try:
            stage(directory, asset)
        except HTTPError as error:
            if error.code != 404:
                raise
            break
    else:
        return
    # Before the first publication the release URLs do not exist. Reject
    # mismatched bytes from either source rather than trying another source.
    with tempfile.TemporaryDirectory(prefix="mpf-intel-artifact-", dir=directory) as build:
        build = Path(build)
        fetch_build(release, build)
        if not all(verify(build / asset["name"], asset) for asset in assets):
            raise ValueError("Intel build assets do not match the reviewed release pins.")
        for asset in assets:
            (build / asset["name"]).replace(directory / asset["name"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    directory = args.directory.resolve()
    if directory == ROOT or ROOT in directory.parents:
        parser.error("stage outside the repository so binaries cannot enter Git history")
    directory.mkdir(parents=True, exist_ok=True)
    release = intel_release()
    if not args.verify_only:
        stage_intel(directory, release)
    for asset in intel_assets(release):
        if not verify(directory / asset["name"], asset):
            raise ValueError(f"Unverified Intel WebRTC release asset: {asset['name']}")


if __name__ == "__main__":
    main()
