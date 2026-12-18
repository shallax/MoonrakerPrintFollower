# Copyright 2026 Thomas Pedley <moonrakerprintfollower@maintain.contact>
# SPDX-License-Identifier: GPL-3.0-only
# Licensed under GNU GPLv3 (version 3 only); see LICENSE.
#
# Selected Git history (newest first; oldest and latest two content changes):
# 2026-12-18 — 6.0.2: Install the WebRTC test stack for local coverage.
# 2026-12-18 — 6.0.2: Refresh available Ubuntu wget and Mesa package pins.
# 2026-10-12 Match capture X11 development pin to Ubuntu security runtime
# 2026-10-06 Add custom toolheads and lighting for v5.2.0
# 2026-09-08 Development tooling: pinned container, quality gates and the Makefile

# Reproducible development/test environment for MoonrakerPrintFollower.
#
# The image carries the toolchain only; the repository is mounted at
# run time, so builds stay fast and iterate on the live checkout:
#
#   docker build -t moonraker-print-follower-dev .
#   docker run --rm -v "$PWD":/work moonraker-print-follower-dev
#
# The default command runs every gate exactly as the CI lint and test
# jobs do (compile, QML structure, qmlformat, ruff, unit tests with the
# real Qt runtime). Override CMD to run a subset, e.g.:
#
#   docker run --rm -v "$PWD":/work moonraker-print-follower-dev \
#       sh -c "python3 -m unittest discover -s tests -p 'test_*.py'"
FROM ubuntu:26.04

# Exact versions from the ubuntu:26.04 archive (bump together when the
# base image moves).
RUN apt-get update && apt-get install -y --no-install-recommends \
        git=1:2.53.0-1ubuntu1 \
        python3=3.14.3-0ubuntu2 \
        python3-pip=25.1.1+dfsg-1ubuntu2 \
        python3-venv=3.14.3-0ubuntu2 \
        wget=1.25.0-2ubuntu4.5 \
        fonts-dejavu-core=2.37-8build1 \
        libegl1=1.7.0-3 \
        libgl1=1.7.0-3 \
        libegl-mesa0=26.2.4-1ubuntu1~26.04.1 \
        libgl1-mesa-dri=26.2.4-1ubuntu1~26.04.1 \
        libxkbcommon0=1.13.1-1 \
        qt6-declarative-dev-tools=6.10.2+dfsg-3 \
        shellcheck=0.11.0-2 \
    && rm -rf /var/lib/apt/lists/* \
    && case "$(uname -m)" in aarch64) lint_arch=arm64; leaks_arch=arm64 ;; *) lint_arch=x86_64; leaks_arch=x64 ;; esac \
    && wget -qO /usr/local/bin/hadolint \
        "https://github.com/hadolint/hadolint/releases/download/v2.12.0/hadolint-Linux-${lint_arch}" \
    && chmod +x /usr/local/bin/hadolint \
    && wget -qO /tmp/gitleaks.tar.gz \
        "https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_${leaks_arch}.tar.gz" \
    && tar -xzf /tmp/gitleaks.tar.gz -C /usr/local/bin gitleaks \
    && rm /tmp/gitleaks.tar.gz

RUN python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir PyQt6==6.11.0 PyQt6-Qt6==6.11.2 PySide6-Addons==6.10.2 ruff==0.16.6 coverage numpy

# These capture-only extensions currently build from source on Python 3.14.
RUN apt-get update && apt-get install -y --no-install-recommends \
        g++=4:15.2.0-5ubuntu1 \
        libx11-dev=2:1.8.13-1ubuntu0.1 \
        python3-dev=3.14.3-0ubuntu2 \
    && rm -rf /var/lib/apt/lists/* \
    && /opt/venv/bin/pip install --no-cache-dir moderngl==5.12.0 glcontext==3.0.0

ENV PATH="/opt/venv/bin:$PATH" \
    QT_QPA_PLATFORM=offscreen

# The bind-mounted checkout is owned by the host user; teach git to
# trust it system-wide (the container usually runs as --user
# "$(id -u):$(id -g)", so a root-home global config would not apply).
RUN git config --system --add safe.directory /work

WORKDIR /work

# The wrapper uses the format-to-stdout diff path (equivalent behaviour
# across Qt versions). The binary installs outside PATH
# (/usr/lib/qt6/bin); the symlink keeps plain `qmlformat` invocations
# working for editors and quick iteration (by request).
COPY tools/check_qml_format.sh /usr/local/bin/check_qml_format
RUN chmod +x /usr/local/bin/check_qml_format \
    && ln -s /usr/lib/qt6/bin/qmlformat /usr/local/bin/qmlformat

COPY tools/webrtc-test-requirements.txt /tmp/webrtc-test-requirements.txt
RUN pip install --no-cache-dir -r /tmp/webrtc-test-requirements.txt \
    && rm /tmp/webrtc-test-requirements.txt

CMD ["sh", "-c", "python3 -m compileall -q mpf tools tests \
    && python3 tools/build_shaders.py \
    && python3 tools/check_qml.py mpf \
    && check_qml_format mpf \
    && ruff check mpf tools tests \
    && shellcheck tools/*.sh \
    && hadolint Dockerfile \
    && gitleaks detect --no-git --no-banner --redact \
    && coverage run -m unittest discover -s tests -p 'test_*.py' \
    && coverage report --include='mpf/*' --fail-under=80 \
    && sh tools/run_captures.sh dist/screenshots"]
