"""Ekran modları (Normal / Geliştirici / Oyun / Gece), otomatik geçişler ve güç menüsü."""
import asyncio
import ctypes
import json
import os
import subprocess
import time
from datetime import datetime
from pathlib import Path

import psutil

from paths import MACOS, NO_WINDOW, WINDOWS
from i18n import t

MODES = ("normal", "dev", "game", "night")

# Bu klasörlerin altından çalışan bir .exe "oyun" sayılır
GAME_DIRS = (
    "/steamapps/common/", "/epic games/", "/riot games/", "/xboxgames/", "/ea games/",
    "/ubisoft game launcher/games/", "/gog galaxy/games/", "/gog games/", "/battle.net/games/",
    # Linux: Heroic, Lutris, itch
    "/games/heroic/", "/lutris/", "/itch/apps/",
)
# Oyun klasörlerinde olup oyun olmayanlar (başlatıcılar, yardımcılar, duvar kağıdı vb.)
IGNORE_NAMES = (
    "launcher", "riotclient", "leagueclient", "crashhandler", "crashreport", "crashpad", "easyanticheat",
    "battleye", "beservice", "setup", "redist", "dxsetup", "uninstall", "unins0", "helper", "updater",
    "overlay", "webhelper", "cefprocess", "vgtray", "service",
)
IGNORE_PATHS = ("/steamworks shared/", "/wallpaper_engine/", "/steamvr/", "/_commonredist/")
# Steam'in Linux çalışma ortamı ve Proton klasörleri oyun değildir
IGNORE_GAME_FOLDERS = ("proton", "steamlinuxruntime", "steam linux runtime", "steamworks shared")


def _game_name(path_low: str, path: str) -> str:
    """Oyun klasörünün adı (son eşleşme: Proton komut satırlarında oyun yolu en sonda)."""
    best = None
    for marker in GAME_DIRS:
        i = path_low.rfind(marker)
        if i >= 0 and (best is None or i > best[0]):
            best = (i, marker)
    if best:
        rest = path[best[0] + len(best[1]):]
        return rest.split("/", 1)[0] or Path(path).stem
    return Path(path).stem


_candidates: dict[int, tuple] = {}  # pid -> (create_time, aday mı, oyun adı, exe adı)


def detect_game() -> dict | None:
    """Çalışan bir oyun var mı? (en çok bellek kullanan aday). Süreç yolları önbelleklenir."""
    best = None
    alive = set()
    for p in psutil.process_iter(["create_time"]):
        pid, ct = p.pid, p.info.get("create_time")
        alive.add(pid)
        cached = _candidates.get(pid)
        if cached is None or cached[0] != ct:
            try:
                exe = p.exe()
            except Exception:
                exe = ""
            path = exe.replace("\\", "/")
            low = path.lower()
            name = os.path.basename(low)
            ok = bool(exe) and any(d in low for d in GAME_DIRS)
            if not ok and not WINDOWS and exe:
                # Proton/Wine: süreç wine-preloader'dır; oyun yolu komut satırında
                try:
                    path = " ".join(p.cmdline()).replace("\\", "/")
                except Exception:
                    path = ""
                low = path.lower()
                ok = any(d in low for d in GAME_DIRS)
            game = _game_name(low, path) if ok else None
            ok = ok and not any(x in low for x in IGNORE_PATHS) and not any(x in name for x in IGNORE_NAMES) \
                and not (game or "").lower().startswith(IGNORE_GAME_FOLDERS)
            cached = (ct, ok, game, os.path.basename(exe))
            _candidates[pid] = cached
        if not cached[1]:
            continue
        try:
            rss = p.memory_info().rss
        except Exception:
            continue
        if rss < 150 * 1024 * 1024:  # küçük yardımcı süreçleri ele
            continue
        if best is None or rss > best["rss"]:
            best = {"name": cached[2], "exe": cached[3], "pid": pid, "since": ct, "rss": rss}
    for pid in list(_candidates):
        if pid not in alive:
            del _candidates[pid]
    return best


def _in_window(now: datetime, start: str, end: str) -> bool:
    def mins(s):
        h, m = s.split(":")
        return int(h) * 60 + int(m)
    n, a, b = now.hour * 60 + now.minute, mins(start), mins(end)
    return a <= n < b if a <= b else (n >= a or n < b)  # gece yarısını aşan aralık


class Modes:
    def __init__(self, data_dir: Path, on_change):
        self.path = data_dir / "modes.json"
        self.on_change = on_change
        self.cfg = {"mode": "normal", "auto_game": True, "auto_night": False, "night_from": "00:00", "night_to": "08:00", "idle_min": 3}
        try:
            self.cfg.update(json.loads(self.path.read_text("utf-8")))
        except Exception:
            pass
        if self.cfg["mode"] not in MODES:
            self.cfg["mode"] = "normal"
        self.game = None
        self._return_to = None        # otomatik geçişten önceki mod
        self._auto_kind = None        # "game" | "night"
        self._suppress_game = None    # kullanıcı oyun modundan elle çıktıysa o oyun için tekrar geçme
        self._suppress_night = False

    @property
    def mode(self) -> str:
        return self.cfg["mode"]

    def _save(self):
        self.path.write_text(json.dumps(self.cfg), "utf-8")

    def _switch(self, mode: str, auto_kind: str | None = None):
        if auto_kind:
            if self._auto_kind is None:
                self._return_to = self.cfg["mode"]
            self._auto_kind = auto_kind
        else:
            self._auto_kind = None
            self._return_to = None
        if self.cfg["mode"] != mode:
            self.cfg["mode"] = mode
            self._save()
            self.on_change()

    # ---------- tabletten ----------
    def set_mode(self, mode: str):
        if mode not in MODES:
            raise ValueError(t("Bilinmeyen mod"))
        # Otomatik moddan elle çıkılıyorsa o durumu bastır
        if self._auto_kind == "game" and mode != "game" and self.game:
            self._suppress_game = self.game["exe"]
        if self._auto_kind == "night" and mode != "night":
            self._suppress_night = True
        self._switch(mode)

    def update_settings(self, data: dict):
        for k in ("auto_game", "auto_night"):
            if k in data:
                self.cfg[k] = bool(data[k])
        for k in ("night_from", "night_to"):
            if k in data:
                v = str(data[k])
                datetime.strptime(v, "%H:%M")
                self.cfg[k] = v
        if "idle_min" in data:
            self.cfg["idle_min"] = max(0, min(120, int(data["idle_min"])))
        self._save()
        self.on_change()

    # ---------- otomatik kurallar ----------
    async def run(self):
        while True:
            try:
                game = await asyncio.to_thread(detect_game)
            except Exception:
                game = None
            changed = (game or {}).get("pid") != (self.game or {}).get("pid")
            self.game = game
            self._apply_rules()
            if changed:
                self.on_change()
            await asyncio.sleep(5)

    def _apply_rules(self):
        mode = self.cfg["mode"]
        # Oyun
        if self.game:
            if self.cfg["auto_game"] and mode != "game" and self.game["exe"] != self._suppress_game:
                self._switch("game", "game")
                return
        else:
            self._suppress_game = None
            if mode == "game" and self._auto_kind == "game":
                back = self._return_to or "normal"
                self._auto_kind = None
                self._return_to = None
                self._switch(back)
                mode = back
        # Gece
        in_night = _in_window(datetime.now(), self.cfg["night_from"], self.cfg["night_to"])
        if not in_night:
            self._suppress_night = False
            if mode == "night" and self._auto_kind == "night":
                self._auto_kind = None
                self._switch(self._return_to or "normal")
        elif self.cfg["auto_night"] and mode == "normal" and not self._suppress_night:
            self._switch("night", "night")

    def state(self) -> dict:
        g = self.game
        return {
            **{k: self.cfg[k] for k in ("mode", "auto_game", "auto_night", "night_from", "night_to", "idle_min")},
            "auto": self._auto_kind,
            "game": {"name": g["name"], "since": g["since"]} if g else None,
        }


# ---------- güç menüsü ----------
def power(action: str):
    """Tabletten onaylı olarak çağrılır. Yanıt tablete ulaşsın diye kısa gecikmeyle çalışır."""
    loop = asyncio.get_running_loop()
    if MACOS:
        cmds = {
            "lock": ["pmset", "displaysleepnow"],  # ekranı kapatır; "parolayı hemen iste" açıksa kilitler
            "sleep": ["pmset", "sleepnow"],
            "restart": ["osascript", "-e", 'tell application "System Events" to restart'],
            "shutdown": ["osascript", "-e", 'tell application "System Events" to shut down'],
        }
        if action not in cmds:
            raise ValueError(t("Bilinmeyen güç işlemi"))
        loop.call_later(0.5 if action == "lock" else 1.5, lambda: subprocess.Popen(cmds[action]))
        return
    if not WINDOWS:
        cmds = {
            "lock": ["loginctl", "lock-session"],
            "sleep": ["systemctl", "suspend"],
            "restart": ["systemctl", "reboot"],
            "shutdown": ["systemctl", "poweroff"],
        }
        if action not in cmds:
            raise ValueError(t("Bilinmeyen güç işlemi"))
        loop.call_later(0.5 if action == "lock" else 1.5, lambda: subprocess.Popen(cmds[action]))
        return
    flags = NO_WINDOW
    if action == "lock":
        loop.call_later(0.3, ctypes.windll.user32.LockWorkStation)
    elif action == "sleep":
        # SetSuspendState(hibernate=False, force=False, wakeupEventsDisabled=False)
        loop.call_later(1.0, lambda: ctypes.windll.powrprof.SetSuspendState(0, 0, 0))
    elif action == "restart":
        subprocess.Popen(["shutdown", "/r", "/t", "3"], creationflags=flags)
    elif action == "shutdown":
        subprocess.Popen(["shutdown", "/s", "/t", "3"], creationflags=flags)
    else:
        raise ValueError(t("Bilinmeyen güç işlemi"))


def open_target(value: str):
    """Özel buton: dosya, klasör, adres ya da uygulama aç."""
    import re
    import shlex
    import shutil
    value = value.strip().strip('"') if value.count('"') == 2 and value.startswith('"') and value.endswith('"') else value.strip()
    is_url = re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]{1,30}:", value) and not re.match(r"^[a-zA-Z]:[\/]", value)
    if WINDOWS:
        if is_url or os.path.exists(os.path.expandvars(value)):
            os.startfile(os.path.expandvars(value))  # noqa: S606
            return
        exe = shutil.which(value.split()[0]) if value.split() else None
        if not exe:
            raise ValueError(t("Bulunamadı: {v}", v=value))
        subprocess.Popen(value, shell=True, creationflags=NO_WINDOW)
        return
    path = os.path.expanduser(value)
    if MACOS:
        if is_url or os.path.exists(path):
            subprocess.Popen(["open", value if is_url else path])
            return
        if not shutil.which(shlex.split(value)[0] if value else ""):
            # "Safari", "Visual Studio Code" gibi uygulama adları
            r = subprocess.run(["open", "-a", value], capture_output=True, timeout=10)
            if r.returncode != 0:
                raise ValueError(t("Bulunamadı: {v}", v=value))
            return
    if is_url or os.path.exists(path):
        subprocess.Popen(["xdg-open", value if is_url else path], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return
    args = shlex.split(value)
    if not args or not shutil.which(args[0]):
        raise ValueError(t("Bulunamadı: {v}", v=value))
    subprocess.Popen(args, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run_detached(command: str):
    """Özel buton: komutu arka planda, çıktısız çalıştır."""
    if WINDOWS:
        subprocess.Popen(command, shell=True, creationflags=NO_WINDOW,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        subprocess.Popen(command, shell=True, start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
