# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
#
# Selected release and Git history (newest first):
# 2026-12-19 — 6.0.2: Verify the exact Intel wheel and restrict wheel redirect origins.
# 2026-12-18 — 6.0.2: Share verified CA trust between wheel downloads and secure signaling.
# 2026-12-18 — 6.0.2: Install the optional pinned WebRTC packages after consent.
"""Optional, user-initiated installation of pinned WebRTC wheels for Cura."""
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import platform
import shutil
import sys
import tempfile
import threading
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, build_opener
import zipfile

from PyQt6.QtCore import QObject, Qt, pyqtSignal

from .WebRtcTls import verified_tls_context
from .WebRtcWheels import INTEL_TARGETS, intel_asset, intel_release

_MANIFEST = Path(__file__).with_name("webrtc-wheels.json")


def host_target():
    """Match the wheel matrix, including the minimum OS ABI."""
    machine = platform.machine().lower()
    if sys.platform == "darwin":
        version = platform.mac_ver()[0].split(".")[0]
        if not version.isdigit() or int(version) < 13:
            raise ValueError("WebRTC setup needs macOS 13 or newer.")
        host = "macos-" + machine
    elif sys.platform.startswith("linux"):
        libc, version = platform.libc_ver()
        try:
            compatible = libc == "glibc" and tuple(map(int, version.split(".")[:2])) >= (2, 28)
        except ValueError:
            compatible = False
        if not compatible:
            raise ValueError("WebRTC setup needs glibc 2.28 or newer.")
        host = "linux-" + machine
    elif sys.platform == "win32":
        host = "windows-amd64" if machine in ("amd64", "x86_64") else ""
    else:
        host = ""
    return f"{host}-{sys.version_info.major}.{sys.version_info.minor}"


def wheel_set(target):
    manifest = json.loads(_MANIFEST.read_text(encoding="utf-8"))
    indices = manifest["targets"].get(target)
    if not indices:
        raise ValueError("No WebRTC runtime is available for this Cura Python and platform.")
    return [manifest["wheels"][i] for i in indices]


def _wheel_size(target, url, digest):
    source = urlsplit(url)
    if source.scheme == "https" and source.netloc == "files.pythonhosted.org":
        return None
    if target in INTEL_TARGETS:
        wheel = intel_asset(intel_release(), "wheel")
        if (url, digest) == (wheel["url"], wheel["sha256"]):
            return wheel["size"]
    raise ValueError("Unexpected WebRTC package source.")


class _WheelRedirect(HTTPRedirectHandler):
    def __init__(self, source):
        self._host = "release-assets.githubusercontent.com" if source == "github.com" else source

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if target.scheme != "https" or target.netloc != self._host:
            raise ValueError("Unexpected WebRTC package redirect.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _open_wheel(url, context):
    return build_opener(HTTPSHandler(context=context), _WheelRedirect(urlsplit(url).netloc)).open(url, timeout=20)


def _unpack_wheel(archive, destination):
    """Install wheel library files into a private directory without running scripts."""
    with zipfile.ZipFile(archive) as wheel:
        total = 0
        for member in wheel.infolist():
            path = PurePosixPath(member.filename)
            parts = path.parts
            if not parts or path.is_absolute() or "\\" in member.filename or ".." in parts:
                raise ValueError("Invalid WebRTC wheel path.")
            if (member.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError("WebRTC wheel contains a symbolic link.")
            if parts[0].endswith(".data"):
                if len(parts) < 3 or parts[1] not in ("purelib", "platlib"):
                    continue
                parts = parts[2:]
            total += member.file_size
            if total > 512 * 1024 ** 2:
                raise ValueError("WebRTC wheel exceeds its size limit.")
            if member.is_dir():
                continue
            output = destination.joinpath(*parts)
            output.parent.mkdir(parents=True, exist_ok=True)
            with wheel.open(member) as source, output.open("wb") as target:
                shutil.copyfileobj(source, target)


def install_wheels(root, target, cancel, progress):
    wheels = wheel_set(target)
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    fingerprint = hashlib.sha256(_MANIFEST.read_bytes()).hexdigest()[:16]
    destination = root / (fingerprint + "-" + target)
    if (destination / ".complete").is_file():
        return destination
    stage = Path(tempfile.mkdtemp(prefix=".webrtc-", dir=root))
    try:
        context = verified_tls_context()
        for index, (url, digest) in enumerate(wheels):
            pinned_size = _wheel_size(target, url, digest)
            maximum_size = 256 * 1024 ** 2 if pinned_size is None else min(pinned_size, 256 * 1024 ** 2)
            if cancel.is_set():
                raise InterruptedError("WebRTC setup cancelled.")
            archive = stage / ".download.whl"
            sha = hashlib.sha256()
            size = 0
            with _open_wheel(url, context) as response, archive.open("wb") as output:
                while True:
                    if cancel.is_set():
                        raise InterruptedError("WebRTC setup cancelled.")
                    block = response.read(256 * 1024)
                    if not block:
                        break
                    size += len(block)
                    if size > maximum_size:
                        raise ValueError("WebRTC package exceeds its size limit.")
                    sha.update(block)
                    output.write(block)
            if sha.hexdigest() != digest:
                raise ValueError("WebRTC package checksum did not match.")
            if pinned_size is not None and size != pinned_size:
                raise ValueError("WebRTC package size did not match.")
            _unpack_wheel(archive, stage)
            archive.unlink()
            progress(index + 1, len(wheels))
        (stage / ".complete").write_text(fingerprint, encoding="ascii")
        try:
            os.replace(stage, destination)
        except OSError:
            # Another Cura instance may have finished the same install.
            if (destination / ".complete").is_file():
                return destination
            raise
        stage = None
        return destination
    finally:
        if stage is not None:
            shutil.rmtree(stage, ignore_errors=True)


class WebRtcRuntime(QObject):
    stateChanged = pyqtSignal()
    _update = pyqtSignal(object)

    def __init__(self, root, parent=None):
        super().__init__(parent)
        self.root = Path(root) / "webrtc"
        self.ready = False
        self.busy = False
        self.status = ""
        self._cancel = threading.Event()
        self._closed = False
        self._managed = False
        self._load_failed = False
        self._target = ""
        self._update.connect(self._on_update, Qt.ConnectionType.QueuedConnection)
        try:
            self._target = host_target()
            wheel_set(self._target)
            fingerprint = hashlib.sha256(_MANIFEST.read_bytes()).hexdigest()[:16]
            installed = self.root / (fingerprint + "-" + self._target)
            if (installed / ".complete").is_file():
                self._activate(installed)
            else:
                self.ready = all(importlib.util.find_spec(name) is not None for name in ("aiortc", "aiohttp"))
        except (OSError, ValueError, ImportError) as exc:
            self.status = str(exc)

    @property
    def available(self):
        return (bool(self._target) and not self._load_failed
                and not self.status.startswith("No WebRTC runtime")
                and not self.status.startswith("WebRTC setup needs"))

    def _activate(self, path):
        path = str(path.resolve())
        if path not in sys.path:
            sys.path.insert(0, path)
        importlib.invalidate_caches()
        self._managed = True
        self.ready = True

    def import_failed(self):
        """Offer the private runtime if Cura's existing packages cannot load."""
        if not self.ready:
            return
        self.ready = False
        if self._managed:
            self._load_failed = True
            self.status = "WebRTC packages could not be loaded. Restart Cura and try again."
        else:
            self.status = ""
        self.stateChanged.emit()

    def setup(self):
        if self._closed or self.busy or self.ready or not self.available:
            return
        self.busy = True
        self.status = "Downloading WebRTC packages…"
        self._cancel.clear()
        self.stateChanged.emit()
        threading.Thread(target=self._install, name="mpf-webrtc-setup", daemon=True).start()

    def _send(self, update):
        try:
            self._update.emit(update)
        except RuntimeError:
            pass  # The Cura-owned QObject was destroyed during shutdown.

    def _install(self):
        try:
            path = install_wheels(self.root, self._target, self._cancel,
                                  lambda n, total: self._send(("progress", n, total)))
            self._send(("done", str(path)))
        except Exception as exc:
            self._send(("error", str(exc)))

    def _on_update(self, update):
        if self._closed:
            return
        if update[0] == "progress":
            self.status = f"Downloading WebRTC packages… {update[1]}/{update[2]}"
        else:
            self.busy = False
            if update[0] == "done":
                self._activate(Path(update[1]))
                self.status = ""
            else:
                self.status = "WebRTC setup failed: " + update[1]
        self.stateChanged.emit()

    def close(self):
        self._closed = True
        self._cancel.set()
