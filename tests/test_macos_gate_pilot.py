# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import macos_gate_pilot as pilot


class MacOSGatePilot(unittest.TestCase):
    def test_both_layouts_cover_the_same_units_and_keep_two_boots_isolated(self):
        inventory = json.loads(pilot.INVENTORY.read_text(encoding="utf-8"))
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
            inventory = json.loads(pilot.INVENTORY.read_text(encoding="utf-8"))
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
            argv, env, budget, _ = run.call_args.args
            self.assertEqual(argv[-1:], ["firstinstall"])
            self.assertEqual(budget, 10)
            self.assertEqual(env["MPF_WORK_DIR"], str(root / "work/firstinstall"))
