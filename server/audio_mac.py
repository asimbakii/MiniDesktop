"""macOS ses: ana ses seviyesi ve sessiz (AppleScript "volume settings").

macOS'ta uygulama başına ses seviyesi için herkese açık bir API yok (bunun için ses sürücüsü kuran
BackgroundMusic gibi uygulamalar gerekir); bu yüzden "Uygulamalar" listesi boş kalır.
"""
import asyncio
import subprocess


def _osa(script: str) -> str:
    r = subprocess.run(["osascript", "-e", script], capture_output=True, timeout=5)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace").strip()[:200] or "osascript")
    return r.stdout.decode("utf-8", "replace").strip()


def _read() -> tuple[float | None, bool]:
    out = _osa('set s to get volume settings\nreturn (output volume of s as text) & "|" & (output muted of s as text)')
    vol, _, muted = out.partition("|")
    try:
        v = max(0.0, min(1.0, float(vol) / 100))
    except ValueError:
        v = None  # çıkış aygıtı ses seviyesi desteklemiyor (ör. HDMI): "missing value"
    return v, muted.strip() == "true"


class Audio:
    async def snapshot(self) -> dict:
        try:
            v, muted = await asyncio.to_thread(_read)
        except Exception as e:
            return {"error": str(e), "apps": []}
        return {"master": {"volume": v if v is not None else 0.0, "muted": muted, "device": "macOS",
                           "fixed": v is None}, "apps": [], "per_app": False}

    async def command(self, action: str, key=None, value=None):
        if action == "master_volume":
            pct = round(max(0.0, min(1.0, float(value))) * 100)
            await asyncio.to_thread(_osa, f"set volume output volume {pct} without output muted")
        elif action == "master_mute":
            await asyncio.to_thread(_osa, "set volume output muted (not (output muted of (get volume settings)))")
        # app_volume / app_mute: macOS'ta yok
