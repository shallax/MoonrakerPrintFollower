# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
#
# Selected release and Git history (newest first):
# 2026-12-18 — 6.0.2: Check pinned installation and dependency recovery.
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import zipfile

QT_AVAILABLE = importlib.util.find_spec("PyQt6") is not None
if QT_AVAILABLE:
    from mpf.monitor.camera import WebRtcRuntime as runtime


def wheel_bytes(name="example/__init__.py"):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        archive.writestr(name, "VALUE = 1\n")
    return data.getvalue()


@unittest.skipUnless(QT_AVAILABLE, "Qt runtime required")
class WebRtcRuntimeTests(unittest.TestCase):
    def test_failed_external_import_offers_private_setup(self):
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(runtime, "host_target", return_value="test"), \
                patch.object(runtime, "wheel_set", return_value=[]), \
                patch.object(runtime.importlib.util, "find_spec", return_value=object()):
            service = runtime.WebRtcRuntime(directory)
            self.assertTrue(service.ready)
            service.import_failed()
            self.assertFalse(service.ready)
            self.assertTrue(service.available)
            service._activate(Path(directory))
            self.addCleanup(lambda: runtime.sys.path.remove(str(Path(directory).resolve())))
            service.import_failed()
            self.assertFalse(service.available)
            self.assertIn("Restart Cura", service.status)

    def test_all_supported_targets_have_pinned_wheels(self):
        manifest = json.loads(runtime._MANIFEST.read_text())
        self.assertEqual(len(manifest["targets"]), 15)
        for target in manifest["targets"]:
            wheels = runtime.wheel_set(target)
            self.assertGreater(len(wheels), 15)
            for url, digest in wheels:
                self.assertTrue(url.startswith("https://files.pythonhosted.org/"))
                self.assertEqual(len(digest), 64)

    def test_install_verifies_and_reuses_wheels(self):
        data = wheel_bytes()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"wheels": [
                ["https://files.pythonhosted.org/example.whl", hashlib.sha256(data).hexdigest()]
            ], "targets": {"test": [0]}}))
            progress = []
            with patch.object(runtime, "_MANIFEST", manifest), \
                    patch.object(runtime, "urlopen", return_value=io.BytesIO(data)) as download:
                installed = runtime.install_wheels(root / "assets", "test", threading.Event(),
                                                   lambda n, total: progress.append((n, total)))
                self.assertTrue((installed / "example" / "__init__.py").is_file())
                self.assertTrue((installed / ".complete").is_file())
                self.assertEqual(progress, [(1, 1)])
                self.assertEqual(runtime.install_wheels(root / "assets", "test", threading.Event(),
                                                        lambda *_: None), installed)
                self.assertEqual(download.call_count, 1)

    def test_bad_checksum_leaves_no_install(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({"wheels": [
                ["https://files.pythonhosted.org/example.whl", "0" * 64]
            ], "targets": {"test": [0]}}))
            with patch.object(runtime, "_MANIFEST", manifest), \
                    patch.object(runtime, "urlopen", return_value=io.BytesIO(wheel_bytes())):
                with self.assertRaisesRegex(ValueError, "checksum"):
                    runtime.install_wheels(root / "assets", "test", threading.Event(), lambda *_: None)
            self.assertEqual(list((root / "assets").iterdir()), [])

    def test_rejects_unsafe_wheel_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, "path"):
                runtime._unpack_wheel(io.BytesIO(wheel_bytes("../outside")), Path(directory))
