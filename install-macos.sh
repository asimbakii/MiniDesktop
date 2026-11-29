#!/usr/bin/env bash
# MiniDesktop — macOS installer (per user, no admin rights needed). Usually started through ./install.sh.
#
#   ./install.sh                 install / update and start MiniDesktop
#   ./install.sh --autostart     also start when you log in
#   ./install.sh --yes           don't ask questions (installs Python with Homebrew if needed)
#   ./install.sh --no-launch     don't start MiniDesktop after installing
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PREFIX="$HOME/Library/Application Support/MiniDesktop"
APP="$PREFIX/app"
VENV="$PREFIX/venv"
BUNDLE="$HOME/Applications/MiniDesktop.app"
AGENT="$HOME/Library/LaunchAgents/com.minidesktop.app.plist"
PORT="${MINIDESKTOP_PORT:-8765}"

YES=0; LAUNCH=1; AUTO=0
for a in "$@"; do
  case "$a" in
    --yes|-y) YES=1 ;;
    --no-launch) LAUNCH=0 ;;
    --autostart) AUTO=1 ;;
    --no-system) ;;  # Linux option, ignored on macOS
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    *) echo "Unknown option: $a"; exit 2 ;;
  esac
done

say()  { printf '\033[1;36m[MiniDesktop]\033[0m %s\n' "$*"; }
warn() { printf '\033[1;33m[MiniDesktop]\033[0m %s\n' "$*"; }
ask()  { [ "$YES" = 1 ] && return 0; [ -t 0 ] || return 1; read -r -p "$1 [Y/n] " r; [[ -z "$r" || "$r" =~ ^[Yy] ]]; }

[ "$(uname -s)" = "Darwin" ] || { echo "This installer is for macOS."; exit 1; }

# ---------------------------------------------------------------- 1) Python 3.10+ with tkinter
ok_python() { "$1" - <<'PY' 2>/dev/null
import sys, tkinter, venv  # noqa
sys.exit(0 if sys.version_info >= (3, 10) else 1)
PY
}
PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3 \
         /opt/homebrew/bin/python3 /usr/local/bin/python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3; do
  p="$(command -v "$c" 2>/dev/null || true)"
  [ -n "$p" ] && ok_python "$p" && { PY="$p"; break; }
done
if [ -z "$PY" ]; then
  if command -v brew >/dev/null && ask "Python 3.12 with Tk is needed. Install it with Homebrew (brew install python@3.12 python-tk@3.12)?"; then
    brew install python@3.12 python-tk@3.12
    PY="$(brew --prefix python@3.12)/bin/python3.12"
    ok_python "$PY" || { echo "Python from Homebrew can't load tkinter."; exit 1; }
  else
    echo "MiniDesktop needs Python 3.10 or newer with Tk."
    echo "Install it from https://www.python.org/downloads/macos/ (includes Tk) or with: brew install python@3.12 python-tk@3.12"
    exit 1
  fi
fi
say "Using $("$PY" -c 'import sys; print(sys.version.split()[0])') ($PY)"

# ---------------------------------------------------------------- 2) stop a running copy
if curl -fsS -m 2 -X POST -H 'Content-Type: application/json' -d '{}' "http://127.0.0.1:$PORT/api/admin/shutdown" >/dev/null 2>&1; then
  say "Stopped the running MiniDesktop server."
  sleep 2
fi
pkill -f "$APP/app/launcher.py" 2>/dev/null || true

# ---------------------------------------------------------------- 3) Now Playing helper (MediaRemote)
if [ ! -f "$SRC/vendor/mediaremote-adapter/mediaremote-adapter.pl" ]; then
  if command -v cmake >/dev/null && xcode-select -p >/dev/null 2>&1; then
    say "Building the Now Playing helper…"
    bash "$SRC/tools/build-mediaremote-adapter.sh" || warn "Building the helper failed."
  fi
fi
[ -f "$SRC/vendor/mediaremote-adapter/mediaremote-adapter.pl" ] || \
  warn "No Now Playing helper: media control works only with Spotify and Music (AppleScript). Use the macOS release archive, or install CMake + Xcode tools and run tools/build-mediaremote-adapter.sh."

# ---------------------------------------------------------------- 4) copy files
say "Installing to $APP"
mkdir -p "$PREFIX"
rm -rf "$APP"
mkdir -p "$APP"
cp -R "$SRC/app" "$SRC/server" "$SRC/web" "$SRC/plugins" "$SRC/tools" "$APP/"
[ -d "$SRC/vendor" ] && cp -R "$SRC/vendor" "$APP/"
cp "$SRC/requirements.txt" "$SRC/VERSION" "$SRC/LICENSE" "$APP/" 2>/dev/null || true
if [ -x "$SRC/bridge/dcbridge" ] || [ -x "$SRC/bridge/build/dcbridge" ]; then
  mkdir -p "$APP/bridge"
  cp "$SRC/bridge/dcbridge" "$SRC/bridge/"*.dylib "$APP/bridge/" 2>/dev/null || cp "$SRC/bridge/build/dcbridge" "$SRC/bridge/build/"*.dylib "$APP/bridge/" 2>/dev/null || true
fi
# Files from a browser download carry the quarantine flag, which stops perl from loading the helper
xattr -dr com.apple.quarantine "$APP" 2>/dev/null || true

# ---------------------------------------------------------------- 5) Python environment
say "Creating Python environment (this can take a minute)…"
if [ -x "$VENV/bin/python" ] && ! ok_python "$VENV/bin/python"; then rm -rf "$VENV"; fi
[ -x "$VENV/bin/python" ] || "$PY" -m venv "$VENV"
"$VENV/bin/python" -m pip install -q --disable-pip-version-check --upgrade pip
"$VENV/bin/python" -m pip install -q --disable-pip-version-check -r "$APP/requirements.txt"

# ---------------------------------------------------------------- 6) app bundle (Launchpad / Spotlight / Dock)
say "Creating $BUNDLE"
rm -rf "$BUNDLE"
mkdir -p "$BUNDLE/Contents/MacOS" "$BUNDLE/Contents/Resources"
cat > "$BUNDLE/Contents/MacOS/MiniDesktop" <<EOF
#!/bin/bash
exec "$VENV/bin/python" "$APP/app/launcher.py" "\$@"
EOF
chmod +x "$BUNDLE/Contents/MacOS/MiniDesktop"
VERSION="$(cat "$APP/VERSION" 2>/dev/null || echo 1.0)"
cat > "$BUNDLE/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>MiniDesktop</string>
  <key>CFBundleDisplayName</key><string>MiniDesktop</string>
  <key>CFBundleIdentifier</key><string>com.minidesktop.app</string>
  <key>CFBundleExecutable</key><string>MiniDesktop</string>
  <key>CFBundleIconFile</key><string>MiniDesktop</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>$VERSION</string>
  <key>CFBundleVersion</key><string>$VERSION</string>
  <key>LSMinimumSystemVersion</key><string>11.0</string>
  <key>NSHighResolutionCapable</key><true/>
  <key>NSAppleEventsUsageDescription</key><string>MiniDesktop controls music apps and sends keyboard shortcuts for your tablet buttons.</string>
</dict></plist>
EOF
ICONSET="$(mktemp -d)/MiniDesktop.iconset"
mkdir -p "$ICONSET"
for s in 16 32 128 256 512; do
  sips -z $s $s "$APP/web/icon-512.png" --out "$ICONSET/icon_${s}x${s}.png" >/dev/null 2>&1 || true
  d=$((s * 2)); [ $d -le 512 ] && sips -z $d $d "$APP/web/icon-512.png" --out "$ICONSET/icon_${s}x${s}@2x.png" >/dev/null 2>&1 || true
done
iconutil -c icns "$ICONSET" -o "$BUNDLE/Contents/Resources/MiniDesktop.icns" 2>/dev/null || warn "Could not create the app icon."
touch "$BUNDLE"

# ---------------------------------------------------------------- 7) start at login
if [ "$AUTO" = 1 ]; then
  mkdir -p "$(dirname "$AGENT")"
  cat > "$AGENT" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.minidesktop.app</string>
  <key>ProgramArguments</key><array><string>$VENV/bin/python</string><string>$APP/app/launcher.py</string><string>--tray</string></array>
  <key>RunAtLoad</key><true/><key>ProcessType</key><string>Interactive</string>
</dict></plist>
EOF
  say "MiniDesktop will start when you log in."
fi

say "Installed MiniDesktop $VERSION."
warn "When macOS asks whether Python may accept incoming network connections, click Allow — the tablet connects on port $PORT."
warn "For tablet buttons that send keyboard shortcuts: System Settings → Privacy & Security → Accessibility → allow MiniDesktop."

if [ "$LAUNCH" = 1 ]; then
  say "Starting MiniDesktop…"
  open "$BUNDLE"
fi
