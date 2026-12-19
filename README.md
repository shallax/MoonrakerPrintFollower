# Moonraker Print Follower

[![CI](https://github.com/shallax/MoonrakerPrintFollower/actions/workflows/ci.yml/badge.svg)](https://github.com/shallax/MoonrakerPrintFollower/actions/workflows/ci.yml)
[![Coverage](https://codecov.io/gh/shallax/MoonrakerPrintFollower/branch/main/graph/badge.svg)](https://codecov.io/gh/shallax/MoonrakerPrintFollower)

Moonraker Print Follower is a unified Cura integration for Klipper/Moonraker. It keeps Cura Preview synchronised with a live print, provides Cura's Moonraker upload/print destination, and adds a full live Monitor view, so the separate Moonraker Connection plugin is no longer required.

- **Author:** shallax
- **Maintainer:** moonrakerprintfollower@maintain.contact
- **Project:** https://github.com/shallax/MoonrakerPrintFollower
- **Release:** 6.0.2
- **Target:** Cura 5.7–5.14.0 / SDK 8.7–8.13
- **Copyright:** 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
- **Licence:** [GNU GPLv3, version 3 only](LICENSE) (`GPL-3.0-only`)

## What changed in 6.0.2

The Monitor automatically recognises Creality WebRTC signaling URLs and
Moonraker go2rtc and MediaMTX webcams. When the optional packages are missing,
**Set up WebRTC** offers a one-time download inside Cura. Configure the camera
URL and check the supported platforms in the [camera setup notes](#webrtc-camera-setup).
Creality was tested with a simulated peer; physical printer verification is
still needed. MJPEG and snapshot cameras continue to work without this setup.
The **Live** badge shows which of the three camera types is being displayed.
WebRTC supports large H.264 keyframes from high-bitrate webcams. On machines
with multiple network interfaces, Cura tries the operating system's route
first when equally ranked WebRTC routes are available, without removing fallbacks.

Remove the Toolhead Endstops readout and its background queries. Klipper can
now reach its idle timeout without the Monitor resetting it. This also stops
continuous Stats logging caused by those queries.

### WebRTC camera setup

WebRTC camera support is optional. The Monitor automatically selects it for
Creality's `/call/webrtc_local` endpoint and Moonraker webcams using the
`webrtc-go2rtc` or `webrtc-mediamtx` service. Existing MJPEG cameras continue
to work without additional packages. When a WebRTC camera is selected, choose
**Set up WebRTC** in the Monitor and approve the download. The plugin installs
the required packages in its own data folder and retries the stream. Setup
requires an internet connection and Cura running Python 3.10–3.12 on
macOS 13+, Windows x64, or glibc 2.28+ Linux x64/ARM64.

For a Creality camera, configure its local HTTP signaling URL as the Moonraker webcam's
stream URL, for example `http://PRINTER:8000/call/webrtc_local`. An HTTPS
reverse proxy can carry WebRTC signaling, and Cura sends the Moonraker API
key for camera requests on the printer's configured origin. Cura and the
camera server still need a working WebRTC media path; proxying HTTPS doesn't
relay the video. The FPS control limits display cadence for WebRTC; it does
not change the camera's transmitted frame rate. A configured snapshot URL
can still be used at 5 FPS and below.

## What changed in 6.0.1

Update the Cura build and UI harness baseline to stable Cura 5.14.0 / SDK 8.13.
The harnesses, CI release gate and UI Version Sweep use the stable release.

## What changed in 6.0.0

6.0.0 adds interrupted-print recovery and heater controls, alongside fixes for file-list sorting and stale operations,
frozen-camera detection, and temperature-command ordering across the product.
On Windows, scanning and background layer preparation run in separate processes
to keep the webcam and UI responsive. Preparation uses up to eight parallel workers,
and scan summaries avoid per-motion allocation overhead. The first build installs a verified CPython helper, reusing
the STEP helper archive if present; CAD packages are not required. Compact layer
boundaries transfer back to Cura, and visible motion data loads on demand.
The parser and toolpath geometry are also available as a dependency-free Python
`moonraker_toolpath` library, with immutable document snapshots and optional Qt rendering: see [reusing the components](docs/LIBRARY.md)
for installation, public APIs and a standalone rendering example. Raster painting
and scene-graph rendering have separate imports; cache/residency and bed-mesh
geometry can also be reused independently. The plugin separates recovery,
selection, validation, import and detection workflows from Cura presentation;
see the [architecture](docs/ARCHITECTURE.md) and
[modularity implementation record](docs/MODULARITY_IMPLEMENTATION.md).

- Support Cura 5.14.0 / SDK 8.13, with 5.14.0 as the primary CI version,
  5.13 as secondary, and both releases in the UI Version Sweep.

Print Follower can recover a paused virtual-SD job from an exact,
selected motion boundary. It can also select an unloaded root G-code file and
start it at that boundary after power loss, without running the file's print-start
macro. Scrub to the suspected stop, mark it manually or choose a filament
sensor marker, then use **Recover interrupted print from selected point…**
beneath the follower sliders. While attached, the live layer and completed-move
count pre-populate the selection; detaching is optional. The recovery button is
disabled while printing. An optional lead-in rewinds through a contiguous
extrusion run. The review shows the actual replay start, nozzle XYZ, file byte
and reconstructed E value, including accumulated absolute extrusion. Checking
the G-code sends no printer commands. A separate, explicit confirmation starts
the guarded handover. Ordinary Resume remains a distinct control.

The Recovery settings tab discovers filament sensors and macros from the printer
configuration. Selected sensors with `pause_on_runout: true` remain owned by
Klipper; the follower may request PAUSE after a confirmed runout transition only
for selected sensors with that option disabled. Sensors are optional: manual stop
markers and selection work without them. Source macros, pause state, lead-in,
clearance, return speeds, command/status/heat timeouts, and optional nozzle priming
at a configured XYZ position, extrusion amount and speed are configurable.
The **Setup macro in the G-code** list is for an early slicer start command such
as `PRINT_START`. It lets the planner read past that call after the file explicitly
sets absolute XYZ, resets E with `G92 E` and establishes a feed rate with `F`;
it does not call the macro again.
Set the nozzle and bed parameter names to match the slicer invocation (for example
`HOTEND` and `BED`). The **Transparent macro in the G-code** list is for a command
whose completed call leaves print state unchanged, such as a camera marker with
parking disabled. Leave either list empty if the file does not contain a qualifying
macro. An unlisted macro stops planning rather than letting the plugin guess what
it did. The check lists all unclassified commands in the reconstruction range
together. Open **Settings → Printer → Manage Printers**, select your printer,
then **Configure Moonraker → Recovery → G-code macros**. Review each macro's
Klipper definition, select its name in the appropriate list and click **Add**.
When all qualifying macros have been classified, click **Save**, reopen recovery
and retry **Check G-code**. If a macro is missing from the choices, connect to
the printer and click **Refresh** in Recovery. Commands that fit neither
contract remain blocked. Macros encountered after the restart point run as part of the file.
The plugin waits for the latest nozzle and bed targets before moving; if it
cannot derive a target from the file, it asks for one. Return travel uses the
selected restart layer plus the configured clearance (5 mm by default), capped
at the permitted Z limit.
If Z was homed on the object, enter the original file Z of that homed surface in
the follower's recovery review; the plugin sets a temporary G-code Z origin
with `G92` and confirms it before moving. Klipper restores its normal origin
at the next Z homing. Home XYZ safely away from the object first.
Recovery refuses unsupported G-code, printer state or motion geometry before seeking.
It restores the selected arc plane and current object when those Klipper modules
are configured. Active object exclusions are unsupported: use a fresh file with
no excluded objects, because exclusion-specific coordinate offsets cannot be
reconstructed from public status. A bed target of zero is explicitly restored
without waiting for the bed to cool.
Nozzle priming remains off by default. Its initial values are X0, Y250, Z100,
50 mm of filament at 5 mm/s; change them for the printer before enabling it.
The configured priming Z is retained when above the restart layer; otherwise
priming uses restart Z + 5 mm, capped at the permitted maximum. Travel to the
prime point uses the higher of current Z and effective prime Z without an extra
clearance lift. The configurable dwell occurs only after purging (default 5 s,
0–300 s). After purging, the nozzle moves to the restart X/Y at its current height,
then lowers to the clearance plane. If below that plane, it lifts before moving
across. File seek, modal restoration and pause cleanup finish above the print;
the final descent and restart are sent together without a dwell at the surface.

The confirmation lists exact coordinates, estimated descent time, the restart
layer and the next move. Its step selector shows an angled front-right view and
XY, XZ and YZ views of the nozzle, restart marker, recorded deposition and bed
bounds. Red X, green Y and blue Z arrows start at zero; flat views show only
their two visible axes. Bed outlines use the printer's reported XY travel limits,
so printers with extra travel beyond the physical bed should interpret them as
travel bounds. Recorded G-code progress is not proof that filament was deposited:
a jam can leave missing layers without triggering a runout sensor. Future restart
points carry an explicit warning about skipped toolpath.

**Use point** selects a stop bookmark without starting anything; **Remove** deletes
that bookmark without changing the current selection. After confirmation, **Dismiss**
closes the dialogs without cancelling recovery. Reopening a dialog scrolls to the
top and resets the preview step to 1. Keep Cura open and connected until recovery
reports completion; an interrupted handover needs inspection before another attempt.

The renamed **Temperatures** section includes per-heater sliders, Off, and +/- bumps
of 1, 5, 10 or 25 °C. Limits come from Moonraker's heater configuration and are
checked again before dispatch. Temperature profiles can be selected during printing.
Cooldown covers the printer's discovered writable heaters even without saved
profiles. Selecting a profile or cooldown discards older queued slider/bump
changes so they cannot overwrite the new targets. A later individual heater
choice also cancels any older profile or cooldown still waiting in the command
queue; scripts already submitted to the printer cannot be withdrawn.


## What changed in 5.4.0

Optional Obico model, ONNX Runtime and STEP/CAD downloads now come from assets
on this plugin version's GitHub release. The plugin checks the downloaded bytes
against pinned sizes and SHA-256 hashes and keeps existing verified caches. If
GitHub fails, it retries the original source under the same integrity checks.
Windows STEP import uses the system's Microsoft Visual C++ x64 runtime; if it
is missing, Following settings links to Microsoft's official installer.
Middle drag pans the webcam; middle or right drag pans Print Follower.
Diagnostics can remove cached CAD downloads without removing saved models.

## What changed in 5.3.0

Custom toolheads now retain STEP material names, transparency and separate body
occurrences. Recognized material annotations or clear part names select appearance
presets automatically. Unknown parts remain nonmetallic; colour alone does not
identify a material. **Surface detail** adds subtle model-anchored plastic grain;
set it to zero for smooth surfaces. Glass and metal receive no generated grain.
These are visual presets, not measured physical finishes. Older cached models
still load; reimport STEP to recover annotations absent from the old cache.

The editor's **Appearance** section lets you select bodies and CAD faces together,
assign material types, choose colours, and adjust roughness, reflectivity and opacity independently.
Temporary colours identify material types while painting; leaving edit mode restores
CAD colours with any explicit colour overrides. Automatic and Imported reset each property separately, and invisible
parts remain selectable through the body list. See [appearance controls and defaults](docs/TOOLHEAD_MATERIALS.md).

In normal Cura Preview, reflective parts show a cached approximation of the actual
bed and visible G-code through six perspective views from the toolhead housing
centre. Complete colour faces and roughness mipmaps are published together;
short transitions soften replacement as the head moves. Capture antialiasing
stabilizes thin paths, and detected flat beds use bounded reprojection between
captures. A single capture point cannot reveal geometry hidden behind other
surfaces, so visibility and parallax remain approximate. Unchanged maps sleep.
Legacy compatibility mode keeps ordinary shading. Glass retains its imported
alpha without refraction.

Qualified native vertex buffers and immutable full print-path indices are shared
by the main rendering passes and fenced reflection captures. Lighting retains
full pixel density while cropping its surface and output targets when coverage
permits; output crops keep the original camera projection. Intermediate targets
have bounded caches, and inactive rendering storage is released. Capture matrices,
material values and fan rotations avoid redundant CPU work. Memory savings depend
on the model, view and illuminated coverage.

The model editor's **Fans** section lets you pick a whole rotor body, inspect or
override its centre and axis, and use **Update preview** before confirming rotation.
Direction is viewed from the positive axis toward the centre. Choose visual RPM
and optional blur, or bind an actual printer fan. Valid reported RPM takes precedence,
including zero; otherwise the fan's power scales your full-speed visual RPM and is
shown as estimated. Unavailable readings stop rotation. This binding only reads
telemetry and never changes printer fans. The editor's slow preview is independent
of printer speed. Settings apply through the existing Done/Save workflow.

The new **Toolhead** pane puts printer controls at the top left of Cura
**Preview**, below the stage menu. Collapse it to the left and reopen it with
the right-pointing arrow. It leaves Cura's object list, job summary and
perspective controls available and follows the light or dark theme.

Use the compass to jog X/Y, the stalk arrows to jog Z, and the snapping
distance slider for 0.1–125 mm presets. The numeric box accepts exact values
from 0.01 to 300 mm and places the handle between neighbouring presets.
Values above 125 mm keep their exact distance while the handle stays at the end.
Position readouts are physical machine coordinates; **Move to** (**G-code · absolute**)
uses absolute G-code coordinates. Leave an axis blank to keep it unchanged.
Individual/all-axis homing and the actions menu expose the printer's supported
levelling, bed-mesh calibration and motor-release operations while idle.

Jog and Move-to require a non-printing state and fresh, usable firmware
position, travel limits and coordinate-transform data. Both Preview and Monitor
share a queue that checks every position move before sending it and restores
the previous coordinate mode and feedrate. G-code zero is an inclusive lower
bound on each commanded axis; negative targets are rejected. Firmware alone
handles bed-mesh compensation. Upper travel limits still apply, and unsupported
kinematics or transforms show a reason.
These checks cannot make a firmware query and later command atomic against
commands from another client, and do not replace firmware protections.

**Z-offset** has its own down/up arrows and remains available during printing.
Nudges and reset are operator calibration: the client cannot infer actual
nozzle/bed clearance and does not apply geometry, homing or travel checks to
them. They use the shared command lane with connection, ownership, control-lock
and input checks. Firmware decides whether the immediate adjustment can execute.
Switching printers or reconnecting discards unfinished edits and retires old
control bindings.

Toolhead, View Options and Print Follower now share boxed titles that highlight
on hover or keyboard focus. Preview and Print Follower ETA clocks include `+1`, `+2`, etc.
for additional days, matching Print job Finish. The webcam zoom control is
narrower while still fitting `800%`.

Optional detection and STEP runtime downloads use assets on the matching
Moonraker Print Follower GitHub release. The inventory and release procedure
are recorded in [Runtime mirror](docs/RUNTIME_MIRROR.md).

## What changed in 5.2.0

**View Options** groups the toolhead, object banners and bed-mesh controls beside
the Preview card. Choose **True position** to follow live travel and parking,
even with no G-code or an unrelated file loaded, or **Smooth path** to
follow the toolpath smoothly. Both choices work with Cura’s standard nozzle or
a custom model. This replaces the separate Smooth path progress setting.
Untick **Show custom toolhead model** to restore Cura's standard nozzle, adjust
opacity to fade both the custom model and its lights, or toggle lighting on the
bed and models. Without an uploaded model, **Set up custom toolhead…** opens
the current printer's Following settings at the upload controls.
**Enable lighting** switches all toolhead and scene lights off together, including
the perimeter lights. It preserves the bed/model choices and disables their
controls while off; the model remains visible in its base colours.
**Enable reflections** independently switches bed/model reflections on or off.
A complete colour environment map captures the surroundings from the toolhead
centre and uses mipmaps for rough surfaces. Single-probe reflections approximate
parallax and only include surfaces visible from that capture point.
Both switches retain their saved Preview choices across restarts.
Unavailable live positions show a reason; estimated positioning requires a toolpath.

Choose a custom toolhead under **Configure Moonraker → Following → Toolhead
model**. STL uses millimetres with Z pointing up. STEP/STP preserves colours
and placed assembly parts, then converts them into one cached mesh. The first
STEP import offers a local CAD reader download; your model stays on your
computer. The reader supports macOS 11+ (Apple Silicon and Intel), Windows
x86-64, and Linux glibc 2.31+ (x86-64 and ARM64). It uses a pinned CPython
3.12 helper independently of Cura's Python version.

The automatic nozzle anchor is the centre of the lowest surface's XY bounds,
so a nozzle hole keeps its centre alignment. Right-drag the preview to rotate,
middle-drag to pan, scroll to zoom, or left-click in picking mode to select the
nozzle. Model XYZ fields also provide a precise manual override.
**Reset automatic** restores the detected anchor. **Save** adopts the model for
this printer; **Cancel** keeps the saved selection. Import limits are 128 MiB
and one million triangles. STEP conversion runs in a separate process, with
the current stage, elapsed time and a live triangle count during display-mesh
construction. There is no automatic time cutoff; **Cancel import** terminates
the converter and discards its result. Native CAD faults are isolated from Cura. The converter has no hard
memory limit or filesystem sandbox.

The configuration preview also places coloured lights on model surfaces. Each
light points outward, has live brightness and reach controls, and can optionally
paint its face. Removing the light restores the original face colour. Save keeps
the model, nozzle and lights for this printer. The same lights illuminate the
bed and G-code; older outer walls and hole walls remain lit alongside the selected
top layer. The toolhead stays below interface panes and above the bed outline.

Rendering retains unchanged geometry, completed toolpaths and lighting buffers
to reduce repeated work. Object banners avoid unnecessary rebuilds, hovering
over interface panes no longer selects objects behind them, and the loading
row disappears when idle. Detailed toolpaths and lighting can still increase
GPU load; the lighting switches let you control which surfaces are illuminated.

Runtime licences, source references and GPLv3 compatibility notes, including
Obico, are listed in [Third-party software](docs/THIRDPARTYSOFTWARE.md).

## What changed in 5.1.0

Cura Preview can now show an object-name banner above each object in the
current print. The collapsible **Object banners** bar beside the Preview card
lets you turn banners on or show them only while hovering. Hovering over a
loaded G-code print uses object footprints: if several objects share the point
under the cursor, all of their banners appear. Hovered banners stand out while
the others fade. Leaders stay tied to each object's centre, and long names
scroll back and forth instead of being cut off.

When the G-code has object markers, banners can show per-object progress and
an estimated finish time. They appear only when Cura has loaded the G-code for
the active Moonraker print. Cura does not expose per-object picking for a
G-code toolpath, so footprint hover is approximate; selectable scene models
still use Cura's object selection. The **Moonraker Print Follower** Preview
card also collapses to its Attach/Detach and Load current print buttons,
leaving more of the toolpath visible.

## What changed in 5.0.0

Version 5.0.0 adds optional local print-failure detection using the selected
Moonraker webcam. With consent, Cura downloads and verifies the model and
CPU inference runtime once; it needs no cloud account, video upload, Docker
service or second camera connection. Supported hosts are checked before setup
and benchmarked with a real inference call before detection can be enabled.
Detection watches only while Cura is open, Monitor is active and the selected
webcam is streaming.

The **Detection** settings tab holds shared setup, a global on/off switch,
health and recovery controls, and the safety explanation. Each printer has a
separate **Enable** checkbox in Monitor's Failure Detection section. Its
primary sensitivity, advanced adaptive bounds, safe period, notification and automatic-pause
options are independent. The camera frame and signal scale show green, amber
or red only for a fresh analysed frame during an active print. While the
first reading is pending, a grey frame shows "Wait" without a score marker.
On first use of a camera, or after resetting its training data, six analysed
frames establish a baseline before any score or alert appears. Other unavailable
signals stay neutral. The scale can be dragged left into a line or a number
pill; click the pill to expand it. Automatic-pause protection is saved before
the command is sent and retained if its outcome is uncertain.
**Re-arm automatic pause** lets you explicitly
allow another pause after cleaning up a failure. The Z-offset controls also
gain a generic Klipper **Apply Z offset** action; saving the resulting
configuration remains a separate step.
The mini Bed Mesh, Exclude Object Picker and Print Follower views use the
available Information-pane width while retaining each printer bed's aspect
ratio. Print Follower's antialiasing setting also smooths the grid in its bed
and the Exclude Object Picker.

**Detection is an assistant, not a safety system.** It can miss spaghetti
or raise false alarms; its adaptive signal is not a calibrated failure
probability. Automatic pause is off by default.

## What changed in 4.6.2

Version 4.6.2 splits the Monitor,
file browser, camera, toolhead, Preview, dashboard and test harness into
smaller owners while retaining existing settings and workflows.

The Print Follower and Exclude Object Picker beds gain red left-pointing X
and green downward Y arrows on their top and right borders, beneath print
geometry. The default-on **Axis arrows** checkbox in Print Follower saves
your choice for both views, on small and enlarged beds, without hiding the
grid or print. Print Follower's controls stay in place as you zoom, and the
pause schedule's **Clear** button stays legible at narrow widths.

A thumbnail that fails to start no longer rebuilds the file listing; file
refusals also appear in the file popup rather than leaving it waiting.
The per-printer cache retains full G-code with its index and prepared layers
across Cura restarts, evicting whole prints by LRU under a 2048 MiB default
budget. Older unmarked 512 MiB settings adopt the new default; newly chosen
512 MiB limits remain explicit. Even with a cached index, a missing source
shows a flipping hourglass while its identity resolves, then byte-based
download progress. Failures show an unavailable state rather than a perpetual
spinner. Metadata retries independently; transient transport failures get at
most two automatic re-download attempts, while deterministic refusals wait
for an explicit **Load**. Writer backpressure resumes below its low-water
mark, and cross-volume cache publication copies off the UI thread and
finishes on normal shutdown.

## What changed in 4.6.1

Version 4.6.1 brings smooth following to vase prints. Print Follower tracks
the nozzle's continuous Z rise through the flat-to-spiral transition, fades
the previous layer during the handoff, and moves the head toward its first
observed position on the new layer. Ordinary flat layers keep their existing
path tracking. You can also detach and scrub before the print reaches its
first indexed layer.

At 5 FPS and below, webcams with a usable snapshot URL switch from MJPEG to
snapshot polling, closing the stream to save bandwidth. Camera zoom and FPS
touchpad scrolling now match follower zoom sensitivity. The auxiliary and
console interval sliders no longer jump to their maximum when grabbed.

Developers can build and test natively on macOS and Windows through the same
Make workflow used on Linux. Docker remains available by choice on those two
platforms; Linux defaults to its pinned Docker toolchain.

## What changed in 4.6.0

Version 4.6.0 adds an interactive build plate and Print Follower to
Monitor, with GPU rendering for both the follower and Exclude Object picker.
The follower shares Cura Preview's colour modes and tracks live motion along
the indexed toolpath.

- **GPU plate views** — retained geometry keeps pan, smooth zoom, scrubbing
  and width changes responsive. The themed grid moves with the toolpath,
  and the last complete frame stays visible while a new layer loads.
  Diagnostics offers a software-renderer fallback for both plate views.
- **The object picker** — see included, current, excluded and visited objects
  on the bed. Triple-click to exclude or restore one object; the status line
  counts clicks and reports the outcome. Hover to read its name and state.
- **Smooth live following** — Preview and Monitor share accepted motion
  progress. With Smooth path progress enabled, the GPU follower reveals each move
  progressively and moves the toolhead along the indexed path, including
  curves. Keep centred follows the toolhead; panning switches it off.
- **Cura Preview colours** — Material colour, Line type, Speed, Layer
  thickness, Flow rate and Line thickness use Cura's selected palette and
  print-wide gradient ranges. Material colour supports multiple tools.
  Travels distinguish non-retracted, retracting, retracted and priming moves.
- **Readable layers and widths** — choose 1–8 px strokes or True thickness,
  which estimates each extrusion's width from the G-code. Previous layers
  are coloured and solid; next layers are coloured and dashed; Layer ghost
  stays grey. Anti-aliasing is an optional saved setting. Retractions and
  Priming show small hollow arrows only after those events occur.
- **Layer inspection and pauses** — seeking a layer detaches live following;
  scrub its progress, attach again, or schedule a pause at its end. The pause
  list shows ETAs and read-only pauses already baked into the G-code.
- **Faster indexing and preparation** — workers yield regularly, publish
  bounded progress updates and prepare demanded layers off the UI thread.
  GPU geometry and decoded layers have bounded memory caches and nearby
  layers are prefetched. Per-printer disk caches reuse prepared prints,
  checkpoint interrupted preparation and evict whole prints least recently
  used first; the default limit is 512 MiB per printer.
- **Webcam and printer controls** — webcam zoom is smooth. Restart last print
  remembers a file for this Cura session only and is disabled while a print
  is active. Resume allows 120 seconds for the command to finish. Speed and
  extrusion multipliers accept 1–50,000%, with bounds enforced on input.
- **Monitor polish** — print progress has two decimal places, Last action
  includes a timestamp, and index-download offers disappear once indexing
  succeeds, including during PRINT_START. Hidden download controls no longer
  accept clicks or show tooltips. Button text, legends and empty states are
  aligned consistently. The temperature chart retains its own one-second
  sampling clock.

## What changed in 4.5.0
- The webcam comes up in milliseconds on the Monitor page — the startup's two races (a refresh restarting its own websocket, and the first discovery applying the stream twice) are fixed.
- The webcam stream renders through the plugin's own MJPEG engine — a healthy stream stays connected indefinitely instead of restarting on large frames, with paced, newest-frame-wins playback and bounded memory.
- The performance pass: one publish per heartbeat, no disk reads on the heartbeat, debounced console writes, and a temperature chart that builds only what the open view renders.
- The camera's API key never rides to a foreign webcam origin, and stale telemetry can no longer re-arm the Z-floor safety projection.
- The Cura floor is now 5.7 / SDK 8.7, verified end to end on every minor through 5.13.

Version 4.5.0 is the persistence release: the plugin's settings move
into one MoonrakerPrintFollower folder beside Cura's configuration,
migrated automatically on the first start with a backup taken first.
Nothing else changes for a healthy upgrade — the Status pane's
Position row now reads in the axis colours and the emergency-stop
label is readable in dark mode.

## What changed in 4.4.0

Version 4.4.0 is the configurable-sections release: every pane's
collapsed strip is a real readout, the sections are hideable and
reorderable, the next scheduled pause is visible ahead of time, and
the G-code index builds in one pass.

- **Configurable sections** — each pane's configure popover lists
  its sections with a shared all/none selector, per-row toggles,
  drag handles and a reset-to-defaults label; the layout persists
  per pane.
- **Collapsed readouts** — the collapsed panes show live
  temperatures, ETA and finish, the layer count, the stacked
  progress bars, the flow rate, and the X/Y/Z position and Z offset
  in their axis colours; unavailable values hide their glyphs
  whole.
- **The next pause** — a Next pause row under Finish gives the
  countdown and the deadline (marked "(baked)" for gcode pauses),
  and both stacked bars gain a third fill in the mesh's neon orange
  tracking the progress toward the pause in time.
- **The theme document** — the plugin's colours live in one theme
  singleton instead of repeated hex literals.
- **One-pass indexing** — the G-code index builds in a single pass
  with real byte progress through the download and index phases.

## What changed in 4.3.0

Version 4.3.0 is the QML componentisation release: every
collapsible section of the Monitor page is its own component, and
the Preview card gains a status strip.

- **Every section its own component** — the Monitor page's panes
  are now thin shells; all twenty-two collapsible sections ride
  their own property-driven QML components (thirteen in the
  controls dashboard, nine in the monitor). The panes, dialogs,
  pop-over and the emergency dock stay with the hosts; the slider
  freeze/refocus machinery is single-owner behind one interaction
  sink; the pop-over and confirmation dialogs are requested
  through signals. The console remains a pane by design.
- **The Preview status strip** — two fixed rows under the card
  title: Pause/Resume (status-only, driven by the permission
  policy's rows with the reason words as the tooltip), the hotend/
  bed pair, and the middle slot carrying the print ETA or the
  policy's refusal reason. Fed by per-poll preview blocks with an
  explicit staleness clock — a stale strip says so instead of
  pretending.
- **One pause policy** — `can_pause`/`can_resume` join the policy
  table: busy is a row terminator, never pause-first, and the
  verdicts publish with the reason words the buttons carry.
- **Print-start ownership and metadata adoption** — the print-start
  arm owns its timeout; the coordinator adopts Moonraker's
  metadata only when the job matches, with a bounded give-up per
  key.
- **The UI-state store** — section expansion persists through the
  state file's second consumer with atomic merge writes; the
  chart's flat-map migration merges and deletes only what it owns.
- **The slider track-click fix** — clicking the slider track moves
  the handle AND commits the value; a track click no longer
  silently discards the request.
- **The caption states** — the print-job caption names
  Disconnected, Printer state unknown and Locked — never a lying
  "Idle" while the socket is down.
- **Harness evidence visibility** — every resolving step records
  the element's geometry and the walk that resolved it, and the
  harness composites the outline onto each captured frame.
- **Baked pauses in the Preview list** — pauses baked into the
  gcode appear as read-only rows, sorted with the manual schedule;
  a baked layer refuses a manual pause on top, and passed rows dim
  as "baked · passed".
- **The pause list rework** — five rows with a scroll cap and
  up/down affordances, a stable in-place model (the scroll never
  jumps on refreshes or add/remove), wall-clock ETAs, a red ✕
  remove glyph, and confirmed pauses that stay listed as "passed".
- **The M117 fix** — status messages no longer vanish while
  printing: Moonraker's per-field pushes now merge in the socket
  accumulator, and the boot chain subscribes within one aux tick.
- **Windows fixes** — platform-aware state-store flags, single
  upgrade/sync lines after reconnects, and the diagnostics toggle
  that actually arms the probe.
- **The leak instrument** — a gated 10-second sampler behind a
  Diagnostics-page toggle: physical footprint, QML and collection
  growth, camera-stream gauges, and an opt-in Python allocation
  trace; cross-platform and silent while disabled.
- **Preview card polish** — arrow temperature pairs, black ETA and
  mesh labels, the status line above the strip, the bed-mesh
  button at the card's foot, the reflowing mesh legend, "(host)"
  duplicate-temperature labels, and layout-stable loading/prompt
  overlays.
- **The monitor loading prompt** — a centred loading note while
  connected with no data yet.
- **The harness log scan** — every UI run reads the Cura log and
  fails on plugin-originated warnings and polish loops.

## What changed in 4.2.0

Version 4.2.0 is the printer-state release: three live motion
readouts join the Monitor card, and the controls that cannot be used
now say why.

- **Three new Monitor readouts** — Velocity, the acceleration limit
  Klipper has configured, and the Flow rate in mm³/s, in a block
  after Position. Flow rate is the COMMANDED volumetric flow:
  Klipper's live extruder velocity × the filament cross-section from
  the printer.cfg diameter (per tool, so a mixed 1.75 mm / 2.85 mm
  machine reads correctly; no override — a wrong diameter is a
  printer.cfg error). A retraction reads negative, which is correct,
  and the number can lag for up to 30 seconds after the last
  extrusion.
- **Disabled controls say why** — every permission now comes from
  one policy table: disconnected, unknown, locked and print-running
  states each carry a concise reason on the toolhead's status line
  (and the restart buttons' tooltips), instead of silently greying
  out. A printer state that has not been observed yet is no longer
  treated as ready.
- **Dispatch-time revalidation** — queued one-shots (the restarts
  included) re-check their permission when they actually dispatch,
  so a restart clicked while idle can never fire against a print
  another client started; print-start re-checks at confirm time, not
  dialog-open time.
- **The panel state's file gets an owner** — one state store with a
  merge-write that preserves the file's other keys for the next
  release, and persistence failures now report once per session
  instead of vanishing.
- **The bed-mesh range filter** — a dual-ended slider on both the
  Information pop-over and the Preview card, one shared window so
  the two stay synchronised: drag between the handles to move the
  whole window, click the groove to jump the nearest handle, and
  everything outside the window greys out on both surfaces so peaks
  and troughs stand out. The window follows each new mesh until
  touched and is never persisted, by design.
- **Scale z-max** — the Preview's bed-mesh exaggeration adjusts from
  0 (flat) to 1000×, remembered between sessions (default 20×).
- **Klipper-faithful bed-mesh visuals** — the extended areas use
  Klipper's own clamp (boundary values continued, no made-up
  slope), the orange outline marks the probed bounds, hovering the
  extended area reads the clamped value with an orange crosshair,
  and the map no longer shows the cell-edge grid.
- **Read-only firmware fans** — controller, temperature and heater
  fans show their speed without a slider (Klipper regulates them;
  the command lane refuses them fail-closed).
- **Independent LED channels and brightness** — the channel sliders
  hold your percentages; the brightness slider scales the result;
  nudging one never moves the other.
- **Eager first connection** — the printer's data appears as soon as
  Moonraker answers: the quiet-period floor and the failure ladder
  never gate a session that has not received a status yet, and the
  connect transition re-broadcasts everything known to every
  listener.

## What changed in 4.1.0

Version 4.1.0 is the deep-harness-coverage release: the real-Cura
gate grew teeth, and the review-driven repairs land with it.

- **The parallel local matrix** — `harness_release.sh -j N` runs
  every gate unit in its own container and working directory; the
  local full matrix takes 532 s against the 945 s serial baseline.
  The serial run stays the default (its shared boot proves the
  debris the next unit must survive).
- **The evidence spine, with teeth** — every step leaves a
  machine-readable record (op, verdict, capture, delivery, class);
  mis-sized captures fail the step; the coverage execution check
  verifies every mapped surface in the run's evidence; a run whose
  evidence never lands fails whatever its verdict said.
- **Real input, verified delivery** — the jog pad, the home row,
  the file-manager confirms, the console and pause/resume ride real
  press/release events whose acceptance is checked against the
  target's own item chain (the refused-press and overlay proofs run
  live in the gate; the broken-start journey runs as the red
  scenario that must fire the failure verdict).
- **The file manager no longer re-sorts on a temperature tick** —
  one file-view projection per revision set: on a staged 400-file
  listing, ten unchanged publishes went from 90 pipeline
  evaluations to zero and publish latency from 4.76 ms to 0.025 ms
  warm.
- **Upload refusals say why** — a nested refusal body unwraps into
  the popup's status line, and the simulator's upload lane answers
  the honest body (accepted and refused verdicts both proven).
- **A one-time "What's new" popup per version** — when Cura starts
  after an update, an overlay shows what changed in the new version,
  with previous releases in collapsed sections below and a link to
  the project's home; Esc, a press outside the card or the Close
  button dismiss it, and it stays gone until the next release.
- **The testing document describes the real harness** — docs/TESTING.md's
  claims are reconciled and a doc-pin test stops the drift; the
  exclusion records carry reason, evidence, date and re-check
  trigger.

## What changed in 4.0.2

Version 4.0.2 is a correctness release: five repairs to the transfer
and print-identity paths. Downloads retire cleanly on cancel or
printer switch (the previous behaviour could freeze Cura or corrupt a
file), memory stays bounded with progress and the size cap reset per
attempt, the file-manager Download button reports its failures in the
popup and can no longer stick "loading" forever, uploads dispose
their replies on every path and report honestly (a second same-name
upload is refused, and "upload and print" says started / queued /
refused), and the previous print's metadata can never read as the new
print's. See the changelog for the full list.

## What changed in 4.0.1

Version 4.0.1 is the harness release — no product changes; the plugin
behaves exactly as in 4.0.0. The test infrastructure behind the release
gate hardened: progress output through the long phases, failure reports
with the known-benign warnings filtered out, the conditional G-code
suitability message dismissal, actionlint over the workflow files, the
CodeQL harness exclusion and the smoke job's registry image pull with
the run-scoped token. The documentation was cleaned up — verbatim
quotes and attributions removed, the roadmap re-cut. See the changelog
for the full list.

## What changed in 4.0.0

Version 4.0.0 is the websocket release: the Moonraker status transport
moves from per-request HTTP polling to Moonraker's websocket
subscription. Klipper pushes object updates once per interval and
Moonraker fans them out to every subscriber — one serialization shared
by all clients instead of one full query per client per poll, which
removed the dwells a busy printer showed under polling load. HTTP
polling stays available per printer (Connection tab toggle, websocket
default) and engages automatically when the socket cannot deliver,
with the reason shown.

What else changes, user-visibly:

- **Delivery-cadence sliders** on the Connection tab: status update
  interval (log-spaced, 250 ms to ~34 min), auxiliary status cadence
  and console cadence (250 ms–60 s), per printer, with a 250 ms floor
  and helper text explaining the printer's push cadence.
- **The connected status names the live transport** ("Moonraker
  connected over websocket" / "… over HTTP polling").
- **Camera bridge**: a camera behind a header-auth proxy now renders —
  the plugin fetches the stream with the API key and republishes it on
  a keyless loopback endpoint for Cura's loader.
- **Preview**: the current-layer info label fills while attached (and
  collapses when there is nothing to say); a scroll or slider drag
  detaches immediately and stays detached while you keep inspecting;
  the empty "Load current print" card appears only when nothing is
  loaded.
- **Monitor**: temperatures and other unchanged objects appear right
  after connecting, and a device switched on mid-print shows up
  without a reconnect.
- **Settings**: a wrong API key on Test connection reads "the API key
  was rejected (HTTP 401)".
- **Console**: a successful send returns the view to the prompt even
  from a scrolled-up position; a refused send keeps your typed draft
  and your place.
- **Scheduled pauses**: an entry leaves the Enabled-pauses list only
  when the printer is actually observed paused at that layer — a
  missed pause stays listed, marked in red.
- **ETA**: a new "Improve ETA from observed progress" checkbox on the
  Following tab (off by default) rescales the remaining estimate by
  the drift between the slicer's per-layer times and what the printer
  really took.
- **Camera**: if a bridged stream dies, the plugin restarts it
  automatically (throttled) behind a "Camera recovering…" veil.
- **Restart arming**: a new print clears the previous print's
  emergency-stop assumption when the printer demonstrably restarts,
  and the prior print's tracked commands can never verdict against
  the new one.

## What changed in 3.6.0

Version 3.6.0 is the file-manager release. The new **Files** popup on the
Monitor tab lists, searches, filters and pages the printer's gcode store
with per-column sort, resize and show/hide (titles can never shrink below
their own text), frozen left columns over a clipped horizontal scroll, a
search **breadcrumb** under the filename so same-named files in different
folders stay tellable, and folder chips with their own context menu.
Snapshots 2 and 3 add print/download, upload with a progress bar, rename
with live collision checks, delete (files and folders), create-folder, and
thumbnail previews with a coalesced fetch queue. A **Reconnect** button in
the Printer controls' System section cycles the connection and re-arms the
monitor after a printer error. The console resizes by dragging its divider
and keeps the error bell fed while collapsed. The print-start watchdog now
verdicts on the printer's state *change*, so same-file re-prints are
watched properly. The auxiliary objects query steps down to one per 2.5 s
while printing (a first step on host load).


Version 3.5.1 is the stability patch for 3.5.0. No control on the Monitor
tab disappears any more — every state-gated button renders permanently and
simply **disables**, status lines are permanent single-line slots, and
reserved space uses opacity, so nothing the printer does can move a button
under the pointer mid-click. With the printer **disconnected**, every
Monitor control disables (including the emergency stop) while the console
stays scrollable and selectable in a greyed well, the camera dims with a
"Camera offline" caption, and a **connection dot** sits before the Printer
status title (green/red, visible while collapsed) with each connect and
disconnect noted in the console feed. The readouts adopt the MCUs-style
two-column pattern across the Printer-controls sections, the status lines
carry short forms with the full sentence in a tooltip, and a **Klipper restart**
button joins the System section. Full details in `CHANGELOG.md`.

## What changed in 3.5.0

Version 3.5.0 is the informational half of Mainsail parity. The Information
pane gains a 30-minute **temperature history chart** (solid actuals in
per-sensor colours, translucent target bands, a heater-power axis, a
Mainsail-style legend that persists per printer, hover readouts with a
clock, and a compact mini-chart of the hotend/bed/chamber) and a **bed-mesh
mini map** whose enlarged view adds a probe-snapping crosshair. A
**G-code console** sits below the webcam with up/down recall, a
per-printer transcript (the last ~50 lines of commands and output survive
across sessions, with restored lines greyed), and Klipper's actual output:
Moonraker's command store is polled once a second while the console is on
screen, so replies and errors stream in as they happen — `!!` errors in
red. The **remaining-time estimate** now prefers the
layer timings of the downloaded G-code scaled by the observed speed, with
the ETA readout showing which estimate is active (colour and tooltip) and
a button to download and index the print. Full details in `CHANGELOG.md`.

## What changed in 3.4.0

Version 3.4.0 adds manual toolhead control to the Monitor tab: a **Toolhead** section with an X/Y/Z compass, distance presets from 0.1 to 125 mm plus free-text entry, per-axis home and home-all, motors off, centre/Z-to-0 parking moves, KlipperScreen-style extrusion controls and a readout of homed axes, move mode and the live position. Moves run while the printer is idle or paused; the jog controls are disabled while printing — pause first, and a safety net pauses and drains any tap that lands while the print is starting.

The Monitor layout is overhauled into three panes — **Information**, **Printer status** and **Printer controls** — each with Cura-style collapsible accordion sections (icons, chevrons, hover tinting) whose state persists across restarts. Every pane collapses into a thin strip with a rotated title (click anywhere to re-expand), the controls can be locked behind a padlock glyph, and the emergency stop — two clicks, then a held third press — docks across the bottom of the window. Full details in `CHANGELOG.md`.

## What changed in 3.3.1

Version 3.3.1 is an audit-driven hardening pass over 3.3.0. An adversarial multi-agent review against the architecture contract fixed the following:

- The smoothing CSV trace is now opt-in via the `MOONRAKER_FOLLOWER_SMOOTHING_TRACE` environment variable (see `docs/INSTRUCTIONS.md`) instead of writing to Cura's cache on every smoothed print.
- The display timer now snaps to the target and stops when pure gap decay converges, instead of ticking at 30 Hz for the whole duration of a pause.
- Failed G-code downloads retry on a backoff ladder (2 s → 60 s) instead of wedging the file service for the rest of the print.
- Start-print power-on probes every configured power device; a powered socket can no longer mask a powered-down PSU.
- Failed layer hydration is latched until a new file or index arrives, so a broken file is not re-read in full on every poll.
- While a compact layer hydrates, the animation driver is reset so a stale target cannot fight the follower's own writes.
- The velocity window scales with the measured poll interval, keeping the glide honest at slow polling rates.
- Service failure messages are logged instead of being emitted with no listener.
- Corrected documentation that still described the removed lookahead and the old fallback behaviour, plus regression tests for every fix above.

## What changed in 3.3.0

Version 3.3.0 smooths the Preview path head: the displayed position converges
toward the newest physical observation without ever getting ahead of it or
snapping back, and layer transitions are jumped rather than animated. The
smoothing is display-only — ETA still uses the physical path fraction — and
can be turned off with **Smooth path progress** in the Following tab. The 3.2.0
release paid down the architecture debt; full details for both are in
`CHANGELOG.md`.

Version 3.0.0 combined Preview following, Cura-to-Moonraker upload/print support and live monitoring into one plugin and one per-printer configuration.

For each Cura printer, the same Moonraker URL and optional API key now drive:

- live Cura Preview following
- Cura's **Upload to _printer_** destination
- G-code or UFP uploads
- an optional upload filename/folder dialog
- remembered remote folders
- optional immediate printing after upload
- optional Moonraker power-device startup before printing
- non-blocking waits for Klippy to become ready
- upload progress and success/error reporting
- optional browser handoff to a configured frontend URL
- filename character translation/removal
- Cura's **Monitor** stage with Moonraker webcam discovery
- multiple-camera selection, rotation and flips
- live job state, progress and resolved current layer
- temperatures, heaters, fans and filament sensors discovered from the printer
- Pause, Resume and Cancel controls
- Moonraker power-device controls
- estimated remaining time and finish time
- Exclude Object plate map and controls when Klipper exposes `exclude_object`
- Klippy, host and MCU health information

The generic Cura output controller remains conservative and does not advertise unrelated preheat/manual-control capabilities that are not implemented by this plugin. Print controls are provided by the dedicated Monitor view.

### Upgrading from Moonraker Connection

On startup, Moonraker Print Follower looks for the standalone plugin's existing per-printer preference data under `moonraker/instances` and imports compatible settings once.

Existing Moonraker Print Follower URL/API-key values take precedence when already configured. Upload-specific settings such as format/path, start-print behaviour, power devices, retry interval, frontend URL and filename translation are imported from Moonraker Connection. Its legacy camera URL, rotation and mirror settings are also imported as a fallback for Moonraker installations that do not expose webcam configuration through the webcam API.

The 4.5 settings migration moves the old preference data into the plugin's new per-machine settings files and, after verifying the move, removes the old preferences. Rollback and recovery are provided by a timestamped copy of Cura's configuration file (`cura.cfg.<timestamp>`) taken before anything is removed.

If a retryable migration step fails, the old preferences are left in place and the migration is retried on the next start. If the legacy data is corrupt, the plugin preserves the original `cura.cfg` backup, records the recovery failure in the new settings document, and removes the unusable legacy preferences only after that recovery state has been written successfully.

After verifying the integrated plugin with your printers, the separate Moonraker Connection plugin can be removed.

## Cura / SDK compatibility

The plugin targets **Cura 5.7 / SDK 8.7** through **Cura 5.14.0 / SDK 8.13**. The package declares SDK 8.7 as its minimum package SDK, and `plugin.json` records the SDKs 8.7 through 8.13 — a deliberate product boundary; the 5.7 floor is not an API dependency.

Cura 5.14.0 has upstream defects in its legacy Preview renderer. The
macOS CI runs use Cura's supported modern OpenGL preference; Cura 5.13
retains default-renderer coverage. The plugin does not patch Cura classes or
change users' graphics preferences. See [renderer qualification](docs/TESTING.md).

The implementation stays on APIs present across Cura 5.7–5.14.0: Machine Actions, `globalContainerStackChanged`, public `readLocalFile()`, output devices, `NetworkMJPGImage`, SimulationView layer/path controls, and Cura's native nozzle interface. Optional conveniences are capability-checked where required.

Cura 4.x / SDK 7.x is not supported, and neither is Cura 5.6 or older. On Cura 5.11 alone the preview integration is limited by a 5.11 SimulationView bug: that version rebuilds its view layers only when the Preview stage is re-entered, and the plugin's load lands while Preview is already open — so the live print does not appear in the view and the layer slider stays hidden after a load until you switch tabs and come back (the follower's card, state and pause scheduling still work throughout).

Actual rendering, output-device presentation, webcam streaming and printer interaction should still be smoke-tested on representative Cura releases before publishing a compatibility claim.

## Configuration

There is no **Extensions → Moonraker Print Follower** settings dialog. Configuration lives with the Cura printer it belongs to:

1. Open **Settings → Printer → Manage Printers**.
2. Select the Cura printer you want to configure.
3. Click **Configure Moonraker**.
4. Use the **Connection**, **Following**, **Upload**, **Detection** and
   **Diagnostics** tabs.
5. Click **Save**.

The settings UI is implemented as a native Cura Machine Action QML page, so Cura owns the dialog and its modal lifecycle.

## Connection tab

The Connection tab contains the settings shared by following, uploading and monitoring:

- Moonraker URL
- optional API key
- live-status polling interval
- **Test connection**

For documentation or testing, use a deliberately non-routable example such as `http://printer.example.invalid:7125`. Do not commit real printer addresses or credentials to the source tree.

A valid Moonraker URL makes the Moonraker upload destination and Monitor view available for the currently active Cura printer even when automatic Preview following is disabled.

## Following tab

Each Cura printer has its own follower settings. Only Cura's **currently active printer** can own the live follower session; changing the active Cura printer tears down the old printer's polling/download/index work before the new printer can connect.

Settings include:

- enable or disable automatic following
- follow mode
- within-layer path following
- native Cura live printhead fallback
- fallback layer-number convention
- automatic switching to Preview
- Z-height fallback and tolerance

### Follow modes

- **Exact current layer** — follows the layer currently being printed.
- **Last completed layer** — shows the previous completed layer.
- **Look ahead one layer** — shows the layer after the current printer layer.
- **Window around current layer (±2)** — shows a five-layer window around the live layer where Cura supports it.

Manual movement of either Cura layer handle or either within-layer path handle detaches following. **Attach** in the Preview card catches the view back up without stopping Moonraker polling. Within a live layer, follower progress is monotonic so repeated or closed toolpaths cannot make Cura visibly rewind and retrace a section when Moonraker's live position is ambiguous.

## Upload tab

The Upload tab configures Cura-to-Moonraker uploads:

- **Frontend URL** — optional destination for the success message's Open Browser action; falls back to the Moonraker URL.
- **Upload format** — G-code or UFP. Pre-sliced jobs fall back to G-code.
- **Show filename/path dialog** — lets you edit the remote folder, filename and start-print choice for each upload.
- **Default remote folder** — path below Moonraker's `gcodes` root.
- **Start printing after upload by default**.
- **Remember upload choices** — remembers remote folders and, when enabled, the last folder/start-print choice.
- **Auto-hide successful upload message**.
- **Power devices** — comma-separated Moonraker power device names. When a print is requested, the plugin powers on every configured device that is off before waiting for Klippy.
- **Printer-ready retry interval** — Qt timers are used rather than blocking sleeps, so Cura remains responsive while a powered-on printer starts.
- **Filename translation** — position-for-position replacement plus a set of characters to remove.

Upload-only mode does not require Klippy to be ready; Moonraker's file service can still accept a G-code file while the printer MCU is unavailable. Immediate-print mode waits for `server/info` to report `klippy_state: ready` before sending the upload with `print=true`.

Cancelling the upload dialog cleanly terminates Cura's write lifecycle without reporting a failed upload, so the Upload action remains immediately reusable.

## Monitor tab

The unified output device supplies Cura's normal **Monitor** stage with a dedicated Moonraker dashboard.

### Webcam

The camera panel queries Moonraker's webcam API and automatically uses enabled webcams already configured for Mainsail/Fluidd/Moonraker. Relative stream URLs are resolved against the configured Moonraker host. If more than one webcam is available, Monitor displays a selector. Moonraker rotation plus horizontal/vertical flip settings are applied in Cura. **Refresh** re-reads the current camera and printer capabilities without restarting Cura.

The FPS control limits MJPEG decoding above 5 FPS. At 5 FPS or below, a webcam with a valid `snapshot_url` switches to polling snapshots and closes the MJPEG stream to save bandwidth. The green section of the FPS bar appears only when that webcam has a usable snapshot URL; other webcams continue using `stream_url` at every rate. Camera zoom and FPS use the same touchpad scroll-distance sensitivity as Print Follower zoom; mouse wheel steps remain discrete.

If Moonraker does not expose a webcam list, the plugin falls back to camera URL/rotation/mirror settings imported from the standalone Moonraker Connection plugin.

### Print status and controls

Monitor displays:

- printer/job state and active filename
- overall print progress
- resolved current/total layer
- elapsed print duration
- estimated remaining time and estimated finish time
- speed and extrusion multipliers
- live X/Y/Z position when `motion_report` is available
- live toolhead speed, the configured acceleration limit, and the
  commanded volumetric flow rate (mm³/s, negative on retraction)
- Pause, Resume and Cancel controls while a print is active

The Monitor layer resolver uses the same interpretation as the Preview follower. It prefers explicit `SET_PRINT_STATS_INFO CURRENT_LAYER` values mapped from the active G-code, then applies the configured zero/one-based printer numbering, and then uses the indexed G-code layer ranges with `virtual_sdcard.file_position`, and finally uses the configured Z-height fallback when necessary. Slicer layer comments define the indexed ranges, not the printer’s numbering. This avoids requiring every Klipper setup to populate `print_stats.info.current_layer`.

### Temperatures, fans and filament

Monitor asks Klipper which printer objects actually exist instead of assuming a specific printer configuration. Where available it shows:

- hotend and bed temperature/current target
- generic heaters and temperature sensors
- heater power percentage
- part, generic, controller, heater and temperature-controlled fans
- fan RPM when tachometer data is exposed
- filament switch and filament motion sensor state

Unsupported object types simply do not appear.

### Exclude Object

When Klipper exposes `exclude_object`, Monitor draws the print's objects to scale on the bed in the Information pane: included objects in the text colour, the object printing right now in the accent, excluded objects red, and the objects the print has already visited green while the print's index is available. An object whose definition carries no usable polygon still appears, as a centre point with a hit radius.

A click on the pane's map opens the picker. **Triple-click an object to exclude it, and triple-click an excluded object to bring it back** — the gesture is the confirmation, so no dialog asks, and the old list of object names and its per-name action are gone. The picker's permanent line counts the clicks and names the direction while a command is in flight, and the status line under the map reports the outcome, refusals included. Restoring sends Klipper's name-scoped reset (`EXCLUDE_OBJECT RESET=1 NAME=…`), so one object comes back instead of the whole plate.

### Print Follower

The Information pane's second plate section shows the current layer's printed
portion and live toolhead. Click it to open the follower pop-over. Both this
view and the Exclude Object picker use GPU rendering by default; Configuration
→ Diagnostics has a software-renderer fallback for both.

Zoom and pan the plate, or seek any layer with the Layer slider, which detaches
live following. The layer-progress slider plays that layer through by hand;
Detach and Attach are explicit. **Jump to toolhead** moves the view to the
live position. **Keep centred** follows it while attached; panning turns this
off, while zooming keeps it enabled. The themed grid uses 10 mm minor lines
and 50 mm major lines. The previous frame remains visible during layer loads.

The colour dropdown shares Cura Preview's Material colour, Line type, Speed,
Layer thickness, Flow rate and Line thickness modes and palette. Gradient
bounds cover the whole indexed print; material colours follow each tool.
Travels are hidden by default and distinguish non-retracted, retracting,
retracted and priming moves. Previous-layer strokes are coloured and solid;
next-layer strokes use 0.5 mm dashes and 0.5 mm gaps. **Layer ghost** remains
translucent grey in every mode.

Set extrusion strokes to **1–8 px**, independent of zoom, or enable **True
thickness** to estimate width per motion from filament volume, path length and
layer height. Its readout says **True**; using the pixel-width controls disables
it and resumes the previously saved pixel setting. Travels remain 1 px and
grid widths are independent. This estimates a rectangular bead cross-section;
it does not infer volumetric E or live flow overrides. Missing diameter metadata
uses 1.75 mm filament; invalid width estimates use 0.4 mm.

**Anti-aliasing**, **Retractions** and **Priming** are saved checkbox choices.
The latter two show hollow up/down arrows only after the events occur, and
thin dense markers when zoomed out. Exclude Object is always antialiased and
has no additional rendering controls. **Smooth path** in Preview’s
View Options enables smooth progress in both views. The GPU follower animates
line progress and toolhead position
along the indexed path between observations. The software fallback keeps its
discrete presentation. Preview and Monitor use the same accepted live motion
progress.

The follower can also pause the print. Click the pane's plate to open the pop-over, slide its Layer slider to a layer, and the button at the foot of the schedule offers the end of that layer: one press schedules the pause, and the same button then removes it. The list beside the plate carries the whole schedule — each pause with its own ETA (`in 31m · ≈14:32`), a row's ✕ cancelling that one and **Clear** cancelling the rest — with a pause the printer has already taken dimmed to "passed" and one whose moment went by untaken left in the list as "pause not taken". Two kinds of row share the list. The pauses you schedule are fired by the plugin: it sends Klipper's `PAUSE` itself as the print crosses the layer, so the schedule lives with that print — it is dropped when the print ends, a new print starts with an empty list, and nothing survives a Cura restart. A pause the gcode already carries is listed as "baked" and is read-only — it belongs to the slicer, so the ✕ does nothing on it and the layer cannot be scheduled again from here.

The detached follower's selected-layer ETA and scheduled pause clocks include
`+1`, `+2`, etc. when their deadline falls on a later calendar day, using the
same convention as Print job **Finish**.

### Power

Moonraker power devices appear in Monitor and can be toggled directly. Devices configured in the Upload settings are preferred when that list is present; otherwise Moonraker's reported devices are shown. Devices that Moonraker marks as locked while printing cannot be toggled during an active print. Turning off an otherwise-toggleable device during a print requires confirmation.

### System health

The System section can show:

- Klippy state
- Klipper version
- Moonraker version
- one-minute host load from Klipper `system_stats`
- available host memory
- CPU/host temperature when the printer exposes an appropriate temperature sensor
- MCU firmware versions

### Control panels

The dashboard includes direct printer controls when the printer is idle:

- **Macros** — run any non-private `gcode_macro`, with typed parameter fields inferred from `{% set x = params.NAME|default(...) %}` declarations
- **Live tuning** — speed and extrusion multipliers from 1% to 50,000%, and fan sliders that preview during a drag and send one debounced command after release
- **Print** — pause, resume and cancel, plus Restart last print when idle. Restart remembers only this Cura session’s last file for the selected printer; it is disabled during printing or a pause and when disconnected or busy. Resume allows 120 seconds for its command to complete, including hotend warming.
- **Z offset** — current offset display, nudging buttons and clear
- **Fans and LEDs** — per-object speed/brightness and RGBW colour controls discovered from the printer
- **PWM outputs** — per-pin percentage controls for `output_pin` objects configured for PWM
- **Temperature presets** — one-click profiles from the configured presets database
- **Setup** — home all, quad gantry level and bed-mesh calibration
- **Emergency stop** — a pinned control that arms on two clicks and fires when the third press is held for 0.6 s

### Bed mesh

When Klipper exposes `bed_mesh`, the plugin provides:

- a 3D mesh overlay in Cura Preview, shown in the build volume with a probe-bounds outline and exaggerated heights, plus minimum/maximum/range readouts
- a Show/Hide mesh toggle in both the Preview card and the Monitor panel
- Monitor mesh controls: **Calibrate mesh**, **Clear mesh** and **Load saved mesh**, with the active profile listed

The overlay is non-sliceable scene decoration, so it never affects slicing, and its visibility preference is remembered per installation.

Monitor always consumes the follower's shared core status stream rather than creating a duplicate poller, whether or not Preview following is enabled. Peripheral status is capability-driven and polled separately, while slower-changing power/system/capability data uses longer intervals.

## Preview controls

**Toolhead** sits at the top left beneath the Preview stage menu. It offers
physical position readouts, guarded jog and absolute Move-to controls, homing,
Z-offset calibration and a supported-actions menu. Collapse it left to a nozzle
tab; its expansion arrow points right. Jogging requires the print to be paused
explicitly. Z-offset adjustments remain available during a print and are
operator-controlled calibration. This pane uses the selected printer's existing
Monitor controller and does not start another status connection.

The follower controls live in their own Cura-styled action-panel card in Preview. The card contains:

- Cura's native nozzle icon and a bold **Moonraker Print Follower** title
- a state icon plus the active Cura printer name and live follower status
- **Detach/Attach** and **Load print** actions
- **Scheduled pause** — pause at the end of a selected layer, with multiple pauses allowed, each showing its own ETA, and one-click removal or clear-all. Polling tightens to 250 ms as the target layer approaches, so the pause fires as close to the layer boundary as HTTP polling allows. The schedule is print-local: it never persists into printer configuration and clears when the print changes.

The panel keeps status changes from shifting its controls and reserves loading progress space only while loading. If the currently active Cura printer is not enabled and configured with a usable Moonraker URL, the follower card is hidden. A configured printer that is temporarily offline still shows the card with its disconnected state.

When exact within-layer following is active, the plugin can keep **Cura's own native SimulationView nozzle** visible when Cura's Preview lifecycle would otherwise leave it uninitialised or suppress it during a live layer change. When a custom toolhead is enabled, it replaces that native nozzle. **View Options** controls its position mode, opacity and lighting, alongside object banners and the bed-mesh overlay.

Untick **Show custom toolhead model** to return to Cura's standard nozzle.
The custom controls appear only after a model has been configured; otherwise
**Set up custom toolhead…** opens the current printer's Following settings
at the model upload controls.

## Screenshots

### Interrupted-print recovery

The recovery selection is pre-filled from the attached follower and can be changed
to an exact layer and completed-move count. These captures use synthetic G-code;
no printer commands are sent.

![Recovery selection and stop bookmarks](screenshots/19-recovery-selection.png)

The full preview panel shows the selected step from four directions, with the bed,
recorded printed paths and nozzle in a shared coordinate frame.

![Recovery step preview with scaled bed and XYZ axes](screenshots/20-recovery-preview.png)
![Recovery step preview in the dark theme](screenshots/20-recovery-preview-dark.png)

Scroll the confirmation to inspect the ordered actions and acknowledge the restart
point. The confirmation controls remain accessible below the scrolling content.

![Recovery action list and final confirmation](screenshots/21-recovery-confirmation.png)

### Monitor and Preview

The interface screenshots are captured deterministically from the plugin's real
QML with the real Cura light/dark themes and synthetic printer data
(see `docs/INSTRUCTIONS.md`). The toolhead
showcase uses the production lighting shaders and fixed model, lighting and
camera fixtures in the same screenshot generation and repeatability checks.

![Preview Toolhead pane, ready](screenshots/15-preview-toolhead.png)
![Preview Toolhead pane in the dark theme](screenshots/15-preview-toolhead-dark.png)

The Preview Toolhead pane: physical XYZ, compass jogging, distance slider,
absolute G-code targets and Z-offset calibration. The actions menu contains
supported levelling and motor controls.

![Preview Toolhead pane during printing](screenshots/17-preview-toolhead-printing.png)
![Preview Toolhead pane disconnected](screenshots/18-preview-toolhead-disconnected.png)

During printing, position moves and homing are disabled while Z-offset
calibration remains available. A disconnected pane retains its layout with
unavailable readouts and disabled controls.

![Stealthburner with amber nozzle lights and purple logo lights](screenshots/13-toolhead-lighting.png)

A coloured STEP Stealthburner with two amber nozzle LEDs and three purple
logo LEDs. Light placement, colour, brightness and painted surfaces are saved
with the model configuration.

![Toolhead lights illuminating a partially printed Voron cube and the bed](screenshots/14-toolhead-printing.png)

The same configuration lights the walls and logo recesses of an 18 mm-high
partial Voron cube, and the bed beneath it. This reproducible render uses
layer contours derived from the original cube STL and a neutral receiver
palette, so the lighting is easy to see. Models by
[Voron Design](https://github.com/VoronDesign); source revisions, licences and
capture details are in [the showcase fixtures](tests/fixtures/toolhead/showcase/README.txt).

![Monitor dashboard](screenshots/01-dashboard-default.png)

The Monitor dashboard: printer status, information panes and printer controls.

![Monitor panes collapsed](screenshots/02-panes-collapsed.png)
![Monitor sections collapsed](screenshots/03-sections-collapsed.png)
![Temperature chart pop-over](screenshots/07-chart-popover.png)

Panes collapse to the window edge with a rotated title; each pane's
sections collapse into an accordion like Cura's own settings.

![Exclude Object Picker](screenshots/10-exclude-object-picker.png)

The Exclude Object Picker shows each object's position and exclusion state.

![Print follower](screenshots/11-print-follower.png)

The print follower renders indexed toolpaths, with layer and progress controls.
Detach it to look at a layer ahead of the print: the popover then shows the
estimated time until the printer reaches that layer, read exactly like a
scheduled pause's ETA. This three-material penguin is generated as
deterministic G-code for the capture.

![Preview panel](screenshots/04-preview-panel.png)

The Preview floating panel: follow controls, bed-mesh view and pause-at-layer.

![Connection settings](screenshots/05-settings-connection.png)
![Following settings](screenshots/05-settings-following.png)
![Upload settings](screenshots/05-settings-upload.png)
![Diagnostics settings](screenshots/05-settings-diagnostics.png)

The settings tabs: Connection, Following, Upload, Detection and Diagnostics.

![Detection settings](screenshots/05-settings-detection.png)
![Detection settings after setup](screenshots/05-settings-detection-ready.png)

**Local failure detection** is off until you opt in: one explicit,
verified download of the Obico model (~193 MiB) and CPU inference
runtime, a real inference check on your computer, then a global switch
— no account, no cloud upload, no Docker or server to run. The model is
shared across printers; everything after setup runs locally on the Cura
computer. The weights are Obico's, licensed AGPL-3.0; the plugin is
GPL-3.0, and the licences combine under GPL-3.0 section 13.
Diagnostics can remove the shared downloads; that also clears saved monitored
regions on every printer.
Diagnostics can separately remove the CAD reader and STEP helper downloads.
Saved toolhead models remain available, and the next STEP import downloads the
runtime again.

![Failure Detection controls](screenshots/12-detection-controls.png)

Each printer keeps its own opt-ins on the Monitor: sensitivity, advanced adaptive
bounds, a safe period at the start of a print, and
notification and automatic-pause switches that stay off by default. An
alert names the printer, carries an **Acknowledge** button, and repeats
a bounded number of times while it stands unacknowledged. Monitoring runs while Cura is open with the Monitor active and its selected camera streaming. The frame that raised an alert and each
print's score timeline are kept in a bounded evidence folder, opened
from Diagnostics.

You can mute notifications and automatic pause for the rest of the current print
while analysis continues. Draw monitored polygons directly on the webcam; pixels
outside their union are excluded and the enclosing bounds are cropped before
inference. Regions are saved separately for each printer and camera; their
outlines hide when the printer's Failure Detection checkbox is off. Start
with rectangles, drag
vertex handles to reshape them, click midpoint handles to add vertices, and
delete selected vertices or whole shapes. Up to four regions with 32 vertices
each are supported; Save applies them together and Cancel/Escape discards edits.
Empty regions monitor the
full frame. Optional boxes show sampled suspicious regions, with the analysis
age displayed; they are model proposals rather than confirmed failures. Mute
and automatic-pause protection use Moonraker's active history identity so they
follow the same print across reconnects and restarts. Detection and its controls
are suspended when the camera is unavailable or its feed is disabled; returning
requires fresh analysis.

The raw camera baseline is shown in Printer controls. A newly enabled camera
shows **Learning baseline** for its first six analysed frames. **Reset training
data** in the Webcam pane clears only the selected camera's learned scores;
the button hides when that pane is too narrow. Widen the pane to use it.
The same action in Detection settings clears every camera's learned scores for
that printer. Both ask for confirmation and keep the saved regions and tuning.
Training survives Cura restarts and spans prints, so a print with a different
footprint may warrant a reset before detection resumes.

![Upload dialog](screenshots/06-upload-dialog.png)

The Cura-to-Moonraker upload dialog.

![What's new popup](screenshots/08-whats-new.png)

The once-per-version what's-new popup: the new release's items open
at the top, previous versions in collapsed sections, the project link
at the bottom.

![File manager](screenshots/09-file-manager.png)

The file manager: recent prints, breadcrumb navigation, filters and a
sortable table of every file on the printer with its slicer metadata,
size and print history.

## Moonraker transport

Follower live status uses a Moonraker websocket subscription by default, with HTTP polling selectable per printer (and the automatic fallback where subscriptions are unavailable).

- the configured interval is used while the connection is healthy
- failed requests back off through 1 s → 2 s → 5 s → 10 s → 30 s
- the normal interval resumes immediately after a successful response
- capabilities are inferred from the objects Moonraker actually exposes

Monitor consumes the same core status stream as the follower. Webcam configuration is discovered independently because it changes rarely. Uploads use Moonraker's HTTP file API with multipart form data. Power-device, print-control, printer-readiness and Monitor auxiliary requests also use Moonraker HTTP endpoints. The websocket feed is the default for new and upgraded installs; commands, uploads and the console always use HTTP. There is no automatic printer discovery.

## Large G-code handling

Large G-code files used by the follower are streamed and indexed without loading the complete file into Python memory. Very large files use a compact layer index and hydrate detailed motion information only for layers that need it. The next layer is prepared ahead of the transition; if its detailed index is not ready yet, Preview briefly holds at the start of that layer rather than showing a coarse estimate and then jumping backwards.

Persistent indexes are validated against remote file identity before reuse. Layer markers are recognised for Cura, PrusaSlicer, SuperSlicer and OrcaSlicer, with `SET_PRINT_STATS_INFO CURRENT_LAYER=...` available as a self-describing fallback.

## Installation

### Cura package

Release builds use the canonical Cura/Marketplace package id `MoonrakerPrintFollower`. CI compiles and tests the plugin, builds the `.curapackage`, verifies its Marketplace layout and uploads the installable package as a workflow artifact.

### Manual installation from source

For development/testing:

1. Open **Help → Show Configuration Folder** in Cura.
2. Open that configuration folder's `plugins` directory.
3. Create a `MoonrakerPrintFollower` directory there if necessary.
4. Copy the contents of this repository's `mpf` directory into it.
5. Restart Cura completely.
6. Open **Settings → Printer → Manage Printers** and select **Configure Moonraker**.

When replacing another development build with the same version number, uninstall/remove the existing plugin files and restart Cura before installing the replacement so Cura cannot retain stale Python or QML files.

## Upgrade compatibility

The 1.0.x and 1.1.x follower-settings migration remains supported. Existing legacy global follower settings are migrated once to the active Cura printer after Cura has established its global machine stack.

Version 3.0.0 additionally migrates compatible upload and fallback-camera settings from the standalone Moonraker Connection plugin. Neither migration forces Cura's lazy `MachineManager` into existence during early plugin loading.

## Internal structure

High-risk logic is separated into focused modules. The authoritative ownership map — which module owns which mutable domain — lives in `docs/ARCHITECTURE.md`, together with the design rules and the import/dependency contract enforced by the test suite. A few landmarks:

- `FollowerRuntime.py` — the composition root; constructs the follower's components and implements no domain policy
- `PrintCoordinator.py` — cross-domain orchestration with explicit constructor dependencies
- `PrinterConfig.py` — unified per-Cura-machine settings, URL normalisation and both migrations
- `MoonrakerFollowerMachineAction.py` — native Manage Printers configuration backend
- `MoonrakerFollowerConfiguration.qml` — Connection / Following / Upload settings UI
- `MoonrakerOutputDevicePlugin.py` — exposes the Moonraker upload destination and Monitor view for the active Cura printer
- `MoonrakerOutputDevice.py` — G-code/UFP writing, power/readiness orchestration, multipart upload, progress and browser handoff
- `UploadController.py` — one upload operation: discovery, readiness, multipart streaming and cancellation
- `MoonrakerUploadDialog.qml` — per-upload remote path/name/start-print dialog
- `MoonrakerMonitorModel.py` — the single Qt Monitor model; declarative properties over controller projections
- `MonitorData.py` — Monitor request lifetime, category timers and the frozen Monitor snapshot
- `MonitorControls.py` / `MonitorCommands.py` / `MonitorTuning.py` / `MonitorCamera.py` — focused Monitor policy owners
- `MonitorFormatting.py` — pure projections, parsers and the shared printer-object classification table
- `MoonrakerMonitor.qml` — Cura Monitor dashboard presentation
- `MoonrakerClient.py` — resilient live-status HTTP polling, retry backoff and capability detection
- `MoonrakerSession.py` — session state, poll policy, coalescing and command acknowledgement
- `MoonrakerTransport.py` — the only module that constructs a `QNetworkAccessManager`
- `FollowController.py` — follower state machine and follow-mode decisions
- `PreviewFollower.py` — Preview state, attachment, path progress and ETA
- `PreviewFormatting.py` — pure status/icon/pause projections for the Preview panel
- `BedMeshPresenter.py` — the active mesh overlay, visibility preference and mesh controls
- `CuraIntegration.py` / `CuraAdapter.py` / `CuraLifecycleBridge.py` — Cura API isolation and lifecycle guards
- `GCodeIndex.py` — streaming/compact parsing, lazy layer hydration and persistent index cache
- `MoonrakerProtocol.py` — endpoint construction, file identity and coordinate conversion
- `DownloadStream.py` — bounded streaming G-code downloads
- `RemoteFileService.py` — per-job metadata, download retry and source lifecycle
- `RawSourceCache.py` — atomic raw-source publication and restoration within the whole-print cache

## Development and release checks

The same Makefile targets drive development on Linux, macOS and Windows:
`make dev_install`, `make build`, `make lint`, `make run_tests`,
`make test_files FILES="tests.test_index"`, and `make package`.
Linux defaults to the pinned Docker toolchain. macOS and Windows default
to native host toolchains, with no Docker requirement; either can opt
into the Linux image with `BACKEND=docker` (for example,
`make BACKEND=docker build`). See [INSTRUCTIONS.md](docs/INSTRUCTIONS.md)
for setup, capture parity and the complete command list.

The standard-library `unittest` suite under `tests/` protects established follower behaviour and the unified upload/Monitor path. Contracts cover single-active-printer ownership, per-printer settings, standalone-plugin migration, HTTP status handling, follow modes, startup safety, manual Preview override detection, multiple slicer layer markers, compact/lazy indexes, G-code/UFP upload, power-device startup, non-blocking readiness waits, upload cancellation, multipart uploads, webcam migration/discovery, Monitor layer resolution, Monitor controls and Cura SDK compatibility.

Release auditing also checks that shipped plugin sources do not contain release nicknames in runtime comments/UI, and that the source contains no hard-coded real printer names, local-network addresses or literal sample API keys. Example network values must use reserved non-routable domains.
