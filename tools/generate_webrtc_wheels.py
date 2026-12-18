#!/usr/bin/env python3
# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
#
# Selected release and Git history (newest first):
# 2026-12-18 — 6.0.2: Generate the pinned WebRTC wheel matrix.
"""Resolve pinned binary wheels for the supported Cura runtimes.

Review the manifest and run the optional loopback tests when updating pins.
This release-maintenance tool is never run by Cura.
"""
import concurrent.futures
import json
from pathlib import Path
import subprocess
import sys
import tempfile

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

# This OpenSSL / cryptography pair passed the local media loopback test.
PINS = ["aiortc==1.14.0", "aiohttp==3.13.3", "pyopenssl==25.3.0", "cryptography==46.0.3"]


def resolve_target(arguments):
    name, platforms, version, directory = arguments
    report = Path(directory) / (name + "-" + version + ".json")
    command = [
        sys.executable, "-m", "pip", "install", "--dry-run", "--ignore-installed",
        "--only-binary=:all:", "--python-version", version, "--implementation", "cp",
        "--abi", "cp" + version.replace(".", ""), "--index-url", "https://pypi.org/simple",
        "--report", str(report), *PINS,
    ]
    # pip evaluates environment markers using the host interpreter.
    if version == "3.10":
        command.append("async-timeout==5.0.1")
    for platform in platforms:
        command.extend(("--platform", platform))
    subprocess.run(command, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    entries = json.loads(report.read_text(encoding="utf-8"))["install"]
    wheels = []
    for entry in entries:
        download = entry["download_info"]
        wheels.append((download["url"], download["archive_info"]["hashes"]["sha256"]))
    return name + "-" + version, sorted(wheels)


def main():
    with tempfile.TemporaryDirectory(prefix="mpf-webrtc-manifest-") as directory:
        targets = [(name, platforms, version, directory)
                   for name, platforms in PLATFORMS.items()
                   for version in ("3.10", "3.11", "3.12")]
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            results = dict(pool.map(resolve_target, targets))
    wheels = sorted({wheel for target in results.values() for wheel in target})
    manifest = {"wheels": wheels,
                "targets": {name: [wheels.index(wheel) for wheel in target]
                            for name, target in results.items()}}
    output = Path(__file__).resolve().parents[1] / "mpf/monitor/camera/webrtc-wheels.json"
    output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
