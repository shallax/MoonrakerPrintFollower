# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
#
# Selected release and Git history (newest first):
# 2026-12-18 — 6.0.2: Check the canonical import path on hosts with aliased temp directories.
# 2026-12-18 — 6.0.2: Check pinned installation, cancellation and dependency recovery.
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
import zipfile

QT_AVAILABLE = importlib.util.find_spec("PyQt6") is not None
if QT_AVAILABLE:
    from PyQt6.QtCore import QCoreApplication
    from mpf.monitor.camera import WebRtcRuntime as runtime
    PRODUCTION_MANIFEST = runtime._MANIFEST


def wheel_bytes(*members):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for member in members or ("example/__init__.py",):
            archive.writestr(member, "VALUE = 1\n")
    return data.getvalue()


@unittest.skipUnless(QT_AVAILABLE, "Qt runtime required")
class WebRtcRuntimeTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.manifest = self.root / "manifest.json"
        self.start_patch(runtime, "_MANIFEST", self.manifest)

    def start_patch(self, obj, name, *args, **kwargs):
        patcher = patch.object(obj, name, *args, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def write_manifest(self, data, url="https://files.pythonhosted.org/example.whl"):
        self.manifest.write_text(json.dumps({
            "wheels": [[url, hashlib.sha256(data).hexdigest()]], "targets": {"test": [0]},
        }))

    def test_platform_and_abi_qualification(self):
        for os_name, machine, mac, libc, expected in (
                ("darwin", "arm64", "13.1", ("", ""), "macos-arm64"),
                ("darwin", "x86_64", "12.6", ("", ""), None),
                ("linux", "aarch64", "", ("glibc", "2.28"), "linux-aarch64"),
                ("linux", "x86_64", "", ("glibc", "unparseable"), None),
                ("linux", "x86_64", "", ("musl", "1.2"), None),
                ("win32", "AMD64", "", ("", ""), "windows-amd64"),
                ("win32", "ARM64", "", ("", ""), ""),
                ("freebsd", "x86_64", "", ("", ""), "")):
            with self.subTest(os=os_name, machine=machine, version=mac or libc), \
                    patch.object(runtime.sys, "platform", os_name), \
                    patch.object(runtime.platform, "machine", return_value=machine), \
                    patch.object(runtime.platform, "mac_ver", return_value=(mac, (), "")), \
                    patch.object(runtime.platform, "libc_ver", return_value=libc):
                if expected is None:
                    with self.assertRaisesRegex(ValueError, "WebRTC setup needs"):
                        runtime.host_target()
                else:
                    version = runtime.sys.version_info
                    self.assertEqual(runtime.host_target(), f"{expected}-{version.major}.{version.minor}")

    def test_setup_publishes_worker_progress_and_activates_persisted_install(self):
        app = QCoreApplication.instance() or QCoreApplication([])
        data = wheel_bytes("example/", "example/__init__.py",
                           "example.data/purelib/extra.py", "example.data/scripts/ignored")
        self.write_manifest(data)
        self.start_patch(runtime, "host_target", return_value="test")
        self.start_patch(runtime.importlib.util, "find_spec", return_value=None)
        download = self.start_patch(runtime, "urlopen", return_value=io.BytesIO(data))
        spawn = self.start_patch(runtime.threading, "Thread")
        self.start_patch(runtime.sys, "path", runtime.sys.path.copy())
        service = runtime.WebRtcRuntime(self.root)
        states = []
        service.stateChanged.connect(lambda: states.append((service.busy, service.ready, service.status)))

        service.setup()
        service.setup()  # Busy consumers share the same installation.
        spawn.assert_called_once()
        spawn.return_value.start.assert_called_once_with()
        spawn.call_args.kwargs["target"]()
        app.processEvents()
        self.assertEqual(states, [
            (True, False, "Downloading WebRTC packages…"),
            (True, False, "Downloading WebRTC packages… 1/1"),
            (False, True, ""),
        ])
        installed = next(service.root.iterdir())
        self.assertTrue((installed / "extra.py").is_file())
        self.assertFalse((installed / "ignored").exists())
        self.assertEqual(runtime.sys.path[0], str(installed.resolve(strict=True)))
        self.assertTrue(runtime.WebRtcRuntime(self.root).ready)
        download.assert_called_once()

    def test_setup_reports_failure_and_close_ignores_later_worker_result(self):
        app = QCoreApplication.instance() or QCoreApplication([])
        self.write_manifest(wheel_bytes())
        self.start_patch(runtime, "host_target", return_value="test")
        self.start_patch(runtime.importlib.util, "find_spec", return_value=None)
        install = self.start_patch(runtime, "install_wheels", side_effect=OSError("disk full"))
        spawn = self.start_patch(runtime.threading, "Thread")
        service = runtime.WebRtcRuntime(self.root)
        self.assertFalse(service.ready)
        service.import_failed()  # No optional import had succeeded before setup.
        self.assertEqual(service.status, "")
        service.setup()
        spawn.call_args.kwargs["target"]()
        app.processEvents()
        self.assertFalse(service.busy)
        self.assertEqual(service.status, "WebRTC setup failed: disk full")

        service.close()
        self.assertTrue(install.call_args.args[2].is_set())
        service._send(("done", str(self.root)))
        app.processEvents()
        self.assertFalse(service.ready)
        service.setup()
        spawn.assert_called_once()

    def test_unsupported_target_is_not_offerable(self):
        self.write_manifest(wheel_bytes())
        self.start_patch(runtime, "host_target", return_value="unknown")
        service = runtime.WebRtcRuntime(self.root)
        self.assertFalse(service.available)
        self.assertIn("No WebRTC runtime", service.status)

    def test_cancel_during_download_leaves_no_partial_install(self):
        data = wheel_bytes()
        self.write_manifest(data)
        cancel = threading.Event()

        def read(_):
            cancel.set()
            return data

        response = io.BytesIO()
        with patch.object(runtime, "urlopen", return_value=response), patch.object(response, "read", side_effect=read):
            with self.assertRaisesRegex(InterruptedError, "cancelled"):
                runtime.install_wheels(self.root / "assets", "test", cancel, Mock())
        self.assertEqual(list((self.root / "assets").iterdir()), [])

    def test_unexpected_package_origin_is_rejected_without_downloading(self):
        self.write_manifest(wheel_bytes(), url="https://packages.invalid/example.whl")
        assets = self.root / "assets"
        with patch.object(runtime, "urlopen") as download, \
                self.assertRaisesRegex(ValueError, "Unexpected WebRTC package source"):
            runtime.install_wheels(assets, "test", threading.Event(), Mock())
        download.assert_not_called()
        self.assertEqual(list(assets.iterdir()), [])

    def test_install_reuses_a_concurrent_install_only_if_it_completed(self):
        data = wheel_bytes()
        self.write_manifest(data)
        assets = self.root / "assets"
        for complete in (False, True):
            def competing_install(stage, destination, complete=complete):
                if complete:
                    shutil.copytree(stage, destination)
                raise OSError("destination changed")

            with self.subTest(complete=complete), \
                    patch.object(runtime, "urlopen", return_value=io.BytesIO(data)), \
                    patch.object(runtime.os, "replace", side_effect=competing_install):
                if complete:
                    installed = runtime.install_wheels(assets, "test", threading.Event(), Mock())
                    self.assertTrue((installed / ".complete").is_file())
                    self.assertEqual(list(assets.iterdir()), [installed])
                else:
                    with self.assertRaisesRegex(OSError, "destination changed"):
                        runtime.install_wheels(assets, "test", threading.Event(), Mock())
                    self.assertEqual(list(assets.iterdir()), [])

    def test_failed_external_import_offers_private_setup(self):
        self.write_manifest(wheel_bytes())
        self.start_patch(runtime, "host_target", return_value="test")
        self.start_patch(runtime.importlib.util, "find_spec", return_value=object())
        self.start_patch(runtime.sys, "path", runtime.sys.path.copy())
        service = runtime.WebRtcRuntime(self.root)
        self.assertTrue(service.ready)
        service.import_failed()
        self.assertFalse(service.ready)
        self.assertTrue(service.available)
        service._activate(self.root)
        service.import_failed()
        self.assertFalse(service.available)
        self.assertIn("Restart Cura", service.status)

    def test_all_supported_targets_have_pinned_wheels(self):
        self.start_patch(runtime, "_MANIFEST", PRODUCTION_MANIFEST)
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
        self.write_manifest(data)
        assets = self.root / "assets"
        progress = Mock()
        with patch.object(runtime, "urlopen", return_value=io.BytesIO(data)) as download:
            installed = runtime.install_wheels(assets, "test", threading.Event(), progress)
            self.assertTrue((installed / "example" / "__init__.py").is_file())
            self.assertTrue((installed / ".complete").is_file())
            self.assertEqual(runtime.install_wheels(assets, "test", threading.Event(), progress), installed)
        progress.assert_called_once_with(1, 1)
        download.assert_called_once()

    def test_bad_checksum_leaves_no_install(self):
        self.write_manifest(b"expected data")
        assets = self.root / "assets"
        with patch.object(runtime, "urlopen", return_value=io.BytesIO(wheel_bytes())):
            with self.assertRaisesRegex(ValueError, "checksum"):
                runtime.install_wheels(assets, "test", threading.Event(), Mock())
        self.assertEqual(list(assets.iterdir()), [])

    def test_rejects_unsafe_wheel_paths(self):
        link = zipfile.ZipInfo("link")
        link.external_attr = 0o120777 << 16
        for name, message in (("../outside", "path"), (link, "symbolic link")):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, message):
                runtime._unpack_wheel(io.BytesIO(wheel_bytes(name)), self.root)
