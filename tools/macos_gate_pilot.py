# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
"""Compare one macOS job per gate unit with fewer, serial shards."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

from tools.gate_summary import render
from tools.gate_units import load
# Balance baseline job execution time, not the interval spent waiting for
# a runner. Keep the two-boot unit and the other Cura version by themselves.
GROUPED = (
    ("group-configure", "group-printing"),
    ("group-visual", "group-webcams", "group-settings"),
    ("group-probe", "group-files", "group-console", "group-stress"),
    ("group-motion", "group-preview", "group-temperatures"),
    ("smoke-primary", "group-status", "group-connection"),
    ("smoke-secondary",),
    ("firstinstall",),
)


def matrix(inventory, layout):
    groups = GROUPED if layout == "grouped" else [(name,) for name in inventory]
    if Counter(name for group in groups for name in group) != Counter(inventory.keys()):
        raise ValueError("macOS pilot must run every gate unit exactly once")
    return {"include": [
        {"shard": str(index), "units": " ".join(group)}
        for index, group in enumerate(groups, 1)
    ]}


def archive_profile(home, work):
    # Use Cura's real macOS home paths (also what the native harness seeds)
    # rather than depending on whether the app observes a HOME override.
    for directory, snapshot in (("Application Support", "old-profile"), ("Caches", "old-cache")):
        existing = home / "Library" / directory / "cura"
        if existing.exists() or existing.is_symlink():
            shutil.move(str(existing), work / snapshot)


def run_phase(argv, env, budget, groups):
    child = subprocess.Popen(argv, env=env, start_new_session=True)
    groups.append(child.pid)
    try:
        return child.wait(timeout=budget * 60)
    except subprocess.TimeoutExpired:
        print(f"timed out after {budget} minutes: {' '.join(argv)}", flush=True)
        child.kill()
        child.wait()
        return 124


def run_unit(name, spec, work_root, gallery_root):
    work, gallery = work_root / name, gallery_root / name
    work.mkdir(parents=True)
    gallery.mkdir(parents=True)
    env = dict(os.environ, MPF_WORK_DIR=str(work), RUN_DIR_NAME=str(gallery),
               HARNESS_RUN_DIR=str(gallery))
    group = [spec["group"]] if spec.get("group") else []
    groups = []
    started = time.monotonic()
    stage = "fresh profile"
    rc = 1
    try:
        archive_profile(Path.home(), work)
        stage = "native setup"
        rc = run_phase(
            ["bash", "tools/native_harness.sh", "macos", spec["cura"], *(group or [spec["mode"]])],
            env, 30, groups,
        )
        if not rc:
            stage = "scenario"
            rc = run_phase(["bash", "tools/run_gate_macos.sh", spec["mode"], *group],
                           env, spec["budget"], groups)
    except OSError as error:
        print(f"{name}: {stage}: {error}", file=sys.stderr)
        rc = 1
    finally:
        # The simulator and first Cura boot intentionally outlive setup.
        # Stop only the process groups started by this unit, before
        # touching the next profile. Firstinstall (which spawns its second
        # boot in another session) is a singleton in both layouts.
        for pgid in reversed(groups):
            try:
                os.killpg(pgid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        elapsed = time.monotonic() - started
        diagnostic = subprocess.run(
            ["bash", "-c", 'if [ -f "$MPF_WORK_DIR/harness_env.sh" ]; then '
             '. "$MPF_WORK_DIR/harness_env.sh"; fi; '
             'python tools/collect_native_diagnostics.py --output "$RUN_DIR_NAME/native-diagnostics"'],
            env=env, check=False,
        )
        if diagnostic.returncode and not rc:
            stage, rc = "diagnostics", diagnostic.returncode
        verdict = {"unit": name, "exit_code": rc, "stage": stage, "seconds": elapsed}
        (gallery / "verdict.json").write_text(json.dumps(verdict) + "\n", encoding="utf-8")
        summary = Path(os.environ["GITHUB_STEP_SUMMARY"])
        with summary.open("a", encoding="utf-8") as out:
            status = "PASS" if rc == 0 else f"FAIL ({stage}, exit {rc})"
            out.write(f"## {name}: {status} in {elapsed:.1f}s\n\n")
            out.write(render(gallery, f"macOS pilot: {name}"))
            if spec["mode"] == "firstinstall":
                out.write(render(gallery / "boot2", "macOS pilot: firstinstall repeat boot"))
    return rc


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("matrix")
    plan.add_argument("layout", choices=("baseline", "grouped"))
    execute = commands.add_parser("run")
    execute.add_argument("--work", required=True, type=Path)
    execute.add_argument("--gallery", required=True, type=Path)
    execute.add_argument("units", nargs="+")
    args = parser.parse_args()
    inventory = load()
    if args.command == "matrix":
        print(json.dumps(matrix(inventory, args.layout)))
        return 0
    if sys.platform != "darwin" or os.environ.get("RUNNER_ENVIRONMENT") != "github-hosted":
        parser.error("the pilot modifies Cura and may only run on a disposable hosted macOS runner")
    if any(unit not in inventory for unit in args.units):
        parser.error("unknown gate unit")
    if not any(tuple(args.units) == units for units in GROUPED) and len(args.units) != 1:
        parser.error("invalid pilot shard")
    failures = [run_unit(unit, inventory[unit], args.work, args.gallery) for unit in args.units]
    return 1 if any(failures) else 0


if __name__ == "__main__":
    raise SystemExit(main())
