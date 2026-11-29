"use strict";
/* Görünüm (tema) ve özel butonlar (Stream Deck benzeri). */

/* ================= Tema ================= */
const ACCENTS = ["#4cc2ff", "#a78bfa", "#f472b6", "#fb7185", "#fb923c", "#facc15", "#4ade80", "#2dd4bf"];
const WALLS = [
  { k: "art", name: t("Albüm kapağı") },
  { k: "gradient", name: t("Gece mavisi") },
  { k: "aurora", name: t("Kuzey ışıkları") },
  { k: "sunset", name: t("Gün batımı") },
  { k: "ocean", name: t("Okyanus") },
  { k: "black", name: t("Siyah") },
  { k: "custom", name: t("Özel resim") },
];
const GAPS = { compact: 6, normal: 10, roomy: 16 };
const RADII = { square: 4, normal: 10, round: 18 };
let theme = null;
let themeSig = "";
let themeSendTimer = null;

function applyTheme(th) {
  const sig = JSON.stringify(th);
  if (sig === themeSig) return;
  themeSig = sig;
  theme = { ...th };
  const root = document.documentElement.style;
  root.setProperty("--accent", th.accent || "#4cc2ff");
  root.setProperty("--gap", (GAPS[th.density] ?? 10) + "px");
  root.setProperty("--radius", (RADII[th.corners] ?? 10) + "px");
  const z = th.scale && th.scale !== 1 ? String(th.scale) : "";
  $(".windows").style.zoom = z;
  $(".taskbar").style.zoom = z;
  const wp = $("#wallpaper");
  wp.dataset.wp = th.wallpaper || "art";
  if (th.wallpaper === "custom" && th.wp_v) wp.style.setProperty("--wp-url", `url("/api/wallpaper?token=${encodeURIComponent(token)}&v=${th.wp_v}")`);
  else wp.style.removeProperty("--wp-url");
  if (!$("#theme-fly").hidden) fillThemeFly();
}

let themePending = null;
function setTheme(patch) {
  applyTheme({ ...theme, ...patch });
  themePending = { ...(themePending || {}), ...patch }; // art arda değişiklikler birlikte gönderilir
  clearTimeout(themeSendTimer);
  themeSendTimer = setTimeout(() => {
    send("ui", "theme", { value: themePending });
    themePending = null;
    themeSendTimer = null;
  }, 350);
}

function seg(options, cur, onPick) {
  const box = el("div", "th-seg");
  for (const [k, label] of options) {
    const b = el("button", k === cur ? "on" : "", label);
    b.onclick = () => onPick(k);
    box.append(b);
  }
  return box;
}

function fillThemeFly() {
  const fly = $("#theme-fly");
  const th = theme || {};
  fly.replaceChildren();
  fly.append(el("div", "th-title", t("Görünüm")));

  fly.append(el("div", "th-h", t("Vurgu rengi")));
  const acc = el("div", "th-acc");
  for (const c of ACCENTS) {
    const b = el("button", "th-sw" + (c === th.accent ? " on" : ""));
    b.style.background = c;
    b.setAttribute("aria-label", c);
    b.onclick = () => setTheme({ accent: c });
    acc.append(b);
  }
  const pick = document.createElement("input");
  pick.type = "color";
  pick.className = "th-pick";
  pick.value = th.accent || "#4cc2ff";
  pick.setAttribute("aria-label", t("Özel renk"));
  pick.onchange = () => setTheme({ accent: pick.value });
  acc.append(pick);
  fly.append(acc);

  fly.append(el("div", "th-h", t("Duvar kağıdı")));
  const walls = el("div", "th-walls");
  for (const w of WALLS) {
    if (w.k === "custom" && !th.wp_v) continue;
    const b = el("button", "th-wall" + (w.k === th.wallpaper ? " on" : ""));
    b.dataset.wp = w.k;
    if (w.k === "custom") b.style.setProperty("--wp-url", `url("/api/wallpaper?token=${encodeURIComponent(token)}&v=${th.wp_v}")`);
    b.append(el("span", null, w.name));
    b.onclick = () => setTheme({ wallpaper: w.k });
    walls.append(b);
  }
  fly.append(walls);
  if (!th.wp_v) fly.append(el("div", "th-note", t("Kendi resmini PC'deki yönetim panelinden (Görünüm) yükleyebilirsin.")));

  fly.append(el("div", "th-h", t("Boyut")));
  const sc = el("div", "th-scale");
  const range = document.createElement("input");
  range.type = "range";
  range.min = 75; range.max = 140; range.step = 5;
  range.value = Math.round((th.scale || 1) * 100);
  const val = el("b", null, range.value + "%");
  range.oninput = () => { val.textContent = range.value + "%"; };
  range.onchange = () => setTheme({ scale: range.value / 100 });
  sc.append(range, val);
  fly.append(sc);

  fly.append(el("div", "th-h", t("Boşluklar")));
  fly.append(seg([["compact", t("Sıkı")], ["normal", t("Normal")], ["roomy", t("Geniş")]], th.density, (k) => setTheme({ density: k })));
  fly.append(el("div", "th-h", t("Köşeler")));
  fly.append(seg([["square", t("Köşeli")], ["normal", t("Normal")], ["round", t("Yuvarlak")]], th.corners, (k) => setTheme({ corners: k })));
}

(() => {
  const fly = el("div");
  fly.id = "theme-fly";
  fly.hidden = true;
  document.body.append(fly);
  $("#sm-theme").onclick = (e) => {
    e.stopPropagation();
    closeStart();
    fillThemeFly();
    fly.hidden = false;
  };
  document.addEventListener("pointerdown", (e) => {
    if (!fly.hidden && !e.target.closest("#theme-fly, #sm-theme")) fly.hidden = true;
  });
})();

/* ================= Özel butonlar ================= */
let deckSig = "";
function renderDeck(list) {
  const sig = JSON.stringify(list || []);
  if (sig === deckSig) return;
  deckSig = sig;
  const body = $("#deck-body");
  body.replaceChildren();
  if (!list || !list.length) {
    body.append(el("div", "dk-empty", t("Buton yok. PC'de localhost:8765/admin → Butonlar bölümünden ekle.")));
    return;
  }
  for (const b of list) {
    const btn = el("button", "dk-btn");
    btn.style.setProperty("--dk", b.color || "#2b2b2b");
    if (b.icon) btn.append(el("span", "dk-ic", b.icon));
    if (b.label) btn.append(el("span", "dk-lb", b.label));
    btn.onclick = () => {
      send("deck", "run", { value: b.id });
      btn.classList.remove("hit");
      void btn.offsetWidth;
      btn.classList.add("hit");
    };
    body.append(btn);
  }
  fitDeck();
}

// Butonları kutuya en kare olacak şekilde diz (sütun sayısını pencere boyutuna göre seç)
function fitDeck() {
  const body = $("#deck-body");
  const n = body.querySelectorAll(".dk-btn").length;
  if (!n) { body.style.gridTemplateColumns = body.style.gridTemplateRows = ""; return; }
  const cs = getComputedStyle(body);
  const gap = parseFloat(cs.columnGap) || 10;
  const W = body.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
  const H = body.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
  if (W <= 0 || H <= 0) return;
  let best = { score: -1, cols: 1, rows: n };
  for (let cols = 1; cols <= n; cols++) {
    const rows = Math.ceil(n / cols);
    const w = (W - gap * (cols - 1)) / cols, h = (H - gap * (rows - 1)) / rows;
    const score = Math.min(w, h * 1.15);
    if (score > best.score) best = { score, cols, rows };
  }
  // Çok küçük olacaksa kaydırılabilir ızgaraya dön
  if (best.score < 76) {
    body.style.gridTemplateColumns = "";
    body.style.gridTemplateRows = "";
    body.classList.add("dk-scroll");
    return;
  }
  body.classList.remove("dk-scroll");
  body.style.gridTemplateColumns = `repeat(${best.cols}, minmax(0, 1fr))`;
  body.style.gridTemplateRows = `repeat(${best.rows}, minmax(0, 1fr))`;
}
new ResizeObserver(() => fitDeck()).observe($("#deck-body"));

/* ================= Giriş noktası ================= */
/* Eklenti rozetleri: penceresi ekranda olmayan eklentinin state.badge sayısı görev çubuğunda */
let badgeSig = "";
function renderPluginBadges(st) {
  const items = [];
  for (const [pid, data] of Object.entries(st.plugins || {})) {
    const id = "p-" + pid;
    const n = data && +data.badge;
    if (n > 0 && WIDGETS[id] && !WIDGETS[id].gone && !isVisible(id)) items.push([id, n, data.badge_title || ""]);
  }
  const sig = JSON.stringify(items);
  if (sig === badgeSig) return;
  badgeSig = sig;
  let box = $("#pl-chips");
  if (!box) { box = el("span", "pl-chips"); box.id = "pl-chips"; $("#conn").before(box); }
  box.replaceChildren();
  for (const [id, n, title] of items) {
    const b = el("button", "tb-chip pl-chip");
    b.append(el("span", "pl-chip-ic", WIDGETS[id].icon), el("b", null, n > 99 ? "99+" : String(n)));
    b.title = title || WIDGETS[id].name;
    b.onclick = () => gotoWidget(id);
    box.append(b);
  }
}

function renderCustom(st) {
  const ui = st.ui || {};
  if (ui.theme && !themeSendTimer) applyTheme(ui.theme); // gönderilmemiş yerel değişikliği ezme
  if (isVisible("deck")) renderDeck(st.deck);
  renderPlugins(st);
  renderPluginBadges(st);
}
