# Development instructions

How changes are made in this repository. The architecture itself is described
in `ARCHITECTURE.md`; release history lives in `CHANGELOG.md`; the 5.0.0
local-detection work's status, contracts and remaining gates live in
`LOCAL_DETECTION_IMPLEMENTATION.md`.

## Source ownership

Place Python, QML and feature-specific behaviour together under the domain or
screen that owns them; use the package ownership table in `ARCHITECTURE.md`.
Host adapters stay in `cura/`, cross-domain workflows in `application/`, and
shared primitives in their explicit domain rather than in a consumer screen.
Do not create compatibility aliases for retired package paths. Update real
imports, patch targets, harness registrations and resource paths when moving
files. Keep source moves separate from rendering, threading and policy changes.

Run the package-boundary and resource-reference tests after a move, followed by
the normal full gates. Basename lookup in content tests does not verify the
layout. The resource tests check dynamically loaded entry points and packaged
files; the real-QML engine gate checks local types and singleton imports.

## Development environment

The live environment map uses six perspective colour faces captured from the
housing centre, excluding the head. Each face retains local depth testing but
exports only colour. All faces and roughness mipmaps complete before publication;
unchanged scenes sleep until their key changes. The material shader keeps one
cube lookup outside a short transition between complete maps, with a sharper
artist roughness mip curve and optional detected-flat-bed reprojection, avoiding
exported depth and search-hierarchy work. This is a
single-probe approximation, with incomplete visibility behind captured surfaces
and approximate parallax. Original CAD shading, opacity and depth remain in the
raster path. Full immutable path indices may be shared through the existing
fenced worker input leases. Lighting outputs use integer viewport offsets to
crop storage without changing the original camera projection; moving output
crops do not retain a growing motion trail. Enable reflections directly controls the map; removed renderer and
fallback preferences are ignored.

Apple's software OpenGL renderer can drop textured draws under a small scissor.
Context-qualified fallbacks render ordinary foreground fully and clip the final
fragment, shade window-coordinate lighting within a smaller viewport, and compose
the exact texture intersection. Accelerated rendering retains its existing path.
Software fixture proofs separate native varying precision from exact pixel mapping;
they retain strict coverage, category, alpha, depth and composed-image assertions.

The unused split receiver/query and shadow-map prototypes are excluded from the
release. Their source is preserved at commit `80c4b263`; the old combined
geometry-query/CAD-PBR variant caused a Metal GPU hang and must not be rerun.
Directional depth-search helpers and hierarchy storage remain explicit reference
fixtures. Their GPU tests prove boundary and nearest-hit behavior independently
of the production central colour lookup. Standalone GPU measurements must be
reported separately from live Cura responsiveness; a locked desktop prevents
live visual or frame-rate validation.

The Makefile is the entry point on every host. Linux defaults to the
pinned Docker image; macOS and Windows default to native host tools.
On macOS and Windows, run `make dev_install` once. Linux builds its
Docker toolchain on demand; its existing `make dev_install` links the
checkout into a local Cura installation. Then use `make build`, `make lint`,
`make run_tests`, `make test_files FILES="tests.test_index"`,
`make generate_screenshots`, `make verify_captures`, and `make package`
with the same names on each system. Set `BACKEND=docker` on macOS or
Windows to run those targets in the Linux dev image instead. For example,
`make BACKEND=docker dev_install` builds the image and
`make BACKEND=docker build` uses it. Docker Desktop is only needed for
that opt-in. On Apple Silicon and Windows ARM, the Docker backend uses
a native arm64 Linux image for checks and packages; screenshot refresh
uses the amd64 image that defines the committed pixel baseline.
`make help` lists the complete target set.

Native development uses `tools/native/dev.py` on macOS and Windows.
The Docker option uses `tools/native/docker.py`, which invokes the pinned
image without requiring a host shell. Linux continues to use its
existing `tools/*.sh` procedures. The native driver keeps the PyQt6,
PySide6, ruff, DejaVu, shellcheck, gitleaks and actionlint pins aligned
with the image. `make dev_install` prints actual versions so differences
are visible; a Python 3.14 patch release difference is acceptable.

- Python 3.10+ with the standard library can run individual non-Qt tests
  directly. The Makefile's full suite requires PyQt6 and fails clearly
  when it is missing, so a skipped Qt half cannot appear to pass.
- For the Qt tests, create a venv with PyQt6 (CI pins 6.11.0). Some systems
  lack `libxkbcommon`; if `import PyQt6.QtGui` fails with that library
  missing, obtain it from the distro's binary packages and add its
  directory to `LD_LIBRARY_PATH`, and run the suite with
  `QT_QPA_PLATFORM=offscreen`.
  The Linux compatibility CI jobs run under Xvfb with Mesa software OpenGL,
  including the coverage workers. `MPF_REQUIRE_OFFSCREEN_GL=1` makes an
  unavailable context fail the environment/rotor tests instead of skipping
  their GPU assertions. The material shader tests share the showcase's
  context setup, including the CPU renderer and retained Mesa DLL directory
  on headless Windows.
- Linters: `ruff` (`pip install ruff`, configuration in `ruff.toml` —
  correctness core only, not style) and `qmlformat` from
  `qt6-declarative-dev-tools`. QML files must stay qmlformat-canonical:
  `tools/check_qml_format.sh` formats to stdout and diffs (qmlformat
  before Qt 6.5 has no `--check`), `tools/check_qml.py` verifies
  structure, and the token tests in `tests/test_monitor_qml_contracts.py` must be
  written so the formatter cannot break them (pin semantics, not
  whitespace).
- The Linux-default pinned, disposable dev container (`Dockerfile`) carries the whole
  toolchain — Ubuntu 26.04, git, Qt 6.10.2's qmlformat, Python 3.14,
  PyQt6 6.11.0, ruff 0.16.6 and the other pinned build tools; the repository is
  bind-mounted at `/work`. The image is rebuilt from the Dockerfile
  (docker layer caching makes unchanged rebuilds instant), so deleting
  the container costs nothing. `tools/docker_dev.sh <command…>` runs
  any command inside it as the host user (the build-if-needed,
  `--user "$(id -u):$(id -g)"` and bind-mount incantation lives there —
  never run `docker run` by hand for this repo).
- Every procedure has a `make` target (see `make help`):
  `make build` (the full verification build — every gate plus fresh
  captures; the Docker backend also refreshes committed screenshots),
  `make lint` (structure, qmlformat, ruff and tool checks), `make run_tests`
  (the full suite on the selected backend),
  `make test_files FILES="tests.test_a tests.test_b"` (a CHOSEN list of
  test files, one process per file, run in PARALLEL — see below),
  `make generate_screenshots`, `make package`, `make library`, `make format`
  (qmlformat on the selected backend), `make coverage` (mpf/ report,
  the coverage gate), `make snapshot_package` (build + verify + copy to
  `mpf.curapackage` in the host's temporary directory), `make snapshot_quick`
  (the fast iteration path: lint + tests + package, no captures),
  `make install_hooks`, `make clean`. `make docker_exec ARGS="…"`
  is available with the Docker backend. The targets call the native
  driver or the Linux scripts according to the selected backend.
- For local full validation, `make all` runs shader compilation, lint, the
  full suite, fresh captures, capture determinism, package verification and
  the local package snapshot and installed-library verification in that order. GitHub CI enforces the full suite
  on standalone branch pushes and pull requests; the pre-commit hook runs
  fast checks only. Default-branch pushes always run **Branch CI**. Other
  pushes use that workflow unless **CI** already has a qualifying run for
  the same open PR, source repository, branch and commit. If Actions
  cannot verify the match, it runs both rather than losing validation.
  The push workflow never cancels or supplies the required PR checks.
- **To run a subset of the tests, use `make test_files`, never one
  `unittest` invocation naming several files.** For a fast local loop, run
  `make test_files FILES="tests.test_monitor_qml_contracts tests.test_index"`
  with the dotted module names for the files you changed. A single
  `python3 -m unittest tests.a tests.b tests.c` runs those files
  SERIALLY inside one process — that is where the minutes go — and the
  real-Qt files cannot share a process in any case: the QML domain files
  own their `QGuiApplication` and reject a foreign application.
  `tools/run_some.sh` applies the same per-file fan-out
  `tools/run_tests.sh` already uses for the whole discovery, scoped to
  the files a change actually touches — one process per file, up to `JOBS`
  workers at a time (native default: core count capped at 16; Linux
  container `test_files` default: 8), one log and one verdict line per
  file, and a non-zero exit if ANY file fails. It never reports a pass for an empty
  list. CI runs the full suite once per Python version. The 3.12 coverage
  workers emit JUnit and per-module process timings (including startup) during
  that same run, including the nested harness modules. Download
  `python-312-test-reports` on a passing or failing test run; Codecov receives
  the same JUnit report. The seek performance test still runs alone, without
  coverage instrumentation.
  Qt raster-drain tests use wall-clock deadlines alongside event-loop-turn
  floors: workers run on real threads even when the follower clock is
  simulated, so a fixed turn count can expire before a loaded Windows
  runner finishes a render.
- The Makefile is the single entry point for procedures another
  developer would run: recurring work (docker invocations, unittest
  runs, capture refreshes, lint combinations) belongs behind a `make`
  target — a thin wrapper, with the real logic in `tools/native/dev.py`
  or `tools/*.sh` according to the backend. Add a
  target only when it would genuinely benefit other users or
  maintainers of the project; one-off and session-specific commands
  should just be run as-is.
- Install the pre-commit hook with `make install_hooks`; it runs the
  compile, structure, ruff, qmlformat and other available static checks
  locally, without the full test suite.
- Builds: `tools/build_curapackage.py` (Cura package) and
  `tools/build_marketplace_source.py` (Marketplace ZIP), verified by the
  matching verify tools; CI uploads both as artifacts.
- Seeded capture content: `tools/capture_monitor.py` feeds the dashboard
  with a bed mesh, two console lines and ~10 minutes of
  synthetic temperature history (patching the model instance's own time
  module — never the global one), grabs a fourth scene with the chart
  pop-over open, and asserts the mini-chart region contains painted
  pixels (the requestPaint regression test).
  It also captures the Exclude Object Picker and Print Follower popovers,
  cropped to their real cards. `tools/capture_penguin.py` generates a
  deterministic three-material illustration as G-code; the production
  indexer and prepared-layer renderer draw those motions. This fixture
  is for screenshots, not a printer job. Native UI seeds and the shared
  offscreen capture printer use a 250 x 250 x 250 mm volume; the penguin
  is centred at X=125, Y=125 in both. Both cards participate in the
  normal light/dark determinism, contrast and committed-image sync gates.
  Native input probes must use window-relative coordinates for QTest;
  the driver's evidence rectangles are desktop-relative. The macOS
  available-desktop fit moves the content below the menu/title bars,
  so assuming a window origin of (0, 0) misses controls and drag handles.
- Preview Toolhead screenshots use synthetic data only.
  `tools/capture_preview_toolhead.py` adds four real-QML Toolhead states:
  ready, collapsed, printing with Z-offset available, and disconnected.
  A normal refresh emits light and dark-suffixed images; `CAPTURE_THEME`
  selects a single theme for the separate repeatability legs. Signals terminate in the local
  presentation; no printer model, connection or command handler is created.
  These scenes participate in the normal contrast and repeatability checks.
  Their isolated software icon provider reproduces Uranium's alpha-mask tint,
  so dark header/tab icons retain their production text colour. It is capture
  tooling only and is never packaged into the plugin.
- The 3-D toolhead showcase is part of the same capture commands, through
  `tools/capture_toolhead.py`. Its attributed model, cube, and exact saved light
  configuration live in `tests/fixtures/toolhead/showcase/`; generation never
  reads a developer's Cura settings. It compiles the production GLSL with
  ModernGL 5.12.0/glcontext 3.0.0 (development dependencies only). Linux uses
  the pinned Mesa EGL rasteriser; Windows CI provides Mesa through MSYS2 and
  `GLCONTEXT_WIN_LIBGL`; those Windows captures select LLVMpipe rather than
  the headless runner's D3D12 adapter. Native GPU captures remain smoke evidence.
  Both new images participate in `make generate_screenshots` and
  `make verify_captures`; only amd64 container output goes in `screenshots/`.
- Deterministic captures: the harness freezes EVERY live input the
  scenes render — the formatter's wall clock is patched to a fixed
  instant (`FrozenDatetime`, patching every module object loaded from
  MonitorFormatting.py because the Qt runtime registers plugin modules
  under synthetic names), the model's time module is patched
  module-scoped during seeding, and the console pane renders no caret.
  `make verify_captures` runs the full capture suite TWICE on the
  selected backend and fails on any byte difference — a deterministic
  catch for leaks the committed-compare only catches by chance. Run it
  after changing anything the captures render.
- The capture scripts: `tools/capture_monitor.py` plus the sibling
  `capture_preview.py` / `capture_settings.py` / `capture_upload.py`
  render the real plugin QML offscreen using the REAL Cura and Uranium
  QML components and the real cura-light theme copied into
  `tests/theme_assets` (upstream LGPLv3 assets, refreshed deliberately —
  see its README). `tools/theme_support.py` materialises the capture
  tree: it splices the Python-registered types (stub ColorImage /
  I18nCatalog, an inert ToolTip stand-in), regenerates the UM qmldir
  across versions 1.0-1.8, and generates a literal `UM.Theme` singleton
  (Qt 6.11 pragma-Singletons must be self-contained). Lessons baked in:
  module resolution is last-import-path-wins (real tree last, stubs
  first), and PyQt6 collects inline `setContextProperty` temporaries —
  hold Python references. Outputs land in `dist/screenshots/*.png` (the
  CI artifact no longer includes them). `capture_settings.py` writes one PNG per
  settings tab (Connection / Following / Upload / Detection / Diagnostics) plus
  the post-setup detection render (`05-settings-detection-ready.png`), each fitted to that
  tab's Flickable content height. Three lessons from the fit that was
  silently not running: the active page comes from the `StackLayout`'s
  `currentIndex` (its `currentItem` is null on Cura's engine — Qt fills
  it during the layout's own rearrange), the measured height must hold
  still across REAL-TIME pumps (the first reads after a tab switch
  report the previous page and can agree with each other while stale —
  the detection page read 123 px twice, then settled at 598 px), and an
  unmeasurable or absurd height fails the capture instead of quietly
  keeping the old canvas and clipping the page. The page's `UM.TabRow`
  appears as a composite class name (`TabRow_QMLTYPE_nn`), not
  `QQuickTabBar`.
  Two more hard-won lessons: at interpreter exit the QML engine
  re-evaluates bindings against already-collected context-property
  wrappers and spews nondeterministic "Cannot read property ... of
  null" TypeErrors AFTER the grabs (the PNGs are unaffected) — tear the
  scene down in dependency order (deleteLater the item, then drop the
  engine) while the wrappers are still referenced; and stubs must
  declare the same property surface as the real types they stand in for
  (a stub NetworkMJPGImage without imageWidth/imageHeight throws
  ReferenceErrors in every capture). The canonical copies for the README
  live in `screenshots/` and must be regenerated inside the dev
  container (whose pinned fonts make the output canonical — host font
  metrics differ): `tools/refresh_screenshots.sh` regenerates them in
  the container and refreshes the committed copies in one step — the
  `screenshots/` tree at the repo root is the canonical copy the README
  links; `dist/screenshots/` is only the harness's working directory. The CI
  **Screenshot sync**
  job enforces this on every push: it rebuilds the pinned image,
  regenerates the captures inside it and rejects stale committed copies.
  The comparison permits sparse RGB rounding differences of up to 32 pixels,
  with at most 2 levels per channel. Extra hand-captured files are allowed
  and never checked. The native build jobs also run capture scripts as a
  render smoke test (each script fails on a blank capture) and retain their
  PNGs as artifacts. These capture the 2-D UI
  only: the 3-D Preview (bed-mesh overlay on a rendered model) needs a
  real Cura session. The native harness exercises Preview with screenshots
  and video (see TESTING.md); choose marketing captures deliberately.

## Windows development

Windows defaults to the shared native driver under `tools/native`,
selected by the OS switch at the top of the `Makefile`. The target names,
arguments and meaning of the build and verification commands match the
other platforms. The version table makes toolchain deviations explicit.

Getting started (once per machine):

1. Install GNU make: `winget install ezwinports.make` (user scope, no
   elevation). Git for Windows is worth having beside it — the harness
   path pins and the `sh`-based helper tests find `sh` in
   `C:\Program Files\Git\usr\bin` (`MPF_SH` overrides the lookup) and
   skip with a reason when no shell exists.
2. Run `make dev_install`. It creates `.venv` with the pinned
   toolchain and prints a parity table against the container:

   | component | container (Ubuntu 26.04 image) |
   | --- | --- |
   | Python | 3.14.3 (installed per-user if missing — no PATH change, no elevation) |
   | PyQt6 / Qt | 6.11.0 / 6.11.2 |
   | qmlformat | 6.10.2 (from the PySide6 wheel; `qt6-declarative-dev-tools` on Linux) |
   | ruff | 0.16.6 |
   | shellcheck / hadolint / gitleaks / actionlint | 0.11.0 / 2.12.0 / 8.30.1 / 1.7.12 |
   | fonts | DejaVu 2.37, the offscreen platform's font directory |

   The linters land in `.venv/tools/bin` and the fonts in `.venv/fonts`;
   both are gitignored, and `make lint` always prefers them. Anything
   the machine already has at a different version is reported as
   `DIFFERS` rather than adopted silently.
3. `make lint`, `make run_tests`, `make test_files FILES="…"`,
   `make package` — the same commands as everywhere else. `JOBS` (or
   `--jobs`) sizes the one-process-per-file fan-out; the default is the
   machine's core count, capped at 16.

What differs on this leg, and why:

- **Scratch stays on a Windows temp path.** The native build driver uses
  Python's temporary directory under `mpf/` (`MPF_SCRATCH` overrides it).
  The desktop harness uses `RUNNER_TEMP` or the Windows temp directory
  under `mpf-native/` (`MPF_WORK_DIR` overrides it).
- **The committed screenshots stay container-canonical.**
  `make generate_screenshots` renders `dist/screenshots` for a look;
  it does not copy into `screenshots/`, because the CI sync job
  compares against renders made with the container's pinned fonts.
  `make verify_captures` does work natively. UI captures remain byte-exact.
  Only the two native 3D toolhead showcase images allow at most 16 changed
  pixels, each differing by no more than one 8-bit RGB level, with fully
  opaque alpha. This bounds native OpenGL rounding without accepting holes
  or geometry changes. Canonical Linux captures remain byte-exact.
  Apple's software renderer uses four fixed floating-point spatial samples
  with one CPU resolve and final byte conversion. Its bed lighting/grid use
  the same physical plane reconstructed from pixel coordinates and the exact
  uploaded camera matrix, avoiding drift in interpolated positions. This is
  a capture-only adapter. Precise/invariant vertex transforms alone did not
  prevent a software-raster shared-edge crack. Tube facets therefore supply
  one enclosing support triangle without an internal raster seam, then use canonical double-precision
  original edge equations with complementary edge ownership in the fragment
  shader. Original barycentrics restore their attributes and depth; samples
  outside the original triangle are discarded. This adapter requires the
  fixed orthographic showcase camera. The large bed plane retains its original
  vertex/raster coverage and depth with no geometry stage: CI lost a whole bed
  triangle with heavily clipped enclosing support. Its physical lighting/grid
  position still uses the fixed-plane uniforms. Both receiver programs receive
  the same camera, lighting and viewport values for each scene.
  Other drivers retain their shader source and native
  four-sample MSAA. The pixel and alpha requirements above remain unchanged.
- **`make ui_test MODE=suite` and `make ui_release_gate` use the native
  desktop harness.** They stage Cura, the plugin and the driver, then
  invoke `tests/harness/runner.py` using the harness environment (see
  TESTING.md). These targets need an interactive desktop and are not
  reached by `make all`.

- **`make dev_up`, `dev_down` and `docker_exec` require
  `BACKEND=docker`.** With the native default, they explain that a
  container is not running and exit non-zero.
- **`actionlint` runs with `-shellcheck=`,** because the Windows
  shellcheck binary deadlocks the pipe actionlint feeds it (reproduced
  on this leg: the lint hangs with the pinned shellcheck on PATH and
  returns in a second without it). `tools/*.sh` are still linted —
  by shellcheck itself, in the step before.
- **Every child process gets stdin from /dev/null,** so a tool that
  decides to prompt fails the gate instead of hanging it.

Line endings: `.gitattributes` pins `* text=auto eol=lf`, and the
build is byte-sensitive (the curapackage is compared file for file,
and `qmlformat` reads a carriage return as file CONTENT, so a CRLF
tree fails the format gate on every QML file). A clone made before
that file landed, or one with `core.autocrlf=true`, should be
normalised once:

    git config core.autocrlf false
    git add --renormalize .
    git checkout -- .        # re-materialises the working tree as LF

The implementation is shared with macOS in `tools/native/dev.py`;
`tools/windows/dev.py` remains a compatibility entry point. Run it directly
(`.venv\Scripts\python.exe tools\windows\dev.py <command>`) when a
step needs its own options; `make help` lists the procedures and the
module docstring lists the commands.

## macOS development

The default `make` backend runs natively on macOS and never invokes Docker.
The Xcode Command Line Tools provide `/usr/bin/make` (`xcode-select
--install` if needed). Install Homebrew if Python 3.14 or hadolint is
missing; then run `make dev_install`. It creates `.venv`,
uses Python 3.14 and installs pinned Qt wheels, downloads native Apple Silicon
or Intel shellcheck, gitleaks and actionlint binaries, installs DejaVu
fonts, and obtains a native hadolint from Homebrew. Existing Python
3.14 patch releases are accepted. The parity table reports the exact
versions, including Homebrew's hadolint version if it differs from the
Linux image's 2.12.0 pin.

Run `make build`, `make lint`, `make run_tests`, `make test_files FILES="…"`,
`make verify_captures`, `make package`, and the other standard targets.
CI runs the same native `make build`, capture determinism and package
targets on `macos-latest` and `windows-latest` without Docker.
PyQt runs with the offscreen platform for tests and captures. Packaged
shaders are compiled by the PySide6 wheel's native `pyside6-qsb`; Cura
users do not need that compiler. `make generate_screenshots` writes
`dist/screenshots`. Committed `screenshots/` remain canonical to the
pinned Linux image because host rasterisation and fonts can differ;
`make BACKEND=docker generate_screenshots` refreshes those copies when
needed. This is the same distinction as the Windows native leg.
When the Ubuntu archive removes a pinned package version, refresh the exact
versions in `Dockerfile`, rebuild the amd64 image, regenerate the committed
captures and rerun the determinism and committed-image comparisons.

`make install_hooks` installs the native checks. `make dev_up`,
`make dev_down`, and `make docker_exec` are available when
`BACKEND=docker` is selected. `make ui_test MODE=suite` and
`make ui_release_gate` use the native real-Cura harness through the
same targets as the other hosts (see TESTING.md). They need an
interactive desktop session and are separate from `make all`.
The macOS harness replaces Cura and deletes/reseeds its user profile;
run it only on a disposable test host. Outside GitHub Actions,
`HARNESS_DISPOSABLE_HOST=1` is required before it can make those changes.

## Repo hygiene — the standing rule on addresses

No real machine addresses go into the git repo (the rule,
2026-09-11). Fictional placeholders (``voron-0.2.local`` in the capture
fixtures) and unreachable LAN-internal names are tolerable; public
hostnames, proxy endpoints and any host an outsider could reach are
not. API keys never enter any tracked file (the gitleaks gate and the
literal-key pin enforce it). Real deployment details belong in the
git-ignored ``review/`` log, not in the roadmap, docs or code. If an
address slips in despite the rule, it is written OUT OF HISTORY, not
merely fixed forward (the 2026-09-11 amendment).

## Release workflow

Branch pushes go through `branch-ci.yml`, which calls `ci.yml` for the
normal lint, test, build and capture stages unless a qualifying PR run
already covers that exact push. Pull requests run those checks plus the
full Cura release gate directly in `ci.yml`. Lint completes before the
builds and suites; the full Cura gate waits for the native builds, Linux
Qt suites, repeat-boot smoke, and package scan. CI builds one Linux
package artifact for the smoke and gate runs; native package builds
separately verify macOS and Windows. CI also runs on its weekly schedule
and when manually dispatched.

Prefer qualifying before creating a tag:

1. On current upstream `main`, run `gh workflow run release-qualify.yml
   --ref main -f commit=<full-sha> -f tag=vX.Y.Z`. The commit must match
   the dispatch, current `main`, and both plugin version manifests. No tag is
   needed. This runs the release checks and seals the plugin, source archive,
   reusable wheel, runtime mirrors, notices, and release notes as one Actions
   artifact named `release-candidate-<attempt>`. It does not write tags,
   releases or registry packages.
2. Wait for the run to succeed. Download that attempt's candidate
   (`gh run download <run-id> -n release-candidate-<attempt>`) and use its
   `.curapackage` for the manual smoke checks below. Keep the candidate and
   `release-candidate.json` in the maintainer's release records if evidence
   is needed beyond the 30-day Actions artifact retention. Keep native
   Intel inputs separately as described in [the runtime mirror guide](RUNTIME_MIRROR.md).
3. While `main` still points to that commit, run `gh workflow run release.yml
   --ref main -f commit=<full-sha> -f tag=vX.Y.Z -f qualification_run=<run-id>`.
   Promotion accepts only the completed, successful upstream `main` qualification
   for that commit and attempt. It downloads the immutable artifact by ID,
   validates the full inventory, sizes and digests before writing, creates the
   missing tag at that SHA, and creates a **draft** with the same bytes. It
   verifies GitHub's stored assets, including the candidate manifest. Promotion
   never rebuilds release assets or publishes a draft; the separate harness
   image refresh maintains the shared build cache.

Pushing a version tag directly remains supported: if it points to current
`main`, the tag run qualifies and creates a draft from its own attempt's
candidate. A feature-branch tag, moved tag, stale main SHA, failed run, or
expired/deleted candidate cannot be promoted. For an expired candidate,
qualify again; an operator backup is evidence, not a way around workflow
provenance checks. Start a fresh qualification run if a partial rerun did not
produce a candidate for its final attempt. Promotion never overwrites a release:
it accepts an existing draft with the exact assets without changes, refuses a
public release, and requires manual inspection/removal of an incomplete or
differing draft before retrying.
Do not publish in the GitHub UI until the workflow has verified the draft.

Only trusted maintainers should have upstream workflow/ref write access.
Protect `main`, restrict `v*` tag creation and updates, and keep edits to the
release workflows under review. Dispatch only on upstream `main`; the
qualification jobs cannot write releases or registry packages. Promotion code
comes from the trusted ref, never the downloaded artifact. Release write
permission goes only to the draft job, and registry write only to the
separate harness refresh. Do not add a fork or PR trigger to either path.

New releases follow the `/new-feature` skill (`.claude/skills/new-feature/SKILL.md`):
plan with real push-back → one round-1 critic
before going deep → build with tests → a six-persona panel
(architecture/UX/engineering/product/security and the
Klipper/Moonraker/Cura domain expert, read-only, findings funnel back
through the maintainer; a 3D-printer enthusiast/pro-user persona joins
from 3.6.0 on, feeding next-release feature planning rather than
gate-calls) → decisions logged in `review/DECISIONS.md` (git-ignored) →
round-3 verification → the snapshot loop (live testing of the
temporary-directory `mpf.curapackage`, normally `/tmp/mpf.curapackage`
on macOS and Linux; commits and pushes hold until it is
confirmed good) → ship via PR.

Development snapshots (`make snapshot_package` and `make snapshot_quick`)
stamp their archives with a fresh time unless `SOURCE_DATE_EPOCH` is explicitly
set. Ordinary `make package` and release artifacts still use the HEAD commit
time for reproducibility. Repeated uncommitted QML builds otherwise retain
identical timestamps, allowing Cura's QML cache to reuse a compiled reference
to a component that the new package removed. Keep the previous working plugin
until the replacement has rendered in Cura.

## Version bump checklist

When bumping the version (for example 3.1.0 → 3.2.0), every one of these must
change together:

1. `package.json` — `package_version`
2. `mpf/plugin.json` — `version`, and `pyproject.toml` — `project.version`
   (the Cura plugin and reusable library ship the same release)
3. `CHANGELOG.md` — a new section at the top, following the existing format
4. `README.md` — the release header (`**Release:**`) and the "What changed"
   section
5. `mpf/whatsnew/WhatsNew.py` — a new head entry (headline + user-facing items)
   and the frozen-history pin in `tests/test_whatsnew.py` recomputed: a
   shipped release's notes are FROZEN — later releases add their own entry,
   never edit the older ones
6. `docs/ROADMAP.md` — name the active `release/v<version>` branch and its scope;
   keep older release plans as history
7. `docs/TESTING.md` — keep the current-release testing commands and evidence
   at the top; label older harness audits as historical
8. Source headers — complete the end-of-cycle history review below, including
   fixes made after the first release candidate, before building final archives.
9. At release time, Git tag — `v<version>`; the release workflow validates it
   against both version fields and creates it at promotion if it does not exist

The version test asserts `package_version` and `plugin` `version` stay in
sync; `make library` also checks the wheel version against both manifests. The
release workflow asserts the plugin manifests equal the git tag, so no test edit
is needed per release. Public library changes must update `docs/LIBRARY.md` and
the isolated consumer proof in the same change; keep core imports free of Qt/Cura.
Maintain the explicit module/resource boundary in `tools/library_manifest.py`;
reuse the production source files rather than copying implementations, and keep
application services out of the standalone distribution.

`sdk_version` in `package.json` is a compatibility floor, not a release number:
change it only when the Cura SDK floor moves (see `tests/test_sdk_compatibility.py`).

## Test suite organisation

- One file per cohesive domain or domain responsibility (`test_architecture.py`,
  `test_session.py`, `test_qml_plate_navigation.py`, …). Split a large domain by
  responsibility when its serial runtime blocks parallel runs; do not split
  unrelated cases into arbitrary numbered shards.
- Never name test files or classes after versions, releases, or individual
  fixes (no `test_v31_*`, no `*_regressions`).
- New tests join the appropriate domain file; a new responsibility gets a new file.
- Shared `*_support.py` modules contain fixtures and doubles, not test methods.
  Construct Qt applications lazily during test setup, never at import time.
  `qml_engine_support.py` owns its application and retains QML context objects;
  `test_qml_harness_lifecycle.py` verifies import-time ownership and execution
  without silent skips. Production model DPI tests run separately from
  dashboard doubles.
- Do not inherit test-bearing classes to reuse fixtures: unittest runs every
  inherited test again. The scheduler split removes 102 such duplicate executions
  while retaining all unique cases. Keep fixtures and assertions separate.
- The seek performance budget runs alone after the parallel correctness pool in
  both full and subset runners. Its five-second limit measures implementation
  performance, rather than competition with other test processes.
- For expiry, cadence and recency rules, inject a controllable clock and
  advance it in the test. Do not use `time.sleep` to make a timestamp change.
  For actual worker, socket and Qt completion, wait on a signal or condition
  with a bounded timeout so a stalled completion fails rather than hanging.
  Keep real elapsed-time measurements isolated from parallel correctness tests.
- CI coverage and the release workflow also isolate files. The Python 3.12
  matrix leg uses `tools/run_some.py --coverage-dir <fresh-directory>` and
  combines its per-worker data; the wall-clock seek benchmark runs without
  instrumentation. The JUnit analytics pass runs only on Python 3.12.
  Never restore a single-process Qt discovery in either workflow: another
  module's application can silently skip the real-engine cases.
- Tests that need real Qt are guarded with
  `@unittest.skipUnless(QT_AVAILABLE, ...)`. They skip in stdlib-only local
  runs and run in CI, where `ci.yml` installs PyQt6 and NumPy for the
  bed-mesh and GPU geometry cases.

## Architecture contract

- `ARCHITECTURE.md` is the implementation contract, not a roadmap. Code
  changes that alter a boundary must update the doc and its tests together —
  never rename source strings just to make tests pass.
- Component import rules live in the allowlist in
  `tests/test_architecture.py`; changing a component's dependencies updates
  that allowlist.
- New components are constructed in `FollowerRuntime.py` and wired by
  `PrintCoordinator.py`; add them to the ownership map in `ARCHITECTURE.md`.

## Monitor controls pane

### Standing UI rules

Two rules govern every control on the Monitor tab; both are pinned by
`tests/test_monitor_qml_contracts.py` (`test_no_controls_disappear_controls_disable`
and `test_disconnected_disables_every_monitor_control`) — update the
pins in the same commit as any change to a control.

- **No reflow, ever**: no controls disappear, ever — only
  disablement/enablement. Nothing may cause the UI to reflow unless
  the user explicitly asks for it (expanding/collapsing sections,
  resizing things, etc). The
  reasoning: a control vanishing mid-interaction moves the button
  under the pointer — genuinely dangerous during jog nudges. So
  state-gated controls render permanently and toggle `enabled`; status
  lines are permanent single-line slots (fixed height, elided,
  no-wrap) whose text changes; and space that must be reserved is held
  with `opacity`, never `visible`. Capability-static gates (a feature
  the machine simply lacks, changing only on a printer switch) keep
  `visible:` — they are whitelisted in the structural test.
- **The narrow-window collapse/lock machinery is frozen** (the
  2026-09-19 ruling): the squeeze fold, the camera-hinged expansion
  locks, the per-pane costs and the release behavior are a locked
  contract. ANY change to this logic — refactors, reviews, panel
  suggestions included — must be explicitly called out and
  double-confirmed before landing, even when the change appears to be
  requested. The contract is enforced by the real-engine tests
  (CollapseOnShrinkTests, ReExpansionGuardTests); a change that does
  not trip them is a coverage gap, fixed in the same pass.
- **Disconnected disables everything** (the ruling): while
  the printer is disconnected every Monitor control disables — the
  emergency stop included — via section-level
  `enabled: root.printer == null || (!root.printer.controlsLocked &&
  root.printer.monitorConnected)` gates. The console is the exception
  on the input side only: the transcript stays scrollable, selectable
  and copyable (its section keeps `enabled: root.printer != null`),
  the well greys out, and only the input row and Send/Clear disable.
  The camera veils while disconnected and carries a Live badge while
  live, and the console feed notes every connect/disconnect with its
  own `#` lines. The reasoning: nothing should look actionable when
  the printer cannot act on it, while the previous session's feed
  stays readable evidence.

### Adding a collapsible section

Since 4.3.0 every collapsible section is its own property-driven
component; the panes are thin shells. A new section is a new QML
file, never inline content:

1. The component (`FooSection.qml`) — a `ColumnLayout` root
   (`id: root`, `spacing: 0`) with `property var printerModel: null`,
   then the shared `CollapsibleSectionHeader`
   (`mpf/widgets/CollapsibleSectionHeader.qml`, instantiated directly —
   no Loader) with `Layout.fillWidth: true`,
   `printerModel: root.printerModel`, `title`, `sectionId` and
   `sectionIcon`. The icon must be one Cura's own QML references (the
   header resolves `UM.Theme.getIcon(sectionIcon)` at runtime; guessing
   names risks an empty slot). Known-good names: Printer, House, Nozzle,
   Function, PrintQuality, Sliders, Spinner, Star, ThreeDots, CircleOutline,
   Settings, Save, Buildplate, MeshTypeNormal, Spool, Fan, Plugin,
   LinkExternal, Information, ChevronSingleDown/Left, ArrowDoubleCircleRight.
2. Content — a `ColumnLayout` with `Layout.topMargin`/
   `Layout.bottomMargin` of `default_margin`, `Layout.leftMargin` of
   `narrow_margin + section_icon / 2`, `Layout.fillWidth: true`, and
   `visible: root.printerModel == null || root.printerModel.sectionExpandedMap["<id>"] !== false`.
   The missing-key check is deliberate: sections not in the map are
   expanded. The margins ride the gated content, so a collapsed
   section contributes nothing and headers stack flush. NO spacer
   Items, NO anchors, NO `width: parent.width` inside the layout
   root — the layout manages its children (probe-verified: a plain
   Column root counted the invisible children's implicit heights
   into the pane's scroll length, and a width binding inside the
   layout broke to 0).
3. The host instantiation is a SIBLING in the pane's content column:
   `FooSection { Layout.fillWidth: true; printerModel: root.printer }`.
   Never nested inside another section's instantiation (valid QML,
   wrong layout — the adjacency pin catches it). The id boundary runs
   BOTH directions: content never reads the host's ids, AND the host
   never names the section's ids — it reaches the section through
   the instantiation id (an accessor function) or a signal. The
   capability gates (hide while the data is absent, refuse while the
   permission is absent) ride the SECTION body.

Then update the pins in `tests/test_monitor_qml_contracts.py` in the same commit:
the `CollapsibleSectionHeader` counts and the `sectionIcon:` counts
per QML file plus the totals, and the section-id haystack — a moved
section decrements one file and increments another, and the totals
catch a dropped section that a per-file pin alone would read as
"moved". Section ids are unique across all panes (the map is
shared). Persistence is automatic — the stored map only records
sections the user has touched.

### Collapsing a whole pane

Every pane follows the same recipe: a header row whose frozen pane title
sits beside a `Cura.SecondaryButton` toggle (the toggle hugs the edge the
pane collapses into — right for rightmost panes, left for leftmost), a
`Flickable` whose `visible` binds to the pane's collapsed property, and
a collapsed-strip wrapper: an `Item` anchored to the **header row**
(`anchors.top: <header>.bottom + thin_margin`,
`anchors.horizontalCenter: parent.horizontalCenter`) sized from the
label's extents (`width: label.implicitHeight`,
`height: label.implicitWidth`), with the label `rotation: 90` and
`anchors.centerIn` — the rotated text then occupies the wrapper exactly,
starting under the header. Never anchor to the toggle inside the header:
QML only allows anchoring to a parent or sibling, so that anchor is
silently dropped and the title floats. The pins in `tests/test_monitor_qml_contracts.py`
enforce the header-row anchors. The pane widths collapse to
`<toggle>.width + 2 * thin_margin`.

The Printer status strip adds the connection dot: it leads the rotated
title in its own 24 px band at the top (the title shifts down 12 px
via `anchors.verticalCenterOffset`), matching the expanded header's
dot-before-title order with a space-width gap. The dot binds
`connectionDotColour` from the pane root; the collapsed-strip pin in
`tests/test_monitor_qml_contracts.py` enforces it.
The state is a model bool: add it to
`_read_state`/`_write_state`/`_save_state` in `MoonrakerMonitorModel.py`
(with a `bool(decoded.get(..., False))` default), a
`value_property` + signal group + `set…Collapsed` slot, the QML root
binding (`property bool …Collapsed: root.printer != null ?
root.printer.…Collapsed : false`), and the surface lists in
`tests/test_runtime_monitor_composition.py`.

Plugin-drawn glyphs (see `mpf/resources/svg/PadlockLocked.svg`,
`PadlockUnlocked.svg` and `Power.svg`) must carry no hardcoded fills:
`UM.ColorImage` injects the theme colour into the root `<svg>` element,
so the glyph follows Cura's theme and scaling automatically. Reference
them from a header with
`sectionIconUrl: Qt.resolvedUrl("../resources/svg/Name.svg")` or from
a button with the same `iconSource` — the URL resolves relative to
the importing document, so the `..` count follows its depth.

### Persisting monitor panel state

Production panel state lives in `MoonrakerPrintFollower/state.json` under
Cura's preferences directory. `FollowerRuntime` constructs the shared
`PluginPersistence` facade and the model merges through it. The old
`moonrakerprintfollower_sections.json` path remains a migration source and
a standalone test fallback — never Uranium's preference store, which drops
reads and writes on unregistered keys, only persists on Cura's own save
cycle, and mangles values through configparser.

- File shape: `{"sections": {...}, "controlsCollapsed": bool,
  "controlsLocked": bool, "infoCollapsed": bool, "statusCollapsed": bool,
  "consoleHeight": int, "fileManagerColumns": {...},
  "toolhead": {...}, "whatsNewSeen": ...}` — the model's save payload
  rewrites these WHOLE top-level keys per save. `temperatureChart` is
  read-only here (it migrated into the per-printer record; the
  migration deletes the key once). The UI-state store's `sections`
  key lives as a top-level SIBLING of these: anything nested inside
  it gets erased by the next whole-key save. New fields default via
  `bool(decoded.get(..., False))` and the column config goes through
  `FileManagerPolicy.normalise_columns` (the file manager owns it; the
  model only merges and saves).
  The first shipped format was a flat section map; `_read_state` migrates
  it — recognised ONLY when every value is a bool, so a document that
  lacks `sections` and carries the UI-state store's sibling keys never
  hydrates them as sections. New fields must default with
  `bool(decoded.get(..., False))` and never break legacy reads.
- The FILE is the `StateStore`'s (4.2.0): writes are atomic
  (`.tmp` + `os.replace`, O_NOFOLLOW + 0o600) read-modify-write
  MERGES on every change — foreign keys survive (4.3.0's UI-state
  store consumes the same file). `write(..., delete=(...))` drops
  named keys inside the merge — the chart migration's only job. The
  full-document replace is GONE: it was the sibling rule's single
  exception and silently erased every other consumer's keys. A
  missing file is the first run — silent; genuine failures note once
  per session through the console.
- The model owns its values: slots mutate fields, `_save_state()`,
  then `_publish()`. QML binds to the model properties and calls the
  setter slots — never a local default. The sections map is the
  exception (4.3.0): it persists through the `UiStateStore`, the
  file's second consumer — the model hydrates it but no longer
  writes it.
- Every new property and slot also goes into the surface lists in
  `tests/test_runtime_monitor_composition.py` (the properties string and the slot
  list) and the `_SIGNAL_KEYS` grouping in the model.

### Rehydration order

Restore persisted values into the model eagerly — before their widgets
even exist. A sensor colour saved yesterday must apply to the samples
that arrive today, the console history is just a list, and the
probe-points toggle is a plain bool: all are safe to rehydrate at model
construction. The trap is the reverse direction: pruning, validating or
projecting persisted state against a live set that is still EMPTY
(startup before the first auxiliary reply) silently discards or
misreads what the user saved. The rules: never prune persisted entries
while the live set is empty; never treat "no data yet" as "nothing
configured"; and pin the set-before-arrival scenario with a Qt test
(see `test_chart_config_set_before_history_arrives_still_persists`).
The same rule covers widget INSTANCES created after the model already
holds the value: a freshly instantiated `BedMeshMap` must rehydrate its
`showProbePoints` from the printer property at creation — waiting for a
toggle event left the checkbox on while the freshly opened map drew no
dots (the 3.5.0 probe-points persistence bug).

### QML gotchas

Each of these cost real iterations; the pins and recipes above exist so
they cannot recur silently.

- **Anchors only reach parents and siblings.** `anchors.top:
  <toggle>.bottom` where the toggle lives inside a sibling header row is
  illegal — the engine logs "Cannot anchor to an item that isn't a
  parent or sibling" and *silently drops the anchor*. Anchor to the
  header row instead; `tests/test_monitor_qml_contracts.py` pins the header-row
  anchors. Related: expression reads of anchor lines
  (`y: item.bottom + margin`) evaluate to 0/NaN — only the anchor form
  positions reliably; a probe with the real engine proved both.
- **On direct instantiations, assign — never declare.** The old Loader
  pattern (`property string title: …`) worked because the Loader injects
  its declared properties into the loaded item. On a direct
  `CollapsibleSectionHeader { … }` instantiation the same syntax
  *declares a new local property*, silently leaving the type's own
  property at its default: empty titles, every header reading
  `sectionExpandedMap[""]`. The negative pins (`assertNotIn("property
  string sectionId:", …)`) guard it.
- **Layout spacing belongs on children, not the layout.** A collapsed
  section's `visible: false` content is excluded from the layout, but
  layout-level `spacing` still adds dead space between the remaining
  siblings — the "gap between collapsed sections" bug. Pane content
  columns keep `spacing: 0`; every child carries its own
  `Layout.topMargin`/`bottomMargin`.
- **`Layout.*` is ignored outside Layouts.** A plain `Column` neither
  honours `Layout.alignment` (the camera bar's centring bug) nor
  `Layout.fillWidth`/margins (the status pane's zero-width headers). If
  an item must sit in a plain positioner, position it with anchors.
- `sectionExpandedMap` is a QVariant-wrapped dict; `map[id] !== false`
  is the expanded check, not `=== true`. A missing key means expanded.
- Rotated text spins around the label's centre: to place vertical text
  precisely, wrap it in an `Item` whose width/height swap the label's
  implicitHeight/implicitWidth and centre the label inside it.
- Keep icon slots fixed-size (`visible:` toggles, `width:`/`height:` stay)
  so titles stay aligned even if a theme lacks an icon.
- **Hover stickiness in Flickables.** `containsMouse` can stay true after
  the pane scrolls under a stationary cursor, latching the header tint.
  Drive hover from `onEntered`/`onExited`, clear it in `onPressed` and
  re-check in `onReleased` (see `CollapsibleSectionHeader.qml`).
- **Icon sourcing.** The set of icons Cura's *QML* references
  (`getIcon("…")` in the sources) is a subset: setting categories carry
  icons through the printer definitions (`resources/definitions/
  *.def.json` — e.g. Cooling uses `Fan`), which the QML grep misses.
  Check both before drawing a plugin glyph.
- `tools/check_qml.py` must pass before commit — it catches unbalanced
  braces and stray bare-type declarations that text scanners miss but the
  real QML engine rejects.
- **Component-scoped ids are invisible outside their Component.** The
  mesh detail map's `id: meshDetail` lives inside `Component { id:
  meshContent }`; three outer-scope call sites referenced it and threw
  `ReferenceError` — which also killed the auto-close statement that
  followed the throw. Inner components see outer ids, never the
  reverse; put refresh `Connections` inside the component.
  `tests/test_monitor_qml_contracts.py` pins `meshDetail.refresh()` to exactly one
  in-scope call.
- **Pop-over anchoring is a single consistent offset.** Both pop-overs
  open at `x: cameraArea.x + margin, y: margin` — clear of the
  Information-pane openers, so a second click dismisses without moving
  the mouse (the chosen position).
- **Cursor-following tooltips live OUTSIDE the clipped card.** The
  chart's hover values are a floating, root-scoped `Item` (z above the
  pop-overs) positioned from the chart's cursor point mapped with
  `mapToItem(root, …)`, proxied through properties on the pop-over
  shell. A tooltip is allowed to overflow any boundary; putting the
  readout inside the card made the pop-up stretch past the window
  instead.
- **Never combine `fixedWidthMode: true` with `Layout.fillWidth`** on the
  same button: the two fight every layout pass and sent
  `QQuickGridLayoutBase` into an endless, memory-eating invalidate loop
  that froze pane collapses (the 3.5.0 capture runaway). Likewise never
  bind a pop-over shell's height to its content column's implicit height
  while the content uses `Layout.fillHeight` — the same cycle.
  `tests/test_monitor_qml_contracts.py` pins both.

### QML change discipline (learned the hard way)

- Prefer structural edits with exact anchors read from the file over
  text-scan surgery; brace-scanned edits have broken the monitor QML
  twice (naive check_qml and the unit suites both passed).
- Before ANY scripted text surgery (regex or string replaces over a
  large span), copy the file to `/tmp/mpf` first — or commit — so a
  mangle is always revertible. The 2026-09-11 model mangle ate the
  whole `_publish` function and only the previous package's copy made
  the restore exact.
- Before committing QML changes, load the document on the REAL engine
  (the capture harness's theme/materialise setup) — structural errors
  and unresolved names only surface there. A binding's unqualified
  name does NOT resolve through the visual parent (ReferenceError);
  qualify through ids.
- Check the capture log explicitly (`tools/refresh_screenshots.sh`
  exits 0 AND reports all scenes) before committing; a silent capture
  failure makes CI's screenshot sync fail.
- For animation/layout behaviour, add an engine-level test that
  instantiates the pattern and measures it (see
  `test_sweep_phase_advances_on_the_real_engine`), rather than
  debugging through the full-suite loop.
- Bindings on the ROOT object do not track setProperty-driven changes
  to the root's own properties (engine-proven: the root's `visible`
  stayed frozen while a child's identical binding flipped). Gate with
  an inner item/row instead; children may reference the root's id.
- `tools/check_qml_engine.py` loads every plugin QML document on the
  real engine and fails on component errors and engine diagnostics
  (ReferenceError, dropped bindings, binding loops, TypeError,
  non-existent-property assignments); it runs in the LOCAL lint gates
  and the pre-commit hook only — it is not part of any GitHub
  workflow, and it is an INSTANTIATION smoke test: documents load
  with a null printer and closed pop-overs, so guarded branches and
  Loader-gated content never evaluate (a live-model variant is 4.0.0
  debt). External context contracts
  (manager, actionDialog, OutputDevice) are stubbed there —
  the manager stub covers BOTH the machine-action settings surface and
  the upload-dialog surface (the dialog reads the same `manager`
  context property), the stubs are pyqtProperty-declared (dynamic
  setProperty values are not visible to QML bindings as typed
  properties), and every stub QObject keeps a Python reference for the
  whole run (PyQt6 releases unrooted wrappers and QML then reads null).
  Documents must tolerate standalone instantiation without a parent
  (`parent != null` guards) — the gate creates them that way.
- The monitor's progress bars and sliders are plugin-owned outline
  components (`OutlineProgressBar`, `OutlineSlider`), not the themed
  `ProgressBar`/`Slider`: the themed controls render a black slab in
  the inactive-window palette. Tracks are transparent with a lining
  border and the fill is Cura's brand blue (`primary`, the same accent
  as buttons and slider handles). New bar/slider uses go through the
  outline components; the unit pins forbid bare themed ones. The
  capture harness seeds `virtual_sdcard.progress` so the bars show a
  fill, and asserts accent-blue pixels inside every visible bar and
  slider — a fill that stops rendering fails the screenshot job.
- **The no-reflow rule (the 2026-09-10 ruling):** a control
  never disappears — every state lives in `enabled`, never `visible`
  ("no controls disappear, ever. It's only disablement/enablement").
  Nothing reflows unless the user asked for it (section collapse,
  resize): state-dependent status lines occupy permanent single-line
  slots whose TEXT changes, and reserved space uses opacity, never
  visibility. **Reasoning:** the jog-reflow hazard (the live report,
  2026-09-09) — while hammering a toolhead move, the
  pause/cancel buttons (and other state-gated controls and labels)
  vanished and reappeared as printer state changed, so the nudge
  button UNDER THE POINTER could move mid-click. Incredibly dangerous
  during nudges. Every QML change must therefore keep the geometry
  constant outside user-initiated actions. `test_no_controls_disappear_controls_disable`
  pins the banned `visible:` patterns and the replacement `enabled:`
  bindings; the explicit carve-outs (data-driven section gates —
  fans/LEDs/macros/power sections on machines without them, the
  scheduled-pause list, the temp-chart first-data swap) are listed in
  the test and in `review/DECISIONS.md` round 6 for review.
- **The tooltip rule (the 2026-09-18 ruling):** EVERY tooltip follows
  Cura's placement pattern — a `UM.ToolTip` child of the annotated
  control, positioned BELOW it with the arrow at the control's
  top-centre (`targetPoint: Qt.point(parent.width / 2, 0)`, `x: 0`,
  `y: parent.height + <margin>`), shown on the control's own hover
  (`visible: parent.hovered` for Button-family controls; a
  `HoverHandler` for surfaces without `hovered`, one unique id per
  tooltip per scope). Never the native `tooltip:` property, never a
  `UM.TooltipArea` over a control — a popup that can cover its
  control swallows the click when the pointer crosses it (the live
  find: a reset button's tooltip ate presses, and the native-property
  popups pointed at the wrong control entirely). `test_monitor_qml_contracts`'s
  tooltip-discipline pin fails the leg if either form returns.
  Passive readouts get the same pattern, not an exemption.
- **The Uranium-controls-first rule (the 2026-09-18 ruling):** where
  possible, use Cura's native controls — `UM.CheckBox`, `UM.ToolTip`,
  `Cura.ComboBox`, `Cura.RadioButton` and the rest — over raw Qt
  Quick Controls or bespoke drawn ones. The native controls carry the
  theme (light and dark) for free; a bespoke control forks that
  theming and drifts (the live report: the popover rows' drawn
  checkbox, the tri-state selector, the file-manager select-all and
  row checkboxes, the filter markers and the page-size radios all
  drifted from the native set). Bespoke drawing stays only where no
  native control fits (e.g. the drag handles; the multi-select filter
  rows, which `Cura.ComboBox` cannot express).

### Verifying QML geometry

When a layout claim matters (rotated text, anchors), don't argue with the
code — measure it. A throwaway probe with the real engine settles
positioning in seconds: instantiate the same structure in a
`QQmlComponent` under `QGuiApplication` (offscreen platform), dump the
items' `x/y/width/height` from `Component.onCompleted`, and compute the
rotated visual bounds (`rotation: 90` maps width→down, height→left
around `transformOrigin`). The probes used for the collapsed-title and
anchor diagnoses live in this session's scratch, and the pattern is
reproducible with only PyQt6.

## Comment discipline

Project-owned source, test and build files carry the copyright notice
`Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>` and
an SPDX licence identifier. The project licence is GNU GPLv3, version 3 only
(`GPL-3.0-only`); the full text is in `LICENSE`. Preserve upstream attribution
and licence terms in derived camera modules and vendored fixtures.

Source headers keep a short, newest-first selection of pertinent history entries
with dates and file-specific summaries. They do not include commit hashes or
copied commit subjects; Git remains the complete history.

At the end of **every release cycle**, review every project-owned source header
against the Git history since the preceding release tag (or the recorded cycle
base when no tag exists). **Update each changed file's header with its pertinent
changes before building the final release archives and tagging.** This also
applies when finalizing another candidate without changing the version number.

Use brief, file-specific summaries of meaningful behaviour changes, fixes or
structural changes, with `YYYY-MM-DD` dates from the relevant Git commits and the
release version. Follow renames when finding earlier history. Add new entries
newest first, retain the original provenance, and keep only a short selection of
recent pertinent entries: Git is the complete history. Do not manufacture
entries for unchanged files, pure renames or edits confined to notices. Recheck
late release fixes so their entries are included in the final packaged sources.

Shebangs, encoding declarations and
format directives retain their required positions before the header. Do not add
comments to JSON, binary/generated assets or byte-sensitive G-code fixtures.
Vendored Cura/Uranium files retain their original notices without project headers.

Comments state WHY, briefly:

- One or two lines for the ordinary case; a documented trap may earn
  four or five; nothing earns ten. If a comment is heading that way,
  the explanation belongs in `ARCHITECTURE.md` (the design) or here
  (the lesson), not inline.
- No play-by-play of what the code plainly does, no restating the
  design doc, no quoting people (the ruling: comments speak
  in their own voice).
- The design notes live in `ARCHITECTURE.md` and `ROADMAP.md`; inline
  comments carry only the local why. New code matches its file's
  comment density — the ~20% neighbourhood the plugin settled at is
  the ceiling, not the target.

## Diagnostics

`PreviewMotion` can write a CSV trace of observations and display ticks for
smoothing analysis. It is off by default; set the
`MOONRAKER_FOLLOWER_SMOOTHING_TRACE` environment variable to a file name
(written inside Cura's cache directory, rolling at 512 KB) to enable it on
the next plugin start. Used to diagnose path-end stalls and smoothing
regressions on real printers; not needed in ordinary operation.

The settings' Diagnostics tab drives `LeakProbe`: the main toggle arms a
10-second sampler to `~/moonraker_leak.log` (physical footprint, resident
size, stage, layer and camera gauges each tick, plus QML class diffs and
plugin collection sizes), the Python allocation trace is a separate
heavier opt-in sampled once a minute, and the camera kill-switch stops
the stream for isolation tests. Used for leak hunts and field reports;
not needed in ordinary operation.

**Remove local CAD downloads** in Diagnostics clears the cached STEP reader
and isolated Python helper after any active import has finished. Saved toolhead
models remain available. The next STEP import downloads the runtime again.

## Release gates

Local checks (the hook runs lint/static checks, not the full suite):

    make lint        # compileall, check_qml(.py + engine), qmlformat, ruff,
                     # shellcheck, hadolint, gitleaks on the selected backend
    make run_tests   # intentional full local suite, once per file

CI runs the same checks (the `lint` job) plus the full suite including the
real-Qt tests (PyQt6 6.11.0). Release qualification additionally
builds reproducible archives and verifies source/package byte parity and the
Marketplace layout. Its reusable CI runs the artifact scan despite release mode's
intentionally skipped lint job, then requires the package, scan and full Cura
gate and the native CAD conversion matrix to succeed before publication; a
skipped required check fails qualification.
After those gates, qualification stages
and hashes all optional runtime assets, copies them from `v5.4.0` for later
versions, and binds the plugin and runtime files to the candidate manifest. It
also stages the pinned corresponding-source and notices
companion from `v5.4.0`, verifies that its covered runtime payloads are unchanged,
and requires its exact size and digest before promotion. The archive
stays outside Git. If runtime pins change, audit and pin a new matching companion
in `tools/stage_runtime_companion.py`; never reuse the old bundle merely to pass
the gate. Run `python tools/verify_runtime_release.py vX.Y.Z --require-companion`
before making the draft public. After publication, run it again with
`--require-companion --public-downloads` to hash the direct URLs used by the
plugin. Never publish a release whose companion or selected assets are missing.
Before promoting (or pushing a version tag), run the smoke checks the harness
cannot cover (the full matrix from the panel round, restored after a
transcription drift):

- Real QML rendering on the qualified artifact (not a stale local build).
- Native nozzle/bed-mesh integration in the Preview.
- Cura file-writer compatibility (save/upload paths).
- Multi-printer interaction and large files.
- Chart continuity across preheat / print / pause / target-change.
- Power-area plausibility (heater power bands on the chart).
- Persistence across a Cura restart AND a printer switch (the
  clean-install restart half is automated now — `MODE=firstinstall`,
  TESTING.md §3).
- Multi-hotend / chamber mini-widget selection.
- A dense 25x25 bed mesh crosshair.
- The bed-mesh pop-over open with its probe-points toggle (the one
  pop-over path the capture harness does not exercise).
- Escape-dismiss hand-test on the pop-overs.
- Multi-hour Canvas/CPU sanity while printing.
- One old + one current Cura (the README claims Cura 5.7-5.14.0 /
  SDK 8.7-8.13).
Once the candidate artifacts exist, unpack the curapackage and
grep the shipped QML/Python for the verification markers — no `BISECT`,
no `visible: false` console gate or endstop query,
no `~` backup files — before announcing; a stale local `dist/` build can
look identical to the real artifact by eye.

## Development install loop

On Linux, `make dev_install` (`tools/install_dev.sh`) symlinks this checkout's
`mpf/` into Cura's user plugin directory
(`~/.local/share/cura/<version>/plugins/MoonrakerPrintFollower`), so
edits appear on the next Cura restart — no package download, unzip or
drag. The symlink shadows the packaged copy; `rm` it to go back to the
installed package. QML/plugin changes still need a Cura restart (Python
modules and the QML engine cache), which is the floor the loop can
reach without in-process reload machinery.

A plugin must never self-update at runtime: replacing its own files
while loaded is fragile (file locks, half-written states, no rollback)
and Marketplace rules expect updates to flow through the Marketplace
channel.

Diagnostic traces are per-printer settings in the plugin's
configuration: "Log layer resolution" writes the layer inputs every
5 s to Cura's log; "Log HTTP requests" logs every request. Both off
by default — request FAILURES always log a warning regardless.

### Follower shader maintenance

The release archives include `mpf/resources/shaders/stroke.vert.qsb` and
`stroke.frag.qsb`; Cura users need no compiler or additional dependency.
`make all`, `make build`, and `make package` generate the bundles before
packaging; CI and release artifact builds do the same. Windows package and
snapshot commands also compile them. For shader-only iteration, run
`make generate_shaders` (or supply `QSB=/path/to/qsb`). The development
toolchains install PySide6-Addons 6.10.2, which provides qsb.
On Linux, install `libegl1` before invoking the wheel's qsb executable;
it links the Qt graphics runtime even for offline shader compilation. CI
installs the capture runtime before this build step for that reason.
`tools/build_shaders.py` requests shader-bundle format 64 and embeds GLSL,
HLSL and Metal translations. Format 64 is readable by Qt 6.4 and later;
Cura 5.7 already pins Qt 6.6, so the format covers the supported Cura 5.7 through 5.14.0 range.
The bundles have been exercised on Cura 5.13's Qt 6.6 OpenGL backend;
this is not a claim that every Cura/platform combination was tested locally.
The graphics driver compiles the packaged target shader when first used;
Cura users need neither qsb nor a runtime GLSL-to-QSB compiler.
Commit the GLSL and regenerated bundles together.

### Native UI harness window bounds and macOS capture

Use the shared 1840×900 baseline on a 1920×1080 desktop. Do not restore
1840×1040 in scenario cleanup or native launchers: on the macOS CI host,
that window exceeded the usable desktop and native pixels stayed on an
old Prepare frame while QML and even frameSwapped continued answering.
Repeated comparisons passed recording at 1840×900 and failed at
1840×1040. The apparent resize recovery actually changed the latter to
1840×943 after Cocoa constrained it. At a fitted size, repeated Prepare
model translations, valid sliced Preview layer changes and Monitor
updates all presented without resizing between changes. This reproduces
a size-dependent presentation fault; it does not identify whether macOS,
Qt or Cura owns the underlying bug.

Only macOS uses the additional bounds policy: HarnessDriver fits the
whole frame into the current QScreen.availableGeometry(), subtracting
frameMargins() in Qt logical coordinates. Boot and every scenario verify
the actual content size and frame bounds. The one-second bounds watchdog
preserves deliberate smaller collapse tests, corrects later out-of-bounds
changes and reports repairs/errors. Never lower Cura's actual minimum to
make a test fit. Linux and Windows retain exact requested geometry.

Native macOS screenshots and video are enabled by default; their static
and display/liveness checks must stay judged. HARNESS_CAPTURE=off remains
an explicit diagnostic override with a recorded reason. A responsive QML
tree or internal grab is not proof of current WindowServer pixels. These
software-rendered CI recordings are evidence of the UI, not physical-Mac
GPU performance. See TESTING.md for the capture contract and investigation.

The still-frame check compares each sampled picture with both its predecessor
and the first picture of its candidate static span. Adjacent similarity alone
can chain gradual card/slider motion into a false freeze. Keep the one-level
grey tolerance, 60-second floor, 35% share and driven-input requirement; encoder
dither stays tolerated and genuine frozen recordings still fail.

The toolhead restoration probe must check that the plugin releases both its
override flag and native suppression owner. Normal SimulationView also requires
the native nozzle under the current scene root. Cura's OpenGL compatibility mode
deliberately omits that nozzle; record the mode and ownership diagnostics rather
than requiring a node that Cura itself does not render there.

For a single native scenario diagnosis, dispatch `leg.yml` with its exact
scenario ID as `group` (for example `b12`) and `mode=suite`. This uses the
same runner and assertions as the full group, without running its siblings.

### Shared Cura-log verdict

Native and container UI journeys share `tests/harness/log_gate.py`. Both must
fail on plugin-owned warnings/errors and QML polish or binding loops; missing
logs are a failure, not a clean verdict. Keep this module beside the staged
runner. First-install and migration journeys must retain and check both boots.
Normal pre-telemetry startup is not a warning; optional layer diagnostics own
that debug message. Do not suppress a warning merely to turn a journey green.

The shared harness log gate also checks fault-injection evidence: an exact expected
warning is allowed only after its scenario passes every step, and only for the
declared count. Repeated authentication refusals use the verified scenario's
recorded start/end time instead. Neither allowance exempts unrelated warnings,
errors or critical tracebacks.
