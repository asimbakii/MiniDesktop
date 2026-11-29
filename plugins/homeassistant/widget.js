// Home Assistant plugin — tablet side (Home Assistant tile cards).
MiniDesktop.widget("homeassistant", {
  title: () => "Home Assistant",

  mount(root) {
    root.innerHTML = `<div class="ha-grid"></div>`;
  },

  render(data, root, api) {
    if (!data) return;
    const sig = JSON.stringify(data);
    if (root.dataset.sig === sig || root.querySelector(".ha-drag")) return; // sürgü sürüklenirken yeniden çizme
    root.dataset.sig = sig;
    const grid = root.querySelector(".ha-grid");
    grid.replaceChildren();
    if (!data.configured) {
      grid.append(api.el("div", "ha-msg", api.t({
        en: "Connect Home Assistant on the PC: localhost:8765/admin → Plugins → Home Assistant (address + long-lived access token).",
        tr: "Home Assistant'ı PC'de bağla: localhost:8765/admin → Eklentiler → Home Assistant (adres + uzun ömürlü erişim anahtarı).",
      })));
      return;
    }
    if (data.error && !data.entities.length) {
      grid.append(api.el("div", "ha-msg bad", api.t({ en: "Home Assistant: {e}", tr: "Home Assistant: {e}" }, { e: data.error })));
      return;
    }
    const ICON = { light: ["💡", "💡"], switch: ["🔌", "🔌"], fan: ["🌀", "🌀"], input_boolean: ["⏻", "⏻"], media_player: ["📺", "📺"],
      automation: ["🤖", "🤖"], scene: ["🎬", "🎬"], script: ["📜", "📜"], button: ["🔘", "🔘"], input_button: ["🔘", "🔘"],
      climate: ["🌡️", "🌡️"], cover: ["🪟", "🪟"], lock: ["🔒", "🔓"], sensor: ["📈", "📈"], binary_sensor: ["⚪", "🟢"], humidifier: ["💧", "💧"] };
    const ST = {
      on: api.t({ en: "On", tr: "Açık" }), off: api.t({ en: "Off", tr: "Kapalı" }), unavailable: api.t({ en: "Unavailable", tr: "Erişilemiyor" }),
      locked: api.t({ en: "Locked", tr: "Kilitli" }), unlocked: api.t({ en: "Unlocked", tr: "Açık" }), open: api.t({ en: "Open", tr: "Açık" }),
      closed: api.t({ en: "Closed", tr: "Kapalı" }), playing: api.t({ en: "Playing", tr: "Çalıyor" }), paused: api.t({ en: "Paused", tr: "Duraklatıldı" }),
      idle: api.t({ en: "Idle", tr: "Boşta" }), heat: api.t({ en: "Heating", tr: "Isıtma" }), cool: api.t({ en: "Cooling", tr: "Soğutma" }), auto: "Auto",
    };
    for (const e of data.entities) {
      const on = ["on", "open", "playing", "unlocked", "heat", "cool", "heat_cool", "auto"].includes(e.state);
      const tile = api.el("div", `ha-tile d-${e.domain}` + (on ? " on" : "") + (e.state === "unavailable" ? " na" : ""));
      if (e.rgb && on) tile.style.setProperty("--ha", `rgb(${e.rgb.join(",")})`);
      const icons = ICON[e.domain] || ["◻️", "◻️"];
      const ic = api.el("span", "ha-ic", e.domain === "lock" ? icons[e.state === "locked" ? 0 : 1] : icons[on ? 1 : 0]);
      const name = api.el("b", "ha-name", e.name);
      let stateText = ST[e.state] || e.state;
      if (e.domain === "sensor") stateText = `${e.state}${e.unit ? " " + e.unit : ""}`;
      if (e.domain === "light" && on && e.brightness != null) stateText = `${e.brightness}%`;
      if (e.domain === "climate") stateText = `${e.current ?? "—"}${e.unit} → ${e.target ?? "—"}${e.unit}`;
      if (["scene", "script", "button", "input_button"].includes(e.domain)) stateText = api.t({ en: "Tap to run", tr: "Çalıştırmak için dokun" });
      const st = api.el("span", "ha-state", stateText);
      const head = api.el("div", "ha-head");
      const txt = api.el("div", "ha-txt");
      txt.append(name, st);
      head.append(ic, txt);
      tile.append(head);
      const readonly = ["sensor", "binary_sensor"].includes(e.domain);
      if (!readonly && e.domain !== "climate") {
        head.onclick = () => { tile.classList.add("busy"); api.send("toggle", { id: e.id }); };
      }
      if (e.domain === "light" && e.dimmable && on) {
        const r = document.createElement("input");
        r.type = "range"; r.min = 1; r.max = 100; r.value = e.brightness || 100;
        r.className = "ha-bri";
        r.oninput = () => { st.textContent = r.value + "%"; tile.classList.add("ha-drag"); };
        r.onchange = () => { tile.classList.remove("ha-drag"); api.send("brightness", { id: e.id, value: +r.value }); };
        tile.append(r);
      }
      if (e.domain === "climate") {
        const row = api.el("div", "ha-temp");
        const minus = api.el("button", null, "−"), plus = api.el("button", null, "+");
        minus.onclick = () => api.send("temp", { id: e.id, delta: -(e.step || 0.5) });
        plus.onclick = () => api.send("temp", { id: e.id, delta: e.step || 0.5 });
        row.append(minus, api.el("b", null, `${e.target ?? "—"}${e.unit}`), plus);
        tile.append(row);
      }
      grid.append(tile);
    }
    if (data.error) grid.append(api.el("div", "ha-msg bad", data.error));
  },
});
