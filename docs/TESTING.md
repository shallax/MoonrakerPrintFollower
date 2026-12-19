# TESTING.md — the real-Cura UI test harness

## 6.0.2 validation

The isolated macOS suite passed 6,391 tests in 301 processes on 18 December
2026. QML structure and engine checks, Ruff, Cura package and Marketplace
source parity, and installed library checks passed. Four additional local
WebRTC loopback tests passed with the optional dependencies installed,
covering Creality, go2rtc, WHEP and WHEP negotiation failure. These tests use
simulated peers. Physical Creality playback, reconnection and Klipper idle
timeout behaviour still need confirmation on a printer.

The loopback suite also checks that go2rtc rejects signaling redirects and
ends negotiation when the answer deadline or early ICE candidate limit is hit.
The WHEP loopback decodes an H.264 keyframe spanning more than 256 RTP
packets to catch a connected-but-blank camera when reassembly drops the keyframe.
The HTTPS and WSS loopbacks use the bundled CA trust path and reject an untrusted
peer. The HTTPS loopback also decodes the large keyframe through a WHEP
endpoint that requires an API key. A redirect is neither followed nor treated
as a WHEP session to retire.
Cura 5.14.1 on macOS decoded a physical 1080p MediaMTX camera both on the LAN
and through an authenticated HTTPS proxy.
The receive-buffer test checks that the WebRTC peer can grow a small UDP
socket buffer without shrinking a larger one. A physical-camera comparison
on macOS measured fewer missing RTP packets with the larger UDP buffer; it
did not eliminate packet loss.
The frame-delivery test holds RGB conversion open while video keeps arriving
and checks that only the newest waiting frame is converted when it catches up.
The ICE route test checks that the OS-routed interface is tried first while
alternate interfaces remain eligible, including when a route cannot be probed.
On the physical 1080p MediaMTX LAN camera at a 30 FPS target, the packaged
receiver in Cura 5.14.1 (macOS arm64, Python 3.12) selected the OS route on a
Mac with two eligible interfaces. It delivered 28.95 FPS at the display
callback over 50 seconds, with no gaps in 36,443 RTP packets and a longest
callback gap of 48 ms. This measurement is specific to the tested LAN.

Run `make run_tests`, `make package` and `make library` for the local
checks. The tag workflow runs the full release gate, including installed-Cura
and platform coverage. The Linux Python 3.12 coverage job and the local
development toolchains install the WebRTC test dependencies so the loopback
tests contribute to the unchanged 95% per-file gate. For an existing native
development environment, rerun `make dev_install` before `make coverage`.
Cura's runtime still requires opt-in setup where the packages are missing.

The Monitor regression in `tests/test_preview_monitor_data.py` checks that
refreshes and timer ticks never query endstops in either transport mode,
including standby, complete, cancelled, printing and paused states. Run
`make run_tests` for the isolated suite and `make package` and `make library`
for the release artifact checks. The tag workflow runs the full release gate.

The canonical amd64 committed-image comparison passed after refreshing the
What's New capture for 6.0.2.

## Validation workflow

Use `make all` for the complete local gate and `make coverage` for the coverage
report. Install the repository hooks with `make install_hooks`; hooks run fast
static checks, while the full suite and package checks remain part of the build
and CI. The Makefile and this document describe the supported local commands and
their evidence.

PR acceptance includes native Windows and macOS builds, supported Python and Qt
runtime jobs, package verification, installed-Cura checks and the full three-
platform release scenarios. The on-demand UI Version Sweep covers every Cura
version configured in `.github/workflows/sweep.yml`; run it against the exact PR
head and confirm all matrix jobs complete before relying on it as release
evidence. CI retains per-step logs and job verdicts.

### Limits and real-world qualification

Statement coverage measures executed lines; it does not prove every interaction,
printer macro, timing order or UI path. Automated checks do not establish a
bug-free product or a whole-product performance guarantee. A configured matrix
is not evidence that it ran: verify the workflow conclusion and tested commit.

Release-check regressions cover normalized older Cura runtime metadata, readable
macOS QtTest bindings, missing Windows QtTest runtime installation and boot input
readiness. Real-QML stage replacement tests check both rendered pixels and actual
mouse delivery; a visible-property check alone missed a disappearing Preview card.
Native test files have a 300-second process deadline, report start/end progress
immediately and dump thread stacks every 60 seconds while running. Failed or
cancelled CI jobs retain their per-file logs. `tools/native/test_worker.py` keeps
the same isolated module/script and coverage invocation under that watchdog.
UI-driver RPCs have one total deadline and never replay a command after a send
attempt. Losing the driver stops the suite and finalizes its partial gallery.
The first harness handshake has a bounded 90-second cold-start budget, shared
with window discovery: the driver listener can exist while Cura still builds
its initial QML tree. Subsequent RPCs retain the ordinary 20-second deadline
unless their operation declares another bound. A sent command is never replayed;
a lost driver still fails the scenario and preserves its gallery.

macOS gate artifacts also retain launcher/configuration logs, Cura's redirected
Python streams and native crash reports under `native-diagnostics/`, even when
the scenario process is interrupted before its own cleanup runs.
For a native macOS crash that lacks useful OS reports, dispatch the `Leg`
workflow with `native_backtrace=true`; its explicit LLDB launch preserves C++
thread stacks and loaded-image addresses in `native-backtrace.log`. Ordinary
release gates use the normal application launch. Debugger setup is restricted to
disposable GitHub runners; it preserves Cura's entitlements and adds debug access
to that installation. The diagnostic run does not replace an ordinary gate.

Additional qualification remains necessary before claiming physical recovery
validation or sustained whole-product performance:

- Validate paused and unloaded recovery on a disposable physical print, including
  within-layer selection, prime/XY/Z order, object-top reference and final restart.
  Earlier user trials and simulated firmware tests do not qualify this exact build.
- Record performance and memory behaviour during sustained following,
  large-file indexing/seeking, camera decoding and combined rendering/lighting.
  Existing seek budgets and historical rendering measurements cover specific
  cases; no whole-product performance or long-duration stability claim is made.

Do not restart an active user Cura session or issue printer commands to obtain
this evidence. Use an isolated Cura profile/simulator and a deliberately prepared
disposable printer test. Release publication remains a separate decision.

### Historical validation record — 6.0.0

The initial 18 October whole-product audit passed **6,232 tests in 275 isolated
processes**, with **97.58% overall statement coverage** and every required
in-process module at or above 95%. `ToolpathGeometry`, `GCodeDocument`, the
recovery controller and heater target discovery/tuning owner were at 100%. The
isolated STEP helper retained its separate 95% native-CAD coverage gate in CI.
Canonical Linux captures were regenerated; all 54 light/dark capture pairs were
byte-identical. Native and Docker wheel checks passed, including external
installation and the rendering example.

### Recovery regression audit

Run these focused tests with
`make test_files FILES="tests.test_qml_recovery tests.test_recovery_protocol tests.test_coordinator_coverage tests.test_recovery_controller"`.

- Real Qt Quick windows receive mouse clicks to choose layer and within-layer
  restart points, open confirmation, acknowledge it and submit. A refusal must
  remain visible. Small-panel geometry and independent recovery/slider state
  gates are checked. The numbered confirmation checks travel coordinates,
  configurable clearance, purge/dwell order and estimated descent time.
- A command-interpreting printer double executes the recovery sequence and
  checks final XYZ, extrusion, feed rate and file offset across mesh offsets,
  restart Z references and optional priming. Every pending operation is tested
  for cancellation and transport failure; stale and duplicate replies must not
  advance an attempt. Dwell tests check its duration and nozzle position after
  extrusion, omission when priming is disabled, and transport timeout allowance.
  Success requires matching print, SD and pause states.
- The real coordinator and recovery controller run together with a source file
  and simulated transport. The new-print notification deliberately arrives
  before the resume command reply; recovery must survive its own new run while
  unrelated jobs invalidate it.

These tests run in the normal suite. The Qt tests use Cura component doubles,
and the protocol model is not Klipper. They do not establish installed-Cura
compatibility, custom macro correctness or physical print quality.

### Historical whole-product regression audit and library consumers

The historical 6.0.0 audit also covered descending file sorts, recursive-list failure/retry
and stale walk callbacks, active-file destination/directory protection, upload
confirmation invalidation and late print acknowledgements. Heater tests click real
QML controls and wait beyond the debounce interval to prove a newly selected
profile or cooldown cannot be overwritten by older bumps. Cooldown works without
saved profiles. Real command/tuning-owner tests also hold a Home acknowledgement
while profiles, cooldown and individual Off commands race; newer choices cancel
older unsent group scripts, while invalid inputs preserve the valid queued choice.
Camera tests cover EOF after a decoded frame, stalled frame counters,
recovery indicators and IPv6 bridge origins.

Recovery protocol tests include independent G90/G91 and M82/M83 modes, configured
arc planes, selected object state, active-exclusion refusal, missing feed rates,
zero bed targets, cancellation after restart submission and independently malformed
physical/G-code coordinates. These augment the click-through workflow tests above.

`make library` verifies the selective module/shader inventory, every shared source
byte and both plugin versions,
then installs outside the checkout. A `-I -S` consumer exercises parsing, exact
boundaries, compact hydration and CPU vertices without site packages. AST checks
cover lazy imports so new application dependencies cannot silently enter the wheel.
Document tests prove source-file independence, nested snapshot immutability,
cross-document concurrent reads, cancellation and refusal of incomplete retained
motion geometry. Real Qt tests cover immutable empty/retraction-only payloads
through QVariantMap conversion as well as pixel parity. Optional installed Qt
probes verify raster pixels, retained geometry and the standalone example; they do
not claim an installed GPU-shader frame or physical-printer validation. The core
consumer also runs in the normal test suite. Docker and native commands use their
selected backend rather than requiring host Qt for Docker builds.

## 5.4.0 — historical validation

Run `make all` and the platform CAD smoke matrix on `release/v5.4.0`. The
release workflow stages all 27 optional assets, verifies their hashes against
the committed pins, and checks the GitHub draft release asset digests. After
publication, `tools/verify_runtime_release.py v5.4.0 --public-downloads`
checks the actual direct download URLs. The Windows CAD smoke uses the derived
DLL-free archives and the system Microsoft Visual C++ x64 runtime.

## 5.3.0 — historical validation

The final 12 October rendering round shares full immutable path indices across
main passes and fenced worker captures, and moves cropped lighting outputs at
full pixel density with the original projection. Live allocation receipts
confirmed one shared full index buffer and a smaller output while following the
large print; these are storage estimates, not FPS or driver-residency claims.
The final measured `make all JOBS=2` passed 5,982 tests in 257 isolated processes,
97.8% total statement
coverage, every required file above 95%, nine lint steps, screenshot determinism
and verified packages. CI run `38248913949` regenerated all 29 canonical Linux
PNGs from commit `48fdc0f1`; its 25 capture scenes were byte-identical across
two runs. Only the What's New image changed, and it was visually inspected
before promotion. Cross-platform CI confirmation remains the final branch
check. Both package manifests and the current What's New entry use 5.3.0.

Cross-driver GL checks distinguish storage/coverage failures from numerical
rounding. Depth, material category, alpha and pixels outside foreground clips
remain exact. Arbitrary-gradient surface fixtures retain a declared empirical
interpolation bound and a real-lighting output bound of one RGB8 step; a separate
dyadic fixture checks exact coordinates. Exhaustive foreground-alpha pairs also
compare float32 reference arithmetic and preserve exact alpha. These fixtures
do not establish universal CAD silhouette equality. Required-GL runs fail when
the context is unavailable; optional contexts report counted per-test skips.
The exhaustive standalone blend fixture has its own test module/process so
Mesa EGL and Qt GLX do not require a context handoff on the same test thread.
Portable native-buffer transaction tests cover admission, replacement, rollback
and retained generations without requiring installed Cura sources. The native
adapter/GL fixtures remain separate integration evidence; their absence cannot
leave those ownership rules below the per-file coverage gate.
Apple Software Renderer reproductions exposed dropped draws under small scissors.
Foreground fragment clipping, lighting viewport bounds and texture-intersection
composition have exact image/depth proofs. Software-only pixel-derived fixtures
test exact mapping independently of native varying interpolation; the original
arbitrary-gradient fixture retains its empirical precision and final-lighting bounds.

The `release/v5.3.0` branch adds Preview Toolhead controls, a shared physical
position-move guard, boxed Preview headers, multi-day layer ETA clocks and a
narrower webcam zoom face. Z-offset nudges/reset are operator calibration
controls: they bypass client geometry/homing checks and remain available while
printing. Jog and Move-to require fresh firmware inputs, allow G-code zero on each axis,
reject negative targets and check upper travel limits. Firmware handles bed-mesh
compensation.

**Never operate printer controls in the developer's live Cura session.** The
printer is running a multi-day print. This includes Z-offset, homing, jogging,
calibration, pause/resume, motor controls and programmatic command invocation.
Use invented telemetry, isolated real QML and fake transports with no printer
connection. Installing a snapshot or restarting Cura is permitted; profiles
and backups must remain untouched. The destructive native desktop harness
must run only on a disposable CI host.

Run `make all JOBS=2` before committing or pushing. Focused checks use isolated
processes through the standard runner:

```sh
make test_files JOBS=2 FILES="tests.test_physical_motion tests.test_guarded_motion_dispatch tests.test_preview_toolhead_readout tests.test_preview_toolhead_host tests.test_preview_toolhead_qml tests.test_qt_toolhead_integration tests.test_monitor_model_runtime tests.test_monitor_controls tests.test_preview tests.test_qml_camera_controls tests.test_whatsnew tests.test_architecture"
```

The synthetic Toolhead captures cover ready, collapsed, printing and
disconnected states in both themes. Printing disables position moves and
homing while leaving Z-offset available. Captures use the real pane and theme
assets without a printer model or command handler. `make verify_captures`
includes these scenes in strict UI pixel comparisons; the narrow native-only
rounding allowance applies solely to the two existing 3-D showcase images.
Refresh committed screenshots with `make BACKEND=docker generate_screenshots`;
only the pinned amd64 container defines their pixels.

Regression checks cover queued-position freshness, G92/base-coordinate changes,
inclusive G-code zero, negative targets, firmware compensation ownership,
unknown transforms, missing limits, finite inputs,
three-second query expiry and invalidated owner/revision/queue-head replies.
Separate calibration tests prove both Z-offset directions/reset work without
homing or geometric telemetry, remain serialized behind prior commands, and
cannot escape connection/control-lock/ownership rules. Real-QML tests check
host placement, stage visibility, light/dark contrast, slider interpolation,
scrolling, collapse/focus and discarded drafts at printer switches.

Read-only live Cura inspection confirmed the top-left placement, retained
native controls, printing-state offset availability and cleared error text.
No live printer command was used. Branch CI, native Windows/Linux checks and
the disposable real-Cura release gate remain subsequent validation; local
fixtures are not a substitute for those checks.

On 7 October 2026, the final release-preparation native `make all JOBS=2` passed
5,368 tests in 220 isolated processes, shader compilation, all nine lint
checks, 29 screenshot scenes, 46 byte-identical light/dark capture pairs
(zero native rounding exceptions), and exact package/source parity for
both 5.3.0 archives. The final capture-tooling lint also passed.

Canonical committed screenshots came from the pinned amd64 Linux container
in branch CI run `37672052512`, at source commit
`6b3d8e9727333e13fa4937674d0ee18dc9e58754`. All 29 promoted PNGs match the
downloaded render bytes, and both light/dark repeatability pairs passed.
The expanded pane appears in the README in both themes, alongside printing
and disconnected states; collapsed captures remain validation fixtures.
The developer's stopped Colima service was left untouched.

The initial CI coverage gate identified two new modules just below the
95% per-file floor. Additional invented-telemetry tests exercise missing
configuration, malformed mesh, invalid axis mappings, mixed coordinate
frames, center/Z-zero intent and malformed readout numbers. Focused isolated
coverage now measures 100% of statements in both `PhysicalMotion.py` and
`ToolheadReadout.py`; no product behavior changed for this coverage repair.

Branch CI run `37675893151` passed the coverage and screenshot gates but
its repeat-boot smoke correctly refused the simulator's jog: the fixture
omitted travel limits, G-code position/origin and printer kinematics.
The simulator now publishes a homed 250 mm Cartesian envelope with matching
planned/G-code coordinates. A loopback HTTP query contract exercises the
production guard against that reply, rejects out-of-travel and negative-Z
targets, rejects missing limits and verifies scenario reset restores them.
Product travel guards and smoke command-count assertions remain unchanged.

The Monitor Print Follower's detached layer ETA and scheduled pause clocks now
use the same deadline projection as Preview. Fixed local-time regression cases
compare them directly with Print job Finish before midnight, across midnight
(`+1`) and across two calendar dates (`+2`). An isolated real-QML test also
verifies the multi-day text reaches the follower popover's ETA label and fits
on one line without elision, including a days/hours/minutes duration. The field
uses its natural text width within the row, with a bounded maximum and explicit
no-wrap behavior.

The finalized baseline's subsequent native `make all JOBS=2` passed 5,396
tests in 220 isolated processes (including the enabled loopback simulator
contracts), all nine lint checks, 29 screenshot scenes, 46 byte-identical
light/dark capture pairs with zero rounding exceptions, and both exact
source/package layout validators. No live printer commands were used.

## 5.2.0 — historical validation

Version 5.2.0 adds custom STL/STEP toolheads, True position/Smooth path modes, a
GPU model editor with nozzle and light placement, and View Options controls
for opacity, lighting, object banners and bed mesh. Disabling the custom model
restores Cura's default nozzle; without an uploaded model, the setup action
opens the active printer's Following settings at the model section.

Use `make all` for the complete source, real-Qt, shader, capture, determinism
and package gates. Focused checks run through `make test_files`, for example:

```sh
make test_files FILES="tests.test_toolhead_presenter tests.test_toolhead_settings tests.test_qml_toolhead_editor tests.test_preview_object_tags tests.test_preview_presentation tests.test_coordinator_coverage tests.test_toolhead_capture tests.test_whatsnew"
```

`make generate_screenshots` includes the Stealthburner lighting and partial
Voron cube scenes. Their pinned, licensed fixtures and saved five-light setup
live in `tests/fixtures/toolhead/showcase/`; they use production shaders without
opening Cura or reading a user's profile. The cube depicts illustrative layer
contours, not a sliced printer job. `make verify_captures` checks 38 light/dark
scenes across two runs. Refresh committed PNGs with the amd64 Docker backend;
host-native GPU output is smoke evidence rather than the canonical baseline.

On 6 October 2026, the final native `make all JOBS=4` passed 5,298 tests in
214 isolated processes, all nine lint checks, shader compilation, 21 capture
scenes, 38 byte-identical light/dark scenes across two runs, and exact
package/source parity. Coverage passed at 98% overall, with every non-exempt
file clearing the 95% bar. The added import UI and surface-map checks also
passed in the pinned amd64 Linux environment (13 tests). Canonical Linux
screenshots were regenerated and all 38 light/dark scenes were byte-identical
across two runs. [Branch CI](https://github.com/shallax/MoonrakerPrintFollower/actions/runs/37510365393)
passed at `8da5d38c`, including native macOS/Windows checks, the Python 3.10–3.12
matrix, all ten native CAD conversion jobs and Cura repeat-boot smoke.
The [UI Version Sweep](https://github.com/shallax/MoonrakerPrintFollower/actions/runs/37514314119)
then passed all 112 jobs across Cura 5.7–5.13 for that same commit. The release
PR and tag workflow still enforce their own full Cura release gate.

Live macOS Cura checks exercised STEP colours, nozzle picking, saved lights,
opacity, pane layering and a large loaded print. The user accepted final
live-print performance as comparable with the custom toolhead disabled.
The user also tested the plugin locally on Windows and accepted its appearance.
Profiling was affected by disk pressure and desktop screen capture; there is
no final uncontaminated FPS comparison or claim that all intermittent hitches
are eliminated.

A later large-print load completed parsing but left the main thread spinning
in NumPy float32 matrix multiplication / OpenBLAS `exec_blas` in two separated
CPU samples. Print-sized depth-proof and receiver-bound transforms now use
direct single-threaded contraction. The 68 simulation-pass/path-geometry tests
and all nine lint checks pass, including float32 chunk boundaries, transformed
bounds and oblique-path rejection. Subsequent live-print testing included this
fix.

STEP imports now have a 128 MiB
source limit and no automatic conversion timeout, with stage reports, elapsed
time, triangle counts during mesh construction and cancellation. The 102 focused
import/model/settings/architecture tests and nine lint checks passed. Native CAD
fixtures passed with 96.90% isolated-worker statement coverage; a generated sphere
reported 32,768 triangles during construction and completed with 40,220. This is
progress-reporting evidence, not a prediction of conversion time for other CAD.

The real-Cura Preview journeys cover switching True position back to Smooth
path (`p9`) and the View Options section labels and toolhead setup dialog
(`p10`). The isolated real-QML import test delivers a mouse click to Cancel,
checks elapsed time beyond three minutes and a changing triangle-count status,
and verifies that cancellation preserves the prior model and restores the
import controls. Native converter termination is covered separately by the
worker-process tests. New desktop journeys still require the disposable-host
CI gate; the local QML checks do not stand in for those runs.

The v5.1.0 scheduled-pause CI race is fixed forward by seeding and holding the
simulator layer before UI waits. Native CAD conversion has dedicated platform
CI jobs; cross-platform CI and the real-Cura release gate remain required for
publication. Run any local native harness only with an explicitly disposable
profile. Never reset, reseed or restore a user's live Cura configuration to test
this release.

## 5.1.0 (historical)

Version 5.1.0 adds Preview object banners, footprint hover for loaded G-code,
per-object progress and finish estimates, and collapsible Preview controls.
`make test_files FILES='tests.test_preview_object_tags tests.test_preview_presentation tests.test_qml_dashboard_layout tests.test_qt_cura_integration tests.test_whatsnew'`
checks banner placement, real-QML pane geometry, current-print file identity,
the collapsible card and release notes. `make lint`, `make run_tests` and
`make package` are the local source and package gates. The real-Cura UI
harness below remains the cross-platform release gate.

On Cura 5.13, the active marked G-code was loaded and its banners appeared
after parsing completed. The expanded Object banners bar and collapsed
Preview card were also checked in the live window. Cura's G-code toolpath
does not expose per-object picking, so the hover check uses indexed XY
footprints; a footprint may cover empty space inside its boundary.
The final local tree passed 4,829 tests, the 99% overall and 95% per-file
coverage gates, all nine lint checks, package/source parity verification and
34 byte-identical light/dark capture scenes across two runs.

## 5.0.0 (historical)

Version 5.0.0 adds opt-in local inference and the Detection settings tab,
per-printer sensitivity, bounds and safe periods, per-printer/camera monitored
regions, six-frame baseline learning and scoped training resets, webcam signal
rendering, and separate notification/automatic-pause opt-ins with explicit
pause re-arm.
`make test_files FILES="tests.test_detection_policy tests.test_detection_model tests.test_detection_assets tests.test_detection_service tests.test_monitor_model_runtime tests.test_monitor_controls tests.test_qml_camera_controls tests.test_qml_settings tests.test_whatsnew"`
runs focused parallel coverage; `make all` runs the complete local gate.
The `group-webcams` simulator journey exercises settings and synthetic
readiness on macOS, Windows and Linux, **not native inference** on every
host: a green journey does not qualify a host's inference. Automatic pause
is not a guaranteed failure safeguard.

### Historical 4.6.2

Version 4.6.2 decomposes the plugin's internals and adds shared, switchable
bed-axis arrows, zoom-stable Print Follower controls and a readable pause
**Clear** button. It also routes thumbnail start failures to the thumbnail
channel and file refusals to the popup. The decomposition was checked with
the whole suite, per-file coverage at the 95% bar and capture comparisons;
the changed plate captures are intentional. `make verify_captures` compares
current rendering to the committed captures.

Run the cross-platform test suite with `make run_tests JOBS=2`; use
`make test_files FILES='tests.test_index_physical_progress tests.test_qml_settings' JOBS=1`
for the indexed follower and settings slider regressions. The index tests
exercise both continuous-Z vase G-code and conventional flat layers through
the parser. The extracted owners carry their own suites —
`tests.test_plate_render_controller`, `tests.test_monitor_publish_transaction`,
`tests.test_monitor_publication`, `tests.test_camera_recovery`,
`tests.test_pause_at_layer_presentation`, `tests.test_plate_view_policy`,
`tests.test_plate_painter` and `tests.test_prepared_store`.
Axis geometry, shared preference and render-path coverage live in
`tests.test_plate_axis_geometry`, `tests.test_gpu_follower`,
`tests.test_qml_object_picker` and `tests.test_qml_plate_geometry`.
Camera transport coverage lives in `tests.test_monitor_camera_runtime`,
`tests.test_moonraker_mjpg` and `tests.test_qml_camera_controls`.
`make lint`, `make verify_captures`, and `make package` cover the
remaining local gates. The real-Cura UI harness below provides additional
end-to-end evidence through `make ui_test` and `make ui_release_gate`.

The `status` group's **b12** plays the README penguin through the GPU
Print Follower popover; the `preview` group's **p8** follows that same
G-code in Cura's attached 3D Preview. Each playback takes 20 seconds
(the simulator caps any requested duration at 30). Byte offsets, layer,
tool and interpolated positions come from an independent linear-motion
parser, not the plugin's index or matching results. The scenarios require
smoothing, attachment, advancing geometry and arrival at layer 3. Their
normal step screenshots and group videos provide native-screen evidence.
The existing 5.11 loaded-toolpath limitation applies to p8 too; b12 still
exercises its 2D follower. Static README captures deliberately hold a
complete layer and do not claim to test smoothing.

On macOS CI, Cura 5.14.0 uses the supported `force_modern` OpenGL
preference. The Apple software renderer provides a 4.1 core context, but Cura
normally prefers legacy 2.1 for speed. Cura 5.14.0 has two upstream legacy
mesh/colour bugs; the plugin does not patch either host class. Cura 5.13
retains its default renderer and the legacy nonempty-mesh assertion. The 5.14.0
legacy Preview remains an upstream limitation, not a qualified rendering path.

The release gate's primary and secondary Cura versions are configured in
`.github/workflows/ci.yml`. The UI Version Sweep tests every version declared in
`.github/workflows/sweep.yml`, across every configured release unit.

To test a selected version locally, `make ui_test MODE=suite CURA_VERSION=<version>`
uses the real-Cura harness on every supported host. Linux stages Cura
in its headless Docker harness; macOS and Windows stage and drive their
native desktop Cura installations. `make ui_release_gate` runs the
corresponding release sequence. Both commands are explicit desktop or
headless harness work, outside `make all`. The Docker mandate below
records the original Linux headless harness requirement; it does not
require Docker for native macOS or Windows development.

> **Historical audit — Reconciliation status (2026-09-15, the 4.1.0 release):** this
> records the harness as audited then. Later platform changes are
> described above and in `INSTRUCTIONS.md`. Every section below
> carries its status inline; claims struck or amended in the 4.1.0
> reconciliation are marked **STRUCK**/**AMENDED** with the reason,
> and a doc-pin test fails if a struck phrase re-enters the text.
> The re-review's second pass (2026-09-15) struck the surviving
> false claims — the handshake and supervision claims, the
> transcript replay, the profile budgets, the red-gallery claims
> and the letter catalogue, among the rest named inline.
> The sections the release gate may CITE are: §1, §2.1's delivery
> and addressing rules, §2.3's run/artifact layout, §2.5, §3's
> catalogue, §4's flake policy, §6. Sections marked *planned* are
> design intent for later releases, never gate inputs.

The original 4.0.0 release gate called for an automated suite that drives the REAL Cura
application with REAL clicks against the REAL UI, connected to a full
Moonraker simulator over the same websocket and HTTP transports a real
printer speaks, and produces SCREENSHOTS AND VIDEO of every step as
the proof artifact.

## Original mandate (2026-09-11)

1. REAL Cura, not instantiating QML and faking things: the plugin
   must be installed in Cura and live in the real runtime with a
   real UI being rendered, exactly as live testing does.
2. Screenshots as the evidence of tests passing — video recordings
   are even better (in the style of Cypress or Browserstack).
3. Cura 5.14.0 for now, with the version specifiable.
4. Open enough to test everything end-to-end, eventually.
5. Any single test must be runnable on its own, for fast iteration
   on one thing.
6. Run in Docker: the host is headless and must not be polluted.
7. Connect to a Moonraker simulator over both the HTTP and websocket
   transports; the simulator must behave per Moonraker's API specs.
8. Where the simulator is not accurate enough (dwell testing, say),
   it must be possible to point the framework at a real printer.
9. The plugin and Cura should not need modifying to facilitate
   testing (orchestration only — logging, performance counters —
   unless absolutely necessary).

The original rulings required screenshots as proof and end-to-end coverage
where feasible. The historical `v4.0.0-harness` branch instructions below
describe how the harness was developed; the current PR gate uses
the cross-platform Make targets above.

## 1. What "real" means

The harness runs the actual Cura application process — the packaged
AppImage, the real QML engine, the real plugin installed in it — under
a real X server inside a purpose-built Docker image. The ONLY
components that are not production ones are the network peer (the
Moonraker simulator) and the observation channel (a test-only driver
plugin). Both substitutions are legitimate: the peer replaces what the
PRINTER runs, never what Cura runs; the driver replaces a camera
pointed at the screen, never the screen.

Hard rules, in order:

1. Real input for the critical journeys. **AMENDED (2026-09-15):**
   the activation path is the driver's QTest-injected press/release —
   XTEST (`xdotool`) is never invoked anywhere, and the claim that
   it is was struck. A press is real when the delivery record shows
   it was ACCEPTED by the target's own item chain (an overlay or a
   disabled control fails the step by construction); the 4.1.0
   conversion moved the critical journeys onto this path, and the
   remaining direct-invocation steps carry their declared
   classification in the run's evidence record. Off-viewport
   controls are scrolled into the rendered viewport first (the
   containment is asserted).
2. No stubbing of the plugin's dependencies inside Cura. The model,
   the transport, the socket client, the bridge — all production code.
3. Screenshots and video are the deliverable. Every step captures;
   every scenario records; every failed assertion keeps its evidence.
4. Evidence must be independent of the claim. At least one assertion
   per scenario reads a peer-side fact (what the simulator received)
   or rendered pixels (what the X server drew), never only the
   plugin's own published values.
5. Determinism by environment, not by luck: pinned image, pinned Cura
   build with checksum, pinned fonts, software GL, fixed geometry
   (one display geometry: the 1920x1080 screen, the 1840x900
   window, the pinned DPI), seeded configuration.

## 2. Architecture

```
┌──────────────────────────── harness image (docker) ───────────────────────────┐
│  Xvfb :99 (1920x1080, the one geometry) + ffmpeg (x11grab)                   │
│   └─ real Cura AppImage (5.14.0 baseline; CURA_VERSION selects others)       │
│        └─ plugin (production code) ──┐  real TCP: websocket + HTTP           │
│        └─ HarnessDriver (test-only   ├────────────►  Moonraker simulator     │
│           plugin, never shipped)     │               (Tornado, scripted)     │
│   test runner (out-of-process,        │         or  ┌─ real printer          │
│   python3 runner in the image)       ├────────────► │ (opt-in, read-only)    │
└───────────────────────────────────────────────────────┴───────────────────────┘
```

### 2.1 The driver: a test-only Cura plugin

`HarnessDriver` lives in `tests/harness/` and is staged into the Cura
plugin path at run time only; the package-parity gate and a new
allowlist pin over `mpf/` contents guarantee it never ships.

- **Assertions** read real objects (QML items, the model, the
  controller) — reading state is not faking interaction.
- **Addressing**: objectName-first on the plugin surface (new
  objectNames added only where a scenario needs them; inert in
  production), class/property/geometry discovery for Cura's own
  surface (Cura 5.13 has no objectNames). On the baseline version a
  geometry fallback hit FAILS the step — **AMENDED (2026-09-15):**
  the per-version manifest that would authorize fallbacks is
  *planned* (struck in §2.4); every Cura-side click is verified
  after the fact against Cura's own state (the stage changed, the
  layer moved by the expected delta). The resolved address (parent
  chain, class, geometry, text) lands in the step's delivery record.
- **Input (the 2026-09-11 ruling; the split validated in
  Phase A) — AMENDED (2026-09-15):** the claim that XTEST is the
  REAL-behaviour path was struck — Phase A found the environment's
  limit: under the WM-less Xvfb, XTEST hover and motion work but
  X-level button ACTIVATION does not (press/release never activate a
  QtQuick button; WM/no-WM/focus variants all tried). QTest is the
  CANONICAL activation path — an injected QtTest binding (PyQt6-Qt6
  pinned to the SAME version the bundle ships, staged on the
  interpreter's path at run time, never shipped) synthesizes events
  directly into Cura's window with exact button/timestamp control,
  for race windows, precise drag paths and delegate rows that shift
  coordinates. Phase A validated QTest end-to-end on Cura's OWN
  stage-header buttons (the injection that was challenged):
  synthesized press/release → DeliveryAgent → Button → clicked →
  handler, all three stages switching for real, on video. XTEST
  remains as the per-phase human-clickability realism control
  (screen-level pointer motion and pixel behaviour), never invoked
  by the suite's scenarios. **IMPLEMENTED (2026-09-15):** the
  delivery introspection the design promised — `deliver_click`/
  `click_text` record the window's mouse events, the item under the
  aim, and whether the press was ACCEPTED BY THE TARGET'S OWN CHAIN
  (a scroll container grabbing a disabled child's press reads as a
  refusal); a press that did not reach its intended item fails the
  step, and an overlay covering the target fails it by construction
  (proven live: the z15 dimmer refusal, and the harness catching
  itself when a leftover popup scrim refused the next scenario's
  clicks). Off-viewport controls are scrolled into the rendered
  viewport first, with the containment asserted.
- **The RPC surface** — **AMENDED (2026-09-15):** the driver
  exposes 53 verbs (re-counted 2026-09-24), not the ≤ a dozen this
  line once promised; the
  pinned structural test covers the runner's step-vocabulary (the
  census-pinned ratchet: real-input steps may only grow, direct
  invocation may only shrink), and the real-mode allowlists are
  pinned exactly (deny-by-default for input verbs against a live
  printer). The listener binds loopback port 0 on the GUI thread;
  `wait(condition, budget)` is a DEFERRED reply armed by a QTimer —
  the GUI thread never blocks. One in-flight request at a time.
- **Continuous recording** — **STRUCK (2026-09-15, *planned*):**
  the change recorders, the filmstrip and `watch(invariant,
  duration)` are design intent for a later release, not gate
  inputs. The per-step evidence record (`evidence.json`, schema 1)
  carries what the harness records today: op, spec, verdict,
  capture, duration, the delivery record and the mechanism-derived
  evidence class.
- **Screenshots and video** — **AMENDED (2026-09-15):** the
  canonical capture is `ffmpeg x11grab` (`xwd`/`QScreen.grabWindow`
  was struck as the claim); a capture is checked against the
  declared SIZE (a truncated or mis-sized frame fails the step), and
  the whole-scenario video records the same display. An assertion's
  capture must postdate the state change it claims.

The shared test printer has a **250 x 250 x 250 mm** print volume in
all native Cura seeds and the offscreen runtime/capture double. The README
and native following scenarios use the same penguin G-code, centred at
X=125, Y=125 on that bed.

### 2.2 The Moonraker simulator

A Tornado-based double (Tornado is Moonraker's own stack) speaking the
REAL protocols over real TCP, in both transports:

- **Websocket** (`/websocket`): subscribe reply carries the complete
  snapshot ONCE, then `notify_status_update` frames push only changes;
  `notify_klippy_ready` / `notify_klippy_disconnected` broadcasts; and
  — because Moonraker wipes every client subscription on a Klippy
  restart — the simulator models per-connection subscription state and
  DROPS it on `klippy_ready`, pushing nothing until a fresh subscribe
  arrives. RPC responses cover every method the plugin calls.
- **HTTP**: every endpoint the plugin actually calls, both lanes the
  plugin uses (commands, console store, files
  list/upload/download/move/delete/print/start, metascan, metadata,
  thumbnails, history/recents, database items, power,
  restarts, webcams) plus an MJPEG camera endpoint serving two
  dialects (with/without Content-Length, boundary variants, a slow
  first frame — the hard variant is the default).
- **Fidelity is audited, not assumed.** (a) The endpoint table is
  GENERATED from `MoonrakerProtocol.py`'s pure endpoint builders, and a
  unit test fails if a production endpoint has no simulator route.
  **STRUCK (2026-09-15, *planned*):** the transcript-replay claim —
  no live transcript is in the tree and no conformance scenario
  exists; the endpoint-generation audit is the fidelity oracle
  today.
  (b) The simulator is as STRICT as a real peer where the client's
  wire behaviour is at stake: unmasked client frames, RSV bits,
  unknown opcodes, control-frame length, non-minimal encodings, close
  handshake, per-message caps. Framing edge cases that Tornado cannot
  emit (fragmented server frames) stay in the pure unit suite
  (`tests/test_socket_framing.py`).
- **Cadence realism** — **AMENDED (2026-09-15):** pushes ride a
  fixed cadence (250 ms); the jitter/batch/skip distribution is
  *planned* — the fault arms that exist (dropped frames, the held
  upgrade, the subscribe refusal) cover the ordering risk today.
- **Capacity model (the dwell instrument)**: the simulator records a
  full request ledger `{ts, method, path, bytes, ms, in-flight}` with
  the aggregate stats, and the route-delay lane simulates a loaded
  peer per endpoint. Scenarios assert a request-rate budget over a
  steady window and the runner records the profile — the honest
  proxy for the printer-side dwell, which itself is only
  verifiable in real-printer mode (§2.5).
- **Fault injection**: dropped push frames, a stalled stream, refused
  subscriptions (both the unauthorized and the structured-refusal
  shapes), 401s, socket closes, a slow endpoint, and the
  slow-upgrade / swallowed first objects-list arm that reproduces the
  connect-time aux-subscription race.
- **The hermetic scenario boundary**: `/harness/reset` restores the
  kickoff state, clears every fault arm, the console lines and the
  request ledger between suite scenarios — one scenario's arms can
  never leak into the next (the group-a cascade that took down the
  first calibration sweep). `/harness/state` exposes the full state
  dict plus the counters, so `wait_sim` can assert any object. The
  print routes are faithful: pause/resume/cancel move `print_stats`,
  DELETE removes the file from the listing, and the API-key arm
  refuses the websocket upgrade itself (401), not just HTTP — the way
  the real host does.

### 2.3 Runner, selection and artifacts

The AppImage, container paths and `/tmp/mpf` references in this section
describe the Linux harness. Native macOS and Windows runs stage their
desktop Cura installations with `tools/native_harness.sh` and
`tools/native_harness.ps1`; CI artifacts use the runner's temporary
directory. The Make targets at the top of this file are shared.

`make ui_test` runs the skeleton demo scenario by default; the gates
run as `MODE=scenario1`..`scenario11`, and the suite as
`MODE=suite SCENARIO_GROUP=<group>`. Selection is modular (gospel
truth #5):

- `make ui_test MODE=suite SCENARIO_GROUP=webcams` — one surface
  group by name: smoke, connection, status, temperatures, console,
  webcams, files, motion, printing, settings, visual, preview,
  probe;
- `make ui_test CURA_VERSION=5.12.0 MODE=…` — any selection under any
  pinned Cura. A version is prepared once with
  `python3 tools/fetch_cura.py <version>`: it downloads the official
  AppImage, extracts it to
  `/tmp/mpf/cura_versions/<version>/root`, unpacks the matching
  PyQt6 + PyQt6-Qt6 wheels (read from the bundle, so they always
  match; the driver's QtTest import needs the full PyPI wheel) into
  `wheels/`, and records sources, sha256s and pins in
  `manifest.json` — the version-swap proof. The harness image is
  `tools/harness/Dockerfile`, run with `docker run --init`;
  `tools/harness_release.sh` runs the local matrix (the release
  WORKFLOW orchestrates the whole gate — §5).
- `make ui_test MODE=discover` — dump stage-menu coordinates;
- `make ui_test MODE=firstinstall` — the first-install leg: one clean
  profile booted twice (boot 1 proves the clean activation, boot 2
  the survival of what boot 1 saved — §3). `XDG_SEED=clean|full|keep`
  picks the fixture and is resolved once, like the run dir: `clean`
  is this mode's default (the committed fixture with the plugin's
  folder, its legacy blob and its cura.cfg section removed), `full`
  is the fixture as it ships (every other mode's default), `keep`
  boots the tree the previous run left behind.

Lifecycle and isolation (a scenario is a REBIND — the production
session boundary the plugin already supports): **AMENDED
(2026-09-15):** the scenarios in a group share ONE Cura boot (a
fresh boot per scenario was never the implementation — the claim is
corrected), and each scenario starts from the baseline geometry (a
suite-default pre-step, so a scenario's resize can never leak into
the next). Each unit runs in its own container and working
directory (the isolation ruling: per-slot containers with per-slot
`/tmp/mpf` under `harness_release.sh -j N`; the serial default keeps
the shared-boot debris proof). **STRUCK (2026-09-15):** the
handshake this line once promised was never built — the single-
instance trap is closed by the per-slot containers and work
directories themselves: each unit owns its port file (the boot wait
reads the run's OWN work dir, never the shared tree's copy), its
display, and its seeded tree.

The Cura profile is seeded, not produced by driving Cura's UI: a
pinned config directory checked into `tests/harness/config` (welcome,
What's-New and local-detection offer prompts suppressed, machine and
printer record present, window geometry pinned); a pre-scenario gate
asserts the expected stage is active and no overlay covers it.
The driver waits for `CuraApplication.started` and activates the exact
`FDM Printer Base Description` fixture. An empty startup registry is pending;
it never triggers creation of a replacement printer. A missing fixture fails
the gate. Failed registration, real-input readiness or boot gates stop the
scenario group and save its gallery immediately.

Artifacts land in `/tmp/mpf/ui-artifacts/<run>/`: `index.html` (the
step gallery), `evidence.json` (the machine-readable per-step
record — op, spec, verdict, capture, duration, the delivery record
and the mechanism-derived evidence class, with the per-run
classification summary), the Cura log, the simulator's ledger and
the simulator's scenario log. **AMENDED (2026-09-15):** the
per-step address record is *planned*, not shipped — the evidence
record is what the gate cites today.
That path is the local default. CI puts the host work tree under the
runner's temp directory, mounts it at `/tmp/mpf` inside Linux harness
containers, and uploads the corresponding gallery from the host tree.

The runner supervises the app — **AMENDED (2026-09-15):** the
taxonomy strings and the wedge dump this line once promised were
struck as never built. What ships: Cura runs under an
in-container `timeout`, a failed run prints `ui_test: FAILED steps:
…` (the failing names land in the job log even when the gallery
upload dies) with the log tail and the last captures, and a wedged
boot gets the kernel's verdict — the process chain, each thread's
blocked syscall, then a live `strace` and `gdb` backtrace of the
loader (SYS_PTRACE is granted at container start for exactly this).
The 1800-second timeout runs with the harness's own libraries; only
its Cura child receives the extracted AppImage's `LD_LIBRARY_PATH`,
so an older bundled `libsystemd` cannot prevent the supervisor from
starting.
A failing run is evidence, not a mystery.

### 2.4 Cura version swap

`CURA_VERSION` selects a checksum-pinned AppImage from the cached
store (never downloaded at test time). The staging step generates the
driver's `plugin.json` for the target Cura's SDK; the pre-flight
asserts the plugin AND the driver actually loaded before scenario 1.
Per-version manifests — **STRUCK (2026-09-15, *planned*):** the SDK
verdicts, coordinate maps and theme-token manifests are design
intent for a later release; `HARNESS_COORDS` is exported and never
read today, and no manifest is written by anything. The version-swap
proof the gate cites is the smoke set running on the secondary
pinned Cura.

### 2.5 Real-printer mode (gospel truth #8)

`REAL_URL` (plus the key via env, never files) points the suite at a
real printer. Safety contract: only scenarios marked `real_safe` may
run — strictly read-only observation, no print start, no commands, no
restarts; a scenario that would mutate is refused. This is the mode
for dwell verification when the simulator's capacity model isn't
accurate enough.

Implemented as `make ui_test MODE=real` with `REAL_URL` +
`REAL_API_KEY` in the environment: the launcher rewrites the seeded
machine record at runtime (the host and key never touch the repo, the
logs or any committed file), the simulator is not started, and the
runner dispatches only the r-group (r1 status renders, r2
temperatures populate, r3 webcams stream, r4 the dwell profile, r5
the data-render census against the real printer).
Every step runs through a read-only allowlist — the ops are
observation/UI-navigation only, the slot allowlist is client-UI state
only, and the dwell GETs only `/printer/*` and `/server/*` routes.
Anything else — `sim_*`, file ops, jog/home/macros, print start —
is a hard refusal recorded in the gallery as a failed step, never a
command reaching the printer. A live print is observed, never
touched.

## 3. The scenario catalogue

Two layers. **The gates** are the release acceptance scenarios — each
must be green with its gallery, AND must have been demonstrably red
against the known-broken revision before it counts as evidence
(**AMENDED (2026-09-15):** nothing red is committed to git — the
red evidence is produced live per run: the z14 scenario runs the
broken-start journey against a printer that stays broken and
records the fired verdict as the expected red, and the z10/z11/z15
proof trio records the refused-press and overlay-refusal halves).
**The suite** is the full functional surface, built on the step
vocabulary the gates established.

### The gates — release acceptance (recent failures, proving the process)

1. **Failure state clears itself** — the simulator errors the print
   (`Extrude below minimum temp`), and the START attempt of the NEXT
   print is armed; the scenario must let the 15 s verdict window fire
   against a printer that stays broken (red gallery: the verdict
   fires), then drive the recovery path: cold start → transient error
   → printing. Assertions: the Print job section shows the error; the
   jog pad UNLOCKS; the verdict does NOT fire on a transient error
   that recovers; the peer's ledger shows ONE connection throughout —
   the state cleared with no reconnect.
2. **Card stays through load and after render** — enter Preview with
   nothing loaded (the empty card), click "Load current print", and
   go HANDS-OFF. Assertions, per-card identity, on the recorded
   change trace: the ACTION card (the one with Detach) is visible
   continuously from the click to 30 s after settle; the EMPTY card
   never reappears after the load; a crop of each card's rect
   corroborates at three instants (clicked / mid-load / settled).
   The red gallery is the pre-fix revision's vanish.
3. **M117 in the Print-job section** — the slot label gets an
   objectName. Simulator pushes `display_status.message` A, then B:
   the RENDERED label shows B, then A is absent; then the message
   clears and the slot's previous content returns. Assertions read
   the rendered label text, not the model property.
4. **Camera first load** — the HARD ordering: the Monitor is entered
   while the webcam list is still pending, the list then arrives, and
   the stream must appear with no interaction. The simulator's MJPEG
   frames carry a changing, recognizable pattern (proving liveness
   in the capture); the first variant is the hard dialect with a
   slow first frame. Variants: keyless direct, auth-required bridged.
5. **Temperatures at print start** — the RACE form: the simulator
   holds the websocket upgrade past the bootstrap window while a
   print is already running (and the variant where Cura connects
   mid-print), then releases it; the first aux datum must arrive
   within 3 s of the sync snapshot, timestamped on the simulator's
   event clock. The red gallery is the swallowed-first-objects-list
   revision.
6. **Detach on any layer selection change** — while attached: a drag
   concurrent with a status push, a drag immediately after a view
   swap (the unarmed window — the one that must be red pre-fix), and
   a slow drag spanning several deliveries. Assertions run over the
   recorded `preview.state.attached` and `expected_layer` series:
   detach, stays detached until Attach. Variant: view-swap away and
   back re-attaches — THE ONLY automatic re-attach (the
   2026-09-11 ruling: "view-swap re-attach is the ONLY automatic
   re-attach; any layer-selection change detaches and stays
   detached").
7. **Transport handover** — reopen the Monitor repeatedly in
   websocket mode. The peer's ledger asserts the core-category poll
   count (websocket mode must not fire the HTTP monitor lane beyond
   the bootstrap); the log assertions carry positive sentinel
   controls (the driver emits sentinel lines into the same stream,
   and the step fails if they are absent).
8. **Dwell profile** — a 10-minute soak, console expanded, against
   the capacity-limited simulator: assert the request-rate budget,
   peak in-flight and per-category rates; measure GUI responsiveness
   as scheduled-latency (a 100 ms QTimer's actual−scheduled deltas)
   plus the receipt canary (simulator event timestamp vs the model's
   apply time). The gallery shows the profile chart. Printer-side
   stutter itself: real-printer mode (§2.5).
9. **Pause list verified-only** — schedule an end-of-layer pause;
   drive the printer past the layer WITHOUT pausing; the entry stays
   listed, restyled as missed.
10. **Restart arming / e-stop latch** — print → error/cancel; the
    latch arms; a demonstrably fresh print clears it.
11. **Scroll-to-prompt** — flood the console; the view follows to the
    prompt on send; recall history works.

### The first-install leg (`MODE=firstinstall`)

The committed fixture is pre-migrated: `tests/harness/config` ships
a MoonrakerPrintFollower folder already holding a v2 document, so
every scenario boots a profile the plugin has migrated before. The
one path no scenario covered was the true first install — a machine
with no config folder at all — which is how a config-losing first
install shipped green past the gates. This leg is its proof, and it
is not a suite scenario: it boots twice.

One profile, two boots, one slot (`XDG_SEED=clean`, the mode's
default; the fixture is copied once, before boot 1, and never
re-seeded between them):

1. **Boot 1 — the activation.** With no config folder the plugin
   activates the v2 document directly: `configVersion` 2, no machine
   records, and no migration record in `global` (nothing was
   migrated, so there is nothing to record). The leg then configures
   the printer through the settings dialog's own save verb and reads
   the document back OFF DISK. After configuration, it checks that
   What's New appears before the eligible-host local detection offer,
   declines the offer through its visible button without downloading
   model assets, and records that decision with the saved settings.
   A file edited behind the app would
   prove nothing about the plugin's write path. The app then closes
   itself, so boot 2 reads a tree the app closed rather than one the
   harness killed mid-write; the driver acks the close request
   before Cura closes, so an ack that never arrives is a failure, not
   a shutdown eating its own reply.
2. **Boot 2 — the survival.** The detection offer does not return,
   no model is installed, and the record boot 1 wrote is still
   there, field for field, and the document as a whole is untouched:
   the migration machinery left no record of its own in `global` and
   rebuilt nothing from a legacy blob. The red revision is the one
   this leg was written for: the boot that finds no migration record
   treated the live document as "needs migration" and replaced it —
   the second boot is where a first install lost its configuration.

Evidence is two galleries — the run's own `index.html` and
`boot2/index.html` beside it, each with its recording — and the clean
seed is fail-loud: the transform exits when there was nothing to
remove, so the leg cannot pass against a pre-migrated fixture.

### The suite — the full functional surface, end-to-end

Coverage is machine-derived, not prose: a generator walks the code —
every `@pyqtSlot` on the QML-facing objects, every `objectName`'d
interactive item, every HTTP route from `MoonrakerProtocol.py`, every
published `MonitorFormatting` key — and produces a
surface→scenario matrix. A surface with no scenario entry FAILS the
suite (an explicit, justified exclusion is the only other option).
The selection rule for what merits a UI scenario: correctness that
depends on the real Cura/QML wiring, on real timing, on a reported
live failure, or on an addressable user intent; everything else stays
in the fast unit/Qt suites, and every scenario cites the ruling it
pins.

Groups (each feature gets a scenario; variants that carry distinct
behaviour get named variants; the letter catalogue this once used is
retired — the groups carry their own names): **connection** —
transport & connection (WS connect with the dot green only after the
first accepted snapshot, HTTP-mode full feed, mode switch
mid-session, silence proof → HTTP fallback, subscribe refusal →
HTTP fallback, 401 verdict, klippy ready re-subscribe, klippy lost,
reconnect, disconnected disables every control); **status** —
printer status (every print_stats state,
progress/layer/position/elapsed, filament totals, last-action row);
**temperatures** — temperatures/fans/sensors (targets, fan controls,
sensor hide/show, mini chart, runout); **console** —
console (send/response, error lines and the collapsed bell, clear,
scroll-to-prompt, recall, store backfill once, resize);
**webcams** — camera (first load, selector, rotation/flip
persistence, recovering wash, offline), plus a network-free synthetic
model-readiness journey that verifies the global detection switch hides
and restores the Monitor's printer controls without erasing printer choices
on Linux, macOS and Windows; real inference remains covered by separate
model and runtime tests, not by the simulator; **files** — files & print
start (browse/thumbnails, upload, delete, folder create/rename,
move, recents, print confirm → start verdict, the honest start
watchdog); **motion** — controls (jog pad with peer-verified `G1`s,
home/QGL/mesh calibrate/load/clear, abs/rel gating, extrude/retract,
macros refusing while printing, pause/resume/cancel, e-stop latch
and reconnect-after-emergency, lock toggle, power devices, bed-mesh
popover); **printing** — preview (card states, load end-to-end with
phases, attach/detach rules, scene-change/slicing/load detach, pause
schedule/remove/clear-all, bed-mesh show/hide with legend,
current-layer slot, ETA with drift-learning opt-in, the `</>`
alignment visual check); **settings** — settings & persistence
(transport radios with reason line, test connection, cadence sliders
bounded at 250 ms and persisted, camera config, ETA checkbox with
tooltip, relaunch keeps every preference); **soaks** — soaks &
faults (dwell profile, slow endpoint → degradation not hang,
dropped frames and socket close → recovery without data loss —
defined as a concrete set difference of received samples, a long
simulated print to completion with time-warped virtual_sdcard
progress; the soak group stays out of the release path).

**The visual group — visual fidelity.** Geometry pins (`assert_aligned`:
centre-line, containment, non-overlap; `assert_rect_change` for the
pane shrink/grow; `wait_rect` for rendered presence), rendered
follows-model checks (`wait_rendered`/`assert_rendered` read the
label's actual text after a push — the model being right is not
enough), and the UI exercise the ruling demands: pane
collapse/expand (info panel width, the temperatures section, the
status panel) and window resize to narrow/wide — the console's
width-driven auto-collapse and re-expand, with the panel layout
asserted intact at both extremes. The `</>` button is now pinned for
real: the preview's toolpath pipeline works end to end (the Voron
cube inserts through Cura's reader chain, the engine slices it — the
scenario pins the slice count at 39 — and the panel renders), and
the button appears once a
post-processing script is active — v1 activates PauseAtHeight
through the plugin's manager. The alignment question is
settled by a stock-Cura control boot: the button sits top-aligned
in Cura's native 60px action-panel row identically without the
plugin, so the apparent offset to our card's bottom line is Cura's
design — left alone, with the control's rects as evidence. The
matcher quirk this surfaced: custom Cura components layer labels
over clickable regions and repeater rows share objectNames —
rect/text lookups resolve the topmost visible instance, across
every visible window (the file manager is its own tree). One
limitation remains, documented with dump evidence: the file
manager's modal popups (the print-confirm dialog) open their dimmer
but expose no walkable content to the harness — their containment
stays covered by the model-level flows instead. The
margin-symmetry pin caught and closed a real asymmetry: the controls
pane reserved the scrollbar's width inside itself even when the
scrollbar was hidden, so the right gap read three margins wide
against the left pane's one (the doubled-edge class, the
right side this time). The reservation is gone (the scrollbar
overlays), and the pin now measures the panes' true outer edges:
11px vs 11px, green.

The step vocabulary (`tests/harness/scenarios/`, interpreted in
`runner.py`'s `suite_step`): `sim_set`/`sim_arm`/`sim_klippy`/
`sim_drop` drive the harness lane; `sim_ledger` asserts request
counts with an optional `method` filter; `exec_slot`/`exec_file_slot`
call a model slot with args, surfacing the driver's real error when
one raises (the harness's `slot(*)` bug hid exceptions for weeks —
the failure now names them); `exec_mode`/`assert_mode` apply and
verify the transport preference; `exec_validator` captures the
validator's answer for an `expect` comparison; `exec_test_connection`
runs the settings action's probe (the registry id is
`MoonrakerPrintFollowerConfigureAction`, not the plugin id);
`click_stage`/`click_text`/`click_item` drive the UI — `click_item`
emits the target's `clicked` signal when it has one, because custom
Cura components layer labels over their clickable region and a
coordinate click never reaches the handler; `wait_model`/
`assert_model`/`model_read`/`assert_changed` read published values;
`write_fixture` drops a local gcode for the upload flow; and
`exec_console`/`exec_console_resize`/`exec_stream_start`/`exec_upload`/
`exec_delete`/`exec_folder`/`exec_move`/`exec_extrude` drive the
remaining real paths. The boot gate now also waits for the model
itself (`activePrinter`) and re-emits Cura's
`globalContainerStackChanged` until it materializes — a quarter of
fresh boots restored the machine before the plugin's listener
existed and every later read saw `None`.

## 3b. The test model and the engine

`tests/harness/models/voron_cube.stl` is the suite's test model (the
2026-09-13 ruling): the Voron Design Cube v7, fetched from
a public mirror of the official STL and re-headed to a standard
binary STL header (the official export carries UltiMaker's "ATF"
header variant, which the reader chain silently rejects). The full
pipeline works: the cube loads and meshes (proven: 10,242
vertices), the engine slices it (the scenario pins the slice count
at 39), and the layer data reaches the SimulationView — the two
exec-level
blockers were the engine's relative ELF interpreter (resolved from
Cura's fakehome cwd, not the appdir — symlinked by ui_test.sh and
fetch_cura.py) and the layer job only feeding the view when the
SimulationView is the ACTIVE view (the Preview stage click).

## 4. Determinism and flake policy

- A dedicated harness image carries Xvfb, Mesa (llvmpipe via
  `LIBGL_ALWAYS_SOFTWARE=1`; never `QT_QUICK_BACKEND=software`),
  fontconfig, dbus, xdotool, ffmpeg and Tornado. **AMENDED
  (2026-09-15):** the claim that every package is pinned "by exact
  version" was struck — the Dockerfile is an unpinned base with
  unpinned apt (the render-stack pinning is a follow-up). The
  launcher exports `QT_QPA_PLATFORM=xcb` and `DISPLAY` explicitly;
  the boot gate pins the window to the one display geometry
  (1920x1080 screen, 1840x900 window, pinned DPI) and FAILS unless
  the pin reports BOTH the wanted window size AND the wanted screen
  — a window larger than the screen used to pass by self-report
  alone. The container runs with `docker run --init` (docker-init as
  PID 1) so killed children are reaped instead of piling up as
  zombies, and the launcher (`tools/ui_test.sh`) holds an EXIT trap
  that kills Cura, the video ffmpeg and the simulator when the run
  ends — a finished run leaves no processes behind.
- **Timing budgets — AMENDED (2026-09-15):** the profile claim was
  struck — budgets are inline in the scenario steps (the
  hang detector treats a timeout as HANG, distinct from a red), and
  each latency assertion prints its observed value against its
  budget in the gallery.
- No retries. A flaky scenario is a failing scenario — with machinery
  so that is survivable: a measured baseline (5 clean runs on a green
  build before a scenario counts as a gate), INFRA vs PRODUCT failure
  tags and quarantine with teeth — **AMENDED (2026-09-15, all three
  *planned*):** the tags, the quarantine and the 5-clean-run
  baseline are design intent for a later release; what ships is the
  per-step evidence (the `evidence.json` record: op, spec, verdict,
  capture, duration, the delivery record and the mechanism-derived
  evidence class).
- The boot-time discovery intermittency (2026-09-13): the cold-boot
  race that kept webcams and temperatures empty is closed by a
  discovery watchdog. Three seconds after the connect, a chain that
  never armed (no objects list, no wanted object's data) is re-fired
  once through the same re-subscribe the Klippy-ready broadcast uses
  (ARCHITECTURE.md pins the contract; the Qt suite tests the heal).
- The red-run rule: a scenario that has never been observed failing
  is not evidence. **AMENDED (2026-09-15):** nothing red is
  committed to git — the red evidence is produced live per run by
  the z14 scenario (the broken start that stays broken, the fired
  verdict recorded as the expected red) and the z10/z11/z15 proof
  trio (the refused press and the overlay refusal).
- **Native macOS capture and available desktop bounds (2026-09-27).**
  The shared baseline is 1840×900 on Linux, Windows and macOS; explicit
  smaller collapse tests retain their own dimensions. Native screenshots
  and recordings are enabled. The macOS harness fits Cura's
  complete window frame inside the current screen's Qt `availableGeometry`,
  including its frame margins. It verifies the resulting size and bounds at
  boot and before every scenario. A one-second bounds watchdog preserves
  intentional smaller layout tests and corrects later out-of-bounds changes;
  corrections and errors are reported with geometry evidence. A desktop
  smaller than Cura's real minimum fails rather than changing that minimum.
  Linux and Windows retain their exact requested geometry contract.

  Historically, capture was disabled after macOS recordings remained on
  Prepare while QML and `frameSwapped` continued answering. Controlled
  connection runs passed native recording at 1840×900 and failed at
  1840×1040 on a 1920×1080 desktop. After a resize, Cocoa constrained the
  latter to 1840×943: the recovery was at a fitted size, not the same
  oversized size. Repeated Prepare translations, valid Preview layer
  changes and Monitor updates all present without intermediate resizes at
  the fitted size. The precise Cocoa/OpenGL presentation defect remains
  unidentified; the evidence does not establish that software OpenGL alone
  caused it. Forcing OpenGL 4.1 did not repair it and slowed printing tests.

  `HARNESS_CAPTURE=off` remains an explicit diagnostic override, with its
  reason recorded in `evidence.json`; it is no longer the native macOS
  default. Recording-on legs judge native display/static evidence and
  renderer liveness. An internal frame or heartbeat alone does not prove
  that WindowServer presented current pixels. These software-rendered CI
  captures are visual evidence, not a benchmark of a physical Mac's GPU.
- **The renderer-liveness verdict rides the leg, not the platform
  (2026-09-25, the visual heartbeat).** Every step assertion is
  answered from the QML tree, and a tree keeps answering after the
  renderer has stopped — so on the mac the leg above passed all 45
  steps of a scenario whose window was frozen. Reading the app's own
  `frameSwapped` count was the first answer to that, and it was wrong
  in the other direction: `requestUpdate()` plus a settle proves only
  that a render was *asked for*, never that a frame was **due**. The
  release run of 2026-09-25 (`36119887491`) failed 12 gate legs
  (four groups × three platforms): 29 of that run's judged scenarios
  were called frozen, every one of them on a window that was visible
  and exposed with `gained 0` (`swapped 14 -> 14` on status/ubuntu
  `b6`), and 28 of the 29 painted again later in the same leg. The
  same false positive reproduces locally on `group-status`
  (`swapped=11->11 gained=0 platform=xcb`, capture on). The probe
  therefore makes a frame due. On every sample the driver parents a
  temporary 4x4 px item (`objectName: mpfLivenessHeartbeat`) into the
  window's own scene graph, drives its opacity on Cura's GUI thread —
  the RPC server is served on that thread, so nothing blocks it, and
  the wait drives the event loop (`QTest.qWait` slices through
  `_settle`, whose plain-sleep fallback is reachable only where QTest
  is unavailable) — reads the property back off the item,
  checks the item is still in the scene and visible, and then awaits
  a `frameSwapped` past the count it recorded: event-driven `qWait`
  slices against a monotonic deadline, `FRAME_HEARTBEAT_DEADLINE_MS`
  (1500 ms) per change, two changes per sample (`opacity 0.0->1.0`,
  then `1.0->0.0`) because a software rasteriser's frame interval is
  of the same order as a fixed settle and one missed change is not a
  stopped renderer. The item is out of the scene before the verb
  returns (`setParentItem(None)` + `deleteLater()`), so no still can
  carry it, and its footprint is ~0.002 of the static verdict's
  frame-mean tolerance (MAD 1.0 of 255), so it cannot mask a still
  recording.
  The verdict reads a scenario's two samples. `rendered` when a frame
  answered the closing heartbeat, or when the window's own count
  advanced across the scenario (the span a software-rasterised leg
  needs, measured on the smoke legs at 29-104 frames of real painting
  under a closing sample that gained 0). `stalled` only where every
  gate holds: the window is visible and exposed, the forced change
  verifiably landed on a visible item in that window's own scene, the
  count did not move, the window was not replaced under the sample,
  and this window has been **calibrated** — a heartbeat of its own was
  answered earlier in the run, or it has delivered frames. Calibration
  is per window: the counter carries its window's identity, the
  heartbeat sequence and the answered count, and a boot that replaces
  the window (`fresh_window`) resets all of it, so frames the old
  window painted are never read as this one's history. Everything the
  probe cannot tell apart from a stall is its own named outcome in the
  log and in `evidence.json` (`frames_outcome`), never a silent pass
  and never a silent freeze: `unverified` with the reason — a window
  that is not on the display (hidden or minimised, no frame is due
  from it), a window never seen to present in this run (an
  initialising renderer and a platform that never emits the signal
  look identical from here), a change that did not verifiably land
  (no frame was due from it), a heartbeat that could not be placed (no
  engine reachable), a sample that carried no heartbeat at all, a
  probe that did not answer, and a frame signal that could not be
  attached. `asked`, `attempts`, `verified`, `in_scene`,
  `is_visible`, `swapped_before/after`, `gained`, `waited_ms`,
  `deadline_ms`, `sequence`, `window`, `cleaned` and `reason` all ride
  in the artifact, and every sample prints its own line: `ui_test:
  heartbeat <scenario>/<phase>: … — a frame answered it|no frame
  answered it`.
  **What a miss means is decided per leg, and the decision is
  recorded rather than implied** (`liveness_gating`, `judged` and
  `gating` on every outcome): a leg that captures reads the screen
  beside the app, so a stall is a **failing scenario** — capturing Linux,
  Windows and macOS legs keep their pixel and video checks. The verdict
  fails the scenario through the same `zz-frames` fold whatever the leg
  captured. A leg that captures nothing has declared its own screen
  unjudgeable, so a stall there is a **report-only diagnostic**:
  announced as `ui_test: HEARTBEAT REPORT-ONLY — scenario …`, listed
  under `frames_report_only` (kept apart from `frames_stalled`), never
  a functional scenario's verdict, and never renderer coverage the
  platform has not demonstrated. The failing smoke unit prints both
  lines into the job log itself rather than only into the uploaded run
  root.
  **Historical limitation (2026-09-24), now superseded.** The hosted
  macOS window once reported buffer swaps while its recorded pixels
  remained frozen. Native macOS capture is now on by default and judged
  with the fitted-window policy above. A window that was never shown
  still reads unverified, and the display guard names any stand-down.
- **A still span nobody drove is not judged (2026-09-24).** The
  static rule asks whether the screen moved, and it cannot tell
  "nothing was supposed to happen" from "the window froze".
  `group-status` is the measured case: its first 34 steps push
  simulator state and read models with no input at all, so the screen
  is correctly still — and Windows failed it at 62 s where ubuntu ran
  the same leg at 59 s. A one-second margin deciding a verdict is the
  tell that the span was not the thing being measured.
  Each step now records `at_s` (seconds from the recorder's start),
  and a span is judged only if a real input landed **inside it with
  room to have been answered** — inside the run and at least
  `STATIC_DRIVEN_RESPONSE_S` (2 s: the decode samples at 1 fps and
  the offset carries about a second of ffmpeg startup error) before
  the run ends. That second half is not decoration: a click in a
  run's last moments is the event that ENDED the stillness, so an
  input's own duration must not be allowed to stretch it back over a
  stillness it did not break. Getting that wrong is what failed
  ubuntu's `group-status` on the first run of this rule — the run
  covered seconds 7..67, the first click was at 68.4, and reading the
  input's trailing edge counted that very click as proof the
  stillness was fine. A genuinely frozen window is driven *while* it
  freezes, so the rule keeps its teeth; a leg whose steps cannot be
  aligned (`at_s` absent) keeps the old everything-is-judged
  behaviour rather than silently losing them. First-install and
  migration boot/configuration probes are explicit exceptions when
  their evidence records zero UI interactions: their RPC and disk
  checks do not ask the Prepare window to move, so an idle video is
  recorded as unjudged, not passed as a responsive display. **Known weakness,
  recorded rather than hidden:** the boundary is a response-latency
  question, so a click whose response the encoder catches more than
  two seconds late still reads as "driven"; the rule has now been
  adjusted three times on one-second margins, which is the argument
  for replacing it with a per-input response check rather than
  tuning it again.

## 5. Phasing (each phase ends with screenshots AND video for review)

- **Phase A — the skeleton proof (COMPLETE, 2026-09-12):** boot
  real Cura under Xvfb in the harness image, click PREPARE →
  PREVIEW → MONITOR through the injected QTest path on Cura's OWN
  stage-header buttons, capture root-window frames and video, and
  run one deliberately failing scenario whose failure gallery ships
  with it. The QTest injection is PROVEN (the matching QtTest
  binding imported inside the real bundle interpreter), and the
  stage header renders on good boots — its QML StageModel Repeater
  delegates three buttons; a boot whose header buttons never appear
  is declared bad and retried under the flake policy, never worked
  around. This phase proves the honesty contract before any
  catalogue work.
- **Phase B — the simulator:** both transports, the endpoint table
  generated from the code, the transcript replay, the capacity model,
  the fault arms. Proof: a gallery of the Monitor rendering
  scripted data.
- **Phase C — the gates, first (the recent failures prove the
  process):** the 11 gate scenarios green with galleries AND red
  galleries against the known-broken revisions; the step vocabulary
  is a Phase-C deliverable — a suite scenario must be expressible as
  a short composition.
- **Phase D — the full surface:** the suite matrix lands feature-group
  by feature-group until the suite encompasses all testing
  end-to-end.
- **Phase E — the version swap and CI (COMPLETE, 2026-09-13;
  AMENDED 2026-09-15):** `CURA_VERSION` picks any prepared Cura; the
  swap is proven — the smoke set runs green under both 5.13.0 (the
  primary pin) and 5.12.0 (the secondary). The release workflow runs
  its own matrix (smoke + the twelve suite groups on the primary,
  the smoke again on the secondary) — it does NOT call
  `tools/harness_release.sh`, the envelope and the retry policy this
  line once promised were struck, and the declared budgets are 15
  minutes per group and 20 for the smoke units with ONE attempt per
  unit (a timeout reports HANG, distinct from a red). Every unit's
  log records its wall clock (the performance record), and the gate's
  coverage EXECUTION check verifies the run's evidence: every mapped
  surface's scenario ran, and every objectName'd item mapped to a
  scenario is addressed by one of its steps. The local
  `harness_release.sh -j N` runs the same units in per-slot
  containers; the serial default keeps the shared-boot debris proof.
  **ADDED (2026-09-18):** the local matrix also carries the
  first-install leg (§3) as a 10-minute unit on the primary, and the
  release WORKFLOW's matrix runs it the same way — each unit takes
  its own `mode`, so the first-install step passes `MODE=firstinstall`
  (with no scenario group) instead of `MODE=suite`. The soak group
  stays out of the release path.

## 6. Boundaries

- Production-code surface (gospel truth #9): the harness adds NO
  production behaviour. Plugin-side changes are limited to
  objectNames on the interactive QML items the scenarios address
  (inert in production) and the orchestration logging already added
  for the 4.0.0 diagnostics. **AMENDED (2026-09-15):** 4.1.0 ships
  findings-driven product patches (the F06 projection repair, the
  naming passes) — those are the RELEASE's changes, each carrying
  its red-run evidence and its regression pins; the harness itself
  still adds no production behaviour. The driver, simulator, runner,
  scenarios and manifests live under `tests/` and never ship.
- Cura's own SimulationView internals are driven through Cura's own
  public APIs (the insert/slice exec chain), verified after the fact
  against Cura's own state — never by poking Cura-private state.
- The simulator never touches a real printer; its auth mode uses
  throwaway keys. Real-printer mode is read-only by construction.
- Reversal recorded: INSTRUCTIONS.md's earlier rejection of running
  real Cura under a virtual display is superseded by the gospel truths
  (real Cura under Docker is now the mandate); the doc and its pins
  are updated when the harness lands.

## Domain-tree regression gates

`tests/test_domain_layout.py` checks nested Python imports, screen-independent
core packages and feature co-location. Its resolver tests include a deliberately
forbidden nested screen dependency, so adding a directory cannot make the scan
silently ignore an edge. `tests/test_resource_references.py` checks QML URLs,
`qmldir` targets and the Python-loaded dialog/Preview/Monitor/shader paths in the
source tree and in both actual package formats. Moving or deleting a target is
a failure, including the upload dialog that previously fell outside the scan.
The normal QML engine and capture gates remain mandatory; static path existence
is not a substitute for successful component creation or visual evidence.


## Recovery release validation

`make coverage` runs each test file in an isolated process and enforces 95% as a
minimum both overall and per Python file. Inspect the JSON missing-line report
when adding a workflow; a green total does not excuse an uncovered controller.
Recovery tests cover exact indexed/attached selection, QVariant geometry delivery,
visible model/bed/axis pixels in all four projections, dialog reopen resets,
small-window controls, and Dismiss without cancelling the asynchronous handover.
The independent protocol simulator checks that seek and modal restoration finish
above the print and that the final descent and SD start share one command batch.

Lifecycle tests hold and release asynchronous profile, metadata, source and command
replies around cancellation or session invalidation. They assert that stale replies
cannot restart a handover or send the next command. These are local synthetic
checks, not proof of a safe path around an arbitrary real object.

`tools/capture_recovery.py` adds `19-recovery-selection`, `20-recovery-preview`
and `21-recovery-confirmation` (plus dark variants) to the normal capture commands.
It scans synthetic G-code and renders the shipped QML with real Cura themes, audits
contrast, and deliberately supplies no command slots or network transport. The
preview capture shows the full panel separately; the confirmation capture shows
its scrolled action list and fixed footer. Regenerate committed screenshots through
`make BACKEND=docker generate_screenshots`; native captures are useful local evidence
but do not replace the canonical Linux pixels.

Never close or restart a user's Cura during recovery. Before an explicitly requested
restart, verify a terminal recovery outcome in both the current UI and logs; a
selected point or a stationary nozzle alone does not establish completion.
# CI timing baseline and macOS shard pilot

The observed [PR run 50477021716](https://github.com/shallax/MoonrakerPrintFollower/actions/runs/50477021716)
took 75m02s and ran all 51 real-Cura jobs. The first macOS gate job
started at 49m43s, about 20m47s after the last gate prerequisite (repeat-boot
smoke) finished. That interval is runner wait, not test execution. The 17
macOS gate jobs used 87m41s of summed job time (median 4m33s, longest 10m34s).
The [same-head push run](https://github.com/shallax/MoonrakerPrintFollower/actions/runs/50477018566)
ran for 26m14s and competed for capacity; these timestamps do not establish
how much it contributed to the queue. The
[Python 3.12 job](https://github.com/shallax/MoonrakerPrintFollower/actions/runs/50477021716/job/155750849155)
spent 7m36s checking coverage (6,421 cases across 301 modules) and then
6m46s running a separate, divergent JUnit pass. That second invocation is
removed; it was not the last prerequisite on this run.

To compare layouts on the same candidate commit, dispatch `leg.yml` with
`macos_shards=baseline` (17 jobs) and then `macos_shards=grouped` (7 jobs),
as separate runs so the layouts don't compete with each other. Both run the
same inventory, versions and per-unit budgets and upload a gallery, a
verdict and elapsed seconds for each unit. Each unit gets a fresh Cura
profile and its own scratch directory; first install (both boots) and
the Cura 5.13 smoke check remain standalone.

Compare first runner start minus package completion, summed macOS job
duration, and last macOS finish minus package completion. Check matching
scenario/step verdicts and galleries, including both first-install boots,
before interpreting timings. This pilot does not replace or rename any
required check. There is no measured hosted speedup for the grouped layout
yet.
