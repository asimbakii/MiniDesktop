"""Calendar plugin — PC side.

Reads iCalendar (.ics) feeds: Google Calendar's "secret address in iCal format", Outlook's published
calendar link, any webcal:// / https:// feed or a local .ics file. Recurring events are expanded with
recurring-ical-events. The feed addresses stay on the PC; the tablet only gets the events.
"""
import asyncio
import hashlib
import time
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

COLORS = ["#4cc2ff", "#f472b6", "#4ade80", "#facc15", "#a78bfa", "#fb923c", "#2dd4bf", "#fb7185"]


def _parse_lines(text: str):
    out = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, _, src = line.rpartition("|") if "|" in line else ("", "", line)
        src = src.strip()
        name = name.strip() or (Path(src).stem if not src.startswith(("http", "webcal")) else "")
        out.append((name, src))
    return out


def _read(src: str) -> bytes:
    if src.startswith("webcal://"):
        src = "https://" + src[len("webcal://"):]
    if src.startswith(("http://", "https://")):
        req = urllib.request.Request(src, headers={"User-Agent": "MiniDesktop calendar"})
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.read(20_000_000)
    return Path(src.removeprefix("file://")).expanduser().read_bytes()


def _events(data: bytes, start: datetime, end: datetime, name: str, color: str) -> list:
    import icalendar
    import recurring_ical_events
    cal = icalendar.Calendar.from_ical(data)
    cal_name = name or str(cal.get("X-WR-CALNAME") or "")
    local = start.tzinfo
    out = []
    for ev in recurring_ical_events.of(cal).between(start, end):
        if str(ev.get("STATUS", "")).upper() == "CANCELLED":
            continue
        s, e = ev.get("DTSTART"), ev.get("DTEND")
        if s is None:
            continue
        s = s.dt
        e = e.dt if e is not None else None
        item = {"title": str(ev.get("SUMMARY") or "—")[:200], "location": str(ev.get("LOCATION") or "")[:200],
                "calendar": cal_name, "color": color}
        if isinstance(s, datetime):
            s = s.astimezone(local) if s.tzinfo else s.replace(tzinfo=local)
            if isinstance(e, datetime):
                e = e.astimezone(local) if e.tzinfo else e.replace(tzinfo=local)
            elif "DURATION" in ev:
                e = s + ev["DURATION"].dt
            else:
                e = s + timedelta(hours=1)
            item.update(all_day=False, start=s.timestamp(), end=e.timestamp(), day=s.date().isoformat())
        else:  # tüm gün (date)
            e = e if isinstance(e, date) and not isinstance(e, datetime) else s + timedelta(days=1)
            item.update(all_day=True, start=datetime.combine(s, datetime.min.time(), local).timestamp(),
                        end=datetime.combine(e, datetime.min.time(), local).timestamp(), day=s.isoformat(),
                        last_day=(e - timedelta(days=1)).isoformat())
        uid = str(ev.get("UID") or item["title"])
        item["id"] = hashlib.md5(f"{uid}{item['start']}".encode()).hexdigest()[:12]
        out.append(item)
    return out


class Calendar:
    def __init__(self, ctx):
        self.ctx = ctx
        self.events = []
        self.calendars = []
        self.updated = 0
        self.wake = asyncio.Event()

    async def run(self):
        while True:
            await self.refresh()
            minutes = max(2, min(240, float(self.ctx.settings.get("refresh") or 10)))
            self.wake.clear()
            try:
                await asyncio.wait_for(self.wake.wait(), minutes * 60)
            except asyncio.TimeoutError:
                pass

    async def refresh(self):
        srcs = _parse_lines(self.ctx.settings.get("calendars"))
        now = datetime.now().astimezone()
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        days = max(1, min(60, int(float(self.ctx.settings.get("days") or 7))))
        end = start + timedelta(days=days)
        events, cals = [], []
        for i, (name, src) in enumerate(srcs):
            color = COLORS[i % len(COLORS)]
            try:
                data = await asyncio.to_thread(_read, src)
                evs = await asyncio.to_thread(_events, data, start, end, name, color)
                events += evs
                cals.append({"name": name or (evs[0]["calendar"] if evs else f"#{i + 1}"), "color": color, "ok": True, "count": len(evs)})
            except Exception as e:
                cals.append({"name": name or f"#{i + 1}", "color": color, "ok": False, "error": f"{type(e).__name__}: {e}"[:200]})
                self.ctx.log("calendar", i + 1, e)
        events.sort(key=lambda x: (x["start"], not x["all_day"]))
        self.events, self.calendars, self.updated = events[:400], cals, time.time()
        self.ctx.push()

    def state(self):
        now = time.time()
        soon = next((e for e in self.events if not e["all_day"] and 0 <= e["start"] - now <= 15 * 60), None)
        return {"configured": bool(self.calendars), "calendars": self.calendars, "events": self.events,
                "updated": self.updated, "badge": 1 if soon else 0, "badge_title": soon["title"] if soon else ""}

    async def command(self, action, value):
        if action == "refresh":
            self.wake.set()
        else:
            raise ValueError(f"unknown action: {action}")


def setup(ctx):
    return Calendar(ctx)
