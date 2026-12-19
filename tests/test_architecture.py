# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
# Licensed under GNU GPLv3 (version 3 only); see LICENSE.
#
# Selected release and Git history (newest first; original provenance retained):
# 2026-12-18 — 6.0.2: Include WebRTC owners and their shared TLS trust policy in the dependency checks.
# 2026-10-20 — 6.0.0: Enforce component ownership, portable interfaces and resolved dependency contracts.
# 2026-10-18 — 6.0.0: Verify shared geometry and modular component ownership after extraction.
# 2026-10-18 Complete print recovery controls, temperature adjustment and release documentation
# 2026-10-13 Implement interrupted print recovery handover
# 2026-09-07 Reorganize test suite into domain files for 3.2.0

"""The architecture contract: document assertions, source laws and composition.

Every rule in ARCHITECTURE.md that can be checked mechanically is checked
here. Behavioural details of the tested components live in their own files.
"""
import ast
import json
import pathlib
import re
import unittest
from tests.source_root import SourceRoot, without_source_notice

ROOT = pathlib.Path(__file__).resolve().parents[1]
PLUGINS = SourceRoot(ROOT / "mpf")
ARCH = (ROOT / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")

RETIRED = {
    "Core", "FollowerBootstrap", "FollowerConfiguration", "FollowerCoordinator", "FollowerTransport",
    "CuraLifecycleRuntime", "CuraViewBridge", "CuraFileLifecycle", "PreviewFollowerRuntime",
    "PreviewStatus", "PreviewEta", "PreviewControls", "PreviewLoad", "PreviewFollowEngine",
    "PathFollowEngine", "GCodeIndexRuntime", "RemoteFileTransfer", "PreviewFollowerService",
    "MoonrakerMonitorRuntime", "MoonrakerMonitorControls", "MoonrakerMonitorTypedControls",
    "MoonrakerOutputDeviceLifecycle", "NativeNozzleFallback", "FollowerStateBridge",
    "FollowerSession", "MoonrakerMonitorSession", "MoonrakerOutputSession",
}

RUNTIME_COMPONENTS = (
    "PrinterBinding.py", "CuraIntegration.py", "PreviewFollower.py",
    "PreviewPresentation.py", "PreviewToolheadPresentation.py", "PrintCoordinator.py", "RemoteFileService.py",
    "GCodeIndexService.py", "PauseController.py", "BedMeshPresenter.py",
    "PluginPersistence.py", "CacheNamespaces.py",
    "ToolheadModels.py", "ToolheadPresenter.py",
)

# Resolve names at arbitrary nesting depth: monitor.camera.Foo is Foo,
# not camera. Package imports name their modules through the aliases.
MODULE_NAMES = frozenset(path.stem for path in PLUGINS.rglob("*.py")
                         if path.stem != "__init__")


def imported_names(node):
    """Module-level ownership edges, including nested relative imports."""
    leaf = (node.module or "").rsplit(".", 1)[-1]
    if leaf in MODULE_NAMES:
        return {leaf}
    return {alias.name for alias in node.names}


class ArchitectureDocumentTests(unittest.TestCase):
    """Structural anchors and rule tokens, not sentence-level prose checks.

    Rewording the doc must not fail CI; dropping a rule, a section or a
    component from it must.
    """

    def test_document_keeps_its_section_structure(self):
        for heading in (
            "## 1. Design rules", "## 2. Composition roots and public APIs",
            "## 3. Binding and migration", "## 4. Shared networking and polling",
            "## 5. Physical state and Preview", "## 6. Remote files, leases and bounded indexing",
            "## 7. Commands and scheduled PAUSE", "## 8. Monitor and bed mesh",
            "## 9. File-backed upload lifecycle", "## 10. Extending the architecture",
            "## 11. Verification and release gates",
        ):
            self.assertIn(heading, ARCH)

    def test_document_names_the_runtime_components_and_services(self):
        # Discover modules so a new owner cannot silently escape the table.
        for path in sorted(PLUGINS.rglob("*.py")):
            if path.name == "__init__.py":
                continue
            self.assertRegex(ARCH, r"(?m)^\| `" + re.escape(path.name) + r"` \|",
                             f"missing ownership row for {path.name}")

    def test_document_records_preview_reset_scopes(self):
        self.assertIn("PreviewState", ARCH)
        self.assertIn("`reset_tracking()`", ARCH)
        self.assertIn("`reset_print()`", ARCH)
        self.assertIn("immutable print observations", ARCH)

    def test_document_records_polling_cadence_and_migration(self):
        self.assertIn("Legacy follower preferences", ARCH)
        self.assertIn("Standalone Moonraker Connection settings", ARCH)
        # The exact table row, not the substring: the idle row also says
        # "2500 ms", so a bare substring cannot catch drift in the active row.
        self.assertIn("| Monitor auxiliary, active/paused | 2500 ms |", ARCH)
        self.assertIn("`MonitorData` alone applies Monitor timer policy", ARCH)

    def test_document_records_output_rebind_cleanup_and_network_law(self):
        self.assertIn("`MoonrakerClient.sessionInvalidated`", ARCH)
        self.assertIn("QHttpPart.setBodyDevice()", ARCH)
        self.assertIn("One status feed per printer", ARCH)
        self.assertIn("hand-built on QtNetwork", ARCH)
        self.assertIn("The Monitor's data feed deactivates with the session and re-arms", ARCH)
        self.assertIn("A discovery watchdog holds the same line for the COLD", ARCH)
        self.assertIn("The layer data's arrival (a slice, the engine's",
                         (PLUGINS / "CuraIntegration.py").read_text(encoding="utf-8"))

    def test_document_distinguishes_harness_from_live_cura_validation(self):
        self.assertIn("The harness is not Cura or printer firmware", ARCH)
        self.assertIn("Stdlib-only local runs explicitly skip", ARCH)

    def test_instructions_document_records_the_version_bump_checklist(self):
        instructions = (ROOT / "docs" / "INSTRUCTIONS.md").read_text(encoding="utf-8")
        for token in (
            "package.json", "mpf/plugin.json", "CHANGELOG.md", "README.md",
            "release workflow", "v<version>",
        ):
            self.assertIn(token, instructions)


class SourceContractTests(unittest.TestCase):
    def test_release_metadata_and_license_remain_canonical(self):
        package = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
        plugin = json.loads((PLUGINS / "plugin.json").read_text(encoding="utf-8"))
        # The absolute version is validated against the git tag by the release
        # workflow; here the two metadata files must stay in sync.
        self.assertEqual(package["package_version"], plugin["version"])
        self.assertNotEqual(package["package_version"], "")
        self.assertEqual(package["package_id"], "MoonrakerPrintFollower")
        self.assertIn("GNU GENERAL PUBLIC LICENSE", (ROOT / "LICENSE").read_text(encoding="utf-8"))

    def test_retired_runtime_is_removed_not_hidden_behind_shims(self):
        for name in RETIRED:
            self.assertFalse((PLUGINS / (name + ".py")).exists(), name)
        for path in PLUGINS.rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if isinstance(node, ast.ClassDef):
                    self.assertFalse(node.name.endswith("Mixin"), path.name)
                if isinstance(node, ast.FunctionDef):
                    self.assertNotIn(node.name, {"__getattr__", "__setattr__"}, path.name)
                if isinstance(node, ast.ImportFrom) and node.level:
                    self.assertNotIn(node.module, RETIRED, path.name)
                # Cura loads each plugin's files as top-level modules —
                # an absolute `mpf.X` import (resolvable only when
                # the dev repo root sits on sys.path) breaks the real
                # boot with "could not load plugin". Cross-module
                # imports must stay relative.
                if isinstance(node, ast.ImportFrom) and node.level == 0:
                    self.assertFalse(str(node.module or "").startswith("mpf"),
                                     f"{path.name}: absolute mpf import "
                                     f"({node.module})")

    def test_components_import_only_their_declared_dependencies(self):
        allowed = {
            'ArcGeometry': set(),
            'BedMeshPresenter': {'BedMeshSceneNode'},
            'BedMeshSceneNode': {'BedMeshGeometry'},
            'BedMeshGeometry': set(),
            'PrinterObjects': set(),
            'RecoveryRefusal': set(),
            'RecoveryMessages': set(),
            'ToolheadGeometry': {'ToolheadMeshFormat', 'ToolheadMaterials'},
            'ToolheadMeshFormat': set(),
            'ToolheadMaterials': set(),
            'ToolheadOpacity': {'ToolheadMaterials'},
            'ToolheadRotorAxis': set(),
            'ToolheadRotors': set(),
            'ToolheadFanReadings': {'ToolheadRotors'},
            'ToolheadRotorRender': {'ToolheadGLState','ToolheadSampleTarget'},
            'ToolheadLighting': set(),
            'ToolheadAssetStore': {'ToolheadGeometry', 'ToolheadMeshFormat'},
            'ToolheadImport': {'ToolheadGeometry', 'ToolheadMeshFormat'},
            'CadRuntime': {'RuntimeMirror', 'WindowsRuntimeWithoutRedist'},
            'WindowsRuntimeWithoutRedist': set(),
            'StepWorker': set(),
            'ToolheadImportJobs': {'CadRuntime', 'ToolheadImport'},
            'AppearanceDraft': set(),
            'ToolheadModels': {'AppearanceDraft', 'ToolheadImportJobs', 'ToolheadOpacity', 'ToolheadRotors', 'CadRuntime', 'ToolheadGeometry', 'ToolheadLighting', 'ToolheadMaterials'},
            'ToolheadModelPreview': {'ToolheadOpacity', 'ToolheadMaterials', 'ToolheadGeometry', 'ToolheadPreviewGL'},
            'ToolheadPreviewGL': {'ToolheadMaterials', 'ToolheadRotors', 'PluginPaths', 'ToolheadLighting'},
            'ToolheadCamera': set(),
            'ToolheadSceneNode': {'ToolheadCaptureValues', 'ToolheadSampleTarget','ToolheadShadowValues', 'ToolheadAsyncEnvironment', 'ToolheadCamera', 'ToolheadOpacity', 'ToolheadRotors', 'ToolheadRotorRender', 'ToolheadEnvironment', 'ToolheadEnvironmentScene', 'PluginPaths', 'ToolheadMaterials', 'ToolheadLighting', 'ToolheadSceneLighting', 'ToolheadFrameCache', 'ToolheadOpaqueShader', 'ToolheadSimulationPass', 'ToolheadOcclusion', 'RenderTiming', 'GraphicsCensus'},
            'ToolheadSimulationPass': {'ToolheadGLState', 'ToolheadSampleTarget', 'ToolheadPathGeometry', 'ToolheadSimulationCache', 'ToolheadInstancedShadow', 'RenderTiming'},
            'ToolheadSimulationCache': set(),
            'ToolheadSceneLighting': {'ToolheadCamera', 'PluginPaths', 'ToolheadPathGeometry', 'ToolheadDepthCache', 'ToolheadFrameCache', 'ToolheadSurfaceCache'},
            'ToolheadSurfaceCache': {'ToolheadCamera', 'ToolheadFrameCache'},
            'ToolheadOpaqueShader': {'PluginPaths', 'ToolheadUniformCache'},
            'ToolheadUniformCache': set(),
            'RenderTiming': set(),
            'GraphicsCensus': set(),
            'CameraProjection': set(),
            'ViewportHover': set(),
            'ToolheadPathGeometry': set(),
            'ToolheadInstancedShadow': set(),
            'ToolheadDepthCache': set(),
            'ToolheadGLState': set(),
            'ToolheadEnvironment': {'ToolheadGLState'},
            'ToolheadCaptureValues': set(),
            'ToolheadShadowValues': set(),
            'ToolheadCaptureGL': {'ToolheadGLState'},
            'ToolheadCaptureBuffers': {'ToolheadGLState'},
            'ToolheadDepthHierarchy': {'ToolheadCaptureBuffers', 'ToolheadCaptureGL', 'ToolheadGLState'},
            'ToolheadCaptureDraw': {'ToolheadCaptureBuffers', 'ToolheadPathGeometry', 'ToolheadGLState'},
            'ToolheadCaptureRecipe': {'ToolheadPathGeometry', 'ToolheadDepthHierarchy', 'ToolheadCaptureValues', 'ToolheadCaptureGL', 'ToolheadCaptureDraw', 'ToolheadEnvironmentScene', 'ToolheadGLState', 'ToolheadSceneLighting', 'PluginPaths'},
            'ToolheadEnvironmentMailbox': set(),
            'ToolheadEnvironmentWorker': {'ToolheadDepthHierarchy', 'ToolheadCaptureGL', 'ToolheadCaptureBuffers', 'ToolheadCaptureRecipe', 'ToolheadEnvironment', 'ToolheadEnvironmentMailbox', 'ToolheadGLState', 'GraphicsCensus'},
            'ToolheadAsyncEnvironment': {'ToolheadEnvironment', 'ToolheadEnvironmentWorker', 'ToolheadCaptureRecipe', 'ToolheadGLState'},
            'ToolheadSampleTarget': {'ToolheadGLState'},
            'ToolheadEnvironmentScene': {'ToolheadCaptureValues', 'ToolheadEnvironment', 'ToolheadPathGeometry', 'ToolheadSceneLighting', 'PluginPaths', 'BedMeshSceneNode'},
            'ToolheadFrameCache': {'ToolheadGLState','ToolheadSampleTarget'},
            'ToolheadOcclusion': {'ToolheadTransparency','ToolheadGLState','ToolheadSampleTarget'},
            'ToolheadTransparency': {'ToolheadGLState','ToolheadSampleTarget'},
            'ToolheadPresenter': {'ToolheadGeometry', 'ToolheadSceneNode'},
            'CacheNamespaces': {'IndexCache', 'PreparedStore', 'RawSourceCache'},
            'cache': {'IndexResidency', 'SourceIdentity', 'IndexCache', 'PreparedStore', 'RawSourceCache'},
            'CachePolicy': {'ProcessOwner'},
            'ProcessOwner': set(),
            'SourceIdentity': set(),
            'RawSourceCache': {'CachePolicy'},
            'CameraBridge': {'CameraTiming'},
            'CameraTiming': set(),
            'ConsoleController': {'ConsolePolicy'},
            'ConsolePolicy': set(),
            'CuraAdapter': set(),
            'CuraIntegration': {'CuraLifecycleBridge', 'NativeNozzleLifecycle'},
            'CuraLifecycleBridge': set(),
            'CuraOutputWriter': set(),
            'DownloadStream': set(),
            'FeatureTracker': {'ArcGeometry', 'IndexLimits', 'TravelStates'},
            'FileDownload': {'RemoteFileService'},
            'FileBrowserPresentation': {'FileFormatting', 'FileManagerPolicy', 'FilesViewModel'},
            'FileFormatting': set(),
            'FileManager': {'MultipartUpload', 'FileManagerPolicy', 'MoonrakerProtocol', 'ReplyBodyReader', 'ThumbnailCache'},
            'FileManagerPolicy': set(),
            'ReplyBodyReader': set(),
            'MultipartUpload': {'ReplyBodyReader'},
            'FilesViewModel': set(),
            'FollowController': {'FollowMode'},
            'FollowMode': set(),
            'ConfigConstraints': set(),
            'ConfigValidation': {'ConfigConstraints', 'PrinterConfig', 'FollowMode'},
            'FollowerSelection': set(),
            'RunoutPause': {'RunoutEvents'},
            'RecoverySources': {'FileManagerPolicy'},
            'FollowerColourScheme': {'PreviewColours'},
            'FollowerRuntime': {'WebRtcRuntime', 'IndexProcess', 'ToolheadAssetStore', 'ToolheadModels', 'ToolheadPresenter', 'BedMeshPresenter', 'CacheNamespaces', 'CuraIntegration', 'FileDownload', 'GCodeIndexService', 'LocalDetectionService', 'MigrationNotice', 'MoonrakerClient', 'PauseController', 'PluginPersistence', 'PreviewFollower', 'PreviewMotion', 'PreviewPresentation', 'PreviewToolheadPresentation', 'PrintCoordinator', 'PrinterBinding', 'RemoteFileService', 'WhatsNew', 'WhatsNewOverlay'},
            'AssetInstaller': {'DetectionAssets', 'DetectionDownloadTransport', 'RuntimeMirror'},
            'DetectionAssets': {'RuntimeMirror'},
            'RuntimeMirror': set(),
            'DetectionDownloadTransport': set(),
            'DetectionPolicy': set(),
            'DetectionRegions': set(),
            'DetectionObservation': set(),
            'DetectionMask': set(),
            'PrintRunIdentity': set(),
            'CameraSourceIdentity': set(),
            'DetectionActions': set(),
            'DetectionRun': {'PrintRunIdentity'},
            'MonitorDetection': {'DetectionActions', 'DetectionRun', 'CameraSourceIdentity', 'MonitorCamera', 'MonitorPermissions', 'DetectionPolicy', 'EvidenceStore', 'DetectionObservation', 'DetectionRegions'},
            'LocalDetectionService': {'AssetInstaller', 'DetectionAssets', 'EvidenceStore', 'LocalFailureModel', 'DetectionObservation', 'DetectionMask'},
            'EvidenceStore': set(),
            'LocalFailureModel': {'DetectionMask', 'DetectionObservation'},
            'GCodeDocument': {'GCodeIndex', 'IndexView', 'MotionIndex', 'PlateProgress'},
            'GCodeIndex': {'ArcGeometry', 'FeatureTracker', 'GCodeParser', 'IndexAssembly', 'IndexHeader', 'IndexLimits', 'IndexWork', 'MotionIndex', 'ObjectWork'},
            'GCodeIndexService': {'GCodeIndex', 'IndexTasks', 'IndexView', 'LayerCache', 'MotionIndex', 'ObjectVisitTracker', 'PreparedSession', 'IndexResidency', 'IndexMotionTracking'},
            'IndexMotionTracking': {'PlateSplitTracker', 'MotionRefinement', 'PlateProgress', 'PrintState'},
            'IndexResidency': set(),
            'GCodeParser': set(),
            'GpuFollower': {'GpuStrokeMaterial', 'PlateAxisGeometry', 'PreviewColours', 'TravelStates', 'ToolpathGeometry'},
            'GpuObjectPicker': {'GpuFollower', 'ToolpathGeometry'},
            'GpuStrokeMaterial': {'PluginPaths'},
            'ToolpathGeometry': {'TravelStates'},
            'qt': {'GpuFollower', 'PlateQt', 'PlateRaster'},
            'raster': {'PlateRaster'},
            'scenegraph': {'GpuFollower', 'PlateQt'},
            'RasterFiles': set(),
            'RasterJobs': set(),
            'RasterAssets': {'RasterFiles'},
            'IndexAssembly': {'MotionIndex'},
            'IndexCache': {'ArcGeometry', 'CachePolicy', 'FeatureTracker', 'IndexCodec', 'IndexLimits', 'SourceIdentity', 'MotionIndex', 'MotionRanges', 'ObjectWork'},
            'IndexCodec': {'ArcGeometry', 'IndexLimits'},
            'IndexHeader': {'GCodeParser'},
            'IndexHydrator': {'ArcGeometry', 'FeatureTracker', 'GCodeParser', 'IndexLimits', 'IndexWork', 'MotionIndex'},
            'IndexLimits': set(),
            'IndexProcess': {'IndexCache', 'MotionIndex', 'SourceIdentity', 'PreparedStore', 'CadRuntime'},
            'IndexWorker': {'GCodeIndex', 'IndexCache', 'SourceIdentity', 'IndexHydrator', 'PlateProgress'},
            'IndexTasks': {'IndexHydrator', 'IndexWork', 'LayerCache', 'MotionIndex', 'PlateProgress', 'PreparedStore'},
            'IndexView': {'ArcGeometry', 'MotionIndex', 'ObjectWork'},
            'IndexWork': set(),
            'LayerCache': set(),
            'LeakProbe': {'MoonrakerOutputDevice'},
            'LoadStateTracker': set(),
            'MigrationNotice': set(),
            'MigrationPresentation': set(),
            'MonitorCamera': {'WebRtcStream', 'CameraBridge', 'CameraTiming', 'MoonrakerProtocol'},
            'MonitorCommands': {'MonitorFormatting', 'MonitorPermissions'},
            'MonitorControls': {'PrinterObjects', 'HeaterTargets', 'MonitorFormatting', 'MonitorPermissions'},
            'MonitorData': {'PrinterObjects', 'ToolheadFanReadings', 'CameraTiming', 'ConsolePolicy', 'MonitorFormatting', 'MonitorPermissions', 'MoonrakerSession'},
            'MonitorFormatting': {'PrinterObjects', 'MonitorPermissions', 'Polygons', 'ToolheadReadout'},
            'MonitorPermissions': set(),
            'MonitorPublication': set(),
            'MonitorTemperatureHistory': {'MonitorFormatting'},
            'MonitorTuning': set(),
            'HeaterTargets': {'MonitorFormatting'},
            'MoonrakerClient': {'CameraTiming', 'MoonrakerProtocol', 'MoonrakerSession'},
            'MoonrakerFollowerMachineAction': {'ConfigValidation', 'CacheNamespaces', 'DetectionAssets', 'MigrationPresentation', 'MoonrakerProtocol', 'MoonrakerSession', 'MoonrakerTransport', 'PrinterConfig', 'RunoutEvents'},
            'MoonrakerMJPGImage': {'WebRtcStream', 'FrameDecoder', 'CameraStatistics', 'MJPEGParser'},
            'FrameDecoder': set(),
            'CameraRecovery': {'CameraTiming', 'CameraSourceIdentity'},
            'CameraStatistics': set(),
            'MJPEGParser': set(),
            'MoonrakerMonitorModel': {'FollowerSelection', 'RunoutPause', 'MonitorDetection', 'FileBrowserPresentation', 'TemperaturePresentation', 'CameraRecovery', 'CameraTiming', 'ConsoleController', 'FileManager', 'FileManagerPolicy', 'FilesViewModel', 'MigrationPresentation', 'PauseAtLayerPresentation', 'MonitorCamera', 'MonitorCommands', 'MonitorControls', 'MonitorData', 'MonitorFormatting', 'MonitorPermissions', 'MonitorPublication', 'MonitorTemperatureHistory', 'MonitorTuning', 'PlateRaster', 'PlateRenderController', 'PlateSceneIdentity', 'PrintStartOwner', 'PrinterConfig', 'RunoutEvents', 'SectionLayoutPolicy', 'StateStore', 'ToolheadController', 'ToolheadPolicy', 'UiStateStore', 'WhatsNew'},
            'MoonrakerOutputDevice': {'CuraOutputWriter', 'MonitorPermissions', 'PluginPaths', 'UploadController'},
            'MoonrakerOutputDevicePlugin': {'FollowerColourScheme', 'MoonrakerMonitorModel', 'MoonrakerOutputDevice', 'PluginPaths'},
            'MoonrakerPrintFollower': {'FollowerRuntime', 'LeakProbe', 'WhatsNewOverlay'},
            'MoonrakerProtocol': set(),
            'MoonrakerSession': {'MoonrakerSocket', 'MoonrakerTransport'},
            'MoonrakerSocket': {'SocketFraming'},
            'MoonrakerTransport': {'MoonrakerProtocol'},
            'MotionIndex': {'ArcGeometry'},
            'MotionRanges': set(),
            'MotionRefinement': {'ArcGeometry', 'MotionIndex'},
            'NativeNozzleLifecycle': set(),
            'NextPausePipeline': {'PreviewFormatting'},
            'ObjectVisitTracker': {'PlateProgress', 'Polygons'},
            'ObjectWork': set(),
            'PauseController': {'PauseScheduleService'},
            'PauseAtLayerPresentation': {'PreviewFormatting'},
            'PauseScheduleService': set(),
            'PersistenceMigration': {'PrinterConfig'},
            'PlateProgress': {'ArcGeometry', 'MotionIndex', 'MotionRanges', 'TravelStates'},
            'PlateAxisGeometry': set(),
            'PlateQt': set(),
            'PlateRaster': {'PlateAxisGeometry', 'PreviewColours'},
            'PlateRenderController': {'PlateQt', 'PlateRaster', 'RasterJobs', 'RasterAssets', 'PlateSceneIdentity', 'RenderSurface'},
            'PlateSceneIdentity': set(),
            'PlateSplitTracker': set(),
            'PluginPaths': set(),
            'PluginPersistence': {'PrinterConfig', 'StateStore'},
            'Polygons': set(),
            'PreparedSession': {'IndexTasks', 'PreparedStore'},
            'PreparedStore': {'CachePolicy'},
            'PreviewColours': {'TravelStates'},
            'PreviewFollower': {'CuraAdapter', 'FollowController', 'PreviewFormatting'},
            'PreviewFormatting': set(),
            'PreviewMotion': {'CuraAdapter', 'PreviewSmoothing'},
            'ObjectTagScene': {'ObjectTagPresentation'},
            'ObjectTagPresentation': set(),
            'PreviewPresentation': {'ObjectTagScene', 'ObjectTagPresentation', 'ObjectNameProjection', 'PluginPaths', 'CameraProjection', 'ViewportHover'},
            'PreviewToolheadPresentation': {'PluginPaths'},
            'ToolheadReadout': set(),
            'ObjectNameProjection': {'Polygons'},
            'PreviewSmoothing': set(),
            'PrintCoordinator': {'RecoverySources', 'LoadStateTracker', 'MonitorFormatting', 'MoonrakerProtocol', 'NextPausePipeline', 'PreviewFormatting', 'PrintIdentity', 'PrintState', 'RemoteJobService', 'RecoveryController', 'RecoveryPlanning'},
            'PrintIdentity': set(),
            'PrintStartOwner': set(),
            'PrintState': {'RemoteJobService'},
            'PrinterBinding': {'CameraTiming', 'CuraAdapter', 'PersistenceMigration', 'PrinterConfig'},
            'PrinterConfig': {'ConfigConstraints', 'FollowMode', 'ToolheadOpacity', 'ToolheadRotors', 'DetectionRegions', 'ToolheadLighting', 'ToolheadMaterials'},
            'RemoteFileService': {'DownloadStream', 'MoonrakerProtocol', 'ProcessOwner'},
            'RemoteJobService': set(),
            'RecoveryPlanning': {'RecoveryRefusal', 'ArcGeometry', 'GCodeParser', 'IndexLimits'},
            'RecoveryActions': {'PhysicalMotion'},
            'RecoveryReview': {'RecoveryActions', 'PhysicalMotion'},
            'RecoveryHandover': {'PhysicalMotion', 'RecoveryActions'},
            'RecoveryExecution': {'RecoveryHandover', 'RecoveryActions'},
            'RecoveryController': {'RecoveryRefusal', 'RecoveryMessages', 'RecoveryReview', 'MoonrakerProtocol', 'RecoveryExecution', 'RecoveryPlanning', 'RecoveryHandover', 'PhysicalMotion'},
            'RunoutEvents': set(),
            'RenderSurface': set(),
            'SectionLayoutPolicy': set(),
            'SocketFraming': set(),
            'StateStore': set(),
            'TemperaturePresentation': {'MonitorTemperatureHistory'},
            'ThumbnailCache': set(),
            'ToolheadController': {'MonitorPermissions', 'ToolheadPolicy', 'PhysicalMotion'},
            'PhysicalMotion': set(),
            'ToolheadPolicy': set(),
            'TravelStates': set(),
            'UiStateStore': set(),
            'UploadController': {'MultipartUpload', 'MoonrakerProtocol', 'PrinterConfig'},
            'WebRtcRuntime': {'WebRtcTls', 'WebRtcWheels'},
            'WebRtcStream': {'WebRtcTls'},
            'WebRtcTls': set(),
            'WebRtcWheels': {'RuntimeMirror'},
            'WhatsNew': set(),
            'WhatsNewOverlay': {'PluginPaths', 'WhatsNew'},
        }
        # Cura adapters sanctioned to import cura APIs.
        cura_exceptions = {"CuraOutputWriter", "MoonrakerFollowerMachineAction", "MoonrakerMonitorModel", "MoonrakerOutputDevice", "PrinterBinding", "ToolheadSimulationPass"}
        # The output plugin and Machine Action receive the follower at the
        # documented composition boundary; PrinterConfig and BedMeshPresenter
        # only contain the string inside preference-key literals.
        follower_exceptions = {"BedMeshPresenter", "MoonrakerFollowerMachineAction", "MoonrakerOutputDevicePlugin",
                               "PrinterConfig", "MoonrakerMonitorModel"}  # plugin-namespaced preference keys / file names
        # The allowed set must cover every plugin module: an unlisted
        # module would silently skip the whole check.
        discovered = {path.stem for path in PLUGINS.rglob("*.py")} - {"__init__"}
        self.assertEqual(set(allowed), discovered)
        for module, dependencies in allowed.items():
            source = (PLUGINS / (module + ".py")).read_text(encoding="utf-8")
            # `from . import X` names its modules in the aliases, not in
            # node.module (which is None there): reading only node.module
            # silently imported None into the set.
            imported = set()
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, ast.ImportFrom) and node.level:
                    imported |= imported_names(node)
            self.assertLessEqual(imported, dependencies, module)
            if module not in follower_exceptions:
                self.assertFalse(any(
                    isinstance(node, ast.Attribute) and node.attr == "_follower"
                    or isinstance(node, ast.Name) and node.id == "_follower"
                    for node in ast.walk(ast.parse(source))), module)
            if module not in cura_exceptions:
                self.assertNotIn("from cura.", source, module)

    def test_no_monkeypatching_of_cura_or_uranium_classes(self):
        # The architectural invariant (the review's ruling): production
        # plugin code never assigns to methods or attributes on classes
        # imported from Cura/Uranium — the renderer integration rides
        # the public APIs. The retired patch module must not reappear;
        # the nozzle lifecycle repair is the sanctioned exception, its
        # own module, public APIs only.
        self.assertFalse((PLUGINS / "RendererAdaptation.py").is_file())
        self.assertTrue((PLUGINS / "NativeNozzleLifecycle.py").is_file())
        for path in PLUGINS.rglob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=path.name)
            foreign = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module and (
                        node.module == "UM" or node.module.startswith("UM.")
                        or node.module == "cura" or node.module.startswith("cura.")):
                    foreign.update(alias.asname or alias.name for alias in node.names)
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) \
                                and target.value.id in foreign:
                            self.fail(f"{path.name}: assigns to the Cura/Uranium class "
                                      f"{target.value.id}.{target.attr} — the public-API-only invariant")
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                        and node.func.id == "setattr" and node.args \
                        and isinstance(node.args[0], ast.Name) and node.args[0].id in foreign:
                    self.fail(f"{path.name}: setattr on the Cura/Uranium class {node.args[0].id}")

    def test_local_import_graph_is_acyclic(self):
        def dependencies(path):
            return {name for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
                    if isinstance(node, ast.ImportFrom) and node.level
                    for name in imported_names(node)}

        graph = {path.stem: dependencies(path)
                 for path in PLUGINS.rglob("*.py") if path.stem != "__init__"}
        done = set()
        def visit(name, stack):
            if name in done or name not in graph: return
            self.assertNotIn(name, stack, " -> ".join(stack + [name]))
            for dependency in graph[name]: visit(dependency, stack + [name])
            done.add(name)
        for name in graph: visit(name, [])

    def test_external_integrations_never_access_private_follower_members(self):
        for path in PLUGINS.rglob("*.py"):
            if path.name in {"MoonrakerPrintFollower.py", "FollowerRuntime.py"}: continue
            source = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"(?:self\.)?_follower\._\w+", source), path.name)
            self.assertIsNone(re.search(r'(?:getattr|setattr)\([^,]*follower,\s*[\"\']_', source), path.name)

    def test_only_shared_transport_constructs_network_managers(self):
        # CameraBridge and the MJPEG renderer are the sanctioned
        # camera-side owners: the republisher's upstream fetches and
        # the pane's stream view are their own lanes, not request
        # paths of the shared transport.
        owners = []
        for path in PLUGINS.rglob("*.py"):
            source = path.read_text(encoding="utf-8")
            if "QNetworkAccessManager(" in source: owners.append(path.name)
            self.assertNotIn("QWebSocket", source, path.name)
            self.assertNotIn("_pref_str(", source, path.name)
            self.assertNotIn("_pref_bool(", source, path.name)
        self.assertEqual(sorted(owners), ["CameraBridge.py", "MoonrakerMJPGImage.py", "MoonrakerTransport.py"])

    def test_network_replies_connect_into_bound_handlers_not_bare_closures(self):
        # A live crash report: a SIGSEGV in PyQtSlot::call
        # on the main thread, delivered from a QtNetwork signal right
        # after the file-manager popup opened. A bare closure connected
        # to QNetworkReply.finished is a use-after-free trap in PyQt —
        # every reply connection must follow the transport's pattern:
        # the reply registered in a dict, the signal connected via a
        # default-argument lambda into a bound method of the owning
        # QObject, so nothing can be collected mid-flight.
        for path in PLUGINS.rglob("*.py"):
            source = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"\.finished\.connect\(finished\)", source), path.name)
            # PyQt6 enums never equal plain ints: ``error() != 0`` is
            # ALWAYS true and failed every successful thumbnail fetch
            # (a live report). Compare against the enum.
            self.assertIsNone(re.search(r"\.error\(\)\s*[!=]=\s*0\b", source), path.name)
        thumbnails = (PLUGINS / "ThumbnailCache.py").read_text(encoding="utf-8")
        self.assertIn("self._replies[relpath] = reply", thumbnails)
        self.assertIn(
            "lambda r=reply, p=relpath, g=generation, t=path, l=large: self._finished(p, r, g, t, l)",
            thumbnails,
        )
        # Uranium's Signal stores plain functions weakly — a lambda
        # connected to Message.actionTriggered is collected before the
        # click and the button lands on nothing (the live report).
        # Message actions connect bound methods only.
        device = (PLUGINS / "MoonrakerOutputDevice.py").read_text(encoding="utf-8")
        self.assertNotIn("actionTriggered.connect(lambda", device)
        self.assertIn("actionTriggered.connect(self._on_message_action", device)

    def test_redirect_policy_guards_the_api_key(self):
        # The X-Api-Key rides redirects unless the transport pins the
        # same-origin redirect policy (round-2 security F1) — the pin
        # exists because a dropped policy is invisible to the suite.
        transport = (PLUGINS / "MoonrakerTransport.py").read_text(encoding="utf-8")
        self.assertIn("SameOriginRedirectPolicy", transport)

    def test_qt_adapters_do_not_own_worker_or_http_implementations(self):
        for module in ("MoonrakerPrintFollower", "MoonrakerMonitorModel", "MoonrakerOutputDevice"):
            source = (PLUGINS / (module + ".py")).read_text(encoding="utf-8")
            for forbidden in ("QNetworkAccessManager", "QNetworkReply", "ThreadPoolExecutor", "Thread(", "build_index_from_file"):
                self.assertNotIn(forbidden, source, module)

    def test_preview_qml_keeps_public_workflow(self):
        card = (PLUGINS / "MoonrakerPreviewCard.qml").read_text(encoding="utf-8")
        self.assertIn('text: "Load current print"', card)
        self.assertIn('base.followingPaused ? "Attach" : "Detach"', card)
        self.assertIn("This does not pause the printer.", card)
        # The ONE-card refactor: no second preview card document exists.
        self.assertFalse((PLUGINS / "EmptyPreviewLoadButton.qml").exists())
        self.assertFalse((PLUGINS / "PreviewActionPanelControls.qml").exists())

    def test_removed_preference_api_and_private_follower_access_are_absent(self):
        for path in PLUGINS.rglob("*.py"):
            source = path.read_text(encoding="utf-8")
            self.assertNotIn("self._pref_", source, path.name)
            self.assertNotIn("self._follower._", source, path.name)

    def test_runtime_sources_do_not_contain_release_nicknames(self):
        # Short-form release nicknames stay banned; a full version
        # (v3.0.0) is not a nickname and is always written X.Y.Z.
        for path in PLUGINS.rglob("*"):
            if path.suffix in {".py", ".qml"}:
                source = without_source_notice(path.read_text(encoding="utf-8"))
                self.assertIsNone(re.search(r"\bv3\b(?!\.\d)", source, re.I), path.name)

    def test_qt_imports_name_the_module_that_owns_the_class(self):
        # QHostAddress broke the plugin on Cura 5.13's bundled PyQt6:
        # the container's build re-exports it from QtCore, so the gates
        # stayed green while the real Cura raised ImportError at plugin
        # registration. Pin EVERY Qt import against the module that
        # owns the class — newer PyQt6 re-exports liberally, older
        # bundled builds do not.
        owners = {
            "QAbstractListModel": "QtCore",
            "QAbstractSocket": "QtNetwork",
            "QTcpSocket": "QtNetwork",
            "QSslSocket": "QtNetwork",
            "QTcpServer": "QtNetwork",
            "QByteArray": "QtCore",
            "QCoreApplication": "QtCore",
            "QFile": "QtCore",
            "QIODevice": "QtCore",
            "QLocale": "QtCore",
            "QModelIndex": "QtCore",
            "QObject": "QtCore",
            "QPointF": "QtCore",
            "QRect": "QtCore",
            "QRectF": "QtCore",
            "QSettings": "QtCore",
            "QThread": "QtCore",
            "QRunnable": "QtCore",
            "QThreadPool": "QtCore",
            "QTimer": "QtCore",
            "QBuffer": "QtCore",
            "QUrl": "QtCore",
            "QVariant": "QtCore",
            "Qt": "QtCore",
            "qInstallMessageHandler": "QtCore",
            "qWarning": "QtCore",
            "QColor": "QtGui",
            "QDesktopServices": "QtGui",
            "QFont": "QtGui",
            "QFontMetrics": "QtGui",
            "QGuiApplication": "QtGui",
            "QImage": "QtGui",
            "QImageReader": "QtGui",
            "QOpenGLContext": "QtGui",
            "QSurfaceFormat": "QtGui",
            "QMatrix4x4": "QtGui",
            "QVector3D": "QtGui",
            "QVector4D": "QtGui",
            "QQuickFramebufferObject": "QtQuick",
            "QSize": "QtCore",
            "QOpenGLTextureBlitter": "QtOpenGL",
            "QOpenGLBuffer": "QtOpenGL",
            "QOpenGLFramebufferObject": "QtOpenGL",
            "QOpenGLFramebufferObjectFormat": "QtOpenGL",
            "QOpenGLShader": "QtOpenGL",
            "QOpenGLShaderProgram": "QtOpenGL",
            "QOpenGLVersionFunctionsFactory": "QtOpenGL",
            "QOpenGLVersionProfile": "QtOpenGL",
            "QOpenGLVertexArrayObject": "QtOpenGL",
            "QPixmap": "QtGui",
            "QPainter": "QtGui",
            "QPainterPath": "QtGui",
            "QPen": "QtGui",
            "QPolygonF": "QtGui",
            "QColorConstants": "QtGui",
            "QHostAddress": "QtNetwork",
            "QNetworkAccessManager": "QtNetwork",
            "QNetworkReply": "QtNetwork",
            "QNetworkRequest": "QtNetwork",
            "QHttpMultiPart": "QtNetwork",
            "QHttpPart": "QtNetwork",
            "QSGFlatColorMaterial": "QtQuick",
            "QSGGeometry": "QtQuick",
            "QSGMaterial": "QtQuick",
            "QSGMaterialType": "QtQuick",
            "QSGMaterialShader": "QtQuick",
            "QSGGeometryNode": "QtQuick",
            "QSGNode": "QtQuick",
            "QSGTransformNode": "QtQuick",
            "QSGRendererInterface": "QtQuick",
            "QQuickItem": "QtQuick",
            "QQuickPaintedItem": "QtQuick",
            "QQuickWindow": "QtQuick",
            "QOffscreenSurface": "QtGui",
            "QVector2D": "QtGui",
            "QMessageBox": "QtWidgets",
            "QFileDialog": "QtWidgets",
            "QStandardPaths": "QtCore",
            "QAbstractAnimation": "QtCore",
            "QEasingCurve": "QtCore",
            "QPropertyAnimation": "QtCore",
            "QMetaObject": "QtCore",
            "QQmlComponent": "QtQml",
            "QQmlEngine": "QtQml",
            "qmlEngine": "QtQml",
            "qmlRegisterType": "QtQml",
        }
        import ast
        for path in PLUGINS.rglob("*.py"):
            try:
                tree = ast.parse(path.read_text(encoding="utf-8"), filename=path.name)
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.ImportFrom) or not str(node.module or "").startswith("PyQt6."):
                    continue
                imported_module = str(node.module).split(".", 1)[1]
                for alias in node.names:
                    name = alias.name
                    if name.startswith("pyqt"):
                        continue  # the signal/slot machinery is QtCore's API
                    if name not in owners:
                        self.fail(f"{path.name}: {name} has no owners-map entry — "
                                  f"name the Qt module that owns it")
                    if owners[name] != imported_module:
                        self.fail(f"{path.name}: {name} belongs to PyQt6.{owners[name]}, "
                                  f"not PyQt6.{imported_module}")

    def test_source_contains_no_private_network_examples_or_literal_api_key(self):
        candidates = (list(PLUGINS.rglob("*")) + list((ROOT / "tools").rglob("*"))
                      + list(ROOT.glob("*")) + list((ROOT / "docs").rglob("*")))
        text = "\n".join(p.read_text(errors="replace") for p in candidates if p.is_file() and p.suffix.lower() in {".py", ".qml", ".md", ".json", ".txt"})
        # 127/8 is always the local machine and stays permitted; the
        # gate protects against real private LAN ranges leaking.
        for pattern in (r"\b10\.\d+\.\d+\.\d+\b", r"\b192\.168\.\d+\.\d+\b", r"\b172\.(?:1[6-9]|2\d|3[01])\.\d+\.\d+\b"):
            self.assertIsNone(re.search(pattern, text))
        self.assertIsNone(re.search(r"api_key\s*[=:]\s*[\"'][^\"']+[\"']", text, re.I))


class CompositionStructureTests(unittest.TestCase):
    """The composition rules: what constructs what, and what nothing else owns."""

    def test_exact_service_boundaries_exist_without_duplicate_wrappers(self):
        required = (
            "RemoteJobService.py", "RemoteFileService.py", "GCodeIndexService.py",
            "PreviewFollower.py", "PauseScheduleService.py", "CuraLifecycleBridge.py",
            "MoonrakerSession.py",
        )
        for name in required:
            self.assertTrue((PLUGINS / name).is_file(), name)
        redundant = (
            "PrintTracker.py", "GCodeRepository.py", "PreviewController.py", "PauseScheduler.py",
            "FollowerSession.py", "FollowerStateBridge.py", "MoonrakerMonitorSession.py",
            "MoonrakerOutputSession.py", "NativeNozzleFallback.py",
        )
        for name in redundant:
            self.assertFalse((PLUGINS / name).exists(), name)

    def test_runtime_is_construction_and_teardown_only(self):
        tree = ast.parse((PLUGINS / "FollowerRuntime.py").read_text(encoding="utf-8"))
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef))
        self.assertEqual(cls.bases, [])
        self.assertEqual({n.name for n in cls.body if isinstance(n, ast.FunctionDef)}, {"__init__", "close"})
        self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "super" for n in ast.walk(cls)))

    def test_runtime_composition_is_complete_and_has_no_private_http_stack(self):
        runtime = (PLUGINS / "FollowerRuntime.py").read_text(encoding="utf-8")
        tree = ast.parse(runtime)
        relative_modules = set().union(*(
            imported_names(node) for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom) and node.level))
        for name in RUNTIME_COMPONENTS:
            module = name[:-3]
            self.assertIn(module, relative_modules, module)
            self.assertTrue((PLUGINS / name).is_file(), name)
        implementation = "\n".join(
            (PLUGINS / name).read_text(encoding="utf-8")
            for name in ("FollowerRuntime.py",) + RUNTIME_COMPONENTS
        )
        self.assertNotIn("QNetworkAccessManager", implementation)
        self.assertNotIn("QNetworkRequest", implementation)

    def test_domain_constructors_do_not_accept_whole_follower_or_model(self):
        # The output plugin and Machine Action are the sanctioned composition
        # boundary that receives the follower facade; every other component
        # takes explicit capabilities only.
        for name in ("BedMeshPresenter", "BedMeshSceneNode", "CuraAdapter", "CuraIntegration", "CuraLifecycleBridge",
                     "CuraOutputWriter", "DownloadStream", "FollowController", "GCodeIndex", "GCodeIndexService",
                     "LoadStateTracker", "MonitorCamera", "MonitorCommands", "MonitorControls", "MonitorData", "MonitorFormatting",
                     "MonitorTuning", "MoonrakerClient", "MoonrakerMonitorModel", "MoonrakerPrintFollower",
                     "MoonrakerProtocol", "MoonrakerSession", "MoonrakerTransport", "NextPausePipeline",
                     "PauseController", "PauseScheduleService", "PreviewFollower", "PreviewFormatting",
                     "PreviewMotion", "PreviewPresentation", "PreviewToolheadPresentation", "PreviewSmoothing", "PrintCoordinator",
                     "PrintStartOwner", "PrinterBinding", "PrinterConfig", "PrintState",
                     "ConsoleController", "ConsolePolicy", "RemoteFileService", "RemoteJobService",
                     "ToolheadController", "ToolheadPolicy", "FilesViewModel", "UiStateStore", "UploadController",
                     "PluginPersistence", "PersistenceMigration", "MigrationNotice"):
            source = (PLUGINS / (name + ".py")).read_text(encoding="utf-8")
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, ast.FunctionDef) and node.name == "__init__":
                    self.assertFalse({arg.arg for arg in node.args.args} & {"follower", "model", "context"}, name)
            self.assertNotIn("__getattr__", source)

    def test_public_follower_is_thin_and_coordinator_uses_exact_services(self):
        facade = (PLUGINS / "MoonrakerPrintFollower.py").read_text(encoding="utf-8")
        root = (PLUGINS / "FollowerRuntime.py").read_text(encoding="utf-8")
        coordinator = (PLUGINS / "PrintCoordinator.py").read_text(encoding="utf-8")
        self.assertLess(len(without_source_notice(facade).splitlines()), 85)
        self.assertIn("class MoonrakerPrintFollower(QObject, Extension)", facade)
        for token in (
            "RemoteFileService", "GCodeIndexService", "PreviewFollower", "PauseController", "CuraIntegration",
        ):
            self.assertIn(token, root)
        self.assertIn("RemoteJobService", coordinator)
        self.assertNotIn("Mixin", root)

    def test_monitor_core_and_peripheral_json_use_shared_transport(self):
        client = (PLUGINS / "MoonrakerClient.py").read_text(encoding="utf-8")
        session = (PLUGINS / "MoonrakerSession.py").read_text(encoding="utf-8")
        monitor = (PLUGINS / "MonitorData.py").read_text(encoding="utf-8")
        transport = (PLUGINS / "MoonrakerTransport.py").read_text(encoding="utf-8")
        self.assertIn("MoonrakerSession", client)
        self.assertIn("self._session.transport.send_json", client)
        self.assertIn("MoonrakerHttpTransport", session)
        self.assertIn("_client.transport.send_json", monitor)
        self.assertIn("_client.force_refresh", monitor)
        self.assertNotIn("status_endpoint", monitor)
        self.assertNotIn("QNetworkAccessManager", monitor)
        self.assertIn("QNetworkAccessManager", transport)
        self.assertNotIn("QNetworkAccessManager", client)
        self.assertNotIn("QWebSocket", client)
        # The 4.0.0 restatement (H7/E8): the word ban becomes structural
        # assertions — the mode is a symbol, the socket is reached through
        # the session (never imported by the client), and both feeds
        # admit through one entry point.
        self.assertIn("feed_mode", client)
        self.assertNotIn("from .MoonrakerSocket", client)
        self.assertIn("admit_status", client)

    def test_output_and_follower_reuse_shared_transport(self):
        output = (PLUGINS / "UploadController.py").read_text(encoding="utf-8")
        follower_transport = (PLUGINS / "RemoteFileService.py").read_text(encoding="utf-8")
        self.assertIn("transport.send_json", output)
        multipart = (PLUGINS / "MultipartUpload.py").read_text(encoding="utf-8")
        self.assertIn("MultipartUpload(self._client.transport, self)", output)
        self.assertIn("self._transport.network.post", multipart)
        self.assertNotIn("QHttpMultiPart(", output)
        self.assertNotIn("QNetworkAccessManager", output)
        self.assertIn("self._transport.send_json", follower_transport)
        self.assertIn("self._transport.request", follower_transport)
        self.assertIn("self._transport.network.get", follower_transport)

    def test_connection_probe_reuses_transport_implementation_but_is_isolated(self):
        action = (PLUGINS / "MoonrakerFollowerMachineAction.py").read_text(encoding="utf-8")
        self.assertIn("MoonrakerHttpTransport", action)
        self.assertIn("self._probe_transport", action)
        self.assertIn("self._probe_transport.send_json", action)
        self.assertNotIn("QNetworkAccessManager", action)

    def test_transport_centralizes_cancellation_generation_and_observability(self):
        source = (PLUGINS / "MoonrakerTransport.py").read_text(encoding="utf-8")
        for token in (
            "self._generation", "cancel_owner", "cancel_all", "request_id",
            "category=", "elapsed_ms=", "TransportMetrics", "average_elapsed_ms",
        ):
            self.assertIn(token, source)

    def test_output_reuses_shared_readiness(self):
        source = (PLUGINS / "UploadController.py").read_text(encoding="utf-8")
        self.assertIn("self._client.connected", source)
        self.assertIn("self._upload()", source)
        self.assertNotIn("getvalue()", source)
        multipart = (PLUGINS / "MultipartUpload.py").read_text(encoding="utf-8")
        self.assertIn("part.setBodyDevice(source)", multipart)
        self.assertNotIn("getvalue()", multipart)

    def test_active_machine_switch_resets_session_before_new_binding(self):
        source = (PLUGINS / "PrinterBinding.py").read_text(encoding="utf-8")
        start = source.index("def _machine_changed")
        end = source.index("def _apply", start)
        switch = source[start:end]

        invalidate_pos = switch.index("self._client.stop()")
        assign_pos = switch.index("self._machine_id, self._machine_name = machine_id, name")
        apply_pos = switch.index("self._apply()")

        self.assertLess(invalidate_pos, assign_pos)
        self.assertLess(assign_pos, apply_pos)

        client = (PLUGINS / "MoonrakerClient.py").read_text(encoding="utf-8")
        self.assertIn("def stop(self, *, reset_session: bool = True)", client)
        self.assertIn("if reset_session:\n            self._session.reset()", client)

    def test_specialised_follower_replies_validate_lifecycle_and_job_identity(self):
        files = (PLUGINS / "RemoteFileService.py").read_text(encoding="utf-8")
        pause = (PLUGINS / "PauseController.py").read_text(encoding="utf-8")
        upload = (PLUGINS / "UploadController.py").read_text(encoding="utf-8")
        for source in (files, pause):
            self.assertIn("generation != self._generation", source)
            self.assertIn("job != self._job", source)
        self.assertIn("self._session == self._client.session.generation", upload)
        self.assertIn("self._machine_id == self._active_identity()[0]", upload)


if __name__ == "__main__":
    unittest.main()
