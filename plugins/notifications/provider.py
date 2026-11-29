"""Notifications plugin — PC side.

Windows: reads the Action Center through UserNotificationListener (WinRT) and can dismiss items there.
Linux:   watches org.freedesktop.Notifications.Notify calls on the session bus (D-Bus monitor).
"""
import asyncio
import sys
import time

MAX_TEXT = 400


def _clip(s, n=MAX_TEXT):
    s = (s or "").strip()
    return s if len(s) <= n else s[: n - 1] + "…"


# ------------------------------------------------------------------ Windows
class WinSource:
    can_dismiss = True

    def __init__(self):
        from winrt.windows.ui.notifications.management import UserNotificationListener
        self.listener = UserNotificationListener.current
        self.apps = {}  # app_key -> AppInfo (simge için)

    async def access(self) -> str:
        st = int(self.listener.get_access_status())
        if st == 0:  # henüz sorulmadı
            st = int(await self.listener.request_access_async())
        return {1: "allowed", 2: "denied"}.get(st, "unknown")

    async def fetch(self) -> list:
        from winrt.windows.ui.notifications import KnownNotificationBindings, NotificationKinds
        out = []
        for n in await self.listener.get_notifications_async(NotificationKinds.TOAST):
            try:
                info = n.app_info
                app = info.display_info.display_name if info else ""
                key = (info.app_user_model_id if info else "") or app
                if info:
                    self.apps[key] = info
                texts = []
                binding = n.notification.visual.get_binding(KnownNotificationBindings.toast_generic)
                if binding:
                    texts = [e.text for e in binding.get_text_elements() if e.text]
                out.append({"id": int(n.id), "app": app or "?", "app_key": key, "time": n.creation_time.timestamp(),
                            "title": _clip(texts[0] if texts else "", 120), "body": _clip("\n".join(texts[1:]))})
            except Exception:
                continue
        return out

    def dismiss(self, nid: int):
        self.listener.remove_notification(int(nid))

    async def icon(self, key: str):
        info = self.apps.get(key)
        if not info:
            return None
        from winrt.windows.foundation import Size
        from winrt.windows.storage.streams import Buffer, InputStreamOptions
        ref = info.display_info.get_logo(Size(64, 64))
        stream = await ref.open_read_async()
        size = stream.size
        if not size:
            return None
        buf = Buffer(size)
        await stream.read_async(buf, size, InputStreamOptions.READ_AHEAD)
        return bytes(buf)[: buf.length], stream.content_type or "image/png"


# ------------------------------------------------------------------ Linux
class LinuxSource:
    can_dismiss = False  # başka bir bildirim sunucusunun geçmişi silinemez; sadece listeden kaldırılır

    def __init__(self, on_new):
        self.on_new = on_new
        self.items = []
        self.counter = 0
        self.bus = None
        self.error = ""

    async def start(self):
        from dbus_next import Message, MessageType
        from dbus_next.aio import MessageBus
        self.bus = await MessageBus().connect()
        rule = "type='method_call',interface='org.freedesktop.Notifications',member='Notify'"
        reply = await self.bus.call(Message(destination="org.freedesktop.DBus", path="/org/freedesktop/DBus",
                                            interface="org.freedesktop.DBus.Monitoring", member="BecomeMonitor",
                                            signature="asu", body=[[rule], 0]))
        if reply.message_type == MessageType.ERROR:
            raise RuntimeError(reply.body[0] if reply.body else reply.error_name)
        self.bus.add_message_handler(self._on_message)

    def _on_message(self, msg):
        # Monitor bağlantısı hiçbir şey göndermemeli (yoksa bus bağlantıyı keser): her mesajı "işlendi" say,
        # böylece dbus-next kendiliğinden "bilinmeyen metot" yanıtı göndermez.
        try:
            if msg.member != "Notify" or len(msg.body) < 5:
                return True
            app, _replaces, _icon, summary, body = msg.body[:5]
            self.counter += 1
            self.items.insert(0, {"id": self.counter, "app": app or "?", "app_key": app or "?", "time": time.time(),
                                  "title": _clip(summary, 120), "body": _clip(body)})
            del self.items[200:]
            self.on_new()
        except Exception:
            pass
        return True

    async def access(self) -> str:
        return "allowed" if self.bus else "unknown"

    async def fetch(self) -> list:
        return list(self.items)

    def dismiss(self, nid: int):
        self.items = [i for i in self.items if i["id"] != int(nid)]

    async def icon(self, key: str):
        return None

    def stop(self):
        if self.bus:
            self.bus.disconnect()


# ------------------------------------------------------------------ macOS
class MacSource:
    """macOS başka uygulamaların bildirimlerini okumaya izin veren bir API sunmuyor."""
    can_dismiss = False

    async def access(self) -> str:
        return "unsupported"

    async def fetch(self) -> list:
        return []

    def dismiss(self, nid):
        pass

    async def icon(self, key):
        return None


# ------------------------------------------------------------------ provider
class Notifications:
    def __init__(self, ctx):
        self.ctx = ctx
        self.items = []
        self.access = "unknown"
        self.error = ""
        self.sig = ""
        self.wake = asyncio.Event()
        if sys.platform == "win32":
            self.src = WinSource()
        elif sys.platform == "darwin":
            self.src = MacSource()
        else:
            self.src = LinuxSource(self.wake.set)
        self.icons = {}

    def _excluded(self) -> set:
        return {x.strip().lower() for x in str(self.ctx.settings.get("exclude") or "").splitlines() if x.strip()}

    async def run(self):
        if isinstance(self.src, LinuxSource):
            try:
                await self.src.start()
            except Exception as e:
                self.access, self.error = "unavailable", str(e)
                self.ctx.push()
                return
        while True:
            try:
                self.access = await self.src.access()
                self.error = ""
                items = await self.src.fetch() if self.access == "allowed" else []
            except Exception as e:
                items, self.error = [], f"{type(e).__name__}: {e}"
            ex = self._excluded()
            items = [i for i in items if i["app"].lower() not in ex]
            items.sort(key=lambda i: i["time"], reverse=True)
            keep = int(self.ctx.settings.get("keep") or 50)
            self.items = items[:max(5, min(200, keep))]
            sig = repr((self.access, self.error, [(i["id"], i["title"]) for i in self.items]))
            if sig != self.sig:
                self.sig = sig
                self.ctx.push()
            self.wake.clear()
            try:
                await asyncio.wait_for(self.wake.wait(), 2)
            except asyncio.TimeoutError:
                pass

    def state(self):
        show = self.ctx.settings.get("show_content", True)
        items = [dict(i, title=i["title"] if show else "", body=i["body"] if show else "") for i in self.items]
        latest = self.items[0] if self.items else None
        return {"access": self.access, "error": self.error, "items": items, "can_dismiss": self.src.can_dismiss,
                "platform": sys.platform, "hidden": not show, "badge": len(self.items),
                "badge_title": f"{latest['app']}: {latest['title']}" if latest and show else (latest["app"] if latest else "")}

    async def command(self, action, value):
        if action == "dismiss":
            self.src.dismiss(int(value))
        elif action == "clear_app":
            for i in [i for i in self.items if i["app_key"] == value]:
                self.src.dismiss(i["id"])
        elif action == "clear_all":
            for i in list(self.items):
                self.src.dismiss(i["id"])
        else:
            raise ValueError(f"unknown action: {action}")
        self.wake.set()

    async def asset(self, name):
        # name = "icon-<app_key>"
        if not name.startswith("icon-"):
            return None
        key = name[5:]
        if key not in self.icons:
            try:
                self.icons[key] = await self.src.icon(key)
            except Exception:
                self.icons[key] = None
        return self.icons[key]

    def stop(self):
        if hasattr(self.src, "stop"):
            self.src.stop()


def setup(ctx):
    return Notifications(ctx)
