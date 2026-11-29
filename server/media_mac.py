"""macOS medya kontrolü.

1) MediaRemote (sistemin "Şu an çalan" bilgisi) — mediaremote-adapter üzerinden. macOS 15.4'ten beri Apple bu bilgiyi
   sadece kendi imzaladığı programlara veriyor; adaptör Apple imzalı /usr/bin/perl içinde küçük bir framework
   yükleyerek çalışır (https://github.com/ungive/mediaremote-adapter, BSD-3). Spotify, Music, Chrome/Safari/Firefox
   (YouTube Music), Podcasts, VLC… hepsini görür.
2) Adaptör yoksa ya da bir macOS güncellemesi onu bozarsa: AppleScript ile Spotify ve Music.
"""
import asyncio
import base64
import hashlib
import json
import time

from paths import ADAPTER_DIR

PERL = "/usr/bin/perl"
BUNDLES = {
    "com.spotify.client": "Spotify", "com.apple.Music": "Music", "com.apple.podcasts": "Podcasts", "com.apple.TV": "TV",
    "com.google.Chrome": "Chrome", "com.apple.Safari": "Safari", "com.apple.WebKit.GPU": "Safari", "org.mozilla.firefox": "Firefox",
    "com.microsoft.edgemac": "Edge", "com.brave.Browser": "Brave", "company.thebrowser.Browser": "Arc", "com.operasoftware.Opera": "Opera",
    "com.vivaldi.Vivaldi": "Vivaldi", "org.videolan.vlc": "VLC", "com.tidal.desktop": "TIDAL", "com.colliderli.iina": "IINA",
    "com.github.th-ch.youtube-music": "YouTube Music",
}
# MRMediaRemoteCommand numaraları
CMD = {"toggle": 2, "next": 4, "prev": 5}
CMD_SEEK = 24

APPLESCRIPT = """
on info(appName)
  if application appName is running then
    tell application appName
      try
        set st to player state as text
        if st is "stopped" then return ""
        set t to current track
        set d to duration of t
        return appName & tab & st & tab & (name of t) & tab & (artist of t) & tab & (album of t) & tab & (d as text) & tab & (player position as text)
      end try
    end tell
  end if
  return ""
end info
set a to info("Spotify")
if a is "" then set a to info("Music")
return a
"""


def app_label(bundle_id: str) -> str:
    if not bundle_id:
        return ""
    return BUNDLES.get(bundle_id) or bundle_id.rsplit(".", 1)[-1].replace("-", " ").title()


async def _run(*args, timeout=5.0) -> tuple[int, str]:
    p = await asyncio.create_subprocess_exec(*args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    try:
        out, err = await asyncio.wait_for(p.communicate(), timeout)
    except asyncio.TimeoutError:
        p.kill()
        return -1, "timeout"
    return p.returncode, (out or err).decode("utf-8", "replace").strip()


def _num(s) -> float:
    try:
        return float(str(s).replace(",", "."))
    except ValueError:
        return 0.0


class Media:
    def __init__(self):
        self.info: dict = {}
        self.proc: asyncio.subprocess.Process | None = None
        self.task: asyncio.Task | None = None
        self.adapter_ok = False
        self.error = ""
        self.preferred = None
        self.art: bytes | None = None
        self.art_mime = "image/jpeg"
        self.art_ver = ""
        self._art_src = None
        self._as = None        # AppleScript yedeği: son okunan bilgi
        self._as_app = ""

    # ------------------------------------------------------------------ adaptör
    def _adapter(self):
        pl = ADAPTER_DIR / "mediaremote-adapter.pl"
        fw = ADAPTER_DIR / "MediaRemoteAdapter.framework"
        return (str(pl), str(fw)) if pl.is_file() and fw.is_dir() else None

    async def start(self):
        if self.task is None and self._adapter():
            self.task = asyncio.create_task(self._stream_loop())

    async def _stream_loop(self):
        pl, fw = self._adapter()
        fails = 0
        while True:
            started = time.time()
            try:
                self.proc = await asyncio.create_subprocess_exec(
                    PERL, pl, fw, "stream", "--micros", "--debounce=80",
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, limit=64 * 1024 * 1024)
                self.adapter_ok = True
                while True:
                    line = await self.proc.stdout.readline()
                    if not line:
                        break
                    try:
                        msg = json.loads(line)
                    except ValueError:
                        continue
                    payload = msg.get("payload") or {}
                    if not msg.get("diff"):
                        self.info = {}
                    for k, v in payload.items():
                        if v is None:
                            self.info.pop(k, None)
                        else:
                            self.info[k] = v
                    self._update_art()
                err = (await self.proc.stderr.read()).decode("utf-8", "replace").strip()
                await self.proc.wait()
                self.error = err[-300:] if err else f"adapter exited ({self.proc.returncode})"
            except asyncio.CancelledError:
                if self.proc and self.proc.returncode is None:
                    self.proc.terminate()
                raise
            except Exception as e:
                self.error = f"{type(e).__name__}: {e}"
            self.adapter_ok = False
            self.info = {}
            fails = fails + 1 if time.time() - started < 10 else 0
            await asyncio.sleep(min(60, 2 ** min(fails, 6)))

    def _update_art(self):
        data = self.info.get("artworkData")
        if data is self._art_src:
            return
        self._art_src = data
        if not data:
            self.art, self.art_ver = None, ""
            return
        try:
            raw = base64.b64decode(data)
        except Exception:
            return
        self.art = raw
        self.art_mime = self.info.get("artworkMimeType") or ("image/png" if raw.startswith(b"\x89PNG") else "image/jpeg")
        self.art_ver = hashlib.md5(raw).hexdigest()[:12]

    def _supported(self, cid: int) -> bool:
        cmds = self.info.get("supportedCommands")
        if not isinstance(cmds, list):
            return True  # bilinmiyorsa dene
        return any(c.get("id") == cid and c.get("enabled", True) for c in cmds if isinstance(c, dict))

    # ------------------------------------------------------------------ AppleScript yedeği
    async def _applescript(self):
        code, out = await _run("osascript", "-e", APPLESCRIPT, timeout=4)
        if code != 0 or not out:
            self._as = None
            return
        parts = out.split("\t")
        if len(parts) < 7:
            self._as = None
            return
        app, st, title, artist, album, dur, pos = parts[:7]
        d = _num(dur)
        if app == "Spotify":
            d /= 1000  # Spotify süreyi milisaniye verir
        self._as_app = app
        self._as = {"app": app, "playing": st == "playing", "title": title, "artist": artist, "album": album,
                    "duration": d, "position": _num(pos)}

    # ------------------------------------------------------------------ ortak
    async def snapshot(self) -> dict:
        out = {"available": False, "sources": [], "preferred": self.preferred}
        if self.adapter_ok:
            i = self.info
            if not i.get("title"):
                return out
            bid = i.get("parentApplicationBundleIdentifier") or i.get("bundleIdentifier") or ""
            label = app_label(bid)
            dur = (i.get("durationMicros") or 0) / 1e6
            pos = (i.get("elapsedTimeMicros") or 0) / 1e6
            playing = bool(i.get("playing"))
            ts = i.get("timestampEpochMicros")
            if playing and ts:
                pos += max(0.0, time.time() - ts / 1e6) * float(i.get("playbackRate") or 1)
            out["sources"] = [{"id": bid, "label": label, "playing": playing}]
            out.update(available=True, source=bid, source_label=label, title=str(i.get("title") or ""),
                       artist=str(i.get("artist") or ""), album=str(i.get("album") or ""), playing=playing,
                       position=max(0.0, min(pos, dur) if dur else pos), duration=max(0.0, dur),
                       can_seek=dur > 0 and self._supported(CMD_SEEK), can_next=self._supported(CMD["next"]),
                       can_prev=self._supported(CMD["prev"]), art=self.art_ver if self.art else None)
            return out
        # adaptör yok ya da çalışmıyor: AppleScript (Spotify, Music)
        await self._applescript()
        a = self._as
        if self.art and not self.adapter_ok:
            self.art, self.art_ver = None, ""
        if not a:
            if self.error:
                out["error"] = self.error
            return out
        out["sources"] = [{"id": a["app"], "label": a["app"], "playing": a["playing"]}]
        out.update(available=True, source=a["app"], source_label=a["app"], title=a["title"], artist=a["artist"],
                   album=a["album"], playing=a["playing"], position=min(a["position"], a["duration"] or a["position"]),
                   duration=a["duration"], can_seek=a["duration"] > 0, can_next=True, can_prev=True, art=None)
        return out

    async def command(self, action: str, value=None):
        if action == "select_source":
            self.preferred = value or None
            return
        if self.adapter_ok:
            pl, fw = self._adapter()
            if action in CMD:
                await _run(PERL, pl, fw, "send", str(CMD[action]))
            elif action == "seek" and value is not None:
                await _run(PERL, pl, fw, "seek", str(int(float(value) * 1_000_000)))
            return
        app = self._as_app
        if not app:
            return
        verb = {"toggle": "playpause", "next": "next track", "prev": "previous track"}.get(action)
        if verb:
            await _run("osascript", "-e", f'tell application "{app}" to {verb}')
        elif action == "seek" and value is not None:
            await _run("osascript", "-e", f'tell application "{app}" to set player position to {float(value):.2f}')
