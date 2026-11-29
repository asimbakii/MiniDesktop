# Changelog

## [1.4.0] - 2026-11-29
### Added
- **macOS support**: Now Playing of any app via MediaRemote (open-source mediaremote-adapter through `/usr/bin/perl`,
  works on macOS 15.4+), AppleScript fallback for Spotify and Music, main volume, clipboard (password managers skipped),
  keyboard shortcuts through System Events, power menu, Dock app with LaunchAgent autostart.
- `install.sh` / `uninstall.sh` on macOS (app bundle in `~/Applications`) and a macOS release archive with the prebuilt helper.
- CI on macOS: helper self-test, media, volume, clipboard, server with plugins, installer, control app.
- Shortcut names `cmd` / `command` / `option`.

## [1.3.0] - 2026-11-29
### Added
- **Notifications** window (Windows 11 notification center look): all PC notifications grouped by app with icons;
  dismissing on the tablet removes them from the PC. Options: hide message text, exclude apps. Linux: D-Bus notifications.
- **Calendar** window: Google Calendar / Outlook / any `.ics` feed, recurring events, agenda by day, countdown to the next meeting.
- **Focus** window: Pomodoro timer (focus, short and long breaks, today's total) running on the PC for all tablets.
- **Home Assistant** window: lights with brightness, switches, scenes, scripts, climate, covers, locks, sensors.
- Plugin API: taskbar badges (`state.badge`) and provider assets (`api.assetUrl`).
- The default Normal layout gets a third page with Calendar, Focus and Notifications.

## [1.2.0] - 2026-11-29
### Added
- **Layout editor** on the tablet (Start → Edit layout): drag, resize, add and remove windows on a 12 × 8 grid, per mode,
  with up to 6 pages (taskbar dots or swipe). Any window can be used in any mode. Layouts are stored on the PC.
- **Buttons** window (Stream Deck-style) with multi-action macros: shortcuts, open app/file/URL, commands, media, volume,
  Discord, mode, paste text, power, wait. Edited in the admin panel; default buttons included.
- **Appearance**: accent color, wallpapers (presets or your own image), size, spacing and corners.
- **Plugins**: add windows with a folder (`manifest.json`, `widget.js`, optional Python `provider.py`); settings in the admin
  panel; bundled **Notes** plugin; [plugin guide](docs/PLUGINS.md).
- More keys for shortcuts: Esc, Tab, Enter, Backspace, arrows, Print Screen, media and volume keys.

### Changed
- The taskbar mini player, Discord mic button and unread badge appear whenever those windows aren't on screen (not only in
  Developer mode). Developer data (git, processes, clipboard) is collected only while one of those windows is in the layout.
- The tablet always revalidates its files, so it picks up a new version right after an update.

## [1.1.0] - 2026-11-24
### Added
- **Linux support** (X11 and Wayland): MPRIS media control, PulseAudio/PipeWire mixer, clipboard (wl-clipboard/xclip),
  Discord keybinds (xdotool/ydotool/wtype), systemd power menu, Steam/Proton/Heroic/Lutris game detection, kernel CPU temperature,
  Discord IPC for native/Flatpak/Snap installs, tray app with XDG autostart.
- `install.sh` / `uninstall.sh` (per-user, installs missing packages on apt/dnf/pacman/zypper) and a Linux release archive.
- CI on every push: Linux smoke test against a real MPRIS player, PulseAudio and X11 (Python 3.10 and 3.12), Windows import check.

### Fixed
- GitHub showed the license as "Other"; LICENSE is now the plain MIT text.

## [1.0.1] - 2026-11-24
### Added
- **English user interface** for the tablet, admin panel, tray app and server messages, with automatic selection from the Windows display language and a *Language / Dil* switch in the admin panel.
- iPad (iPadOS) and HarmonyOS: device names when pairing, home-screen (web app) support, platform instructions in the admin panel.
- English README with screenshots, social preview, contributing guide, issue templates.

### Changed
- English file names: `build.bat`, `bridge/build-bridge.bat`, `bridge/sdk/PUT_SDK_HERE.txt`; Claude Code settings backup is now `settings.json.minidesktop-backup`.

### Fixed
- When Discord was closed, the Discord connection reported a generic error instead of "Discord is not running".
- The Unix time tool in Developer mode could fail to show its result.

## [1.0.0] - 2026-11-23
First public release.
- Tablet web app: media player, Discord, performance gauges, volume mixer, weather, lock screen.
- Modes: Normal, Developer (Claude Code, git/GitHub, commands, ports & processes, clipboard, dev tools), Game (auto-detect), Night.
- Discord: Social SDK bridge (friends, unread DMs), keybind mode and full RPC control.
- Windows tray app with QR pairing, firewall check, start with Windows; per-user installer.
