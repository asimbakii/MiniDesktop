"""Home Assistant plugin — PC side. Talks to the Home Assistant REST API with a long-lived access token.
The address and token stay on the PC; the tablet only gets entity names and states."""
import asyncio
import json
import urllib.error
import urllib.request

TOGGLE = {"light", "switch", "fan", "input_boolean", "media_player", "automation", "humidifier"}
RUN = {"scene", "script", "button", "input_button"}
SHOW = TOGGLE | RUN | {"sensor", "binary_sensor", "climate", "cover", "lock"}
AUTO = ("light", "switch", "fan", "scene", "script", "climate", "cover", "lock")


class HAError(Exception):
    pass


class HomeAssistant:
    def __init__(self, ctx):
        self.ctx = ctx
        self.entities = []
        self.error = ""
        self.wake = asyncio.Event()

    # ---- HTTP
    def _req(self, method, path, body=None):
        base = str(self.ctx.settings.get("url") or "").strip().rstrip("/")
        token = str(self.ctx.settings.get("token") or "").strip()
        if not base or not token:
            raise HAError("not configured")
        req = urllib.request.Request(base + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                raw = r.read()
        except urllib.error.HTTPError as e:
            if e.code == 401:
                raise HAError("401: the access token is not valid")
            raise HAError(f"HTTP {e.code}")
        except urllib.error.URLError as e:
            raise HAError(f"can't reach {base}: {e.reason}")
        return json.loads(raw) if raw else None

    def _wanted(self, states):
        lines = [x.strip() for x in str(self.ctx.settings.get("entities") or "").splitlines() if x.strip()]
        by_id = {s["entity_id"]: s for s in states}
        if lines:
            return [by_id[i] for i in lines if i in by_id]
        picked = [s for s in states if s["entity_id"].split(".")[0] in AUTO and not s.get("attributes", {}).get("hidden")]
        picked.sort(key=lambda s: (AUTO.index(s["entity_id"].split(".")[0]), s.get("attributes", {}).get("friendly_name", "")))
        return picked[:24]

    @staticmethod
    def _entity(s):
        a = s.get("attributes", {})
        domain = s["entity_id"].split(".")[0]
        e = {"id": s["entity_id"], "domain": domain, "state": s.get("state"), "name": a.get("friendly_name") or s["entity_id"]}
        if domain == "light":
            if a.get("brightness") is not None:
                e["brightness"] = round(a["brightness"] / 255 * 100)
            if a.get("rgb_color"):
                e["rgb"] = a["rgb_color"]
            e["dimmable"] = any(m != "onoff" for m in a.get("supported_color_modes", ["brightness"]))
        elif domain in ("sensor", "binary_sensor"):
            e["unit"] = a.get("unit_of_measurement", "")
            e["device_class"] = a.get("device_class", "")
        elif domain == "climate":
            e.update(current=a.get("current_temperature"), target=a.get("temperature"), unit=a.get("temperature_unit", "°C"),
                     step=a.get("target_temp_step") or 0.5)
        elif domain == "cover":
            e["position"] = a.get("current_position")
        return e

    async def refresh(self):
        try:
            states = await asyncio.to_thread(self._req, "GET", "/api/states")
            self.entities = [self._entity(s) for s in self._wanted(states) if s["entity_id"].split(".")[0] in SHOW]
            self.error = ""
        except HAError as e:
            self.error = str(e)
        except Exception as e:
            self.error = f"{type(e).__name__}: {e}"
        self.ctx.push()

    async def run(self):
        while True:
            if self.ctx.settings.get("url") and self.ctx.settings.get("token"):
                await self.refresh()
            secs = max(2.0, min(120.0, float(self.ctx.settings.get("poll") or 5)))
            self.wake.clear()
            try:
                await asyncio.wait_for(self.wake.wait(), secs)
            except asyncio.TimeoutError:
                pass

    def state(self):
        configured = bool(self.ctx.settings.get("url") and self.ctx.settings.get("token"))
        return {"configured": configured, "error": self.error, "entities": self.entities}

    async def _call(self, domain, service, data):
        await asyncio.to_thread(self._req, "POST", f"/api/services/{domain}/{service}", data)

    async def command(self, action, value):
        v = value or {}
        eid = str(v.get("id") if isinstance(v, dict) else v)
        e = next((x for x in self.entities if x["id"] == eid), None)
        if not e:
            raise ValueError("unknown entity")
        d = e["domain"]
        try:
            if action == "toggle":
                if d in RUN:
                    await self._call(d, "press" if d.endswith("button") else "turn_on", {"entity_id": eid})
                elif d == "lock":
                    await self._call("lock", "unlock" if e["state"] == "locked" else "lock", {"entity_id": eid})
                elif d == "cover":
                    await self._call("cover", "toggle", {"entity_id": eid})
                else:
                    await self._call(d if d in TOGGLE else "homeassistant", "toggle", {"entity_id": eid})
            elif action == "brightness" and d == "light":
                pct = max(1, min(100, int(v.get("value", 100))))
                await self._call("light", "turn_on", {"entity_id": eid, "brightness_pct": pct})
            elif action == "temp" and d == "climate":
                target = float(e.get("target") or e.get("current") or 21) + float(v.get("delta", 0))
                await self._call("climate", "set_temperature", {"entity_id": eid, "temperature": round(target, 1)})
            else:
                raise ValueError(f"unknown action: {action}")
        except HAError as err:
            raise ValueError(str(err))
        await asyncio.sleep(0.3)
        await self.refresh()


def setup(ctx):
    return HomeAssistant(ctx)
