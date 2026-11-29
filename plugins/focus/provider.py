"""Focus (Pomodoro) plugin — PC side. The timer runs on the PC so every tablet shows the same countdown."""
import asyncio
import json
import time
from datetime import date

PHASES = ("focus", "short", "long")


class Focus:
    def __init__(self, ctx):
        self.ctx = ctx
        self.path = ctx.data_dir / "focus.json"
        self.phase = "focus"
        self.round = 1
        self.running = False
        self.ends_at = 0.0
        self.left = None      # duraklatılmışken kalan süre
        self.ended_seq = 0
        self.stats = {"day": date.today().isoformat(), "sessions": 0, "minutes": 0}
        try:
            saved = json.loads(self.path.read_text("utf-8"))
            if saved.get("day") == self.stats["day"]:
                self.stats.update(saved)
        except Exception:
            pass

    # ---- ayarlar
    def _minutes(self, phase) -> float:
        key = {"focus": "focus", "short": "short_break", "long": "long_break"}[phase]
        default = {"focus": 25, "short": 5, "long": 15}[phase]
        try:
            return max(1.0, min(180.0, float(self.ctx.settings.get(key) or default)))
        except (TypeError, ValueError):
            return default

    def _rounds(self) -> int:
        try:
            return max(1, min(12, int(float(self.ctx.settings.get("rounds") or 4))))
        except (TypeError, ValueError):
            return 4

    def _total(self) -> float:
        return self._minutes(self.phase) * 60

    def remaining(self) -> float:
        if self.running:
            return max(0.0, self.ends_at - time.time())
        return self.left if self.left is not None else self._total()

    # ---- döngü
    async def run(self):
        while True:
            await asyncio.sleep(0.5)
            if self.running and time.time() >= self.ends_at:
                self._finish()

    def _finish(self, counted=True):
        today = date.today().isoformat()
        if self.stats["day"] != today:
            self.stats = {"day": today, "sessions": 0, "minutes": 0}
        if self.phase == "focus":
            if counted:  # atlanan oturum sayılmaz
                self.stats["sessions"] += 1
                self.stats["minutes"] += round(self._minutes("focus"))
                self.path.write_text(json.dumps(self.stats), "utf-8")
            nxt = "long" if self.round >= self._rounds() else "short"
        else:
            if self.phase == "long":
                self.round = 1
            else:
                self.round += 1
            nxt = "focus"
        if counted:  # sadece süre dolunca uyar (atlamada değil)
            self.ended_seq += 1
        self.phase = nxt
        self.left = None
        auto = self.ctx.settings.get("auto_next", True)
        self.running = bool(auto)
        self.ends_at = time.time() + self._total() if self.running else 0
        self.ctx.push()

    def state(self):
        rem = self.remaining()
        today = date.today().isoformat()
        stats = self.stats if self.stats["day"] == today else {"day": today, "sessions": 0, "minutes": 0}
        label = {"focus": "Focus", "short": "Break", "long": "Long break"}[self.phase]
        return {"phase": self.phase, "running": self.running, "remaining": rem, "total": self._total(),
                "round": self.round, "rounds": self._rounds(), "ended_seq": self.ended_seq,
                "sound": bool(self.ctx.settings.get("sound", False)), "today": stats,
                "badge": int(rem // 60) + 1 if self.running else 0,
                "badge_title": f"{label} · {int(rem // 60):02d}:{int(rem % 60):02d}"}

    async def command(self, action, value):
        if action == "start":
            if not self.running:
                self.ends_at = time.time() + self.remaining()
                self.left = None
                self.running = True
        elif action == "pause":
            if self.running:
                self.left = self.remaining()
                self.running = False
        elif action == "reset":
            self.running, self.left = False, None
        elif action == "skip":
            self._finish(counted=False)
            self.running, self.left = False, None
        elif action == "phase":
            if value not in PHASES:
                raise ValueError("phase")
            self.phase, self.running, self.left = value, False, None
        else:
            raise ValueError(f"unknown action: {action}")


def setup(ctx):
    return Focus(ctx)
