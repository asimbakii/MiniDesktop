// Calendar plugin — tablet side (Outlook agenda look).
MiniDesktop.widget("calendar", {
  title: (api) => api.t({ en: "Calendar", tr: "Takvim" }),

  mount(root, api) {
    root.innerHTML = `<div class="cal-top"><div class="cal-today"><b></b><span></span></div><div class="cal-next"></div></div><div class="cal-list"></div>`;
    // geri sayım her 30 sn'de tazelensin
    this._timer = setInterval(() => { if (this._last && api.visible) this.render(this._last, root, api, true); }, 30000);
  },

  render(data, root, api, tick) {
    if (!data) return;
    this._last = data;
    const now = Date.now() / 1000;
    const today = new Date();
    const sig = JSON.stringify([data.updated, data.calendars, Math.floor(now / 30), api.lang]);
    if (root.dataset.sig === sig && !tick) return;
    root.dataset.sig = sig;

    root.querySelector(".cal-today b").textContent = today.toLocaleDateString(api.locale, { day: "numeric" });
    root.querySelector(".cal-today span").textContent = today.toLocaleDateString(api.locale, { weekday: "long", month: "long" });
    const list = root.querySelector(".cal-list");
    const next = root.querySelector(".cal-next");
    list.replaceChildren();
    next.replaceChildren();

    if (!data.configured) {
      list.append(api.el("div", "cal-empty", api.t({
        en: "Add a calendar on the PC: localhost:8765/admin → Plugins → Calendar (Google, Outlook or any .ics address).",
        tr: "PC'de takvim ekle: localhost:8765/admin → Eklentiler → Takvim (Google, Outlook ya da herhangi bir .ics adresi).",
      })));
      return;
    }
    for (const c of data.calendars.filter((x) => !x.ok)) {
      list.append(api.el("div", "cal-err", api.t({ en: "{name} couldn't be loaded: {e}", tr: "{name} yüklenemedi: {e}" }, { name: c.name, e: c.error })));
    }

    const fmtT = (ts) => new Date(ts * 1000).toLocaleTimeString(api.locale, { hour: "2-digit", minute: "2-digit" });
    const rtf = new Intl.RelativeTimeFormat(api.locale, { numeric: "auto" });
    const events = data.events.filter((e) => e.end > now);
    const timed = events.filter((e) => !e.all_day);
    const current = timed.find((e) => e.start <= now);
    const upcoming = timed.find((e) => e.start > now);
    if (current || upcoming) {
      const e = current || upcoming;
      const box = api.el("div", "cal-nextbox" + (current ? " now" : ""));
      box.style.setProperty("--c", e.color);
      let when;
      if (current) when = api.t({ en: "Now · ends {t}", tr: "Şimdi · {t} bitiyor" }, { t: fmtT(e.end) });
      else {
        const mins = Math.round((e.start - now) / 60);
        when = mins < 60 ? rtf.format(mins, "minute") : mins < 24 * 60 ? rtf.format(Math.round(mins / 60), "hour") : new Date(e.start * 1000).toLocaleString(api.locale, { weekday: "short", hour: "2-digit", minute: "2-digit" });
      }
      box.append(api.el("span", "cal-when", when), api.el("b", null, e.title));
      next.append(box);
    }

    // günlere göre grupla
    const dayKey = (d) => d.toISOString().slice(0, 10);
    const local = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 60000);
    const todayKey = dayKey(local(today));
    const tomorrow = new Date(today); tomorrow.setDate(today.getDate() + 1);
    const tomorrowKey = dayKey(local(tomorrow));
    const days = new Map();
    for (const e of events) {
      // tüm gün etkinlikleri birden fazla güne yayılabilir: bugünden önce başladıysa bugün göster
      const key = e.all_day && e.day < todayKey && e.last_day >= todayKey ? todayKey : e.day;
      if (!days.has(key)) days.set(key, []);
      days.get(key).push(e);
    }
    if (!days.size) list.append(api.el("div", "cal-empty", api.t({ en: "Nothing planned. 🎉", tr: "Planlanmış bir şey yok. 🎉" })));
    for (const [key, evs] of [...days.entries()].sort()) {
      const d = new Date(key + "T12:00:00");
      const label = key === todayKey ? api.t({ en: "Today", tr: "Bugün" }) : key === tomorrowKey ? api.t({ en: "Tomorrow", tr: "Yarın" })
        : d.toLocaleDateString(api.locale, { weekday: "long", day: "numeric", month: "short" });
      list.append(api.el("div", "cal-day", label));
      for (const e of evs) {
        const row = api.el("div", "cal-ev" + (e === current ? " now" : "") + (e.end <= now ? " past" : ""));
        row.style.setProperty("--c", e.color);
        const time = api.el("div", "cal-time");
        if (e.all_day) time.append(api.el("span", null, api.t({ en: "All day", tr: "Tüm gün" })));
        else time.append(api.el("span", null, fmtT(e.start)), api.el("small", null, fmtT(e.end)));
        const info = api.el("div", "cal-info");
        info.append(api.el("b", null, e.title));
        const meta = [e.location, data.calendars.length > 1 ? e.calendar : ""].filter(Boolean).join(" · ");
        if (meta) info.append(api.el("span", null, meta));
        row.append(api.el("i"), time, info);
        list.append(row);
      }
    }
  },
});
