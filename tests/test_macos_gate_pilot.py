# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import gate_units, macos_gate_pilot as pilot


class MacOSGatePilot(unittest.TestCase):
    @unittest.skipUnless(os.name == "posix" and shutil.which("bash") and shutil.which("python3"),
                         "macOS runner requires a POSIX host with bash and python3")
    def test_shared_macos_runner_preserves_exit_and_requires_a_gallery(self):
        script = Path(__file__).resolve().parents[1] / "tools/run_gate_macos.sh"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "harness_env.sh").write_text('export HARNESS_RUN_DIR="$MPF_WORK_DIR"\n',
                                                encoding="utf-8")
            runner = root / "tests/harness/runner.py"
            runner.parent.mkdir(parents=True)
            runner.write_text(
                'import os, sys\nfrom pathlib import Path\n'
                'assert sys.argv[1:] == ["suite", "preview"]\n'
                'if os.environ["EXIT_CODE"] != "0": Path("index.html").write_text("gallery")\n'
                'sys.exit(int(os.environ["EXIT_CODE"]))\n',
                encoding="utf-8",
            )
            for process_code, wrapper_code in ((0, 1), (17, 17)):
                with self.subTest(process_code=process_code):
                    result = subprocess.run(
                        ["bash", str(script), "suite", "preview"], cwd=root, timeout=10,
                        env=dict(os.environ, MPF_WORK_DIR=str(root), EXIT_CODE=str(process_code)),
                        capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, wrapper_code, result.stdout + result.stderr)
                    if not process_code:
                        self.assertIn("EVIDENCE MISSING", result.stdout)

    def test_diagnostic_defaults_match_required_units_and_allow_explicit_overrides(self):
        inventory = gate_units.load()
        for unit, spec in inventory.items():
            with self.subTest(unit=unit):
                self.assertEqual(gate_units.select(unit), {unit: spec})
                self.assertEqual(gate_units.select(unit, diagnostic=True), {unit: spec})
        self.assertEqual(gate_units.select("group-preview", diagnostic=True, group="b12")[
            "group-preview"]["group"], "b12")
        self.assertNotIn("group", gate_units.select(
            "group-preview", diagnostic=True, mode="migration")["group-preview"])
        with self.assertRaises(ValueError):
            gate_units.select("../untrusted", diagnostic=True)

    def test_both_layouts_cover_the_same_units_and_keep_two_boots_isolated(self):
        inventory = gate_units.load()
        baseline = pilot.matrix(inventory, "baseline")["include"]
        grouped = pilot.matrix(inventory, "grouped")["include"]
        self.assertEqual(len(baseline), 17)
        self.assertLess(len(grouped), len(baseline))
        self.assertCountEqual([unit for shard in grouped for unit in shard["units"].split()],
                              [shard["units"] for shard in baseline])
        self.assertIn("firstinstall", [shard["units"] for shard in grouped])
        self.assertIn("smoke-secondary", [shard["units"] for shard in grouped])

    def test_archive_profile_removes_previous_cura_state_but_not_other_software(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            profile = home / "Library/Application Support/cura/5.14"
            cache = home / "Library/Caches/cura"
            other = cache.with_name("other")
            for path in (profile, cache, other):
                path.mkdir(parents=True)
                (path / "state").write_text("prior unit", encoding="utf-8")
            work = root / "work"
            work.mkdir()
            pilot.archive_profile(home, work)
            self.assertFalse(profile.exists())
            self.assertFalse(cache.exists())
            self.assertTrue((work / "old-profile/5.14/state").exists())
            self.assertTrue((work / "old-cache/state").exists())
            self.assertTrue((other / "state").exists())

    def test_setup_failure_and_scenario_failure_get_distinct_verdicts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inventory = gate_units.load()
            with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(root / "summary")}), \
                    patch.object(pilot, "archive_profile"), patch.object(
                        pilot, "run_phase", side_effect=(124, 0, 1)) as run, \
                    patch.object(pilot.subprocess, "run"):
                for name, expected in (("group-connection", 124), ("firstinstall", 1)):
                    self.assertEqual(pilot.run_unit(name, inventory[name], root / "work", root / "gallery"),
                                     expected)
            first = json.loads((root / "gallery/firstinstall/verdict.json").read_text(encoding="utf-8"))
            second = json.loads((root / "gallery/group-connection/verdict.json").read_text(encoding="utf-8"))
            self.assertEqual((first["stage"], first["exit_code"]), ("scenario", 1))
            self.assertEqual((second["stage"], second["exit_code"]), ("native setup", 124))
            self.assertIn("firstinstall repeat boot", (root / "summary").read_text(encoding="utf-8"))
            argv, env, budget, _ = run.call_args.args
            self.assertEqual(argv[-1:], ["firstinstall"])
            self.assertEqual(budget, 10)
            self.assertEqual(env["MPF_WORK_DIR"], str(root / "work/firstinstall"))
