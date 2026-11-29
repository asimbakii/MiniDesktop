# Writing a MiniDesktop plugin

A plugin adds a new window ("widget") to the tablet. It is a folder with a manifest, the tablet-side code and, optionally, a small Python module that runs on the PC.

The bundled [Notes plugin](../plugins/notes) is a complete, minimal example — copy it to start. [Notifications](../plugins/notifications), [Calendar](../plugins/calendar), [Focus](../plugins/focus) and [Home Assistant](../plugins/homeassistant) show background loops, settings, badges, assets and external APIs.

```
my-plugin/
├─ manifest.json   name, icon, default size, settings
├─ widget.js       tablet side: draws the window, sends actions
├─ widget.css      optional styles
└─ provider.py     optional PC side: state + actions (Python)
```

## Installing

Copy the folder into the **user plugin folder** and press **Rescan** in the admin panel (*Plugins* → *Open plugin folder*):

| OS | Folder |
|---|---|
| Windows | `%LOCALAPPDATA%\MiniDesktop\plugins` |
| Linux | `~/.local/share/minidesktop/data/plugins` |
| Windows, running from source | `data\plugins` in the repository |

Then on the tablet: **Start → Edit layout → ＋ Widget** and pick your plugin.

> [!WARNING]
> A plugin's `provider.py` runs on your PC with your user rights. Only install plugins from sources you trust.

## manifest.json

```json
{
  "id": "my-plugin",
  "name": { "en": "My plugin", "tr": "Eklentim" },
  "description": { "en": "What it does." },
  "version": "1.0.0",
  "author": "you",
  "icon": "🧩",
  "size": [4, 4],
  "js": "widget.js",
  "css": "widget.css",
  "provider": "provider.py",
  "settings": [
    { "key": "url", "type": "url", "label": { "en": "Server address" }, "default": "" },
    { "key": "token", "type": "password", "label": { "en": "Access token" }, "help": { "en": "Never sent to the tablet." } }
  ]
}
```

- `id`: lowercase letters, digits, `-` and `_`. The widget's id on the tablet is `p-<id>`.
- `name`, `description`, `label`, `help`: a plain string or `{ "en": …, "tr": … }`.
- `size`: default size on the 12 × 8 layout grid (`[columns, rows]`, minimum 2 × 2).
- `settings` types: `text`, `password`, `number`, `bool`, `url`, `select` (with `"options": [...]`), `textarea`. They are edited in the admin panel. Password values are never sent back to the browser or to the tablet.

## Tablet side (widget.js)

```js
MiniDesktop.widget("my-plugin", {
  title: (api) => api.t({ en: "My plugin", tr: "Eklentim" }),   // optional

  mount(root, api) {
    // Called once. `root` is the window body (an empty <div>).
    root.innerHTML = `<button class="go"></button><div class="out"></div>`;
    root.querySelector(".go").textContent = api.t({ en: "Refresh", tr: "Yenile" });
    root.querySelector(".go").onclick = () => api.send("refresh");
  },

  render(data, root, api) {
    // Called whenever the PC sends new state, while the window is visible.
    // `data` is whatever provider.state() returned (or undefined without a provider).
    if (!data) return;
    root.querySelector(".out").textContent = data.text;
  },
});
```

The `api` object:

| | |
|---|---|
| `api.send(action, value)` | Calls `command(action, value)` in your provider. |
| `api.t(text)` | Translates `{ en, tr }` objects to the tablet's language. |
| `api.el(tag, className, text)` | Small DOM helper. |
| `api.toast(message)` | Shows a short message at the bottom of the screen. |
| `api.setTitle(text)` | Changes the window title. |
| `api.lang`, `api.locale` | `"en"` / `"tr"` and the matching locale for `Intl` formatting. |
| `api.state` | The full MiniDesktop state (media, audio, stats, …) — read-only. |
| `api.visible` | Whether the window is on the current page. |
| `api.assetUrl(name)` | URL of a file your provider serves with `asset(name)` (e.g. icons). |

Styling: scope your CSS to `#w-p-<id>`. The window body is `.pl-body` (a flex column). Use `var(--accent)` for the user's accent color.

## PC side (provider.py)

```python
class MyPlugin:
    def __init__(self, ctx):
        self.ctx = ctx          # see below
        self.text = "Hello"

    def state(self):            # JSON-serialisable; sent to the tablet
        return {"text": self.text}

    async def command(self, action, value):   # from api.send(...)
        if action == "refresh":
            self.text = "Refreshed"
        # the tablet is updated automatically after a command

    async def run(self):        # optional long-running loop
        import asyncio
        while True:
            await asyncio.sleep(60)
            self.text = "…"
            self.ctx.push()     # send new state to the tablets now

    async def stop(self):       # optional cleanup
        pass

    async def asset(self, name):  # optional: files for the tablet, see api.assetUrl()
        return png_bytes, "image/png"   # or None -> 404


def setup(ctx):
    return MyPlugin(ctx)
```

`ctx` gives you:

| | |
|---|---|
| `ctx.settings` | The current settings (dict), always up to date. The provider is restarted when they change. |
| `ctx.data_dir` | A folder for your files (`<data>/plugin-data/<id>`). |
| `ctx.dir` | Your plugin folder. |
| `ctx.push()` | Send fresh state to the tablets. |
| `ctx.lang` | `"en"` or `"tr"`. |
| `ctx.log(...)` | Write to the MiniDesktop log. |

**Taskbar badge.** If `state()` returns `"badge": <number>` (and optionally `"badge_title"`), the tablet shows your icon with that number in the taskbar whenever your window isn't on screen; tapping it jumps to your window. The Notifications, Calendar and Focus plugins use this.

Rules of thumb:

- Never block: use `asyncio` and run blocking work with `await asyncio.to_thread(...)`.
- Keep `state()` fast and small; it is called on every update.
- Raise `ValueError("message")` in `command()` to show the message on the tablet.
- The Windows installer bundles its own Python: only the standard library and MiniDesktop's dependencies (FastAPI, psutil, Pillow, …) are available there. For HTTP, use `urllib.request` in a thread.

## Sharing

Publish the folder in a GitHub repository with the `minidesktop-plugin` topic, so people can find it. Pull requests that add useful plugins to [`plugins/`](../plugins) are welcome too — see [CONTRIBUTING](../CONTRIBUTING.md).
