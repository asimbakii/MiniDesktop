// Notifications plugin — tablet side (Windows 11 notification center look).
MiniDesktop.widget("notifications", {
  title: (api) => api.t({ en: "Notifications", tr: "Bildirimler" }),

  mount(root, api) {
    root.innerHTML = `<div class="nf-head"><span class="nf-count"></span><button class="nf-clear"></button></div><div class="nf-list"></div>`;
    root.querySelector(".nf-clear").textContent = api.t({ en: "Clear all", tr: "Tümünü temizle" });
    root.querySelector(".nf-clear").onclick = () => api.send("clear_all");
  },

  render(data, root, api) {
    if (!data) return;
    const sig = JSON.stringify([data.access, data.error, data.items, Math.floor(Date.now() / 60000)]);
    if (root.dataset.sig === sig) return;
    root.dataset.sig = sig;
    const list = root.querySelector(".nf-list");
    const clear = root.querySelector(".nf-clear");
    list.replaceChildren();
    clear.hidden = !data.items.length;
    root.querySelector(".nf-count").textContent = data.items.length
      ? api.t({ en: "{n} notifications", tr: "{n} bildirim" }, { n: data.items.length }) : "";

    if (data.access === "denied") {
      list.append(api.el("div", "nf-empty", api.t({
        en: "Windows doesn't allow MiniDesktop to read notifications. On the PC: Settings → Privacy & security → Notifications → turn on “Let apps access your notifications”.",
        tr: "Windows, MiniDesktop'ın bildirimleri okumasına izin vermiyor. PC'de: Ayarlar → Gizlilik ve güvenlik → Bildirimler → “Uygulamaların bildirimlerinize erişmesine izin ver”i aç.",
      })));
      return;
    }
    if (data.access === "unsupported") {
      list.append(api.el("div", "nf-empty", api.t({
        en: "macOS doesn't let other apps read your notifications, so this window can't show them on a Mac.",
        tr: "macOS, bildirimlerin başka uygulamalarca okunmasına izin vermiyor; bu pencere Mac'te bildirim gösteremez.",
      })));
      return;
    }
    if (data.access === "unavailable" || (data.error && !data.items.length)) {
      list.append(api.el("div", "nf-empty", api.t({ en: "Notifications can't be read: {e}", tr: "Bildirimler okunamıyor: {e}" }, { e: data.error || "—" })));
      return;
    }
    if (!data.items.length) {
      const e = api.el("div", "nf-empty");
      e.append(api.el("div", "nf-bell", "🔔"), api.el("div", null, api.t({ en: "No new notifications", tr: "Yeni bildirim yok" })));
      list.append(e);
      return;
    }

    // uygulamaya göre grupla (en yeni bildirimi olan uygulama üstte)
    const groups = new Map();
    for (const n of data.items) {
      if (!groups.has(n.app_key)) groups.set(n.app_key, []);
      groups.get(n.app_key).push(n);
    }
    const rtf = new Intl.RelativeTimeFormat(api.locale, { numeric: "auto", style: "short" });
    const ago = (ts) => {
      const s = Math.max(0, Date.now() / 1000 - ts);
      if (s < 60) return api.t({ en: "now", tr: "şimdi" });
      if (s < 3600) return rtf.format(-Math.floor(s / 60), "minute");
      if (s < 86400) return rtf.format(-Math.floor(s / 3600), "hour");
      return new Date(ts * 1000).toLocaleDateString(api.locale, { day: "numeric", month: "short" });
    };
    for (const [key, items] of groups) {
      const g = api.el("div", "nf-group");
      const head = api.el("div", "nf-app");
      const ic = api.el("span", "nf-ic", (items[0].app || "?").slice(0, 1).toUpperCase());
      if (data.platform === "win32") {
        const img = new Image();
        img.alt = "";
        img.onload = () => ic.replaceChildren(img);
        img.src = api.assetUrl("icon-" + key);
      }
      head.append(ic, api.el("span", "nf-name", items[0].app));
      if (items.length > 1 || data.can_dismiss) {
        const x = api.el("button", "nf-x", "×");
        x.setAttribute("aria-label", api.t({ en: "Clear", tr: "Temizle" }));
        x.onclick = () => api.send("clear_app", key);
        head.append(x);
      }
      g.append(head);
      for (const n of items.slice(0, 6)) {
        const card = api.el("div", "nf-card");
        const top = api.el("div", "nf-top");
        top.append(api.el("b", null, n.title || (data.hidden ? api.t({ en: "New notification", tr: "Yeni bildirim" }) : "")), api.el("span", "nf-time", ago(n.time)));
        card.append(top);
        if (n.body) card.append(api.el("div", "nf-body", n.body));
        const x = api.el("button", "nf-x nf-dis", "×");
        x.setAttribute("aria-label", api.t({ en: "Dismiss", tr: "Kapat" }));
        x.onclick = () => { card.classList.add("gone"); api.send("dismiss", n.id); };
        card.append(x);
        g.append(card);
      }
      if (items.length > 6) g.append(api.el("div", "nf-more", api.t({ en: "+{n} more", tr: "+{n} tane daha" }, { n: items.length - 6 })));
      list.append(g);
    }
  },
});
