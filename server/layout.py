"""Tablet düzeni (modlara göre sayfalar ve widget yerleşimi) ve tema.

Izgara: her sayfa 12 sütun x 8 satır. Bir widget bir modda en fazla bir kez yer alır.
Düzen PC'de saklanır, böylece bütün tabletler aynı düzeni görür.
"""
import json
import re
from pathlib import Path

from i18n import t

COLS, ROWS = 12, 8
MODES = ("normal", "dev", "game", "night")
BUILTIN = ("music", "discord", "stats", "mixer", "claude", "git", "cmds", "ports", "clip", "tools", "deck")
# Geliştirici verisi (git taraması, süreçler, pano geçmişi) sadece bu widget'lardan biri görünürken toplanır
DEV_DATA = {"git", "ports", "clip"}


def _it(w, x, y, cw, ch):
    return {"w": w, "x": x, "y": y, "cw": cw, "ch": ch}


NORMAL = [
    {"items": [_it("music", 0, 0, 7, 4), _it("discord", 7, 0, 5, 4), _it("stats", 0, 4, 7, 4), _it("mixer", 7, 4, 5, 4)]},
    {"items": [_it("deck", 0, 0, 8, 8), _it("p-notes", 8, 0, 4, 8)]},
    {"items": [_it("p-calendar", 0, 0, 4, 8), _it("p-focus", 4, 0, 4, 8), _it("p-notifications", 8, 0, 4, 8)]},
]
DEFAULT_LAYOUTS = {
    "normal": NORMAL,
    "dev": [{"items": [_it("claude", 0, 0, 4, 4), _it("git", 4, 0, 4, 4), _it("cmds", 8, 0, 4, 4),
                       _it("ports", 0, 4, 4, 4), _it("clip", 4, 4, 4, 4), _it("tools", 8, 4, 4, 4)]}],
    "game": [{"items": [_it("stats", 0, 0, 7, 8), _it("discord", 7, 0, 5, 4), _it("mixer", 7, 4, 5, 4)]}],
    "night": NORMAL,
}

WALLPAPERS = ("art", "gradient", "aurora", "sunset", "ocean", "black", "custom")
DEFAULT_THEME = {"accent": "#4cc2ff", "wallpaper": "art", "scale": 1.0, "density": "normal", "corners": "normal"}
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
_WID = re.compile(r"^(p-)?[a-z0-9][a-z0-9_-]{0,40}$")


def _clean_pages(pages) -> list:
    if not isinstance(pages, list) or not 1 <= len(pages) <= 6:
        raise ValueError(t("Geçersiz düzen."))
    seen, out = set(), []
    for pg in pages:
        items, grid = [], [[False] * COLS for _ in range(ROWS)]
        for it in (pg or {}).get("items", []):
            w = str(it.get("w", ""))
            if not _WID.match(w) or w in seen:
                continue
            try:
                x, y, cw, ch = (int(it[k]) for k in ("x", "y", "cw", "ch"))
            except Exception:
                continue
            if cw < 2 or ch < 2 or x < 0 or y < 0 or x + cw > COLS or y + ch > ROWS:
                continue
            if any(grid[r][c] for r in range(y, y + ch) for c in range(x, x + cw)):
                continue  # çakışan widget atlanır
            for r in range(y, y + ch):
                for c in range(x, x + cw):
                    grid[r][c] = True
            seen.add(w)
            items.append(_it(w, x, y, cw, ch))
        out.append({"items": items})
    return out


def _clean_theme(th: dict, base: dict) -> dict:
    out = dict(base)
    if _HEX.match(str(th.get("accent", ""))):
        out["accent"] = th["accent"].lower()
    if th.get("wallpaper") in WALLPAPERS:
        out["wallpaper"] = th["wallpaper"]
    if "scale" in th:
        try:
            out["scale"] = round(min(1.4, max(0.75, float(th["scale"]))), 2)
        except (TypeError, ValueError):
            pass
    if th.get("density") in ("compact", "normal", "roomy"):
        out["density"] = th["density"]
    if th.get("corners") in ("square", "normal", "round"):
        out["corners"] = th["corners"]
    return out


class Layouts:
    def __init__(self, data_dir: Path, on_change=None):
        self.path = data_dir / "layout.json"
        self.wallpaper_path = data_dir / "wallpaper"
        self.on_change = on_change or (lambda: None)
        self.layouts: dict = {}
        self.theme = dict(DEFAULT_THEME)
        try:
            raw = json.loads(self.path.read_text("utf-8"))
            for m, pages in (raw.get("layouts") or {}).items():
                if m in MODES:
                    try:
                        self.layouts[m] = _clean_pages(pages)
                    except ValueError:
                        pass
            self.theme = _clean_theme(raw.get("theme") or {}, DEFAULT_THEME)
        except Exception:
            pass

    def _save(self):
        self.path.write_text(json.dumps({"layouts": self.layouts, "theme": self.theme}, indent=1, ensure_ascii=False), "utf-8")
        self.on_change()

    def pages(self, mode: str) -> list:
        return self.layouts.get(mode) or DEFAULT_LAYOUTS.get(mode) or NORMAL

    def uses(self, mode: str, widgets: set) -> bool:
        return any(it["w"] in widgets for pg in self.pages(mode) for it in pg["items"])

    def set_layout(self, mode: str, pages):
        if mode not in MODES:
            raise ValueError(t("Geçersiz mod."))
        self.layouts[mode] = _clean_pages(pages)
        self._save()

    def reset(self, mode: str):
        self.layouts.pop(mode, None)
        self._save()

    def set_theme(self, th: dict):
        self.theme = _clean_theme(th or {}, self.theme)
        if self.theme["wallpaper"] == "custom" and not self.wallpaper_path.exists():
            self.theme["wallpaper"] = "art"
        self._save()

    def set_wallpaper(self, data: bytes | None):
        if data:
            if len(data) > 12 * 1024 * 1024:
                raise ValueError(t("Resim çok büyük (en fazla 12 MB)."))
            self.wallpaper_path.write_bytes(data)
            self.theme["wallpaper"] = "custom"
        else:
            self.wallpaper_path.unlink(missing_ok=True)
            if self.theme["wallpaper"] == "custom":
                self.theme["wallpaper"] = "art"
        self.theme["wp_v"] = int(self.wallpaper_path.stat().st_mtime) if self.wallpaper_path.exists() else 0
        self._save()

    def state(self) -> dict:
        th = dict(self.theme)
        th["wp_v"] = int(self.wallpaper_path.stat().st_mtime) if self.wallpaper_path.exists() else 0
        return {"layouts": {m: self.pages(m) for m in MODES}, "custom": sorted(self.layouts), "theme": th,
                "grid": [COLS, ROWS]}
