#!/usr/bin/env python3
# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
#
# Selected release and Git history (newest first):
# 2026-12-19 — 6.0.2: Share direct pins and lock the approved Intel build only for Intel Cura.
# 2026-12-18 — 6.0.2: Generate the pinned WebRTC wheel matrix.
"""Resolve pinned binary wheels for the supported Cura runtimes.

Review the manifest and run the optional loopback tests when updating pins.
This release-maintenance tool is never run by Cura.
"""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from mpf.monitor.camera.WebRtcWheels import INTEL_TARGETS, intel_asset, intel_release  # noqa: E402

PLATFORMS = {
    "macos-arm64": ["macosx_13_0_arm64", "macosx_11_0_arm64",
                    "macosx_13_0_universal2", "macosx_11_0_universal2", "macosx_10_9_universal2"],
    "macos-x86_64": ["macosx_13_0_x86_64", "macosx_12_0_x86_64",
                     "macosx_11_0_x86_64", "macosx_10_9_x86_64", "macosx_10_9_universal2"],
    "windows-amd64": ["win_amd64"],
}
for architecture in ("x86_64", "aarch64"):
    PLATFORMS["linux-" + architecture] = [
        f"manylinux_2_28_{architecture}", f"manylinux_2_27_{architecture}",
        f"manylinux_2_17_{architecture}", f"manylinux2014_{architecture}",
    ]

def resolve_target(arguments):
    name, platforms, version, directory, intel_path, intel_pin = arguments
    target = f"{name}-{version}"
    report = Path(directory) / (target + ".json")
    command = [
        sys.executable, "-m", "pip", "install", "--dry-run", "--ignore-installed",
        "--only-binary=:all:", "--python-version", version, "--implementation", "cp",
        "--abi", "cp" + version.replace(".", ""), "--index-url", "https://pypi.org/simple",
        "--report", str(report), "-r", str(ROOT / "tools/webrtc-test-requirements.txt"),
    ]
    if target in INTEL_TARGETS:
        command.append(str(intel_path))
    # pip evaluates environment markers using the host interpreter.
    if version == "3.10":
        command.append("async-timeout==5.0.1")
    for platform in platforms:
        command.extend(("--platform", platform))
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if result.returncode:
        raise ValueError(f"Unable to resolve {target}:\n{result.stdout}")
    entries = json.loads(report.read_text(encoding="utf-8"))["install"]
    wheels = []
    for entry in entries:
        download = entry["download_info"]
        url, digest = download["url"], download["archive_info"]["hashes"]["sha256"]
        if url == intel_path.as_uri() and target in INTEL_TARGETS and digest == intel_pin["sha256"]:
            url = intel_pin["url"]
        elif urlsplit(url).scheme != "https" or urlsplit(url).netloc != "files.pythonhosted.org":
            raise ValueError(f"Unexpected wheel source for {target}: {url}")
        wheels.append((url, digest))
    if target in INTEL_TARGETS and (intel_pin["url"], intel_pin["sha256"]) not in wheels:
        raise ValueError(f"{target} did not select the pinned Intel wheel")
    return target, sorted(wheels)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--intel-wheel", required=True, type=Path)
    args = parser.parse_args()
    intel_path = args.intel_wheel.resolve(strict=True)
    intel_pin = intel_asset(intel_release(), "wheel")
    if intel_path.name != intel_pin["name"] or intel_path.stat().st_size != intel_pin["size"] \
            or hashlib.sha256(intel_path.read_bytes()).hexdigest() != intel_pin["sha256"]:
        parser.error("Intel wheel does not match the approved release pin")
    with tempfile.TemporaryDirectory(prefix="mpf-webrtc-manifest-") as directory:
        targets = [(name, platforms, version, directory, intel_path, intel_pin)
                   for name, platforms in PLATFORMS.items()
                   for version in ("3.10", "3.11", "3.12")]
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            results = dict(pool.map(resolve_target, targets))
    wheels = sorted({wheel for target in results.values() for wheel in target})
    manifest = {"wheels": wheels,
                "targets": {name: [wheels.index(wheel) for wheel in target]
                            for name, target in results.items()}}
    output = ROOT / "mpf/monitor/camera/webrtc-wheels.json"
    output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
