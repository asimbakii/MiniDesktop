"""Özel butonlar (Stream Deck benzeri): her buton bir ya da daha çok eylemi sırayla çalıştırır.

Güvenlik: PC'de bir şey çalıştıran butonlar sadece PC'deki yönetim panelinden (localhost) tanımlanır.
Tablet butonlara sadece basabilir; yeni eylem ekleyemez.
"""
import asyncio
import json
import re
import secrets
import sys
from pathlib import Path

from i18n import t

ACTIONS = {
    "keys": "Kısayol tuşu",
    "open": "Uygulama, dosya ya da adres aç",
    "shell": "Komut çalıştır (arka planda)",
    "cmd": "Komut butonu (çıktısıyla)",
    "media": "Medya",
    "audio": "Ses",
    "discord": "Discord",
    "mode": "Mod değiştir",
    "paste": "Metni yapıştır",
    "power": "Güç",
    "delay": "Bekle (ms)",
}
CHOICES = {
    "media": ("toggle", "next", "prev"),
    "audio": ("mute", "up", "down"),
    "discord": ("toggle_mute", "toggle_deaf"),
    "mode": ("normal", "dev", "game", "night"),
    "power": ("lock", "sleep", "restart", "shutdown"),
}
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def _b(label, icon, color, *actions):
    return {"id": secrets.token_hex(4), "label": label, "icon": icon, "color": color,
            "actions": [{"type": a, "value": v} for a, v in actions]}


def default_buttons() -> list:
    common = [
        _b(t("Önceki"), "⏮", "#2b2b2b", ("media", "prev")),
        _b(t("Oynat/Duraklat"), "⏯", "#2b2b2b", ("media", "toggle")),
        _b(t("Sonraki"), "⏭", "#2b2b2b", ("media", "next")),
        _b(t("Sessiz"), "🔇", "#3a2a2a", ("audio", "mute")),
        _b(t("Mikrofon"), "🎙️", "#2c2f5a", ("discord", "toggle_mute")),
        _b(t("Oyun modu"), "🎮", "#1f3b2a", ("mode", "game")),
    ]
    if sys.platform == "win32":
        return common + [
            _b(t("Masaüstü"), "🖥️", "#1d3557", ("keys", "win+d")),
            _b(t("Ekran görüntüsü"), "✂️", "#3d2a55", ("keys", "win+shift+s")),
            _b(t("Görev Yöneticisi"), "📊", "#2a3d3d", ("keys", "ctrl+shift+esc")),
            _b(t("Kilitle"), "🔒", "#402020", ("power", "lock")),
        ]
    return common + [
        _b(t("Ekran görüntüsü"), "✂️", "#3d2a55", ("keys", "printscreen")),
        _b(t("Kilitle"), "🔒", "#402020", ("power", "lock")),
    ]


def _clean_action(a: dict) -> dict | None:
    kind, val = str(a.get("type", "")), a.get("value", "")
    if kind not in ACTIONS:
        return None
    if kind in CHOICES:
        return {"type": kind, "value": val} if val in CHOICES[kind] else None
    if kind == "delay":
        try:
            return {"type": kind, "value": max(0, min(10000, int(val)))}
        except (TypeError, ValueError):
            return None
    val = str(val or "").strip() if kind != "paste" else str(val or "")
    if not val or len(val) > 4000:
        return None
    if kind == "keys":
        import keys
        keys.parse(val)  # bilinmeyen tuşta ValueError
    return {"type": kind, "value": val}


class Deck:
    def __init__(self, data_dir: Path, run_action):
        self.path = data_dir / "deck.json"
        self.run_action = run_action  # async (type, value) -> None
        self.buttons: list = []
        self.busy: set = set()
        try:
            self.buttons = json.loads(self.path.read_text("utf-8")).get("buttons", [])
        except FileNotFoundError:
            self.buttons = default_buttons()
        except Exception:
            self.buttons = []

    def update(self, buttons: list):
        out = []
        for b in buttons[:60]:
            actions = [x for x in (_clean_action(a) for a in b.get("actions", [])[:20]) if x]
            label = str(b.get("label", "")).strip()[:32]
            if not actions or not (label or b.get("icon")):
                continue
            out.append({"id": str(b.get("id") or secrets.token_hex(4))[:16], "label": label,
                        "icon": str(b.get("icon", "")).strip()[:8],
                        "color": b["color"] if _HEX.match(str(b.get("color", ""))) else "#2b2b2b",
                        "actions": actions})
        self.buttons = out
        self.path.write_text(json.dumps({"buttons": out}, indent=1, ensure_ascii=False), "utf-8")

    async def run(self, bid: str):
        b = next((x for x in self.buttons if x["id"] == bid), None)
        if not b:
            raise ValueError(t("Buton bulunamadı."))
        if bid in self.busy:
            return
        self.busy.add(bid)
        try:
            for a in b["actions"]:
                if a["type"] == "delay":
                    await asyncio.sleep(a["value"] / 1000)
                else:
                    await self.run_action(a["type"], a["value"])
        finally:
            self.busy.discard(bid)

    def state(self) -> list:
        # Tablete sadece görünüm gider; eylemlerin içeriği (komutlar, yollar) gitmez
        return [{"id": b["id"], "label": b["label"], "icon": b["icon"], "color": b["color"]} for b in self.buttons]

    def admin_state(self) -> dict:
        return {"buttons": self.buttons, "actions": {k: t(v) for k, v in ACTIONS.items()},
                "choices": {k: list(v) for k, v in CHOICES.items()}}
