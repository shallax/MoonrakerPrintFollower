#!/usr/bin/env bash
# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
set -euo pipefail

# shellcheck source=/dev/null
. "$MPF_WORK_DIR/harness_env.sh"
# Keep the runner unbuffered for timeouts, and require its gallery even
# when a seemingly successful invocation wrote no evidence.
rc=0
python3 -u tests/harness/runner.py "$@" || rc=$?
test -s "$HARNESS_RUN_DIR/index.html" ||
    { echo "EVIDENCE MISSING - no gallery at $HARNESS_RUN_DIR"; exit 1; }
exit "$rc"
