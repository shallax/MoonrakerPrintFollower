# SPDX-License-Identifier: GPL-3.0-only
"""The release pins for the downstream Intel macOS WebRTC wheel."""
import json
from pathlib import Path

from ...resources.RuntimeMirror import release_asset_url


INTEL_TARGETS = frozenset(f"macos-x86_64-{version}" for version in ("3.10", "3.11", "3.12"))


def intel_release():
    return json.loads(Path(__file__).with_name("webrtc-intel-release.json").read_text(encoding="utf-8"))


def intel_asset(release, kind):
    pin = release[kind]
    return {**pin, "url": release_asset_url(release["tag"], pin["name"])}
