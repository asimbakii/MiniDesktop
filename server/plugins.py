"""Widget eklentileri.

Bir eklenti, içinde manifest.json olan bir klasördür:
  plugins/<id>/manifest.json   ad, simge, varsayılan boyut, ayarlar
  plugins/<id>/widget.js       tablet tarafı (MiniDesktop.widget(...) ile kaydolur)
  plugins/<id>/widget.css      isteğe bağlı
  plugins/<id>/provider.py     isteğe bağlı PC tarafı: setup(ctx) -> nesne (state / command / run / stop)

Aranan yerler: uygulamayla gelen plugins/ ve veri klasöründeki plugins/ (kullanıcının ekledikleri).
Rehber: docs/PLUGINS.md
"""
import asyncio
import importlib.util
import json
import re
import traceback
from pathlib import Path

import i18n
from i18n import t

_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,40}$")
_SETTING_TYPES = ("text", "password", "number", "bool", "url", "select", "textarea")


def _loc(v, default=""):
    """{"tr": .., "en": ..} ya da düz metin -> geçerli dildeki metin."""
    if isinstance(v, dict):
        lang = i18n.lang()
        return str(v.get(lang) or v.get("en") or next(iter(v.values()), default))
    return str(v or default)


class Ctx:
    """Sağlayıcıya verilen bağlam."""

    def __init__(self, plugin: "Plugin", push):
        self._p = plugin
        self.id = plugin.id
        self.dir = plugin.dir
        self.data_dir = plugin.data_dir
        self.push = push

    @property
    def settings(self) -> dict:
        return self._p.settings()

    @property
    def lang(self) -> str:
        return i18n.lang()

    def log(self, *a):
        print(f"[eklenti:{self.id}]", *a, flush=True)


class Plugin:
    def __init__(self, folder: Path, manifest: dict, store: "Plugins", builtin: bool):
        self.dir = folder
        self.m = manifest
        self.id = manifest["id"]
        self.builtin = builtin
        self.store = store
        self.data_dir = store.data_dir / "plugin-data" / self.id
        self.provider = None
        self.task: asyncio.Task | None = None
        self.error = ""

    # ---- bilgiler
    def settings(self) -> dict:
        saved = self.store.cfg.get("settings", {}).get(self.id, {})
        return {s["key"]: saved.get(s["key"], s.get("default")) for s in self.m.get("settings", []) if s.get("key")}

    @property
    def enabled(self) -> bool:
        return self.id not in self.store.cfg.get("disabled", [])

    def version(self) -> str:
        files = [self.dir / "manifest.json"] + [self.dir / f for f in (self.m.get("js"), self.m.get("css")) if f]
        return str(int(max((f.stat().st_mtime for f in files if f.exists()), default=0)))

    def widget_info(self) -> dict:
        size = self.m.get("size") or [4, 4]
        v = self.version()
        return {"id": "p-" + self.id, "plugin": self.id, "name": _loc(self.m.get("name"), self.id),
                "icon": str(self.m.get("icon", "🧩"))[:8],
                "size": [max(2, min(12, int(size[0]))), max(2, min(8, int(size[1])))],
                "js": f"/plugins/{self.id}/{self.m['js']}?v={v}" if self.m.get("js") else None,
                "css": f"/plugins/{self.id}/{self.m['css']}?v={v}" if self.m.get("css") else None}

    def admin_info(self) -> dict:
        saved = self.store.cfg.get("settings", {}).get(self.id, {})
        settings = []
        for s in self.m.get("settings", []):
            item = {"key": s["key"], "type": s.get("type", "text"), "label": _loc(s.get("label"), s["key"]),
                    "help": _loc(s.get("help")), "options": s.get("options", [])}
            val = saved.get(s["key"], s.get("default"))
            # parolalar panele geri gönderilmez, sadece ayarlı olup olmadığı
            item["value"] = ("" if val in (None, "") else "••••••") if item["type"] == "password" else val
            settings.append(item)
        return {"id": self.id, "name": _loc(self.m.get("name"), self.id), "icon": self.m.get("icon", "🧩"),
                "description": _loc(self.m.get("description")), "version": self.m.get("version", ""),
                "author": self.m.get("author", ""), "builtin": self.builtin, "enabled": self.enabled,
                "error": self.error, "settings": settings, "path": str(self.dir)}

    # ---- sağlayıcı
    async def start(self):
        if not self.enabled or not self.m.get("provider"):
            return
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            spec = importlib.util.spec_from_file_location(f"mdplugin_{self.id.replace('-', '_')}", self.dir / self.m["provider"])
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            self.provider = mod.setup(Ctx(self, self.store.push))
            if hasattr(self.provider, "run"):
                self.task = asyncio.create_task(self._guard(self.provider.run()))
            self.error = ""
        except Exception as e:
            self.provider = None
            self.error = f"{type(e).__name__}: {e}"
            traceback.print_exc()

    async def _guard(self, coro):
        try:
            await coro
        except asyncio.CancelledError:
            raise
        except Exception as e:
            self.error = f"{type(e).__name__}: {e}"
            traceback.print_exc()
            self.store.push()

    async def stop(self):
        if self.task:
            self.task.cancel()
            self.task = None
        if self.provider and hasattr(self.provider, "stop"):
            try:
                r = self.provider.stop()
                if asyncio.iscoroutine(r):
                    await r
            except Exception:
                traceback.print_exc()
        self.provider = None

    def state(self):
        if self.error and not self.provider:
            return {"error": self.error}
        if self.provider and hasattr(self.provider, "state"):
            try:
                return self.provider.state()
            except Exception as e:
                return {"error": str(e)}
        return None


class Plugins:
    def __init__(self, app_dir: Path, data_dir: Path, push):
        self.data_dir = data_dir
        self.push = push
        self.cfg_path = data_dir / "plugins.json"
        self.dirs = [(app_dir / "plugins", True), (data_dir / "plugins", False)]
        try:
            self.cfg = json.loads(self.cfg_path.read_text("utf-8"))
        except Exception:
            self.cfg = {"disabled": [], "settings": {}}
        self.items: dict[str, Plugin] = {}
        self.scan()

    def scan(self):
        found = {}
        for base, builtin in self.dirs:
            if not base.is_dir():
                continue
            for folder in sorted(base.iterdir()):
                mf = folder / "manifest.json"
                if not mf.is_file():
                    continue
                try:
                    m = json.loads(mf.read_text("utf-8"))
                    if not _ID.match(str(m.get("id", ""))):
                        raise ValueError("manifest id")
                    for key in ("js", "css", "provider"):
                        if m.get(key) and (".." in m[key] or not (folder / m[key]).is_file()):
                            raise ValueError(f"{key}: {m[key]}")
                except Exception as e:
                    print(f"[eklenti] {folder.name} atlandı: {e}")
                    continue
                if m["id"] in found and found[m["id"]].builtin and not builtin:
                    print(f"[eklenti] {m['id']}: kullanıcı klasöründeki sürüm kullanılıyor")
                found[m["id"]] = Plugin(folder, m, self, builtin)
        self.items = found

    def _save(self):
        self.cfg_path.write_text(json.dumps(self.cfg, indent=1, ensure_ascii=False), "utf-8")

    async def start(self):
        for p in self.items.values():
            await p.start()

    async def stop(self):
        for p in self.items.values():
            await p.stop()

    async def set_enabled(self, pid: str, on: bool):
        p = self.items.get(pid)
        if not p:
            raise ValueError(t("Eklenti bulunamadı."))
        dis = set(self.cfg.get("disabled", []))
        dis.discard(pid) if on else dis.add(pid)
        self.cfg["disabled"] = sorted(dis)
        self._save()
        await p.stop()
        if on:
            await p.start()
        self.push()

    async def set_settings(self, pid: str, values: dict):
        p = self.items.get(pid)
        if not p:
            raise ValueError(t("Eklenti bulunamadı."))
        cur = self.cfg.setdefault("settings", {}).setdefault(pid, {})
        for s in p.m.get("settings", []):
            k = s.get("key")
            if k not in values:
                continue
            v = values[k]
            typ = s.get("type", "text")
            if typ == "password" and v == "••••••":
                continue  # değişmedi
            if typ == "bool":
                v = bool(v)
            elif typ == "number":
                try:
                    v = float(v)
                except (TypeError, ValueError):
                    raise ValueError(t("{name} bir sayı olmalı.", name=_loc(s.get("label"), k)))
            elif typ == "select" and v not in s.get("options", []):
                continue
            else:
                v = str(v)[:8000]
            cur[k] = v
        self._save()
        await p.stop()
        await p.start()
        self.push()

    async def reload(self):
        await self.stop()
        self.scan()
        await self.start()
        self.push()

    async def command(self, pid: str, action: str, value):
        p = self.items.get(pid)
        if not p or not p.provider or not hasattr(p.provider, "command"):
            raise ValueError(t("Eklenti hazır değil."))
        r = p.provider.command(action, value)
        if asyncio.iscoroutine(r):
            r = await r
        self.push()
        return r

    async def asset(self, pid: str, name: str):
        """Sağlayıcının tablete sunduğu dosya (ör. uygulama simgesi): provider.asset(name) -> (bytes, mime) | None"""
        p = self.items.get(pid)
        if not p or not p.provider or not hasattr(p.provider, "asset"):
            return None
        r = p.provider.asset(name)
        if asyncio.iscoroutine(r):
            r = await r
        return r

    def file(self, pid: str, name: str) -> Path | None:
        p = self.items.get(pid)
        if not p or not p.enabled:
            return None
        f = (p.dir / name).resolve()
        if p.dir.resolve() not in f.parents or not f.is_file() or f.suffix.lower() == ".py":
            return None
        return f

    def widgets(self) -> list:
        return [p.widget_info() for p in self.items.values() if p.enabled and p.m.get("js")]

    def state(self) -> dict:
        return {p.id: p.state() for p in self.items.values() if p.enabled and p.m.get("provider")}

    def admin_state(self) -> list:
        return [p.admin_info() for p in self.items.values()]

    @property
    def user_dir(self) -> Path:
        return self.dirs[1][0]
