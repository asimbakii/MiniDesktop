"""Kısayol tuşu modu: Discord'un genel tuş atamalarını (Sessize Al / Sağırlaştır) göndererek
mikrofon ve kulaklığı kontrol eder. Developer Portal gerektirmez; ama durum (açık/kapalı) okunamaz.

Kullanıcı Discord -> Kullanıcı Ayarları -> Tuş Atamaları'nda bu kısayolları bir kez tanımlar.

Windows: SendInput. Linux: X11'de xdotool, Wayland'de ydotool ya da wtype.
(Not: Discord'un genel kısayolları Linux'ta X11 / XWayland oturumlarında çalışır.)
"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from i18n import t

DEFAULTS = {"enabled": True, "mute": "ctrl+shift+f9", "deaf": "ctrl+shift+f10"}

VK = {"ctrl": 0x11, "control": 0x11, "shift": 0x10, "alt": 0x12, "win": 0x5B, "super": 0x5B,
      "space": 0x20, "home": 0x24, "end": 0x23, "insert": 0x2D, "delete": 0x2E, "pause": 0x13,
      "scrolllock": 0x91, "pageup": 0x21, "pagedown": 0x22,
      "esc": 0x1B, "tab": 0x09, "enter": 0x0D, "backspace": 0x08, "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
      "printscreen": 0x2C, "volumemute": 0xAD, "volumedown": 0xAE, "volumeup": 0xAF,
      "nexttrack": 0xB0, "prevtrack": 0xB1, "playpause": 0xB3}
VK.update({f"f{i}": 0x6F + i for i in range(1, 25)})           # F1..F24
VK.update({chr(c): c for c in range(ord("A"), ord("Z") + 1)})  # harfler
VK.update({chr(c).lower(): c for c in range(ord("A"), ord("Z") + 1)})
VK.update({str(d): 0x30 + d for d in range(10)})
VK.update({"cmd": 0x5B, "command": 0x5B, "option": 0x12})  # macOS adları
LABELS = {0x11: "Ctrl", 0x10: "Shift", 0x12: "Option" if sys.platform == "darwin" else "Alt",
          0x5B: {"win32": "Win", "darwin": "Cmd"}.get(sys.platform, "Super")}


def _names(combo: str) -> list[str]:
    parts = [p for p in combo.replace(" ", "").lower().split("+") if p]
    for p in parts:
        if p not in VK:
            raise ValueError(t("Bilinmeyen tuş: {part}", part=p))
    if not parts:
        raise ValueError(t("Kısayol boş"))
    return parts


def parse(combo: str) -> list[int]:
    return [VK[p] for p in _names(combo)]


def pretty(combo: str) -> str:
    out = []
    for part in combo.replace(" ", "").split("+"):
        p = part.lower()
        out.append(LABELS.get(VK.get(p), p.upper() if len(p) <= 3 else p.capitalize()))
    return "+".join(out)


# ------------------------------------------------------------------ Windows
if sys.platform == "win32":
    import ctypes
    import ctypes.wintypes as wt

    EXTENDED = {0x2D, 0x2E, 0x24, 0x23, 0x21, 0x22, 0x25, 0x26, 0x27, 0x28, 0x2C, 0x5B}
    KEYEVENTF_EXTENDEDKEY = 0x0001
    KEYEVENTF_KEYUP = 0x0002
    KEYEVENTF_SCANCODE = 0x0008
    INPUT_KEYBOARD = 1

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", wt.DWORD), ("u", _U)]

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.SendInput.argtypes = [wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
    user32.MapVirtualKeyW.argtypes = [wt.UINT, wt.UINT]

    def _event(vk: int, up: bool):
        scan = 0 if vk >= 0xA6 else user32.MapVirtualKeyW(vk, 0)  # medya/ses tuşları sanal kodla gönderilir
        if not scan:
            return INPUT(type=INPUT_KEYBOARD, u=_U(ki=KEYBDINPUT(wVk=vk, wScan=0, dwFlags=KEYEVENTF_KEYUP if up else 0, time=0, dwExtraInfo=0)))
        flags = KEYEVENTF_SCANCODE | (KEYEVENTF_KEYUP if up else 0) | (KEYEVENTF_EXTENDEDKEY if vk in EXTENDED else 0)
        return INPUT(type=INPUT_KEYBOARD, u=_U(ki=KEYBDINPUT(wVk=vk, wScan=scan, dwFlags=flags, time=0, dwExtraInfo=0)))

    def send(combo: str):
        keys = parse(combo)
        for ev in [_event(k, False) for k in keys]:
            user32.SendInput(1, ctypes.byref(ev), ctypes.sizeof(INPUT))
            time.sleep(0.015)
        time.sleep(0.04)
        for ev in [_event(k, True) for k in reversed(keys)]:
            user32.SendInput(1, ctypes.byref(ev), ctypes.sizeof(INPUT))
            time.sleep(0.015)

# ------------------------------------------------------------------ macOS
elif sys.platform == "darwin":
    # AppleScript "System Events" sanal tuş kodları (ANSI klavye)
    MAC_KEYS = {
        "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9, "b": 11, "q": 12, "w": 13, "e": 14,
        "r": 15, "y": 16, "t": 17, "1": 18, "2": 19, "3": 20, "4": 21, "6": 22, "5": 23, "9": 25, "7": 26, "8": 28, "0": 29,
        "o": 31, "u": 32, "i": 34, "p": 35, "l": 37, "j": 38, "k": 40, "n": 45, "m": 46,
        "enter": 36, "tab": 48, "space": 49, "backspace": 51, "esc": 53, "delete": 117, "insert": 114, "home": 115,
        "end": 119, "pageup": 116, "pagedown": 121, "left": 123, "right": 124, "down": 125, "up": 126,
        "f1": 122, "f2": 120, "f3": 99, "f4": 118, "f5": 96, "f6": 97, "f7": 98, "f8": 100, "f9": 101, "f10": 109,
        "f11": 103, "f12": 111, "f13": 105, "f14": 107, "f15": 113, "f16": 106, "f17": 64, "f18": 79, "f19": 80, "f20": 90,
    }
    MAC_MODS = {"ctrl": "control down", "control": "control down", "shift": "shift down", "alt": "option down",
                "option": "option down", "win": "command down", "super": "command down", "cmd": "command down",
                "command": "command down"}

    def send(combo: str):
        names = _names(combo)
        mods = [MAC_MODS[n] for n in names if n in MAC_MODS]
        keys = [n for n in names if n not in MAC_MODS]
        if len(keys) != 1 or keys[0] not in MAC_KEYS:
            raise RuntimeError(t("Bu kısayol macOS'ta gönderilemiyor: {combo}", combo=combo))
        using = f" using {{{', '.join(mods)}}}" if mods else ""
        r = subprocess.run(["osascript", "-e", f'tell application "System Events" to key code {MAC_KEYS[keys[0]]}{using}'],
                           capture_output=True, timeout=5)
        if r.returncode != 0:
            err = r.stderr.decode("utf-8", "replace")
            if "1002" in err or "not allowed" in err or "izin" in err:
                raise RuntimeError(t("macOS izin vermedi: Sistem Ayarları → Gizlilik ve Güvenlik → Erişilebilirlik'te MiniDesktop'ı (ya da Terminal'i) aç."))
            raise RuntimeError(err.strip()[:200])

# ------------------------------------------------------------------ Linux
else:
    # Linux giriş olay kodları (ydotool için)
    EVDEV = {"ctrl": 29, "control": 29, "shift": 42, "alt": 56, "win": 125, "super": 125, "space": 57, "home": 102,
             "end": 107, "insert": 110, "delete": 111, "pause": 119, "scrolllock": 70, "pageup": 104, "pagedown": 109}
    EVDEV.update({f"f{i}": 58 + i for i in range(1, 11)})
    EVDEV.update({"f11": 87, "f12": 88})
    EVDEV.update({f"f{i}": 170 + i for i in range(13, 25)})  # F13=183 … F24=194
    for row, start in (("qwertyuiop", 16), ("asdfghjkl", 30), ("zxcvbnm", 44)):
        EVDEV.update({ch: start + i for i, ch in enumerate(row)})
    EVDEV.update({str(d): 1 + d for d in range(1, 10)})
    EVDEV["0"] = 11
    EVDEV.update({"esc": 1, "tab": 15, "enter": 28, "backspace": 14, "left": 105, "up": 103, "right": 106, "down": 108,
                  "printscreen": 99, "volumemute": 113, "volumedown": 114, "volumeup": 115,
                  "nexttrack": 163, "prevtrack": 165, "playpause": 164})
    XDO = {"ctrl": "ctrl", "control": "ctrl", "shift": "shift", "alt": "alt", "win": "super", "super": "super",
           "space": "space", "home": "Home", "end": "End", "insert": "Insert", "delete": "Delete", "pause": "Pause",
           "scrolllock": "Scroll_Lock", "pageup": "Prior", "pagedown": "Next",
           "esc": "Escape", "tab": "Tab", "enter": "Return", "backspace": "BackSpace", "left": "Left", "up": "Up",
           "right": "Right", "down": "Down", "printscreen": "Print", "volumemute": "XF86AudioMute",
           "volumedown": "XF86AudioLowerVolume", "volumeup": "XF86AudioRaiseVolume", "nexttrack": "XF86AudioNext",
           "prevtrack": "XF86AudioPrev", "playpause": "XF86AudioPlay"}
    MODS = {"ctrl", "control", "shift", "alt", "win", "super"}

    def _run(args):
        r = subprocess.run(args, capture_output=True, timeout=5)
        if r.returncode != 0:
            raise RuntimeError(r.stderr.decode("utf-8", "replace").strip()[:200] or " ".join(args))

    def send(combo: str):
        names = _names(combo)
        wayland = os.environ.get("XDG_SESSION_TYPE") == "wayland" or bool(os.environ.get("WAYLAND_DISPLAY"))
        if os.environ.get("DISPLAY") and shutil.which("xdotool") and not (wayland and shutil.which("ydotool")):
            keys = [XDO.get(n, n.upper() if n.startswith("f") and n[1:].isdigit() else n) for n in names]
            _run(["xdotool", "key", "--clearmodifiers", "+".join(keys)])
        elif shutil.which("ydotool"):
            codes = [EVDEV[n] for n in names]
            _run(["ydotool", "key", *[f"{c}:1" for c in codes], *[f"{c}:0" for c in reversed(codes)]])
        elif shutil.which("wtype"):
            mods = [n for n in names if n in MODS]
            keys = [n for n in names if n not in MODS]
            wt_mod = {"control": "ctrl", "win": "logo", "super": "logo"}
            args = ["wtype"]
            for m in mods:
                args += ["-M", wt_mod.get(m, m)]
            for k in keys:
                args += ["-k", XDO.get(k, k.upper() if k.startswith("f") and k[1:].isdigit() else k)]
            for m in reversed(mods):
                args += ["-m", wt_mod.get(m, m)]
            _run(args)
        else:
            raise RuntimeError(t("Kısayol gönderilemedi: xdotool, ydotool ya da wtype kurulu değil."))


class KeyControl:
    def __init__(self, data_dir: Path):
        self.path = data_dir / "discord_keys.json"
        self.cfg = dict(DEFAULTS)
        try:
            self.cfg.update(json.loads(self.path.read_text("utf-8")))
        except Exception:
            pass

    def update(self, data: dict):
        new = dict(self.cfg)
        if "enabled" in data:
            new["enabled"] = bool(data["enabled"])
        for k in ("mute", "deaf"):
            if k in data:
                parse(str(data[k]))  # geçerli mi?
                new[k] = str(data[k]).strip().lower()
        self.cfg = new
        self.path.write_text(json.dumps(self.cfg), "utf-8")

    def toggle(self, what: str):
        send(self.cfg["mute" if what == "mute" else "deaf"])

    def state(self) -> dict:
        return {"enabled": self.cfg["enabled"], "mute": pretty(self.cfg["mute"]), "deaf": pretty(self.cfg["deaf"]),
                "mute_raw": self.cfg["mute"], "deaf_raw": self.cfg["deaf"]}
