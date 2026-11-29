"""macOS smoke test (CI on macos-latest).

Checks the macOS implementations against the real system:
  * mediaremote-adapter "test" (is MediaRemote reachable through /usr/bin/perl on this macOS?)
  * media_mac (adapter stream), audio_mac (AppleScript volume), clipboard_mac (NSPasteboard / pbcopy)
  * keys (System Events; needs Accessibility, so a permission error is accepted)
  * stats / netinfo / i18n / modes
  * the full server with the bundled plugins (calendar .ics, fake Home Assistant, focus, notifications = unsupported)
  * the control app: single instance + LaunchAgent autostart
Run tools/build-mediaremote-adapter.sh first.
"""
import asyncio
import json
import os
import platform
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "server"), str(ROOT / "app"), str(ROOT / "tests")]
DATA = Path(tempfile.mkdtemp(prefix="md-data-"))
os.environ["MINIDESKTOP_DATA"] = str(DATA)
ADAPTER = ROOT / "vendor" / "mediaremote-adapter"
PASSED, NOTES = [], []


def ok(name):
    PASSED.append(name)
    print(f"  ✓ {name}", flush=True)


def note(text):
    NOTES.append(text)
    print(f"  • {text}", flush=True)


def test_adapter():
    pl, fw, client = ADAPTER / "mediaremote-adapter.pl", ADAPTER / "MediaRemoteAdapter.framework", ADAPTER / "MediaRemoteAdapterTestClient"
    assert pl.is_file() and fw.is_dir() and client.is_file(), "run tools/build-mediaremote-adapter.sh first"
    r = subprocess.run(["/usr/bin/perl", str(pl), str(fw), str(client), "test"], capture_output=True, timeout=60)
    assert r.returncode == 0, f"adapter test failed ({r.returncode}): {r.stderr.decode()[-500:]}"
    ok(f"MediaRemote adapter works on macOS {platform.mac_ver()[0]} ({platform.machine()})")
    r = subprocess.run(["/usr/bin/perl", str(pl), str(fw), "get"], capture_output=True, timeout=30)
    assert r.returncode == 0, r.stderr.decode()[-300:]
    json.loads(r.stdout or b"null")
    ok("MediaRemote adapter: get returns JSON")


async def test_media_audio():
    from media_mac import Media, app_label
    assert app_label("com.spotify.client") == "Spotify" and app_label("com.google.Chrome") == "Chrome"
    m = Media()
    await m.start()
    for _ in range(40):
        await asyncio.sleep(0.25)
        if m.adapter_ok:
            break
    snap = await m.snapshot()
    assert m.adapter_ok, f"adapter stream not running: {m.error}"
    assert "error" not in snap, snap
    ok(f"media: adapter stream running (now playing: {snap.get('title') or 'nothing'})")
    m.task.cancel()

    from audio_mac import Audio
    a = Audio()
    s = await a.snapshot()
    if "error" in s:
        note(f"audio: AppleScript volume not available on this runner: {s['error']}")
    else:
        assert s["per_app"] is False and s["apps"] == []
        if s["master"].get("fixed"):
            note("audio: output device has a fixed volume on this runner")
        else:
            await a.command("master_volume", value=0.33)
            s2 = await a.snapshot()
            assert abs(s2["master"]["volume"] - 0.33) < 0.02, s2
            ok("audio: set and read the main volume (AppleScript)")


def test_desktop_bits():
    import clipboard
    seq1 = clipboard.clipboard_seq()
    clipboard.clipboard_set("MiniDesktop çğş test")
    time.sleep(0.3)
    seq2 = clipboard.clipboard_seq()
    assert clipboard.clipboard_get() == "MiniDesktop çğş test", clipboard.clipboard_get()
    assert seq1 is not None and seq2 is not None and seq2 > seq1, (seq1, seq2)
    ok("clipboard: pbcopy / NSPasteboard round trip (UTF-8) and change counter")
    import keys
    try:
        keys.send("ctrl+shift+f9")
        ok("keys: System Events key code sent")
    except RuntimeError as e:
        note(f"keys: {e}")
    import stats
    snap = stats.Stats().snapshot()
    assert snap["cpu"]["name"] and snap["cpu"]["name"] != "CPU" and snap["ram"]["total"] > 0, snap["cpu"]
    ok(f"stats: cpu '{snap['cpu']['name']}'")
    import netinfo
    ok(f"netinfo: primary ip {netinfo.primary_ip()}")
    import i18n
    assert i18n._system_lang() in ("en", "tr")
    ok(f"i18n: system language '{i18n._system_lang()}' from AppleLanguages")


def http(path, body=None, port=8799):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read())


async def wait_state(ws, pred, timeout=25):
    end = time.time() + timeout
    last = None
    while time.time() < end:
        try:
            m = json.loads(await asyncio.wait_for(ws.recv(), max(0.1, end - time.time())))
        except asyncio.TimeoutError:
            break
        if m.get("type") == "error":
            raise AssertionError(m)
        if m.get("type") == "state":
            last = m
            if pred(m):
                return m
    raise AssertionError(f"timed out; last state: {json.dumps({k: (last or {}).get(k) for k in ('media', 'audio', 'plugins')}, ensure_ascii=False)[:1500]}")


async def test_server():
    import fake_ha
    import make_ics
    import websockets
    env = {**os.environ, "MINIDESKTOP_PORT": "8799"}
    proc = subprocess.Popen([sys.executable, str(ROOT / "server" / "main.py"), "--no-browser"], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        info = None
        for _ in range(80):
            await asyncio.sleep(0.5)
            try:
                info = await asyncio.to_thread(http, "/api/admin/info")
                break
            except Exception:
                if proc.poll() is not None:
                    raise RuntimeError(proc.stdout.read().decode())
        assert info and info["pin"], info
        ok("server: admin API up")
        token = (await asyncio.to_thread(http, "/api/pair", {"pin": info["pin"], "name": "ci"}))["token"]
        fake_ha.start(8797)
        ics = DATA / "sample.ics"
        make_ics.make(str(ics))
        await asyncio.to_thread(http, "/api/admin/plugins", {"action": "settings", "id": "calendar", "value": {"calendars": f"Work | {ics}"}})
        await asyncio.to_thread(http, "/api/admin/plugins", {"action": "settings", "id": "homeassistant",
                                                             "value": {"url": "http://127.0.0.1:8797", "token": fake_ha.TOKEN, "poll": 2}})
        async with websockets.connect(f"ws://127.0.0.1:8799/ws?token={token}") as ws:
            st = await wait_state(ws, lambda m: m.get("stats", {}).get("cpu") and m.get("audio"))
            assert "error" not in (st.get("media") or {}), st["media"]
            ok("server: WebSocket state with media, audio and stats")
            st = await wait_state(ws, lambda m: ((m.get("plugins") or {}).get("calendar") or {}).get("events")
                                  and ((m.get("plugins") or {}).get("homeassistant") or {}).get("entities"))
            titles = [e["title"] for e in st["plugins"]["calendar"]["events"]]
            assert "Design review" in titles and titles.count("Stand-up") >= 5 and "Cancelled thing" not in titles, titles
            ok("calendar plugin: recurring events from .ics")
            await ws.send(json.dumps({"type": "cmd", "target": "plugin", "plugin": "homeassistant", "action": "toggle", "value": {"id": "switch.fan"}}))
            await wait_state(ws, lambda m: {e["id"]: e for e in m["plugins"]["homeassistant"]["entities"]}["switch.fan"]["state"] == "on")
            ok("homeassistant plugin: toggle via REST")
            await ws.send(json.dumps({"type": "cmd", "target": "plugin", "plugin": "focus", "action": "start"}))
            await wait_state(ws, lambda m: m["plugins"]["focus"]["running"])
            ok("focus plugin: timer runs")
            st = await wait_state(ws, lambda m: (m["plugins"].get("notifications") or {}).get("access") == "unsupported")
            ok("notifications plugin: reports 'unsupported' on macOS")
        await asyncio.to_thread(http, "/api/admin/shutdown", {})
        proc.wait(timeout=20)
        ok("server: clean shutdown")
    finally:
        if proc.poll() is None:
            proc.kill()


def test_control_app():
    import control
    inst = control.SingleInstance()
    assert inst.claim() is True
    second = control.SingleInstance()
    assert second.claim() is False
    time.sleep(0.3)
    assert inst.show_requested() is True
    ok("control app: single instance (Unix socket)")
    agent = control.LAUNCH_AGENT
    existed = agent.exists()
    control.autostart_set(True)
    text = agent.read_text()
    assert "--tray" in text and "com.minidesktop.app" in text
    subprocess.run(["plutil", "-lint", str(agent)], check=True, capture_output=True)
    if not existed:
        control.autostart_set(False)
        assert not agent.exists()
    ok("control app: LaunchAgent autostart (valid plist)")


async def main():
    print(f"macOS smoke test — macOS {platform.mac_ver()[0]} {platform.machine()}, Python {sys.version.split()[0]}", flush=True)
    test_adapter()
    await test_media_audio()
    test_desktop_bits()
    await test_server()
    test_control_app()
    print(f"\nAll {len(PASSED)} checks passed." + (f" Notes: {len(NOTES)}" if NOTES else ""))


if __name__ == "__main__":
    asyncio.run(main())
