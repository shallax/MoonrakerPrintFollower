# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"


class TestReporting(unittest.TestCase):
    def run_sample(self, modules, *args):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "tools").mkdir()
            for name in ("run_some.py", "unittest_junit.py"):
                shutil.copyfile(TOOLS / name, root / "tools" / name)
            for path, source in modules.items():
                destination = root / "tests" / path
                destination.parent.mkdir(exist_ok=True, parents=True)
                destination.write_text(textwrap.dedent(source), encoding="utf-8")
            # Real tests may run inside a coverage worker or a different checkout.
            env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
            env.update(TMPDIR=directory, PYTHONPATH=str(root / "tests/harness"))
            result = subprocess.run(
                [sys.executable, "tools/run_some.py", "--discover", "--report-dir", "reports",
                 "--jobs", "2", "--shards", "1", *args],
                cwd=root, env=env, capture_output=True, text=True, timeout=30,
            )
            suite = ET.parse(root / "reports/tests.junit.xml").find("testsuite")
            timings = json.loads((root / "reports/test-module-timings.json").read_text(encoding="utf-8"))
            return result, suite, timings

    def test_recursive_modules_run_once_in_isolated_workers(self):
        source = """
            import os
            import unittest
            from pathlib import Path

            class Sample(unittest.TestCase):
                def test_run(self):
                    self.assertEqual(os.environ["QT_QPA_PLATFORM"], "offscreen")
                    self.assertEqual(os.environ["PYTHONFAULTHANDLER"], "1")
                    with Path(__file__).with_suffix(".ran").open("x"):
                        pass
                    with Path(f"worker-{os.getpid()}").open("x"):
                        pass
        """
        result, suite, timings = self.run_sample({
            "test_sample.py": source,
            "harness/test_sample.py": source,
        })
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(suite.get("tests"), "2")
        self.assertEqual({node.get("classname") for node in suite.findall("testcase")}, {
            "tests.test_sample.Sample", "tests.harness.test_sample.Sample",
        })
        self.assertEqual({record["module"] for record in timings["modules"]},
                         {"tests.test_sample", "tests.harness.test_sample"})
        for record in timings["modules"]:
            self.assertEqual(record["expected"], record["ran"])
            self.assertEqual(record["exit_code"], 0)
            self.assertGreater(record["seconds"], 0)

    def test_failures_skips_import_errors_and_dead_workers_stay_visible(self):
        result, suite, timings = self.run_sample({
            "test_verdicts.py": """
                import unittest

                class Sample(unittest.TestCase):
                    def test_failure(self):
                        with self.subTest(value="sample"):
                            self.fail("invalid XML: \\x00")

                    @unittest.skip("unavailable")
                    def test_skip(self):
                        pass

                    @unittest.expectedFailure
                    def test_unexpected_success(self):
                        pass

                class ClassSkip(unittest.TestCase):
                    @classmethod
                    def setUpClass(cls):
                        raise unittest.SkipTest("class unavailable")

                    def test_skip(self):
                        pass
            """,
            "test_import_error.py": "import nonexistent_mpf_test_fixture",
            "test_worker_exit.py": "import os; os._exit(17)",
            "test_empty.py": "pass",
        })
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(suite.get("failures"), "2")
        self.assertEqual(suite.get("errors"), "4")
        self.assertEqual(suite.get("skipped"), "2")
        self.assertIn("sample", suite.find(".//failure").text)
        self.assertIn("unavailable", {node.get("message") for node in suite.findall(".//skipped")})
        self.assertIsNotNone(suite.find("testcase[@classname='tests.test_verdicts.ClassSkip'][@name='setUpClass']"))
        self.assertEqual([record["exit_code"] for record in timings["modules"]], [1, 1, 1, 17])
        self.assertIn("test_worker_exit", result.stdout)
        self.assertIn("FAIL", result.stdout)
