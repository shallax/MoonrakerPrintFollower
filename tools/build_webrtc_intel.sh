#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Build the downstream Intel macOS WebRTC wheel, not an end-user installer.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
output="${1:?usage: build_webrtc_intel.sh /absolute/path/to/output}"
if [[ "$output" != /* || "$output" == "$root" || "$output" == "$root/"* ]]; then
    echo "Place the Intel WebRTC build output outside the checkout." >&2
    exit 1
fi
if [[ "$(uname -s)" != Darwin || "$(uname -m)" != x86_64 ||
      "$(sysctl -in sysctl.proc_translated 2>/dev/null || true)" == 1 ]]; then
    echo "The release wheel must be built and qualified on native Intel macOS." >&2
    exit 1
fi
mkdir -p "$output"
output="$(cd "$output" && pwd -P)"
if [[ "$output" == "$root" || "$output" == "$root/"* ]]; then
    echo "The build output resolves inside the checkout." >&2
    exit 1
fi
work="$(mktemp -d "${TMPDIR:-/tmp}/mpf-intel-webrtc.XXXXXX")"
trap 'rm -rf -- "$work"' EXIT

fetch() {
    local url="$1" digest="$2" file="$3"
    curl --fail --silent --show-error --location --retry 3 \
        --proto '=https' --proto-redir '=https' "$url" --output "$file"
    printf '%s  %s\n' "$digest" "$file" | shasum -a 256 -c
}

setup_python() {
    local version="$1" digest="$2" directory="$3" base
    base=https://github.com/astral-sh/python-build-standalone/releases/download/20261003
    mkdir "$directory"
    fetch "$base/cpython-$version%2B20261003-x86_64-apple-darwin-install_only_stripped.tar.gz" \
        "$digest" "$directory/python.tar.gz"
    tar -xf "$directory/python.tar.gz" -C "$directory"
}

cd "$work"
mkdir sources
setup_python 3.12.15 562c30864ece2cb1d3e0ad66a1acd498611a47e5a10ce81b99158bef1ccbd355 "$work/cp312"
python="$work/cp312/python/bin/python3.12"
fetch https://files.pythonhosted.org/packages/de/41/6cbdcf9142d00fe82836fbb51e503e58088575cf7a0fe1dbff6695bf0840/cryptography-50.0.0.tar.gz \
    eeac2acb5a20ed25e0ad6d1df9891a520b78b404266b6d11778f25d5d691a6c9 sources/cryptography-50.0.0.tar.gz
fetch https://github.com/openssl/openssl/releases/download/openssl-3.5.10/openssl-3.5.10.tar.gz \
    809c73022dfbda5dc7c6c6908cb838d59cbbace61c02f4e6b5cbf0b3c456ca03 sources/openssl-3.5.10.tar.gz

install_rust() {
    local name="$1-1.93.0-x86_64-apple-darwin"
    fetch "https://static.rust-lang.org/dist/$name.tar.xz" "$2" "$name.tar.xz"
    tar -xf "$name.tar.xz"
    sh "$name/install.sh" --prefix="$work/rust" --disable-ldconfig
    mkdir -p "sources/rust-notices/$1"
    find "$name" -maxdepth 1 \( -name 'LICENSE*' -o -name COPYRIGHT \) \
        -exec cp '{}' "sources/rust-notices/$1/" ';'
}
install_rust rustc 594bb293f0a4f444656cf8dec2149fcb979c606260efee9e09bcf8c9c6ed6ae7
install_rust cargo 95a47c5ed797c35419908f04188d8b7de09946e71073c4b72632b16f5b10dfae
install_rust rust-std f112d41c8a31794f0f561d37fe77010ed0b405fa70284a2910891869d8c52418

export PATH="$work/rust/bin:$PATH"
export CARGO_HOME="$work/cargo" CARGO_TARGET_DIR="$work/cargo-target"
export MACOSX_DEPLOYMENT_TARGET=13.0 SOURCE_DATE_EPOCH=1785507813 ZERO_AR_DATE=1
export RUSTFLAGS="-C link-arg=-Wl,-adhoc_codesign --remap-path-prefix=$work=/build"
tar -xf sources/openssl-3.5.10.tar.gz
(
    cd openssl-3.5.10
    ./Configure darwin64-x86_64-cc no-shared no-module -fPIC \
        "-ffile-prefix-map=$work=/build" --prefix=/opt/mpf/webrtc-openssl
    make -j 4 build_libs
    make "DESTDIR=$work" install_dev
)
export OPENSSL_STATIC=1 OPENSSL_DIR="$work/opt/mpf/webrtc-openssl"

cat >sources/build-requirements.txt <<'EOF'
cffi==2.1.1 --hash=sha256:c8c69575568085ba0b1b10c0249d779a214aea6f6522e949a0fc9fb0fcb449d0
maturin==1.16.0 --hash=sha256:2216d731c9324869d3bff72c0c73009bb6e640b3fa7d340174ae70dc874d1d9f --hash=sha256:131fcc17ddb3ccc48aa183d2172ebf994c322b858e1b9694fb8744d783df66f6
pycparser==3.12 --hash=sha256:a076f3f489b39b43ed13563a1dafe42447445bec2e294154ec5c57fcdda4c85e
setuptools==82.0.1 --hash=sha256:a59e362652f08dcd477c78bb6e7bd9d80a7995bc73ce773050228a348ce2e5bb
EOF
"$python" -m venv "$work/build"
"$work/build/bin/python" -m pip --isolated install --require-hashes --only-binary=:all: \
    -r sources/build-requirements.txt
"$work/build/bin/python" -m pip --isolated wheel --no-build-isolation --no-deps --no-cache-dir \
    --config-settings=build-args=--features=pyo3/abi3-py39 --wheel-dir "$output" \
    sources/cryptography-50.0.0.tar.gz
wheel="$output/cryptography-50.0.0-cp39-abi3-macosx_13_0_x86_64.whl"
test -f "$wheel"

setup_python 3.10.22 6baded25bdb3ae5a78d321b40ff6afb3cedc1de04c97c1d6a6a5aa17a8ad029b "$work/cp310"
setup_python 3.11.17 ba62d0fb634c4e347341a4f3e29d7fb0b27920be6326c614d541c316e4da7693 "$work/cp311"
for version in 3.10 3.11 3.12; do
    "$work/cp${version/./}/python/bin/python$version" -m venv "$work/test$version"
    test_python="$work/test$version/bin/python"
    "$test_python" -m pip --isolated install --only-binary=:all: "$wheel" \
        -r "$root/tools/webrtc-test-requirements.txt" PyQt6==6.11.0
    "$test_python" -m pip check
    "$test_python" -W error -c \
        'from cryptography.hazmat.backends.openssl.backend import backend; assert backend.openssl_version_text().startswith("OpenSSL 3.5.10 ")'
    QT_QPA_PLATFORM=offscreen PYTHONDONTWRITEBYTECODE=1 make -C "$root" test_files \
        "PYTHON=$test_python" \
        "FILES=tests.test_webrtc_loopback tests.test_webrtc_runtime tests.test_webrtc_stream"
done

tar -xf sources/cryptography-50.0.0.tar.gz
# Retain the exact source and notices for Rust dependencies linked into the wheel.
cargo vendor --locked --versioned-dirs --manifest-path cryptography-50.0.0/Cargo.toml \
    sources/cargo-vendor >sources/cargo-vendor-config.toml
cp "$root/tools/build_webrtc_intel.sh" sources/
{
    git -C "$root" log -1 --format='Commit: %H'
    xcodebuild -version
    sw_vers
    rustc -vV
    shasum -a 256 "$wheel" | awk '{print "Wheel SHA-256: " $1}'
} >sources/build-provenance.txt
"$python" - "$output" <<'PY'
import gzip
import os
from pathlib import Path
import sys
import tarfile

epoch = int(os.environ["SOURCE_DATE_EPOCH"])


def normalize(entry):
    entry.mtime = epoch
    entry.uid = entry.gid = 0
    entry.uname = entry.gname = ""
    return entry


target = Path(sys.argv[1]) / "webrtc-intel-source-and-notices.tar.gz"
with target.open("wb") as stream, gzip.GzipFile(fileobj=stream, mtime=epoch, filename="") as gz:
    with tarfile.open(fileobj=gz, mode="w") as archive:
        archive.add("sources", arcname=".", filter=normalize)
PY
(cd "$output" && shasum -a 256 "$(basename "$wheel")" webrtc-intel-source-and-notices.tar.gz)
