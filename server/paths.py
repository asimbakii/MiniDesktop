"""Dosya yolları: geliştirme (kaynak koddan) ve paketlenmiş (PyInstaller exe) durumları için."""
import os
import subprocess
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
WINDOWS = sys.platform == "win32"
LINUX = sys.platform.startswith("linux")
MACOS = sys.platform == "darwin"
# Windows'ta alt süreçler konsol penceresi açmasın
NO_WINDOW = subprocess.CREATE_NO_WINDOW if WINDOWS else 0

if FROZEN:
    APP_DIR = Path(sys.executable).resolve().parent              # MiniDesktop.exe'nin klasörü
    RES_DIR = Path(getattr(sys, "_MEIPASS", APP_DIR))            # paketlenmiş kaynaklar (_internal)
    DATA_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "MiniDesktop"
    BRIDGE_EXE = APP_DIR / "bridge" / "dcbridge.exe"
else:
    APP_DIR = Path(__file__).resolve().parent.parent
    RES_DIR = APP_DIR
    if WINDOWS:
        DATA_DIR = APP_DIR / "data"
        BRIDGE_EXE = APP_DIR / "bridge" / "build" / "dcbridge.exe"
    elif MACOS:
        # macOS: install.sh uygulamayı ~/Library/Application Support/MiniDesktop/app'e kurar
        DATA_DIR = Path.home() / "Library" / "Application Support" / "MiniDesktop" / "data"
        BRIDGE_EXE = APP_DIR / "bridge" / "dcbridge"
        if not BRIDGE_EXE.exists():
            BRIDGE_EXE = APP_DIR / "bridge" / "build" / "dcbridge"
    else:
        # Linux: install.sh uygulamayı ~/.local/share/minidesktop/app'e kurar; veriler XDG klasöründe kalır
        DATA_DIR = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "minidesktop" / "data"
        # Hazır köprü (paket) ya da kaynaktan derlenmiş köprü
        BRIDGE_EXE = APP_DIR / "bridge" / "dcbridge"
        if not BRIDGE_EXE.exists():
            BRIDGE_EXE = APP_DIR / "bridge" / "build" / "dcbridge"

if os.environ.get("MINIDESKTOP_DATA"):
    DATA_DIR = Path(os.environ["MINIDESKTOP_DATA"])

WEB_DIR = RES_DIR / "web"
# macOS "şu an çalan" yardımcısı (mediaremote-adapter, BSD-3): perl betiği + framework
ADAPTER_DIR = APP_DIR / "vendor" / "mediaremote-adapter"
ADMIN_HTML = RES_DIR / "server" / "admin.html"
PORT = int(os.environ.get("MINIDESKTOP_PORT", "8765"))

DATA_DIR.mkdir(parents=True, exist_ok=True)


def hook_command() -> str:
    """Claude Code hook'unun çalıştıracağı komut."""
    if FROZEN:
        return f'"{Path(sys.executable).as_posix()}" --claude-hook'
    py = Path(sys.executable)
    if py.name.lower() == "pythonw.exe":
        py = py.with_name("python.exe")
    return f'"{py.as_posix()}" "{(APP_DIR / "tools" / "claude_hook.py").as_posix()}"'


def server_command(extra: list[str] | None = None) -> list[str]:
    """Sunucuyu ayrı süreç olarak başlatan komut (kontrol uygulaması kullanır)."""
    extra = extra or []
    if FROZEN:
        return [sys.executable, "--server", *extra]
    py = Path(sys.executable)
    pyw = py.with_name("pythonw.exe")  # Windows: konsol penceresi açmadan
    return [str(pyw if WINDOWS and pyw.exists() else py), str(APP_DIR / "server" / "main.py"), *extra]
