#!/usr/bin/env bash
# Builds the macOS "Now Playing" helper (mediaremote-adapter, BSD-3-Clause, by ungive) into vendor/mediaremote-adapter.
# Needs the Xcode Command Line Tools (xcode-select --install), git and CMake (brew install cmake).
# The release archive for macOS already contains the built helper; this is for running from a git checkout.
set -euo pipefail

TAG="v0.9.1"
SHA="ca788dc4375c50433e64c7891a8002eda2018a3d"   # pinned commit of $TAG
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WORK="$ROOT/build/mediaremote-adapter"
OUT="$ROOT/vendor/mediaremote-adapter"

[ "$(uname -s)" = "Darwin" ] || { echo "macOS only."; exit 1; }
command -v cmake >/dev/null || { echo "CMake is required: brew install cmake"; exit 1; }

rm -rf "$WORK"
git clone --quiet --depth 1 --branch "$TAG" https://github.com/ungive/mediaremote-adapter.git "$WORK"
got="$(git -C "$WORK" rev-parse HEAD)"
[ "$got" = "$SHA" ] || { echo "Unexpected commit for $TAG: $got (expected $SHA)"; exit 1; }

cmake -S "$WORK" -B "$WORK/build" -DCMAKE_BUILD_TYPE=Release >/dev/null
cmake --build "$WORK/build" --config Release >/dev/null

rm -rf "$OUT"
mkdir -p "$OUT"
cp "$WORK/bin/mediaremote-adapter.pl" "$OUT/"
cp -R "$WORK/build/MediaRemoteAdapter.framework" "$OUT/"
cp "$WORK/build/MediaRemoteAdapterTestClient" "$OUT/"
cp "$WORK/LICENSE" "$OUT/LICENSE.txt"
echo "$TAG ($SHA)" > "$OUT/VERSION.txt"
echo "Built mediaremote-adapter $TAG -> $OUT"
