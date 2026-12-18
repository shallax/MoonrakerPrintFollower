# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
# Licensed under GNU GPLv3 (version 3 only); see LICENSE.
#
# Selected Git history (newest first; oldest and latest two content changes):
# 2026-12-18 — 6.0.2: Own the optional WebRTC runtime through follower shutdown.
# 2026-10-20 — 6.0.0: Compose host indexing and cache namespaces from the application package.
# 2026-10-13 Implement interrupted print recovery handover
# 2026-10-08 Add toolhead materials, scene reflections and fan animation
# 2026-09-01 Initial release

"""Composition root. This module constructs dependencies; it implements no domain policy.

4.5.0: the persistence facade is constructed HERE — one instance per
process (the panel's H5: the in-memory document makes a single owner
mandatory), with Cura's SaveFile as the injected atomic write and ONE
lock provider for every document the facade owns (the shards share
the settings lock — they are not single-writer by construction). The
destructive half of the boot runs from Cura's initializationFinished
(B1): the binding's latch opens there, never at construction."""

from __future__ import annotations

import os
import sys

from UM.Logger import Logger
from UM.Resources import Resources

from .bedmesh.BedMeshPresenter import BedMeshPresenter
from .application.indexing.CacheNamespaces import CACHE_DIRECTORY_NAME
from .cura.CuraIntegration import CuraIntegration
from .application.indexing.GCodeIndexService import GCodeIndexService
from .settings.MigrationNotice import MigrationNotice
from .whatsnew.WhatsNewOverlay import WhatsNewOverlay
from .moonraker.MoonrakerClient import MoonrakerClient
from .printing.PauseController import PauseController
from .settings.PluginPersistence import OLD_STATE_FILE_NAME, PluginPersistence
from .preview.PreviewFollower import PreviewFollower
from .preview.PreviewMotion import PreviewMotion
from .preview.PreviewPresentation import PreviewPresentation
from .preview.PreviewToolheadPresentation import PreviewToolheadPresentation
from .application.PrintCoordinator import PrintCoordinator
from .cura.PrinterBinding import PrinterBinding
from .files.transfers.RemoteFileService import RemoteFileService
from .files.transfers.FileDownload import FileDownload
from .whatsnew.WhatsNew import should_show as whats_new_should_show
from .toolhead.ToolheadAssetStore import ToolheadAssetStore
from .toolhead.ToolheadModels import ToolheadModels
from .toolhead.ToolheadPresenter import ToolheadPresenter


def _savefile_write(path, text):
    """The injected atomic write (M8): Cura's SaveFile commits with a
    same-directory temp file, an fsync and an flock — the plugin's
    JSON gains the host's own durability story. The folder is
    recreated on demand: a config folder deleted by hand must not
    turn every subsequent save into a silent no-op. The failure is
    reported by return value (the store's contract) — logged here
    with its cause, because a bare False leaves the next unsaved
    setting without a story."""
    try:
        from UM.SaveFile import SaveFile
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with SaveFile(path, "w", encoding="utf-8") as handle:
            handle.write(text)
        return True
    except Exception as error:
        Logger.log("w", "Moonraker persistence could not write %s: %s", path, error)
        return False


def _open_migration_backup_folder(_message, _action):
    """The toast's backup-folder action: a MODULE-LEVEL handler, never
    a local closure — Uranium's Signal holds plain functions weakly,
    and a local handler dies with the frame that raised the toast,
    leaving the action silently dead (the MoonrakerOutputDevice
    precedent)."""
    from PyQt6.QtCore import QUrl
    from PyQt6.QtGui import QDesktopServices
    from UM.Resources import Resources
    QDesktopServices.openUrl(QUrl.fromLocalFile(Resources.getConfigStoragePath()))


def _raise_migration_toast(record):
    """The UM.Message toast (the UX spec): flavour A carries the
    backup-folder action, flavour B has no backup to open."""
    try:
        from UM.Message import Message
    except Exception:
        return
    backup = str(record.get("backupName") or "")
    if record.get("backupWritten") and backup:
        message = Message(
            ("Moonraker Print Follower could not move your settings into its new files, so it started with them empty. "
             "Cura's configuration file was copied to %s before anything was removed. To go back: close Cura, reinstall "
             "the previous version of the plugin, then copy that file over cura.cfg in Cura's configuration folder.") % backup,
            0, False,
        )
        message.addAction("show_backup_folder", "Show backup folder", "", "Open Cura's configuration folder")
        message.actionTriggered.connect(_open_migration_backup_folder)
    else:
        message = Message(
            ("Moonraker Print Follower could not move your settings into its new files, so it started with them empty. "
             "Nothing was removed — your existing Cura configuration is untouched. The move is tried again the next "
             "time Cura starts."),
            0, False,
        )
    message.setTitle("Moonraker — settings did not carry over")
    message.show()


def _state_lock(state_root):
    """The cross-process lock for the plugin's documents (the settings
    file, the global chrome and the per-machine shards — they share
    this one provider, E9/H2), Cura's own lock-file recipe. A host
    without the primitive reports None; the store reads that as "run
    unlocked" and keeps persisting (a lock is never the reason a save
    is lost)."""
    try:
        from UM.LockFile import LockFile
        return LockFile(
            os.path.join(state_root, "moonraker.lock"),
            wait_msg="Waiting for the Moonraker settings lock...",
        )
    except Exception:
        return None


class FollowerRuntime:
    def __init__(self, application, parent):
        self.client = MoonrakerClient(parent)
        # One plugin-owned folder for everything (the 2026-09-18
        # ruling): the settings document, the global state document
        # and the per-machine shards all live under it — one entry
        # in the config dir to browse, one folder to remove.
        persistence_root = Resources.getStoragePath(Resources.Preferences, "MoonrakerPrintFollower")
        os.makedirs(os.path.join(persistence_root, "machines"), exist_ok=True)
        self.persistence = PluginPersistence(
            settings_path=os.path.join(persistence_root, "settings.json"),
            state_global_path=os.path.join(persistence_root, "state.json"),
            state_machine_dir=os.path.join(persistence_root, "machines"),
            save=_savefile_write,
            lock=lambda: _state_lock(persistence_root),
        )
        from .detection.LocalDetectionService import LocalDetectionService
        self.detection = LocalDetectionService(persistence_root, self.persistence, parent)
        from .monitor.camera.WebRtcRuntime import WebRtcRuntime
        self.webrtc_runtime = WebRtcRuntime(persistence_root, parent)
        self.binding = PrinterBinding(
            application, self.client, self.persistence,
            cura_cfg_path=os.path.join(Resources.getConfigStoragePath(), "cura.cfg"),
            old_state_path=Resources.getStoragePath(Resources.Preferences, OLD_STATE_FILE_NAME),
            parent=parent,
        )
        self.cura = CuraIntegration(application, parent)
        self.toolhead_store = ToolheadAssetStore(os.path.join(persistence_root, "toolhead-models"))
        self.toolhead_models = ToolheadModels(self.toolhead_store,
            os.path.join(persistence_root, "cad-runtime"), lambda: self.binding.config,
            lambda: self.binding.identity, parent)
        self.files = RemoteFileService(self.client.transport, parent)
        self.file_download = FileDownload(self.files, self.cura, parent,
            active_identity=lambda: self.binding.identity,
            session_generation=lambda: self.client.session.generation)
        # A session invalidation cancels every in-flight one-shot
        # download — the unconditional entry point the bind/close
        # transitions cannot provide while idle-browsing.
        self.client.sessionInvalidated.connect(self.files.cancel_one_shots)
        # The cache root's name is the SHARED constant (never the
        # package ID — the package manager's purge deletes a
        # directory named after the replaced package, and the cache
        # sits under the storage root the purge walks, so the old
        # name cost the whole index cache on every package install).
        # No migrator: the purge runs during the OLD package's
        # uninstall, before this code boots, so a legacy directory
        # rarely survives to move — the one-time rebuild after this
        # upgrade is the accepted cost, and the clear action still
        # sweeps the legacy name.
        self._cache_root = os.path.join(Resources.getCacheStoragePath(), CACHE_DIRECTORY_NAME)
        # The per-machine namespace owner (the review's persistence
        # finding): the configured printer's stable identity hashes
        # into the cache's own subtree, so two printers can never
        # collide on a filename, an eviction budget or a prepared
        # table. The stores FOLLOW the active machine — the binding's
        # changed signal (fired after every identity re-apply, the
        # machine switch included) rebinds them, and a worker from
        # the old machine never commits into the new one's cache.
        from .application.indexing.CacheNamespaces import CacheNamespaces
        from .application.indexing.IndexProcess import IndexProcessBuilder
        index_builder = IndexProcessBuilder(persistence_root) if sys.platform == "win32" else None
        self.index = GCodeIndexService(self.files, None, parent, None, index_builder=index_builder)
        self.cache_namespaces = CacheNamespaces(
            self._cache_root,
            lambda: self.binding.identity[0] if self.binding.identity else "",
            self.index,
            # The per-machine cache bound (the author's setting): the
            # ACTIVE machine's configured MiB limit, read fresh at
            # every bind — each machine's own cache-v2 directory
            # obeys its own saved value.
            cache_bytes_source=lambda: int(
                getattr(self.binding.config, "cache_max_mb", 2048) or 2048
            ) * 1024 * 1024,
            files=self.files)
        # The namespace follows BOTH its inputs: the machine switch's
        # own signal and the binding's applied-config signal. follow()
        # compares the effective key (machine hash + byte budget), so
        # an unrelated settings save changes neither and costs
        # nothing — a machine switch or a budget change rebinds
        # through the ordinary writer-retirement lifecycle.
        machine_signal = getattr(application, "globalContainerStackChanged", None)
        if machine_signal is not None:
            machine_signal.connect(lambda *_args: self.cache_namespaces.follow())
        self.binding.changed.connect(lambda *_args: self.cache_namespaces.follow())
        self.preview = PreviewFollower(self.cura)
        # The smoothing CSV trace is an opt-in diagnostic (see INSTRUCTIONS.md
        # "Diagnostics"); it is never written in ordinary operation.
        trace_name = os.environ.get("MOONRAKER_FOLLOWER_SMOOTHING_TRACE")
        trace_path = os.path.join(self._cache_root, trace_name) if trace_name else None
        self.motion = PreviewMotion(self.cura, self.preview.remember, parent, trace_path=trace_path)
        self.preview.bind_motion(self.motion)
        self.pauses = PauseController(self.client, parent)
        self.presentation = PreviewPresentation(application, self.cura, parent, persistence=self.persistence)
        self.preview_toolhead = PreviewToolheadPresentation(application, self.cura, parent, persistence=self.persistence)
        self.preview.bind_position_mode(lambda: self.presentation.reported_position)
        self.toolhead = ToolheadPresenter(application, self.cura, self.client, self.binding,
            self.presentation, self.toolhead_store, parent)
        self.toolhead.fanReadingsChanged.connect(self.toolhead_models.setFanReadings)
        self.bed_mesh = BedMeshPresenter(application, self.cura, self.presentation, parent,
                                         persistence=self.persistence)
        self.coordinator = PrintCoordinator(client=self.client, binding=self.binding,
            files=self.files, index=self.index, cura=self.cura, preview=self.preview,
            pauses=self.pauses, presentation=self.presentation, bed_mesh=self.bed_mesh,
            parent=parent, persistence=self.persistence)
        self.presentation.reportedPositionRequested.connect(lambda _reported: self.motion.reset())
        self.presentation.reportedPositionRequested.connect(lambda _reported: self.coordinator.refresh())
        self._closed = False
        # The migration notice (the UX spec): the toast raises once
        # per failure, after the What's-New sequence, from ONE
        # plugin-level owner — never per device.
        self.notice = MigrationNotice(
            self.persistence,
            whats_new_gate=lambda: whats_new_should_show(
                (self.persistence.state_global_document() or {}).get("whatsNewSeen") or ""
            ),
            raise_toast=lambda record: _raise_migration_toast(record),
            parent=parent,
        )
        # The once-per-version offer rides the same plugin-level owner:
        # the plugin re-attaches it to the CURRENT monitor on every
        # (re)install, exactly as it does the notice.
        self.whats_new = WhatsNewOverlay(self.detection)
        # The one-shot's trigger (B1): the clean must run after Cura's
        # second preference read, never from construction — and
        # saveSettings() only works once Cura has started. The
        # binding's latch opens on the same signal (mark_ready runs the
        # migration internally), so construction below only connects.
        finished = getattr(application, "initializationFinished", None)
        # The same boot-ready predicate PrinterBinding uses: a late
        # construction (Cura already started) or a host without the
        # signal is ready NOW — the signal has either fired or will
        # never exist, so waiting would silently skip the migration
        # notice. The binding's start() already handles the
        # already-ready case itself; the notice announces AFTER it so
        # the migration record the announcement reads has landed.
        ready_now = finished is None or bool(getattr(application, "started", False))
        if not ready_now:
            finished.connect(self.binding.mark_ready)
            finished.connect(self.notice.announce)
        self.binding.start()
        if ready_now:
            self.notice.announce()

    def close(self):
        if self._closed: return
        self._closed = True
        self.notice.close()
        self.whats_new.close()
        self.binding.close()
        self.coordinator.close()
        self.pauses.close()
        self.toolhead.close()
        self.toolhead_models.close()
        self.bed_mesh.close()
        self.preview_toolhead.close()
        self.presentation.close()
        self.motion.close()
        self.cura.close()
        self.index.close()
        self.file_download.close()  # in-flight downloads retire BEFORE the files root goes
        self.files.close()
        self.client.transport.close()  # the manager's pooled sockets close with the plugin
        self.detection.close()
        self.webrtc_runtime.close()
