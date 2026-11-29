// Focus (Pomodoro) plugin — tablet side (Windows Clock "Focus sessions" look).
MiniDesktop.widget("focus", {
  title: (api) => api.t({ en: "Focus", tr: "Odak" }),

  mount(root, api) {
    const C = 2 * Math.PI * 88;
    root.innerHTML = `
      <div class="fo-tabs"></div>
      <div class="fo-ring">
        <svg viewBox="0 0 200 200"><circle class="bg" cx="100" cy="100" r="88"/><circle class="fg" cx="100" cy="100" r="88" stroke-dasharray="${C}" stroke-dashoffset="0"/></svg>
        <div class="fo-mid"><b class="fo-time">25:00</b><span class="fo-phase"></span><span class="fo-dots"></span></div>
      </div>
      <div class="fo-ctl"><button class="fo-reset"></button><button class="fo-main"></button><button class="fo-skip"></button></div>
      <div class="fo-today"></div>`;
    this.C = C;
    const tabs = root.querySelector(".fo-tabs");
    for (const [k, en, tr] of [["focus", "Focus", "Odak"], ["short", "Short break", "Kısa mola"], ["long", "Long break", "Uzun mola"]]) {
      const b = api.el("button", null, api.t({ en, tr }));
      b.dataset.k = k;
      b.onclick = () => api.send("phase", k);
      tabs.append(b);
    }
    root.querySelector(".fo-reset").textContent = "↺";
    root.querySelector(".fo-reset").setAttribute("aria-label", api.t({ en: "Reset", tr: "Sıfırla" }));
    root.querySelector(".fo-skip").textContent = "⏭";
    root.querySelector(".fo-skip").setAttribute("aria-label", api.t({ en: "Skip", tr: "Atla" }));
    root.querySelector(".fo-reset").onclick = () => api.send("reset");
    root.querySelector(".fo-skip").onclick = () => api.send("skip");
    root.querySelector(".fo-main").onclick = () => api.send(this.d && this.d.running ? "pause" : "start");
    this.tick = () => this.paint(root, api);
    setInterval(this.tick, 500);
  },

  render(data, root, api) {
    if (!data) return;
    const prev = this.d;
    this.d = data;
    this.endLocal = Date.now() / 1000 + data.remaining; // PC ile tabletin saat farkından etkilenmesin
    if (prev && data.ended_seq > prev.ended_seq) {
      const w = root.closest(".win");
      w.classList.remove("fo-flash"); void w.offsetWidth; w.classList.add("fo-flash");
      if (data.sound) this.chime();
    }
    root.closest(".win").dataset.phase = data.phase;
    for (const b of root.querySelectorAll(".fo-tabs button")) b.classList.toggle("on", b.dataset.k === data.phase);
    root.querySelector(".fo-main").textContent = data.running ? api.t({ en: "Pause", tr: "Duraklat" }) : api.t({ en: "Start", tr: "Başlat" });
    root.querySelector(".fo-phase").textContent = data.phase === "focus" ? api.t({ en: "Focus", tr: "Odak" }) : data.phase === "short" ? api.t({ en: "Short break", tr: "Kısa mola" }) : api.t({ en: "Long break", tr: "Uzun mola" });
    const dots = root.querySelector(".fo-dots");
    dots.replaceChildren(...Array.from({ length: data.rounds }, (_, i) => api.el("i", i < data.round - (data.phase === "focus" ? 1 : 0) ? "done" : i === data.round - 1 && data.phase === "focus" ? "cur" : "")));
    const td = data.today || {};
    root.querySelector(".fo-today").textContent = api.t({ en: "Today: {n} sessions · {m} min", tr: "Bugün: {n} oturum · {m} dk" }, { n: td.sessions || 0, m: td.minutes || 0 });
    this.paint(root, api);
  },

  paint(root) {
    const d = this.d;
    if (!d) return;
    const rem = d.running ? Math.max(0, this.endLocal - Date.now() / 1000) : d.remaining;
    const m = Math.floor(rem / 60), s = Math.floor(rem % 60);
    root.querySelector(".fo-time").textContent = `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
    root.querySelector(".fg").style.strokeDashoffset = String(this.C * (1 - rem / d.total));
  },

  chime() {
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      [0, 0.18, 0.36].forEach((t0, i) => {
        const o = ctx.createOscillator(), g = ctx.createGain();
        o.frequency.value = [880, 1175, 1568][i];
        g.gain.setValueAtTime(0.0001, ctx.currentTime + t0);
        g.gain.exponentialRampToValueAtTime(0.25, ctx.currentTime + t0 + 0.02);
        g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + t0 + 0.5);
        o.connect(g).connect(ctx.destination);
        o.start(ctx.currentTime + t0);
        o.stop(ctx.currentTime + t0 + 0.55);
      });
    } catch {}
  },
});
