# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
# Licensed under GNU GPLv3 (version 3 only); see LICENSE.
#
# Selected release and Git history (newest first):
# 2026-12-18 — 6.0.2: Share verified CA trust between wheel downloads and secure signaling.

"""Verified TLS trust for WebRTC in frozen Cura."""
import ssl


def verified_tls_context():
    """Keep default trust and add the CA bundle shipped with frozen Cura."""
    context = ssl.create_default_context()
    try:
        import certifi
    except ImportError:
        return context
    context.load_verify_locations(cafile=certifi.where())
    return context
