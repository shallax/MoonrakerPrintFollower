# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
# Licensed under GNU GPLv3 (version 3 only); see LICENSE.
#
# Selected release and Git history (newest first; original provenance retained):
# 2026-12-18 — 6.0.2: Describe WebRTC playback, Live badge labels and removal of endstop polling.
# 2026-11-09 — 6.0.1: Add stable Cura 5.14.0 harness notes.
# 2026-10-20 — 6.0.0: Describe narrower reusable APIs and keep the release summary within the default view.
# 2026-10-19 — 6.0.0: Explain batch macro review and clearer setup section headings.
# 2026-10-19 — 6.0.0: Describe shipped changes without claiming product finality.
# 2026-10-19 — 6.0.0: Qualify beta support without claiming an upstream renderer repair.
# 2026-10-18 — 6.0.0: Mention camera stability and corrected printer layer numbering.
# 2026-10-18 — 6.0.0: Describe final recovery, temperature and whole-product reliability changes.
# 2026-10-18 Complete print recovery controls, temperature adjustment and release documentation
# 2026-10-13 Implement interrupted print recovery handover
# 2026-09-15 4.1.0: the one-time what's-new popup, proven through the harness

"""The what's-new content and its once-per-version marker logic.

The overlay shows once per installation, per version: the persisted
state carries the last SEEN version, and a mismatch with the content
list's head (the shipped version) shows the popup.

The content is hand-curated for the popup — every release carries a
headline (what the version IS, in one or two sentences) and a short,
user-facing bullet list. It deliberately reads like release notes
for a user, not the maintainer-level detail CHANGELOG.md keeps; the
release checklist updates this list alongside the version bump, and
the latest-version pin in tests/test_whatsnew.py fails a release
that bumps the package version without a matching entry.

Shipped release notes are FROZEN: a later release adds its own entry
and never edits the older ones — the frozen-history pin in
tests/test_whatsnew.py enforces it mechanically.

Qt-free on purpose: the pure logic is unit-testable outside the
container.
"""
from __future__ import annotations

from typing import List, Tuple

# One entry per release, latest first.
WHATS_NEW: Tuple[dict, ...] = (
    {
        "version": "6.0.2",
        "headline": "Version 6.0.2 adds optional WebRTC cameras and lets Klipper idle while Cura is connected.",
        "items": (
            "The Monitor detects Creality, go2rtc and MediaMTX WebRTC cameras. Choose Set up WebRTC and approve the download if the optional packages are missing. MJPEG cameras continue to work without setup.",
            "The Monitor's Live badge shows whether the camera is using WebRTC, MJPEG, or snapshots. WebRTC supports large H.264 keyframes from high-bitrate webcams.",
            "The Toolhead Endstops readout and its background queries have been removed. Klipper can now idle without those queries resetting its timer.",
        ),
    },
    {
        "version": "6.0.1",
        "headline": "Version 6.0.1 updates the Cura harness baseline to stable 5.14.0.",
        "items": (
            "Build scripts, CI release gates and the UI version sweep now use stable Cura 5.14.0.",
        ),
    },
    {
        "version": "6.0.0",
        "headline": "Version 6.0.0 adds interrupted-print recovery, heater controls and reliability fixes across the plugin.",
        "items": (
            "Recover a paused print or an unloaded G-code file from an exact layer and move. The live point is pre-filled without detaching; you can also select earlier or future points. Ordinary Resume remains separate.",
            "Check the G-code without moving the printer. Unclassified macros are listed together with setup instructions; setup sections have clear headings. Review each action before starting. Angled 3D, top, front and side diagrams show the nozzle, restart point, recorded printed paths and bed bounds to scale, with coloured XYZ axes.",
            "Set return clearance above the selected layer, optional priming XYZ, extrusion amount and speed, and a priming dwell (5 seconds by default). Low prime heights rise to restart Z + 5 mm; travel respects the printer's Z ceiling. After purging, return X/Y before lowering; lift first if below clearance. There is no dwell at the restart point.",
            "Use point selects a stop bookmark; Remove deletes it. Bookmarks and printed paths are estimates, not proof of deposited filament. After starting recovery, Dismiss returns to Print Follower without cancelling it. Reopened dialogs reset their scroll and preview step.",
            "Adjust each heater in Temperatures with a slider or 1, 5, 10 and 25 degree bumps, within limits read from Moonraker. Temperature profiles remain available while printing; cooldown also works without saved profiles.",
            "Cura 5.14 beta 1 is supported alongside 5.13 in CI and the UI version sweep. Recovery also works without a runout sensor.",
            "Fixes cover printer layer numbering, file ordering/stale actions, frozen-camera detection, macOS camera stability and queued heater changes. Developers can reuse indexing, caches, geometry and raster/scene-graph APIs through the documented Python library.",
        ),
    },
    {
        "version": "5.4.0",
        "headline": "Version 5.4.0 keeps optional detection and STEP downloads with the matching plugin release.",
        "items": (
            "After you opt in, the Obico model, ONNX Runtime and STEP reader download from this version's GitHub release. Existing verified downloads remain cached.",
            "Windows STEP import uses your installed Microsoft Visual C++ x64 runtime. If it is missing, Following settings links to Microsoft's official installer.",
            "Middle drag pans the webcam. Middle or right drag pans Print Follower; left drag continues to work on both.",
        ),
    },
    {
        "version": "5.3.0",
        "headline": "Version 5.3.0 adds Preview toolhead controls, material finishes, reflections and animated fan bodies.",
        "items": (
            "STEP retains material annotations, transparency and separate body occurrences. Recognized material names choose visual finishes automatically; Surface detail adds subtle plastic grain, with zero restoring smooth surfaces.",
            "Select bodies or CAD faces to assign material types and adjust roughness, reflectivity and opacity independently. Temporary paint colours identify types; separate resets restore imported appearance, and Cancel discards the draft.",
            "Reflect the bed and visible G-code with six complete environment faces captured around the toolhead centre. Enable reflections switches the effect on or off; glass retains its transparency.",
            "Reflections retain more detail and blend between completed captures as the toolhead moves. Thin printed paths have smoother capture edges, and detected flat beds track motion between captures.",
            "Large previews share print-path graphics storage and reuse cached rendering work. Lighting retains full detail while reducing surface and output storage when illuminated coverage permits; inactive caches are released.",
            "Smooth path preserves motion between telemetry updates and catches up after delayed frames without advancing beyond the latest observation.",
            "Pick whole fan bodies, inspect and confirm their axis, and set visual speed, direction and blur. Optionally follow read-only printer fan telemetry: measured RPM wins, otherwise power scales your visual full-speed RPM and is labelled estimated. Missing readings stop rotation; no fan commands are sent.",
            "Find Toolhead at the top left beneath the Preview stage menu. Collapse it left and reopen it with the right-pointing arrow; Cura's object list and perspective controls remain available.",
            "Jog with the compass and Z arrows. Select a preset on the snapping distance slider or type an exact distance; the handle follows values between presets.",
            "Read physical XYZ positions and move to absolute G-code coordinates. Leave target axes blank to keep them unchanged. Homing and supported levelling, bed-mesh and motor actions are available while idle.",
            "Jog and Move-to share Monitor's queue and check fresh firmware position and upper travel limits before each move. G-code zero is allowed on each axis; moves below zero are rejected. Firmware handles bed compensation. Pause a print explicitly before jogging; unavailable checks show a reason.",
            "Z-offset down/up nudges and reset remain available during printing. These are operator calibration controls without client bed-clearance or homing checks; firmware decides whether the adjustment can execute.",
            "Toolhead, View Options and Print Follower have matching boxed titles with hover and keyboard-focus highlighting, in light and dark themes.",
            "Selected-layer ETA clocks now show additional days, and the webcam zoom control is narrower while still fitting 800%.",
        ),
    },
    {
        "version": "5.2.0",
        "headline": "Version 5.2.0 brings your toolhead into Cura Preview, with live positioning, custom models and coloured lighting.",
        "items": (
            "Import STL or coloured STEP/STP in Following settings, or use Set up custom toolhead in View Options. STEP offers an optional local CAD reader download.",
            "Choose True position for live travel and parking, regardless of loaded G-code. Smooth path follows the toolpath smoothly. Both work with Cura’s standard nozzle or a custom model.",
            "Configure the model in a shaded preview: right-drag to rotate, middle-drag to pan and scroll to zoom. Keep the automatic nozzle anchor or place it with a left-click or precise XYZ coordinates.",
            "Add outward-facing coloured lights, adjust their brightness live and optionally paint their faces. Remove a light to restore its face colour. Save keeps the model, nozzle and lights for each printer.",
            "View Options groups opacity, lighting, object banners and bed mesh. Fade the model and its lights together, switch all lighting off, or choose whether lights affect the bed and printed models.",
            "Untick Show custom toolhead model to restore Cura's standard nozzle. Custom controls stay out of the way until you upload a model.",
            "Rendering reuses unchanged geometry and lighting, object banners avoid unnecessary rebuilds, and the loading row disappears when idle.",
        ),
    },
    {
        "version": "5.1.0",
        "headline": "Version 5.1.0 adds object-name banners and more compact "
            "controls to Cura Preview.",
        "items": (
            "Turn object banners on in the collapsible Object banners bar. "
            "Choose all banners or show them only while hovering over objects.",
            "On loaded G-code, hover follows object footprints and shows "
            "every object under the pointer, including overlapping ones. "
            "Footprint hover is approximate because Cura does not provide "
            "per-object picking for toolpaths.",
            "Hovered banners stand out while the others fade. Crowded "
            "banners keep their leaders attached to object centres, and "
            "long names scroll back and forth.",
            "When the print and G-code provide object data, banners can "
            "show each object's progress and estimated finish time. "
            "Banners disappear when the loaded G-code is not the current print.",
            "Collapse the Moonraker Print Follower Preview card to keep "
            "Attach or Detach and Load current print in a smaller pane.",
        ),
    },
    {
        "version": "5.0.0",
        "headline": "Version 5.0.0 introduces optional local print-failure "
            "detection using your selected webcam and Cura computer.",
        "items": (
            "After you opt in, setup downloads and verifies the model and "
            "CPU runtime, then checks that inference works on this computer. "
            "There is no cloud account, video upload or server to run. "
            "Detection watches while Cura and its Monitor are open.",
            "The Detection settings tab handles shared setup, a global switch "
            "and health checks. Each printer has its own Enable checkbox, "
            "sensitivity, advanced bounds and initial safe period.",
            "Draw up to four monitored regions on a webcam. They are saved "
            "for that printer and camera; the image is cropped to their "
            "bounds and pixels outside them are excluded. Their outlines "
            "hide when detection is off.",
            "A new camera learns its baseline from six analysed frames before "
            "scoring. Reset training data for one camera from Webcam, or "
            "for every camera on a printer from Detection settings. "
            "Your monitored regions stay saved.",
            "A fresh signal during an active print colours the webcam frame "
            "green, amber or red. Before analysis it stays neutral; the "
            "score is not a probability. Drag the scale left to show a "
            "line or just the number.",
            "Notifications and automatic pause are separate opt-ins. A pause "
            "attempt is guarded before its command is sent. Re-arm automatic "
            "pause can allow another attempt during the same print.",
            "An alert names the printer, has an Acknowledge button, and is "
            "repeated a few times while it stands unacknowledged. Detection "
            "settings can show the folder holding the frame that raised an "
            "alert and each print's score timeline.",
            "The Print Follower popover shows the estimated time to reach "
            "the layer you pick while it is detached, down to the point you "
            "select inside it, so a look ahead says exactly how long the "
            "wait is.",
            "The mini Bed Mesh, Exclude Object Picker and Print Follower beds "
            "fill the available pane width, keeping rectangular beds in "
            "proportion. Antialiasing also smooths the Follower and Picker grids.",
            "Klipper's Apply Z offset can stage a probe or endstop adjustment "
            "when the target is clear; Save configuration remains separate.",
            "Detection can miss failures or raise false alarms. Do not rely "
            "on it instead of normal print supervision and safety measures.",
        ),
    },
    {
        "version": "4.6.2",
        "headline": "Version 4.6.2 adds optional axis arrows to the build "
            "plate, alongside smaller internals and "
            "interface fixes.",
        "items": (
            "The Print Follower and object picker beds show red X and green "
            "Y direction arrows on their borders. The saved Axis arrows "
            "checkbox in Print Follower switches them off in both views "
            "without hiding the grid or print.",
            "Print Follower controls stay in place while you zoom, and "
            "the pause schedule's Clear button stays readable.",
            "A thumbnail that fails to start no longer rebuilds the whole "
            "file listing. File refusals appear in the file popup.",
            "Full G-code, its index and prepared layers now survive Cura "
            "restarts in a per-printer cache. The source is saved atomically, "
            "and each print is evicted as a whole in least-recently-used "
            "order; the default limit is 2048 MiB (older default settings "
            "migrate, while new explicit limits remain).",
            "A missing source shows a flipping hourglass while its identity "
            "is resolved and a byte-based download bar while it arrives, "
            "even with a cached index. Failures show an unavailable state; "
            "transient downloads retry briefly, while refusals wait for Load.",
            "The Monitor, camera, file browser and other internals have "
            "been split into smaller parts.",
        ),
    },

    {
        "version": "4.6.1",
        "headline": "Version 4.6.1 lets Print Follower track vase prints "
            "smoothly, including the move from flat layers into a spiral.",
        "items": (
            "Vase prints now follow the nozzle's rising path through layer "
            "changes, including the transition from flat layers into "
            "the spiral. Ordinary flat layers keep their path tracking.",
            "The previous layer fades as the new layer appears, and the "
            "toolhead moves toward its first observed position instead "
            "of jumping there.",
            "You can detach and scrub the Print Follower while the print "
            "is waiting to reach its first indexed layer.",
            "At 5 FPS or below, webcams with a snapshot URL switch off the "
            "MJPEG stream and poll snapshots to save bandwidth. The green "
            "FPS range appears only when that option is available.",
            "Camera zoom and FPS touchpad scrolling match Print Follower "
            "zoom, and the auxiliary and console interval handles no "
            "longer jump to their maximum when grabbed.",
            "Developers can build and test natively on macOS or Windows "
            "with the same Make commands. Docker is still available by "
            "choice on either platform.",
        ),
    },

    {
        "version": "4.6.0",
        "headline": "Version 4.6.0 brings your build plate to Monitor, with a "
            "GPU Print Follower, smooth live motion and Cura Preview colours.",
        "items": (
            "The Print Follower and object picker now render on the GPU. "
            "Pan, smooth zoom, layer scrubbing and width changes stay light; "
            "the last complete frame stays visible while a layer loads.",
            "With Smooth path progress enabled, lines draw progressively and the "
            "toolhead follows the indexed path, including curves. Preview "
            "and Monitor share live motion tracking. Keep centred follows "
            "the toolhead until you pan.",
            "Choose any of Cura Preview's six colour modes, with the same "
            "palette, print-wide gradients and multi-tool material colours. "
            "Travels show non-retracted, retracting, retracted and priming "
            "moves. Previous layers are solid; next layers are dashed; "
            "Layer ghost stays grey.",
            "Choose 1–8 px lines or True thickness, which estimates each "
            "extrusion's width from G-code. Anti-aliasing is optional. "
            "Retractions and Priming can show small hollow arrows after "
            "they occur, without crowding the zoomed-out view.",
            "The object map replaces the old list. Hover to read an object's "
            "name and state; triple-click to exclude it or restore it. "
            "The status line counts clicks and reports the outcome.",
            "Seek a layer to inspect it, scrub its progress, or schedule a "
            "pause at its end. The schedule shows ETAs and lists pauses "
            "already baked into the G-code as read-only.",
            "Indexing and preparation yield to the interface more often. "
            "Bounded memory caches and nearby-layer prefetch speed browsing; "
            "per-printer disk caches reuse prepared prints and resume "
            "interrupted preparation. Diagnostics controls their size and "
            "offers a software-renderer fallback.",
            "Webcam zoom is smooth. Restart last print remembers a file "
            "for this Cura session only and is disabled during an active "
            "print. Resume allows longer for hotend warming. Speed and "
            "extrusion multipliers accept 1–50,000%.",
            "Monitor polish includes two-decimal print progress, timestamps "
            "on Last action, clearer index-download states, aligned button "
            "text and legends, and hidden download controls that no longer "
            "accept clicks. The temperature chart samples once a second.",
        ),
    },

    {
        "version": "4.5.0",
        "headline": "Version 4.5.0 moves the plugin's settings into its own "
            "folder, so your configuration and console history carry over "
            "cleanly and Cura's configuration file stays its own.",
        "items": (
            "All of the plugin's saved data now lives in one "
            "MoonrakerPrintFollower folder beside Cura's settings — "
            "your printers, cameras and panel layout move across "
            "automatically on the first start, with a backup taken "
            "first.",
            "The Status pane's Position row reads in the axis colours, "
            "matching the collapsed readout and the Toolhead.",
            "Dark mode: the emergency-stop label is readable on the "
            "button's dark ground.",
            "The webcam now appears in milliseconds when you open "
            "the Monitor — the startup no longer restarts its own "
            "connection or applies the stream twice.",
            "The webcam stream now plays through the plugin's own "
            "engine: a healthy stream stays connected for as long "
            "as it runs instead of restarting every few seconds on "
            "large frames, playback paces smoothly with the newest "
            "frame winning, and re-announcing the same camera no "
            "longer interrupts it.",
            "As the Monitor window narrows, the Information, Printer "
            "status and Printer controls panes fold away on their own "
            "so the webcam keeps its room — widen the window and "
            "they come back. The webcam never collapses.",
            "The temperature chart stays light: a full 30 minutes of "
            "history no longer weighs on the Monitor page, the "
            "pop-over chart paints in the background, and hovering "
            "the chart no longer redraws it.",
            "The Monitor page publishes once per heartbeat, reads "
            "nothing from disk while it runs, and batches the "
            "console's writes — the page stays responsive on a "
            "chatty printer.",
            "Cura 5.7 or newer (SDK 8.7+) is now the floor — every "
            "version in between verifies end to end, with 5.11's "
            "preview limitation documented in the README.",
        ),
    },
    {
        "version": "4.4.0",
        "headline": "Version 4.4.0 is the configurable-sections release: every "
            "Monitor pane orders and hides its own sections, the collapsed "
            "panes gain live readouts, and the next scheduled pause is "
            "visible ahead of time.",
        "items": (
            "Each Monitor pane's sections can be reordered and hidden "
            "independently from a configure pop-over, and reset to "
            "defaults without touching the other panes.",
            "The collapsed panes now carry live readouts — temperatures, "
            "ETAs, axis positions, the layer count, and the flow rate — "
            "each one hidden until its value arrives, arranged so the "
            "strip clips instead of overflowing.",
            "The print progress readouts in the Print-job section and the "
            "status strip stack the overall and current-layer fills, with "
            "an orange third fill marking the next scheduled pause (baked "
            "or manual) when one lies ahead.",
            "A Next pause row under Finish gives the countdown and the "
            "wall-clock deadline for the next scheduled pause.",
            "The Preview card's strip gains the current layer and height, "
            "and the card hides the pause controls until a toolpath is "
            "available.",
            "The G-code index is built in a single pass with real byte-"
            "offset progress, so the indexing bar shows an actual "
            "percentage.",
            "Pauses already baked into the G-code are now found when "
            "the file loads, so they appear in the pause list and the "
            "next-pause bar like manually scheduled ones.",
        ),
    },
    {
        "version": "4.3.0",
        "headline": "Version 4.3.0 is the QML componentisation release: the "
            "Monitor page is rebuilt out of small self-contained sections, "
            "and the Preview card gains a status strip.",
        "items": (
            "The Monitor page is now built from self-contained sections — "
            "every collapsible section is its own component, so the page "
            "stays readable and each part can change on its own.",
            "The Preview card gains a status strip under the title: Pause "
            "and Resume, the hotend and bed temperatures, and the remaining "
            "time — and when a pause is not available the strip says why.",
            "Pause and Resume answer to the same permission policy as the "
            "rest of the Monitor: busy, disconnected and unknown states are "
            "all named.",
            "Clicking a slider's track now moves the handle and applies the "
            "value — a track click used to move the handle while "
            "discarding the request.",
            "The print-job caption names Disconnected, Printer state "
            "unknown and Locked — never a lying Idle.",
            "Section expansion persists through the same state file "
            "the rest of the plugin uses.",
            "The test harness records what each step looked at and where "
            "it was, and draws the highlight onto the captured screenshots.",
            "Cura 5.11 or newer (SDK 8.11+) is now the floor — older "
            "Cura versions are no longer supported.",
            "The live nozzle indicator in Preview is reliable again for "
            "prints loaded while Preview is already open.",
            "Settings that refuse to save now say which field is wrong "
            "instead of silently discarding the change.",
            "Open Browser after an upload now actually opens the "
            "browser.",
            "Memory diagnostics (toggles on the Diagnostics page) log "
            "the physical footprint, QML and collection growth, and "
            "camera gauges every ten seconds, with a separate Python "
            "allocation trace, so a memory climb can be tracked down.",
        ),
    },
    {
        "version": "4.2.0",
        "headline": "Version 4.2.0 is the printer-state release: three live motion "
            "readouts join the Monitor card, and the controls that cannot be used "
            "now say why.",
        "items": (
            "Three new readouts on the Monitor card: Velocity, the acceleration "
            "limit Klipper has configured, and the Flow rate in mm³/s — like "
            "Position they read a dash until their values arrive (Flow rate "
            "also waits for the printer.cfg diameter).",
            "Flow rate is the commanded volumetric flow — Klipper's own live "
            "extruder velocity times the filament cross-section from your "
            "printer.cfg diameter. A retraction reads negative, which is "
            "correct, and the number can lag for up to half a minute after "
            "the last extrusion.",
            "The filament diameter is read from printer.cfg for the tool in "
            "use, so a mixed 1.75 mm / 2.85 mm machine reads correctly. "
            "There is no override: a wrong diameter is a printer.cfg error.",
            "Controls that are unavailable now say why, instead of only "
            "greying out — a printer that has not reported its state yet, "
            "or a print already running.",
            "A printer state that is not yet known is no longer treated as "
            "ready: the power switches and the restart buttons wait for a "
            "real state before they can be pressed.",
            "The bed-mesh views gain a dual-ended range filter: one shared "
            "window on the Information pop-over and the Preview card, drag "
            "between the handles to move it, and everything outside the "
            "window greys out on both surfaces so peaks and troughs stand "
            "out.",
            "Scale z-max: the Preview's bed-mesh exaggeration now adjusts "
            "from 0 (flat) to 1000×, remembered between sessions.",
            "Fans Klipper regulates itself (controller fans, heater fans, "
            "temperature fans) show their speed read-only instead of a "
            "slider that could not take effect.",
            "The LED channels and their brightness work independently: the "
            "channel sliders hold your percentages, the brightness slider "
            "scales the result, and nudging one never moves the other.",
            "The first connection is eager: the printer's data appears as "
            "soon as Moonraker answers, instead of waiting out a "
            "quiet-period delay.",
        ),
    },
    {
        "version": "4.1.0",
        "headline": "Version 4.1.0 is the deep-harness-coverage release: the real-Cura "
            "gate's coverage and proof machinery, the parallel local matrix, and the "
            "review-driven product repairs, each shipped with its evidence.",
        "items": (
            "The file list no longer re-sorts on a temperature tick, so it "
            "never flickers while you browse.",
            "Upload refusals say why: the printer's own reason appears in "
            "the upload status line.",
            "The ETA improvement works right after loading a print into "
            "the Preview (the hourglass no longer goes missing).",
            "A one-time \"What's new\" popup per version: when Cura starts "
            "after an update, this changelog appears — the new release's "
            "notes open at the top, older releases collapsed below, with a "
            "link to the project's home. Esc, a click outside, or Close "
            "dismisses it, and it stays gone until the next release.",
            "The release test suite got stronger and faster (parallel "
            "local runs), so every release ships with its proof.",
        ),
    },
    {
        "version": "4.0.2",
        "headline": "Version 4.0.2 is a correctness release: five repairs to the transfer "
            "and print-identity paths, each shipped with its regression tests.",
        "items": (
            "Downloads cancel cleanly: cancelling or switching printers "
            "mid-download can no longer freeze Cura or corrupt a file.",
            "Download progress and the size cap reset properly on each "
            "attempt.",
            "The Download button honestly reports what happened, and can "
            "no longer get stuck \"loading\" forever.",
            "Uploads report once, and a second upload of the same file "
            "while one runs is refused with a message.",
            "The previous print's details can never be mistaken for the "
            "new print's.",
        ),
    },
    {
        "version": "4.0.1",
        "headline": "Version 4.0.1 is the harness release: no product changes — the "
            "plugin behaves exactly as in 4.0.0. The test infrastructure around the "
            "release gate hardened, and the documentation was cleaned up.",
        "items": (
            "No user-facing changes: this release hardens the plugin's "
            "test and release tooling and cleans up its documentation.",
        ),
    },
    {
        "version": "4.0.0",
        "headline": "Version 4.0.0 is the websocket release: the Moonraker status transport "
            "moves from per-request HTTP polling to Moonraker's websocket subscription, "
            "with HTTP kept as a selectable, automatic-fallback mode.",
        "items": (
            "A live websocket connection keeps the status feed flowing, "
            "with HTTP polling kept as an automatic fallback.",
            "A transport choice on the Connection tab (websocket is the "
            "default), and the connected status names the live "
            "connection.",
            "The monitor's other requests ride the live connection where "
            "possible, falling back to HTTP when the socket is down.",
            "Delivery-cadence sliders tune how often the status, "
            "auxiliary data and console update — per printer.",
            "The camera bridge: a camera behind a password-protected "
            "proxy now works — the plugin re-serves the stream locally "
            "with the key.",
            "Preview polish: the current-layer label fills while attached "
            "and collapses when idle, and dragging the slider detaches "
            "immediately.",
            "Monitor completeness: steady temperatures and devices "
            "switched on mid-print appear without reconnecting.",
            "Settings polish: a wrong API key on Test connection now "
            "reads \"the API key was rejected (HTTP 401)\".",
            "The 4.0.1 scope folded in: scroll-to-prompt, the "
            "verified-pause-only list, opt-in ETA auto-improvement, a "
            "recovering-camera veil, and restart arming.",
            "Fixes from the live-test round: subscription deadlocks, "
            "drag echo, watchdog snap-back and wrong-card flips.",
        ),
    },
    {
        "version": "3.6.0",
        "headline": "Version 3.6.0 is the file-manager release, closed out with the "
            "post-review sweep and the adversarial round's fixes.",
        "items": (
            "File manager popup: the Monitor tab's Files button opens "
            "the full store browser — search, filters, paging, sortable "
            "columns, folder chips and thumbnails.",
            "Mutations: print with a confirmation, download, upload with "
            "progress and guards, rename with live collision checks, "
            "delete, and create-folder.",
            "Dialog discipline: every dialog closes with Esc or with the "
            "popup, and an upload's progress supersedes its "
            "confirmation.",
            "Print-start watchdog: the verdict follows the printer's "
            "actual state, so re-printing the same file is watched "
            "properly.",
            "Reconnect: a Reconnect button in the System section "
            "recovers a dropped connection.",
            "Console: the pane resizes by dragging its divider, and the "
            "error bell stays fed while collapsed.",
        ),
    },
    {
        "version": "3.5.1",
        "headline": "Version 3.5.1 is the stability patch for 3.5.0: the Monitor tab "
            "never shifts under the pointer, and it behaves sensibly while the printer "
            "is disconnected.",
        "items": (
            "No reflow, ever: no control on the Monitor tab disappears "
            "any more — every state-gated control stays put and simply "
            "disables.",
            "Disconnected state: every control disables while the "
            "console stays readable, and the camera dims with an "
            "\"offline\" caption and shows a Live badge while streaming.",
            "Readout restyle: the two-column label/value pattern applies "
            "across the Printer-controls sections.",
            "Klipper restart button in the System section, a larger "
            "Webcam pane title, and the free-text extrusion distance box "
            "is gone (the presets cover it).",
        ),
    },
    {
        "version": "3.5.0",
        "headline": "Version 3.5.0 is the informational half of Mainsail parity: the "
            "Monitor tab becomes the at-a-glance view of a running printer, with "
            "temperature history, a bed-mesh map, a console with Klipper's live output, "
            "endstop readouts and a better remaining-time estimate.",
        "items": (
            "Temperature history chart in the Information pane: a "
            "30-minute window per sensor, toggleable setpoints and "
            "power, a hover tooltip and a mini-chart. The history resets "
            "when Cura restarts.",
            "Bed-mesh mini map in the Information pane, with a crosshair "
            "that snaps to probe points.",
            "G-code console below the webcam: send commands, recall "
            "history and watch Klipper's live replies — the transcript "
            "persists per printer across sessions.",
            "\"Last action\" row in the Print job grid, showing sent "
            "commands and their confirmed outcome.",
            "Filament used/remaining readouts, correct for "
            "multi-extruder prints.",
            "Live endstop readouts, with an explicit not-homed-yet "
            "state.",
            "A better remaining-time estimate that prefers the G-code's "
            "own per-layer timing.",
            "One shared pop-over shell for the pane's widgets — every "
            "pop-over closes with Esc, its Close button, or an outside "
            "click.",
        ),
    },
    {
        "version": "3.4.0",
        "headline": "Version 3.4.0 is the first Monitor-parity release: manual control "
            "of the physical toolhead from the Monitor tab, and a full overhaul of the "
            "Monitor layout into Cura-style panes and collapsible sections.",
        "items": (
            "Toolhead section: jog arrows with distance presets, "
            "per-axis home, motors off, centre-toolhead and park moves, "
            "plus a live position readout.",
            "KlipperScreen-style extrusion controls with distance and "
            "speed presets.",
            "Jogs respect the axis limits and the pause-first safety "
            "gate: moves queue while the print pauses, then run.",
            "Three Cura-style panes — Information, Printer status and "
            "Printer controls — with collapsible sections that remember "
            "their state across restarts.",
            "Lock-all disables only the controls: the accordion stays "
            "navigable, with padlock icons showing the state.",
            "Setup commands queue in order, and the emergency stop "
            "docks across the bottom of the window.",
            "Camera bar: a compact webcam selector and an icon-only "
            "refresh.",
            "Honest command replies: an uncertain outcome says so "
            "instead of claiming cancellation.",
            "Fixes from the pre-release review: rapid Preview ⇄ Monitor "
            "switching no longer detaches the follower, and narrow "
            "stages compress gracefully.",
        ),
    },
    {
        "version": "3.3.1",
        "headline": "Version 3.3.1 is an audit-driven hardening pass over 3.3.0: an "
            "adversarial multi-agent review against the architecture contract confirmed "
            "and fixed the following.",
        "items": (
            "The smoothing trace is now opt-in instead of writing to "
            "Cura's cache on every smoothed print.",
            "The display timer no longer ticks through a whole pause.",
            "Failed downloads retry with backoff instead of wedging the "
            "file service for the rest of the print.",
            "Start-print power probing covers every configured power "
            "device.",
            "A batch of review-driven repairs, each with a regression "
            "test.",
        ),
    },
    {
        "version": "3.3.0",
        "headline": "Version 3.3.0 is the first feature release after the debt payoff: "
            "follower quality.",
        "items": (
            "Smooth Preview following: the displayed position glides "
            "along the toolpath at the observed physical speed, with no "
            "snapping back within a layer.",
            "The glide is equally smooth at any polling rate.",
            "Slow moves are observed accurately, so the progress reads "
            "smoothly.",
            "A Smooth path progress option (on by default) in the "
            "Following tab.",
        ),
    },
    {
        "version": "3.2.0",
        "headline": "Version 3.2.0 closes the remaining 3.1.0 architecture gaps and "
            "codifies how the repository changes. User-facing behaviour is unchanged.",
        "items": (
            "No user-facing changes: this release reorganises the "
            "internals and codifies how the repository changes.",
        ),
    },
    {
        "version": "3.1.0",
        "headline": "Version 3.1.0 is primarily an internal architecture and "
            "reliability release. It preserves the v3.0.0 user-facing workflow while "
            "reducing duplicated state/transport ownership and making the high-risk "
            "parts independently testable.",
        "items": (
            "No user-facing changes: this release consolidates the "
            "internals into one shared session layer and makes the "
            "risky parts independently testable.",
        ),
    },
    {
        "version": "3.0.0",
        "headline": "Version 3.0.0 turns Moonraker Print Follower into a much more "
            "complete Cura-side companion for Klipper/Moonraker while preserving the "
            "core live Preview follower.",
        "items": (
            "Moonraker connection and G-code upload built into the one "
            "plugin.",
            "A live printer dashboard: temperatures, print state, "
            "macros, power controls, Z offset, speed/flow tuning, fans, "
            "LEDs and an emergency stop.",
            "Rich bed-mesh support, with a 3D Preview overlay and mesh "
            "controls.",
            "Schedule end-of-layer pauses directly from the Preview, "
            "with multiple pauses and ETA display.",
            "Better selected-layer ETA while inspecting future layers.",
            "Preview following controls renamed to Detach / Attach, so "
            "they cannot be confused with pausing the printer.",
            "Better multi-printer behaviour, large-print performance "
            "and stale-response protection.",
        ),
    },
    {
        "version": "2.0.0",
        "headline": "Version 2.0.0 makes Moonraker Print Follower feel like part of "
            "Cura rather than a separate utility.",
        "items": (
            "Configuration moves into Settings → Printer → Manage "
            "Printers → Configure Moonraker Follower.",
            "Full per-printer settings, with one active printer at a "
            "time.",
            "Improved live nozzle handling in the Preview, using Cura's "
            "native nozzle model.",
            "Smoother within-layer following, without visible rewind or "
            "retrace.",
            "Existing 1.x settings migrate automatically.",
        ),
    },
    {
        "version": "1.1.0",
        "headline": "Version 1.1.0 moves Moonraker Print Follower from a single global "
            "setup to a proper per-printer Cura workflow.",
        "items": (
            "Separate connection and following settings for each Cura "
            "printer.",
            "Automatic migration of existing 1.0.x settings.",
            "New follow modes: exact layer, last completed layer, "
            "one-layer look-ahead and a layer window.",
            "Resilient Moonraker polling with automatic retry backoff.",
            "Built-in connection testing and capability detection.",
            "Large G-code files handled through compact indexing and "
            "on-demand loading.",
            "Refined Cura-styled Preview controls and clearer live "
            "status.",
        ),
    },
    {
        "version": "1.0.3",
        "headline": "Version 1.0.3 is a performance and accuracy release aimed "
            "particularly at larger G-code files and long-running prints.",
        "items": (
            "Streams G-code downloads and indexing instead of holding "
            "the whole file in memory.",
            "Persistent path indexes make repeated loads much faster.",
            "Uses the printer's motion data to match the nozzle position "
            "better.",
            "Better layer mapping from the G-code itself.",
            "Stronger manual-override detection and stale-work "
            "protection.",
        ),
    },
    {
        "version": "1.0.2",
        "headline": "Version 1.0.2 focuses on making following behave predictably "
            "while Cura is loading, slicing or changing scenes.",
        "items": (
            "Predictable following while Cura loads, slices or changes "
            "scenes.",
            "More reliable manual-override detection when the Preview "
            "rebuilds.",
            "Cleaner cancellation of downloads, requests and background "
            "indexing.",
            "Better stale-data protection on same-name re-prints.",
            "Lower memory use while indexing large files.",
        ),
    },
    {
        "version": "1.0.1",
        "headline": "This release makes it much easier to inspect a print without "
            "fighting the follower.",
        "items": (
            "Moving the layer or toolpath slider suspends automatic "
            "following.",
            "Resuming following catches the Preview back up to the live "
            "print.",
            "Plugin-driven movement is never mistaken for your own "
            "interaction.",
        ),
    },
    {
        "version": "1.0.0",
        "headline": "Moonraker Print Follower brings a live Klipper/Moonraker print "
            "into Cura Preview.",
        "items": (
            "Follow the printer's current layer and progress in the "
            "Cura Preview.",
            "Load the printing G-code into Cura on demand.",
            "Pause and resume Preview following without pausing the "
            "printer itself.",
            "Configure connection details, polling, layer handling and "
            "Preview behaviour.",
        ),
    },
)


def latest_version() -> str:
    return str(WHATS_NEW[0]["version"])


def should_show(seen: str) -> bool:
    """The once-per-version gate: show when the stored marker is not
    the shipped version (a fresh install stores nothing)."""
    return str(seen or "") != latest_version()


def entries() -> List[dict]:
    """The overlay's content shape: every version with its headline
    and bullets, with the latest flagged so the overlay can render it
    open at the top and the rest as pre-collapsed sections."""
    return [
        {"version": entry["version"], "headline": entry["headline"],
         "items": list(entry["items"]), "isLatest": index == 0}
        for index, entry in enumerate(WHATS_NEW)
    ]
