"""Writes a sample .ics with events relative to "now" (for tests): a meeting in 10 minutes,
a daily recurring stand-up, an all-day event today and a cancelled event."""
import sys
from datetime import datetime, timedelta, timezone


def make(path: str):
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    fmt = lambda d: d.strftime("%Y%m%dT%H%M%SZ")  # noqa: E731
    today = datetime.now().date()
    soon = now + timedelta(minutes=10)
    standup = (now - timedelta(days=3)).replace(hour=7, minute=30)
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//MiniDesktop//test//EN", "X-WR-CALNAME:Work",
        "BEGIN:VEVENT", "UID:soon@test", f"DTSTAMP:{fmt(now)}", f"DTSTART:{fmt(soon)}", f"DTEND:{fmt(soon + timedelta(minutes=30))}",
        "SUMMARY:Design review", "LOCATION:Room 4", "END:VEVENT",
        "BEGIN:VEVENT", "UID:standup@test", f"DTSTAMP:{fmt(now)}", f"DTSTART:{fmt(standup)}", f"DTEND:{fmt(standup + timedelta(minutes=15))}",
        "RRULE:FREQ=DAILY;COUNT=30", "SUMMARY:Stand-up", "END:VEVENT",
        "BEGIN:VEVENT", "UID:allday@test", f"DTSTAMP:{fmt(now)}", f"DTSTART;VALUE=DATE:{today:%Y%m%d}",
        f"DTEND;VALUE=DATE:{today + timedelta(days=1):%Y%m%d}", "SUMMARY:Release day", "END:VEVENT",
        "BEGIN:VEVENT", "UID:cancelled@test", f"DTSTAMP:{fmt(now)}", f"DTSTART:{fmt(now + timedelta(hours=2))}",
        f"DTEND:{fmt(now + timedelta(hours=3))}", "STATUS:CANCELLED", "SUMMARY:Cancelled thing", "END:VEVENT",
        "END:VCALENDAR",
    ]
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write("\r\n".join(lines) + "\r\n")


if __name__ == "__main__":
    make(sys.argv[1])
