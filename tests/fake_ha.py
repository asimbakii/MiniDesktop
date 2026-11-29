"""A tiny fake Home Assistant REST API for tests (stdlib only).

    python tests/fake_ha.py 8798     -> serves until killed; token is "test-token"
"""
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TOKEN = "test-token"
STATES = {
    "light.desk": {"state": "on", "attributes": {"friendly_name": "Desk lamp", "brightness": 128, "supported_color_modes": ["brightness"]}},
    "switch.fan": {"state": "off", "attributes": {"friendly_name": "Fan plug"}},
    "scene.movie": {"state": "scening", "attributes": {"friendly_name": "Movie night"}},
    "sensor.room_temp": {"state": "22.5", "attributes": {"friendly_name": "Room temperature", "unit_of_measurement": "°C"}},
    "climate.office": {"state": "heat", "attributes": {"friendly_name": "Office", "current_temperature": 21, "temperature": 22, "target_temp_step": 0.5}},
}
CALLS = []


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _auth(self):
        if self.headers.get("Authorization") != f"Bearer {TOKEN}":
            self.send_response(401)
            self.end_headers()
            return False
        return True

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if not self._auth():
            return
        if self.path == "/api/states":
            self._json([{"entity_id": k, **v} for k, v in STATES.items()])
        else:
            self._json({"message": "not found"}, 404)

    def do_POST(self):
        if not self._auth():
            return
        n = int(self.headers.get("Content-Length") or 0)
        data = json.loads(self.rfile.read(n) or b"{}")
        parts = self.path.strip("/").split("/")  # api/services/<domain>/<service>
        if len(parts) != 4 or parts[1] != "services":
            return self._json({"message": "not found"}, 404)
        domain, service = parts[2], parts[3]
        CALLS.append((domain, service, data))
        eid = data.get("entity_id")
        st = STATES.get(eid)
        if st:
            if service == "toggle":
                st["state"] = "off" if st["state"] == "on" else "on"
            elif service == "turn_on" and domain == "light":
                st["state"] = "on"
                if "brightness_pct" in data:
                    st["attributes"]["brightness"] = round(data["brightness_pct"] * 255 / 100)
            elif service == "set_temperature":
                st["attributes"]["temperature"] = data["temperature"]
        self._json([])


def start(port: int):
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == "__main__":
    start(int(sys.argv[1]) if len(sys.argv) > 1 else 8798)
    threading.Event().wait()
