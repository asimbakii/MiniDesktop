<div align="center">

<img src="web/icon-192.png" width="96" alt="MiniDesktop logo">

<h1>MiniDesktop</h1>

<p><b>Turn any tablet into a second, touch-friendly mini desktop for your Windows, Linux or Mac.</b><br>
Media controls · Discord friends &amp; mic · live CPU/GPU stats · Claude Code &amp; developer dashboard · game mode</p>

<p>
  <a href="https://github.com/asimbakii/MiniDesktop/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/asimbakii/MiniDesktop?label=download&amp;color=4cc2ff"></a>
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/github/license/asimbakii/MiniDesktop?color=6ccb5f"></a>
  <a href="https://github.com/asimbakii/MiniDesktop/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/asimbakii/MiniDesktop/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="PC: Windows, Linux and macOS" src="https://img.shields.io/badge/PC-Windows%20%7C%20Linux%20%7C%20macOS-0078d4">
  <img alt="Tablets: Android, iPad, HarmonyOS" src="https://img.shields.io/badge/tablet-Android%20%7C%20iPad%20%7C%20HarmonyOS-8b5cf6">
  <a href="https://github.com/asimbakii/MiniDesktop/stargazers"><img alt="GitHub stars" src="https://img.shields.io/github/stars/asimbakii/MiniDesktop?style=social"></a>
</p>

<p>
  <a href="#-download--install"><b>Download</b></a> ·
  <a href="#-features">Features</a> ·
  <a href="#-screenshots">Screenshots</a> ·
  <a href="#-compatible-tablets">Compatible tablets</a> ·
  <a href="#-how-it-works">How it works</a> ·
  <a href="#-build-from-source">Build</a> ·
  <a href="docs/README.tr.md">Türkçe</a>
</p>

<img src="docs/screenshots/normal-mode.jpg" alt="MiniDesktop running on a tablet: YouTube Music player, Discord friends and voice channel, CPU/GPU/RAM gauges and a Windows volume mixer" width="100%">

</div>

<br>

> **What is MiniDesktop?** A free, open-source **second screen / control panel** for Windows, Linux and macOS. Install it on your PC, scan a QR code with your tablet, and your tablet becomes a dashboard that looks like a tiny Windows desktop: a YouTube Music / Spotify player, Discord, Task Manager-style performance gauges, a per-app volume mixer and, for developers, a live **Claude Code**, git and terminal dashboard. Think of it as a **Stream Deck alternative** that uses the tablet you already own. No app store, no account, no cloud: everything stays on your home network.

<br>

<table>
<tr>
<td width="33%" valign="top">

### 🎵 Media
Control **any** Windows player (YouTube Music in Chrome, Spotify, VLC, browsers…): album art, seekable progress bar, play/pause/next, and per-app volume.

</td>
<td width="33%" valign="top">

### 💬 Discord
Your **friends list with online status**, **unread DM badges**, voice channel members (who is speaking), and big **mute / deafen** buttons.

</td>
<td width="33%" valign="top">

### 📊 Performance
Task Manager-style **CPU, GPU, RAM and network** gauges with temperatures, VRAM and power draw (NVIDIA via NVML).

</td>
</tr>
<tr>
<td valign="top">

### 👩‍💻 Developer mode
**Claude Code** session status, **git &amp; GitHub** (branches, PRs, CI), one-tap **command buttons** with live output, ports &amp; processes, clipboard and dev tools.

</td>
<td valign="top">

### 🎮 Game mode
Switches automatically when a game starts (Steam, Epic, Riot, Xbox, EA, Ubisoft, GOG): large GPU/CPU gauges, Discord voice and the mixer.

</td>
<td valign="top">

### 🌙 Night &amp; lock screen
A Windows-style **lock screen** with clock, weather and now playing; a dimmed red **night mode**, burn-in protection and a minimal **power menu**.

</td>
</tr>
<tr>
<td valign="top">

### 🧩 Your layout
**Drag, resize, add and remove** windows right on the tablet, per mode, across **several pages** (swipe between them). Any window works in any mode.

</td>
<td valign="top">

### 🎛️ Buttons
A **Stream Deck-style** panel: shortcuts, apps, URLs, commands, media, mode switches and multi-step **macros** — defined on the PC, pressed on the tablet.

</td>
<td valign="top">

### 🎨 Themes &amp; plugins
Accent color, wallpapers (or your own image), size, spacing and corners. Add new windows with **plugins** — a folder with a bit of JS and optional Python.

</td>
</tr>
<tr>
<td valign="top">

### 🔔 Notifications
Every PC notification (WhatsApp, Teams, Slack, Outlook…) on the tablet, grouped by app. **Dismiss it there, it's gone on the PC.**

</td>
<td valign="top">

### 📅 Calendar &amp; focus
Your **Google / Outlook / .ics** agenda with a countdown to the next meeting, and a **Pomodoro** timer shared by all tablets.

</td>
<td valign="top">

### 🏠 Home Assistant
Lights, switches, scenes, climate and sensors as **touch tiles** — your desk lamp is one tap away.

</td>
</tr>
</table>

---

## ⬇️ Download &amp; install

### Windows 10 / 11

<table>
<tr><td>

1. Download **[MiniDesktop-Setup.exe](https://github.com/asimbakii/MiniDesktop/releases/latest)** and run it. No admin rights and **no Python** needed (per-user install).
2. The **MiniDesktop** window opens and starts the server. If it shows *"Windows Firewall is blocking the tablet"*, click **Allow** (it opens only TCP port `8765`, only for MiniDesktop).
3. On your tablet, **scan the QR code** shown in the window (same Wi-Fi network). That's it — the tablet is paired.
4. Optional: open the **admin panel** (button in the window) to connect Discord, set your city for weather and configure developer mode.

</td></tr>
</table>

> [!NOTE]
> The installer is not code-signed yet, so Windows SmartScreen may warn you: click **More info → Run anyway**.

🌍 **Languages:** English and Turkish. MiniDesktop follows your Windows display language automatically; change it any time in the admin panel (*Language / Dil*). The tablet, admin panel and tray app switch together. [Add your language](CONTRIBUTING.md#adding-a-language) — it is a single dictionary per component.

The window closes / minimizes to the **system tray** (hidden icons) and keeps running. Right-click the tray icon to open the admin panel, copy the tablet address, stop/start the server or quit. *Start with Windows* is a checkbox in the window and in the installer.

### Linux

```bash
curl -L https://github.com/asimbakii/MiniDesktop/releases/latest/download/MiniDesktop-linux.tar.gz | tar xz
cd MiniDesktop && ./install.sh            # add --autostart to start with your session
```

`install.sh` installs per user into `~/.local/share/minidesktop` (no root for MiniDesktop itself), offers to install the few missing system packages (apt, dnf, pacman, zypper), adds **MiniDesktop** to your app menu and a `minidesktop` command, and starts it. Remove it with `./uninstall.sh`.

<details>
<summary><b>Linux details</b> — what is used and what to know</summary>

| Feature | On Linux |
|---|---|
| Media player | **MPRIS** (D-Bus): Spotify, Chrome/Chromium/Firefox (YouTube Music), VLC, Rhythmbox, Elisa… |
| Volume mixer | **PulseAudio / PipeWire** (`pipewire-pulse`) — master and per-app volume |
| Performance | psutil + NVML; CPU temperature from kernel sensors (`k10temp`, `coretemp`) |
| Clipboard | `wl-clipboard` (Wayland) or `xclip` / `xsel` (X11); KeePassXC/KDE password entries are skipped |
| Discord mute/deafen | Keybind mode via `xdotool` (X11), `ydotool` or `wtype` (Wayland). Discord's global keybinds work on X11 / XWayland. Full control (RPC) works on any session. |
| Discord friends &amp; DMs | Needs the Social SDK bridge. The Linux package doesn't include it yet: build it with `bridge/build-bridge.sh` (see *Build from source*). |
| Power menu | `loginctl lock-session`, `systemctl suspend / reboot / poweroff` |
| Game mode | Steam (native + **Proton**), Heroic, Lutris, itch |
| Tray icon | AppIndicator (KDE, XFCE, Cinnamon, …). **GNOME** needs the *AppIndicator and KStatusNotifierItem Support* extension. |
| Firewall | If `ufw` / `firewalld` is active: `sudo ufw allow 8765/tcp` (the installer tells you) |

Every push is tested on Ubuntu (Python 3.10 and 3.12) against a real MPRIS player, PulseAudio, X11 (Xvfb), the server and the tray app — see the [CI workflow](.github/workflows/ci.yml).
</details>

### macOS

```bash
curl -L https://github.com/asimbakii/MiniDesktop/releases/latest/download/MiniDesktop-macos.tar.gz | tar xz
cd MiniDesktop && ./install.sh            # add --autostart to start when you log in
```

Needs **Python 3.10+ with Tk** — from [python.org](https://www.python.org/downloads/macos/), or the installer offers `brew install python@3.12 python-tk@3.12`. It installs per user (no admin rights), creates **MiniDesktop.app** in `~/Applications` and starts it. Remove it with `./uninstall.sh`.

<details>
<summary><b>macOS details</b> — what works and what to allow</summary>

| Feature | On macOS |
|---|---|
| Media player | **Now Playing** of any app (Spotify, Music, Chrome / Safari / Firefox with YouTube Music, Podcasts, VLC…) with artwork, seek and next/previous. Since macOS 15.4 Apple only gives this to its own programs; MiniDesktop uses the open-source [mediaremote-adapter](https://github.com/ungive/mediaremote-adapter) (it runs through Apple's `/usr/bin/perl`). If a future macOS update blocks it, MiniDesktop falls back to Spotify and Music via AppleScript. |
| Volume mixer | Main volume and mute. macOS has no per-app volume API. |
| Notifications window | Not available — macOS doesn't let other apps read notifications. |
| Buttons / Discord keybinds | Keyboard shortcuts are sent through *System Events*: allow MiniDesktop in **System Settings → Privacy & Security → Accessibility**. Use `cmd`, `option`, `ctrl`, `shift` in shortcuts. |
| Performance | CPU, RAM and network. CPU temperature and GPU load need admin rights on macOS and aren't shown. |
| Power menu | Lock (display sleep), sleep, restart, shut down. |
| Window | MiniDesktop lives in the **Dock**: closing the window keeps it running; click the Dock icon to bring it back. |
| Firewall | When macOS asks whether Python may accept incoming connections, click **Allow**. |

Every push is tested on a GitHub macOS machine: the MediaRemote helper's self-test, media, volume, clipboard, the server with plugins, the installer and the control app.
</details>

---

## 📱 Compatible tablets

The tablet side is a **web app** served by your PC, so there is nothing to install from an app store. Any tablet (or phone, or second laptop) with a modern browser on the same network works:

<table>
<tr><th>Platform</th><th>Browser</th><th>Add to home screen / full screen</th></tr>
<tr><td><b>Android</b> tablets (Samsung, Lenovo, Xiaomi…)</td><td>Chrome, Edge, Samsung Internet</td><td>Menu → <i>Add to Home screen</i>. For true full-screen and keep-screen-on, enable <code>chrome://flags/#unsafely-treat-insecure-origin-as-secure</code> for your PC's address (the admin panel shows the exact value), then <i>Install app</i>.</td></tr>
<tr><td><b>iPad</b> (iPadOS)</td><td>Safari</td><td>Share → <i>Add to Home Screen</i>. It opens without browser bars. Set <i>Auto-Lock → Never</i> while charging to keep the screen on.</td></tr>
<tr><td><b>HarmonyOS</b> tablets (Huawei MatePad…)</td><td>Huawei Browser / any Chromium browser</td><td>Browser menu → <i>Add to home screen</i>; increase the screen timeout.</td></tr>
<tr><td>Anything else</td><td>Any modern browser</td><td>Open <code>http://&lt;your-PC-IP&gt;:8765</code> and tap the full-screen button in the taskbar.</td></tr>
</table>

Portrait and landscape are both supported; the layout stacks into a single column in portrait.

---

## 🖼️ Screenshots

<table>
<tr>
<td width="50%"><img src="docs/screenshots/developer-mode.jpg" alt="Developer mode: Claude Code sessions waiting for permission, VS Code-style source control with CI status and pull requests, terminal command output, ports and processes, clipboard history and dev tools"><p align="center"><b>Developer mode</b> — Claude Code, git &amp; GitHub, commands, ports, clipboard, dev tools</p></td>
<td width="50%"><img src="docs/screenshots/game-mode.jpg" alt="Game mode: large CPU, GPU, RAM and network gauges with the detected game name, Discord voice channel and volume mixer"><p align="center"><b>Game mode</b> — switches automatically when a game starts</p></td>
</tr>
<tr>
<td width="50%"><img src="docs/screenshots/start-menu.jpg" alt="Windows 11 style start menu on the tablet to switch between Normal, Developer, Game and Night modes, with a power menu"><p align="center"><b>Start menu</b> — switch modes, auto rules, power menu</p></td>
<td width="50%"><img src="docs/screenshots/lock-screen.jpg" alt="Lock screen with a large clock, date, weather and now playing card over a blurred album art background"><p align="center"><b>Lock screen</b> — clock, weather and now playing</p></td>
</tr>
</table>

<sub>Screenshots use demo data.</sub>

---

## ✨ Features

<details open>
<summary><b>Normal mode</b> — music, Discord, performance, volume mixer</summary>

- **Media player** that mimics YouTube Music (or Spotify when Spotify is playing): album art, title/artist, seekable progress, play/pause/previous/next and the player app's own volume. Works with any app that shows up in Windows' media overlay (Windows `GlobalSystemMediaTransportControls`).
- **Discord panel** styled like Discord: friends with online / idle / do-not-disturb status, unread DM counters, current voice channel with speaking indicators, mute / deafen / disconnect.
- **Performance** gauges: CPU load &amp; temperature, GPU load / temperature / VRAM / power (NVIDIA), RAM, network throughput.
- **Volume mixer** styled like Windows 11: master volume and every app separately.
- **Taskbar** with weather (Open-Meteo, no API key), clock, full-screen button and a Windows 11-style weather flyout with a 4-day forecast.
- **English and Turkish UI**, chosen automatically from your Windows language (switch in the admin panel).
</details>

<details>
<summary><b>Developer mode</b> — a dashboard for programmers</summary>

| Window | What it shows |
|---|---|
| **Claude Code** (Windows Terminal look) | Every Claude Code session with its project, state (*working*, *waiting for permission*, *waiting for your answer*, *done*), the current tool call and your last prompt. Permission requests are highlighted so you never miss them. |
| **Source Control** (VS Code look) | Watched repos: branch, ahead/behind, staged / modified / untracked counts, last commit, **GitHub Actions** status, PRs waiting for your review and your open PRs (via `gh`). Tap a repo to open it in VS Code. |
| **Commands** (terminal tabs) | One-tap buttons for commands you define (`npm run dev`, tests, `docker compose up`…) with live output, exit code and stop. |
| **Resource Monitor** | Listening ports (dev servers highlighted) and the processes using the most CPU/RAM; open a port in the PC's browser or end a process (with confirmation). |
| **Clipboard** (Win+V look) | Recent PC clipboard items, saved snippets, and a box to send text from the tablet to the PC clipboard. Password-manager content is skipped and token-like text is masked. |
| **Dev tools** | UUID generator, Unix timestamp converter, JWT decoder, Base64 and URL encode/decode — with *copy to PC* buttons. |

Whenever the music or Discord window isn't on screen, a mini player, the Discord mic button and the unread badge appear in the taskbar.
</details>

<details>
<summary><b>Game mode, Night mode, lock screen and power menu</b></summary>

- **Game mode** turns on automatically when a game is detected and returns to the previous mode when it closes (can be disabled).
- **Night mode** dims the screen and shows a dim red clock after one minute; it can turn on automatically during set hours.
- **Lock screen** after a few idle minutes (configurable), with burn-in protection.
- **Power menu**: lock, sleep, restart, shut down — each needs two taps.
</details>

<details>
<summary><b>Apps</b> — notifications, calendar, focus timer, Home Assistant</summary>

| Window | What it does |
|---|---|
| 🔔 **Notifications** (Windows 11 notification center look) | Every notification from your PC — WhatsApp, Teams, Slack, Outlook, … — grouped by app with icons. Dismiss one on the tablet and it disappears from the PC too. Option to hide message text and to exclude apps. Linux: notifications sent to your desktop's notification daemon. |
| 📅 **Calendar** (Outlook agenda look) | Upcoming events from Google Calendar, Outlook or any `.ics` feed (recurring events included), with a countdown to the next meeting. The feed address stays on the PC. |
| ⏳ **Focus** (Pomodoro) | Focus sessions with short and long breaks and today's total. The timer runs on the PC, so every tablet shows the same countdown. |
| 🏠 **Home Assistant** | Lights (with brightness), switches, scenes, scripts, climate, covers, locks and sensors as tiles. The access token stays on the PC. |

When a window isn't on screen, its count shows up in the taskbar (unread notifications, a meeting starting soon, the running timer). All four are bundled plugins: configure them in the admin panel → *Plugins*.
</details>

<details>
<summary><b>Customization</b> — layout editor, buttons, themes, plugins</summary>

- **Layout editor** (Start → *Edit layout*): every mode is a 12 × 8 grid with up to 6 pages. Drag windows, resize them from the corner, remove them or add any window — including developer windows in Normal mode, or the Buttons panel in Game mode. Pages are switched with the dots in the taskbar or by swiping a title bar. The layout is stored on the PC, so every tablet gets it; on a phone or in portrait the windows simply stack.
- **Buttons** (Stream Deck-style): each button runs one or more actions in order — keyboard shortcut, open an app / file / URL, run a command, a developer command button with output, media, volume, Discord mute/deafen, switch mode, paste text, power, wait. Buttons are defined in the admin panel (with a *Test* button); the tablet can only press them. Sensible defaults are included.
- **Appearance** (Start → *Appearance*): accent color, wallpaper (album art, five presets or your own image uploaded in the admin panel), size 75–140 %, spacing and corner style.
- **Plugins**: a plugin adds a window. It is a folder with `manifest.json`, `widget.js` and an optional `provider.py` that runs on the PC; settings are edited in the admin panel. The bundled **Notes** plugin (a to-do list) is the reference — see the **[plugin guide](docs/PLUGINS.md)**.
</details>

<details>
<summary><b>PC control app</b></summary>

- Server status with start / stop / restart, tablet address, **QR code**, PIN and paired-device count.
- Status of Discord, friends list, Claude Code, current mode and weather.
- *Start with Windows*, minimize to the system tray, Windows Firewall check with a one-click fix.
- Notices when your PC's IP address changes (the QR code updates automatically; VPN/virtual adapters are ignored).
</details>

---

## 🔌 Discord setup

No Discord Developer Portal account is needed for the basics:

- **Friends &amp; DMs:** admin panel → **Connect with Discord** → click *Authorize* in Discord. Uses the official **Discord Social SDK** (bundled in the installer).
- **Mute / deafen (default, zero setup):** in Discord → *User Settings → Keybinds* add *Toggle Mute* = `Ctrl+Shift+F9` and *Toggle Deafen* = `Ctrl+Shift+F10` (changeable). The tablet sends these shortcuts.
- **Full control (optional):** to also see your mute state and the voice channel, create your own Discord application in a ~3-minute guided wizard in the admin panel (Discord only allows this connection for an app's owner).

Unread counters count DMs received while MiniDesktop is running (the SDK has no read state). Discord features are not available to users under 13.

---

## 🤖 Claude Code integration

Admin panel → *Developer mode* → **Install**. MiniDesktop adds hooks (`SessionStart`, `UserPromptSubmit`, `PreToolUse`, `Notification`, `Stop`, `SessionEnd`) to `~/.claude/settings.json`, after making a backup and without touching your other hooks. The hook only forwards the event to MiniDesktop on `127.0.0.1`. Uninstalling MiniDesktop removes the hooks.

---

## 🧭 How it works

```
 ┌────────────────── PC (Windows / Linux / macOS) ──────────────┐         ┌──────── Tablet ────────┐
 │ MiniDesktop tray app                                         │         │ Browser / home-screen  │
 │   └─ server (Python, FastAPI + WebSocket, port 8765)         │  Wi-Fi  │ web app (HTML/JS/CSS)  │
 │        ├─ media & audio: WinRT + Core Audio / MPRIS + Pulse  │ ◄─────► │  live state over       │
 │        ├─ psutil + NVML (performance)                        │   LAN   │  WebSocket, commands   │
 │        ├─ Discord RPC (local IPC) + Social SDK bridge (C++)  │         │  back to the PC        │
 │        ├─ Claude Code hooks, git / gh, commands, clipboard   │         └────────────────────────┘
 │        └─ admin panel: http://localhost:8765/admin           │
 └──────────────────────────────────────────────────────────────┘
```

- Everything runs **locally**; nothing is sent to a cloud service of ours. External calls: Open-Meteo (weather, only the city name), Discord, and GitHub through your own `gh` login.
- Tablets pair with a **6-digit PIN / QR code** and get a per-device token. The admin panel only opens on the PC itself (`localhost`).
- Data lives in `%LOCALAPPDATA%\MiniDesktop` on Windows, `~/.local/share/minidesktop/data` on Linux and `~/Library/Application Support/MiniDesktop/data` on macOS (paired devices, Discord tokens, settings, log).

---

## 🛠️ Build from source

**Windows**

```powershell
git clone https://github.com/asimbakii/MiniDesktop.git
cd MiniDesktop
powershell -ExecutionPolicy Bypass -File tools\setup.ps1   # installs Python 3.11 via winget if missing, creates .venv
.venv\Scripts\python app\launcher.py                        # run the tray app + server from source
build.bat                                                   # PyInstaller + Inno Setup -> dist\MiniDesktop-Setup-<VERSION>.exe
```

**Linux**

```bash
git clone https://github.com/asimbakii/MiniDesktop.git && cd MiniDesktop
./install.sh                       # or, to run from the checkout:
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python app/launcher.py
python3 tests/linux_smoke.py       # the CI smoke test (needs a session bus, PulseAudio and X11)
```

- Installer build needs **Inno Setup 6** (`winget install JRSoftware.InnoSetup`). The version number lives in [`VERSION`](VERSION).
- The Discord **Social SDK is not included** in this repository (license). Download the C++ SDK from the Discord Developer Portal, extract it into `bridge/sdk/`, and run `bridge\build-bridge.bat` (Visual Studio 2022+ with C++) or `bridge/build-bridge.sh` on Linux (CMake + g++/clang, C++20). `build.bat` / `install.sh` pick up the bridge automatically when it exists.
- CPU temperature on AMD/Intel: run [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) as administrator with *Remote Web Server* enabled (port 8085).

<details>
<summary><b>Project structure</b></summary>

```
MiniDesktop/
├─ app/            PC tray app (tkinter + pystray) and exe entry point (launcher.py)
├─ server/         FastAPI server: media, audio, stats, Discord, Social SDK, modes, dev tools, admin panel
├─ web/            Tablet web app (vanilla HTML/CSS/JS, no build step; layout.js = layout engine)
├─ plugins/        Bundled plugins (notes, notifications, calendar, focus, homeassistant) — docs/PLUGINS.md
├─ bridge/         Discord Social SDK bridge (C++, CMake)
├─ installer/      Inno Setup script (Windows)
├─ tools/          setup.ps1, build.ps1, Claude Code hook, social preview generator
├─ tests/          Linux smoke test (CI), fake Home Assistant, sample .ics generator
├─ docs/           screenshots, Turkish README
├─ build.bat       one-click Windows installer build
└─ install.sh      Linux / macOS installer (uninstall.sh to remove)
```
</details>

---

## 🩺 Troubleshooting

<details>
<summary>The tablet cannot connect</summary>

- PC and tablet must be on the **same network**. Some guest/"AP isolation" Wi-Fi networks block devices from seeing each other.
- Windows: click **Allow** on the firewall warning in the MiniDesktop window. Linux: `sudo ufw allow 8765/tcp` (or the firewalld equivalent).
- If your router gave the PC a new IP address, scan the new QR code. A DHCP reservation in your router prevents this.
</details>

<details>
<summary>Nothing shows in the media player</summary>

Windows: the player must appear in Windows' own media overlay (the one that opens with the volume keys). macOS: the player must show up in Control Center's *Now Playing*. Linux: the player must support MPRIS — check with `playerctl -l`. YouTube Music in Chrome/Edge/Firefox, Spotify and most players do.
</details>

<details>
<summary>Mute / deafen buttons do nothing</summary>

Add the keybinds in Discord (*User Settings → Keybinds*) exactly as shown in the admin panel and use the **Test** buttons there.
</details>

---

## 🤝 Contributing

Issues and pull requests are welcome — especially **new languages**, new tablet widgets and support for more GPUs. See [CONTRIBUTING.md](CONTRIBUTING.md). If MiniDesktop is useful to you, a ⭐ helps other people find it.

## 📄 License

[MIT](LICENSE). The Discord Social SDK is © Discord and distributed only inside the installer under the [Discord Social SDK Terms](https://support-dev.discord.com/hc/en-us/articles/30225844245271-Discord-Social-SDK-Terms); its open-source notices ship next to it.

<sub>MiniDesktop is an independent project and is not affiliated with or endorsed by Microsoft, Discord, Google, Spotify, Anthropic, Huawei or Apple. Product names are used only to describe compatibility.</sub>
