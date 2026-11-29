"""Notes plugin — PC side. Keeps the to-do list in the plugin's data folder.

Provider contract (see docs/PLUGINS.md):
  setup(ctx) -> object with any of:
    state()                    -> JSON-serialisable data sent to the tablet widget
    async command(action, value)
    async run()                -> long-running loop (optional)
    async stop()
"""
import json
import secrets


class Notes:
    def __init__(self, ctx):
        self.ctx = ctx
        self.path = ctx.data_dir / "notes.json"
        try:
            self.items = json.loads(self.path.read_text("utf-8"))
        except Exception:
            self.items = []

    def _save(self):
        self.path.write_text(json.dumps(self.items, ensure_ascii=False, indent=1), "utf-8")

    def state(self):
        return {"title": self.ctx.settings.get("title") or "", "items": self.items}

    async def command(self, action, value):
        if action == "add":
            text = str(value or "").strip()[:500]
            if text:
                self.items.insert(0, {"id": secrets.token_hex(4), "text": text, "done": False})
        elif action == "toggle":
            for it in self.items:
                if it["id"] == value:
                    it["done"] = not it["done"]
        elif action == "delete":
            self.items = [it for it in self.items if it["id"] != value]
        elif action == "clear_done":
            self.items = [it for it in self.items if not it["done"]]
        else:
            raise ValueError(f"unknown action: {action}")
        self.items = self.items[:300]
        self._save()


def setup(ctx):
    return Notes(ctx)
