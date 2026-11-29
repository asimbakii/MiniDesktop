"use strict";
/* Düzen motoru: her mod için sayfalar ve 12x8 ızgarada widget yerleşimi, eklenti widget'ları, düzen editörü.
   Düzen PC'de saklanır (server/layout.py), tüm tabletler aynı düzeni görür. */

const COLS = 12, ROWS = 8;
const WIDGETS = {
  music: { name: t("Müzik"), icon: "🎵", size: [6, 4] },
  discord: { name: "Discord", icon: "💬", size: [5, 4] },
  stats: { name: t("Performans"), icon: "📊", size: [6, 4] },
  mixer: { name: t("Ses karıştırıcısı"), icon: "🔊", size: [5, 4] },
  deck: { name: t("Butonlar"), icon: "🎛️", size: [6, 4] },
  claude: { name: "Claude Code", icon: "✳️", size: [4, 4] },
  git: { name: t("Git ve GitHub"), icon: "🌿", size: [4, 4] },
  cmds: { name: t("Komutlar"), icon: "⌨️", size: [4, 4] },
  ports: { name: t("Portlar ve süreçler"), icon: "🔌", size: [4, 4] },
  clip: { name: t("Pano"), icon: "📋", size: [4, 4] },
  tools: { name: t("Dev araçları"), icon: "🧰", size: [4, 4] },
};
const MODE_NAMES = { normal: t("Normal"), dev: t("Geliştirici"), game: t("Oyun"), night: t("Gece") };
const winEl = (id) => document.getElementById("w-" + id);
const windowsEl = $(".windows");
const narrowMQ = matchMedia("(max-aspect-ratio: 1/1), (max-width: 760px)");
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const overlap = (a, b) => a.x < b.x + b.cw && b.x < a.x + a.cw && a.y < b.y + b.ch && b.y < a.y + a.ch;

/* ================= Eklenti widget'ları ================= */
const PLUGIN_DEFS = {};
const pluginJs = {};
const pluginMounted = new Set();

function pluginApi(pid) {
  return {
    id: pid,
    send: (action, value) => send("plugin", action, { plugin: pid, value }),
    t: (v, vars) => {
      if (typeof v === "string") return t(v, vars);
      let r = String((v && (v[LANG] || v.en || Object.values(v)[0])) || "");
      if (vars) r = r.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? vars[k] : m));
      return r;
    },
    el,
    icon,
    toast,
    lang: LANG,
    locale: LOCALE,
    get state() { return lastState; },
    get visible() { return isVisible("p-" + pid); },
    /** provider.asset(name) ile sunulan dosyanın adresi (ör. simgeler) */
    assetUrl: (name) => `/api/plugin-asset/${encodeURIComponent(pid)}/${encodeURIComponent(name)}?token=${encodeURIComponent(token)}`,
    setTitle(text) {
      const w = winEl("p-" + pid);
      if (w) w.querySelector(".pl-title").textContent = text;
    },
  };
}

window.MiniDesktop = {
  /** Eklenti widget'ı kaydet: MiniDesktop.widget("id", { mount(root, api), render(data, root, api) }) */
  widget(pid, def) {
    PLUGIN_DEFS[pid] = def;
    mountPlugin(pid);
  },
};

function mountPlugin(pid) {
  const def = PLUGIN_DEFS[pid];
  const w = winEl("p-" + pid);
  if (!def || !w || pluginMounted.has(pid)) return;
  pluginMounted.add(pid);
  const body = w.querySelector(".pl-body");
  const api = pluginApi(pid);
  def._api = api;
  try {
    if (def.title) w.querySelector(".pl-title").textContent = typeof def.title === "function" ? def.title(api) : def.title;
    if (def.mount) def.mount(body, api);
    if (def.render) def.render((lastState.plugins || {})[pid], body, api);
  } catch (e) { console.error(`[plugin ${pid}]`, e); }
}

function ensurePlugins(list) {
  const ids = new Set();
  for (const w of list || []) {
    ids.add(w.id);
    WIDGETS[w.id] = { name: w.name, icon: w.icon, size: w.size, plugin: w.plugin };
    if (!winEl(w.id)) {
      const a = el("article", "win plugin");
      a.id = "w-" + w.id;
      a.classList.add("off");
      const head = el("header", "titlebar pl-tb");
      head.append(el("span", "tb-icon pl-icon", w.icon), el("span", "pl-title", w.name));
      a.append(head, el("div", "pl-body"));
      windowsEl.append(a);
    }
    if (w.css && !document.querySelector(`link[data-plugin="${w.plugin}"]`)) {
      const l = document.createElement("link");
      l.rel = "stylesheet";
      l.href = w.css;
      l.dataset.plugin = w.plugin;
      document.head.append(l);
    }
    if (w.js && pluginJs[w.plugin] !== w.js) {
      if (pluginJs[w.plugin]) { location.reload(); return; } // eklenti güncellendi
      pluginJs[w.plugin] = w.js;
      const s = document.createElement("script");
      s.src = w.js;
      s.onerror = () => console.error(`[plugin ${w.plugin}] yüklenemedi`);
      document.body.append(s);
    }
  }
  // kapatılan eklentiler
  for (const [id, info] of Object.entries(WIDGETS)) {
    if (info.plugin) info.gone = !ids.has(id);
  }
}

function renderPlugins(st) {
  for (const pid of pluginMounted) {
    const def = PLUGIN_DEFS[pid];
    if (!def.render || !isVisible("p-" + pid)) continue;
    try { def.render((st.plugins || {})[pid], winEl("p-" + pid).querySelector(".pl-body"), def._api); } catch (e) { console.error(`[plugin ${pid}]`, e); }
  }
}

/* ================= Yerleşim ================= */
let curMode = null;
let editing = null; // { mode, pages, page }
let visible = new Set();
let layoutSig = "";
const pageOf = {};

function isVisible(id) { return visible.has(id); }

function pagesFor(mode) {
  if (editing && editing.mode === mode) return editing.pages;
  const p = ((lastState.ui || {}).layouts || {})[mode];
  return p && p.length ? p : [{ items: [] }];
}
function curPage() {
  const n = pagesFor(curMode).length;
  if (editing) return clamp(editing.page, 0, n - 1);
  if (pageOf[curMode] == null) pageOf[curMode] = +(store.get("md_page_" + curMode) || 0);
  return clamp(pageOf[curMode], 0, n - 1);
}

function place(w, it) {
  w.style.gridColumn = `${it.x + 1} / span ${it.cw}`;
  w.style.gridRow = `${it.y + 1} / span ${it.ch}`;
  w.style.order = String(it.y * COLS + it.x);
}

function applyLayout() {
  const pages = pagesFor(curMode);
  const pi = curPage();
  const items = (pages[pi] || { items: [] }).items;
  const on = new Map(items.map((it) => [it.w, it]));
  visible = new Set();
  for (const id of Object.keys(WIDGETS)) {
    const w = winEl(id);
    if (!w) continue;
    const it = on.get(id);
    if (it && !WIDGETS[id].gone) {
      w.classList.remove("off");
      place(w, it);
      visible.add(id);
    } else {
      w.classList.add("off");
    }
  }
  let hint = $(".page-empty");
  if (!visible.size) {
    if (!hint) { hint = el("div", "page-empty"); windowsEl.append(hint); }
    hint.textContent = editing ? t("Bu sayfa boş. Widget eklemek için ＋ Widget'a dokun.") : t("Bu sayfa boş. Başlat menüsünden Düzeni düzenle'ye dokun.");
  } else if (hint) hint.remove();
  renderPageDots(pages.length, pi);
  if (editing) decorateEditor();
}

function renderPageDots(n, pi) {
  const box = $("#pages");
  box.hidden = n < 2;
  if (box.hidden) return;
  if (box.childElementCount !== n) {
    box.replaceChildren();
    for (let i = 0; i < n; i++) {
      const b = el("button", "pg-dot");
      b.setAttribute("aria-label", t("Sayfa {n}", { n: i + 1 }));
      b.onclick = () => setPage(i);
      box.append(b);
    }
  }
  [...box.children].forEach((b, i) => b.classList.toggle("on", i === pi));
}

function setPage(i) {
  const n = pagesFor(curMode).length;
  i = clamp(i, 0, n - 1);
  if (editing) editing.page = i;
  else { pageOf[curMode] = i; store.set("md_page_" + curMode, i); }
  layoutSig = "";
  applyLayout();
  if (!editing) render(lastState); // yeni görünen widget'lar hemen dolsun
}

/** Görev çubuğu çipleri: widget'ı gösteren sayfaya (gerekirse moda) geç */
function gotoWidget(id) {
  const idx = pagesFor(curMode).findIndex((p) => p.items.some((it) => it.w === id));
  if (idx >= 0) { setPage(idx); return; }
  for (const m of ["normal", "dev", "game", "night"]) {
    const pages = ((lastState.ui || {}).layouts || {})[m] || [];
    const pi = pages.findIndex((p) => p.items.some((it) => it.w === id));
    if (pi >= 0) {
      pageOf[m] = pi;
      store.set("md_page_" + m, pi);
      send("mode", "set", { value: m });
      return;
    }
  }
}

function renderLayout(st) {
  const mode = (st.mode || {}).mode || "normal";
  if (mode !== curMode) {
    if (editing) { endEdit(false); toast(t("Mod değişti, düzenleme kapatıldı.")); }
    curMode = mode;
  }
  ensurePlugins((st.ui || {}).widgets);
  const sig = [curMode, curPage(), JSON.stringify(pagesFor(curMode)), Object.keys(WIDGETS).filter((k) => !WIDGETS[k].gone).join()].join("|");
  if (sig === layoutSig && !editing) return;
  layoutSig = sig;
  applyLayout();
}

// Sayfalar arası kaydırma: başlık çubuğundan ya da boşluktan yatay kaydır
(() => {
  let sx = 0, sy = 0, active = false;
  windowsEl.addEventListener("pointerdown", (e) => {
    active = !editing && !narrowMQ.matches && (e.target === windowsEl || (e.target.closest(".titlebar") && !e.target.closest("button, input, label")));
    sx = e.clientX; sy = e.clientY;
  });
  windowsEl.addEventListener("pointerup", (e) => {
    if (!active) return;
    active = false;
    const dx = e.clientX - sx, dy = e.clientY - sy;
    if (Math.abs(dx) > 70 && Math.abs(dx) > 2 * Math.abs(dy)) setPage(curPage() + (dx < 0 ? 1 : -1));
  });
})();

/* ================= Düzen editörü ================= */
let edBar = null;

function startEdit() {
  if (narrowMQ.matches) { toast(t("Düzeni düzenlemek için tableti yatay tut.")); return; }
  editing = { mode: curMode, pages: JSON.parse(JSON.stringify(pagesFor(curMode))), page: curPage() };
  document.body.classList.add("editing");
  buildEdBar();
  applyLayout();
}

function endEdit(save) {
  if (!editing) return;
  if (save) {
    const pages = editing.pages;
    send("ui", "layout", { mode: editing.mode, value: pages });
    // sunucudan onay gelene kadar yeni düzeni göster
    if (lastState.ui && lastState.ui.layouts) lastState.ui.layouts[editing.mode] = pages;
    pageOf[editing.mode] = editing.page;
    store.set("md_page_" + editing.mode, editing.page);
  }
  editing = null;
  document.body.classList.remove("editing");
  for (const x of document.querySelectorAll(".ed-ov, .ed-cell")) x.remove();
  for (const w of document.querySelectorAll(".windows > .win")) w.classList.remove("ed-bad", "ed-drag");
  if (edBar) { edBar.remove(); edBar = null; }
  $("#ed-pick")?.remove();
  layoutSig = "";
  applyLayout();
  render(lastState);
}

function armed(b, label, fn) {
  if (b.classList.contains("armed")) { b.classList.remove("armed"); b.textContent = label; fn(); return; }
  b.classList.add("armed");
  b.textContent = t("Emin misin?");
  setTimeout(() => { if (b.isConnected) { b.classList.remove("armed"); b.textContent = label; } }, 3000);
}

function buildEdBar() {
  edBar = el("div", "ed-bar");
  edBar.id = "ed-bar";
  const title = el("span", "ed-title", t("{mode} modu · düzenleniyor", { mode: MODE_NAMES[curMode] || curMode }));
  const add = el("button", "ed-b primary", t("＋ Widget"));
  add.onclick = (e) => { e.stopPropagation(); togglePicker(); };
  const prev = el("button", "ed-b ed-prev", "‹");
  prev.setAttribute("aria-label", t("Önceki sayfa"));
  prev.onclick = () => setPage(editing.page - 1);
  const pg = el("span", "ed-pg");
  const next = el("button", "ed-b ed-next", "›");
  next.setAttribute("aria-label", t("Sonraki sayfa"));
  next.onclick = () => setPage(editing.page + 1);
  const addPg = el("button", "ed-b", t("＋ Sayfa"));
  addPg.onclick = () => {
    if (editing.pages.length >= 6) { toast(t("En fazla 6 sayfa.")); return; }
    editing.pages.splice(editing.page + 1, 0, { items: [] });
    setPage(editing.page + 1);
  };
  const delLbl = t("Sayfayı sil");
  const delPg = el("button", "ed-b", delLbl);
  delPg.onclick = () => {
    if (editing.pages.length < 2) { toast(t("Son sayfa silinemez.")); return; }
    const go = () => { editing.pages.splice(editing.page, 1); setPage(editing.page - (editing.page >= editing.pages.length ? 1 : 0)); };
    if (!editing.pages[editing.page].items.length) go();
    else armed(delPg, delLbl, go);
  };
  const resetLbl = t("Varsayılan");
  const reset = el("button", "ed-b", resetLbl);
  reset.onclick = () => armed(reset, resetLbl, () => { send("ui", "reset", { mode: editing.mode }); pageOf[editing.mode] = 0; editing = { ...editing, pages: editing.pages }; endEdit(false); });
  const cancel = el("button", "ed-b", t("Vazgeç"));
  cancel.onclick = () => endEdit(false);
  const save = el("button", "ed-b primary", t("Kaydet"));
  save.onclick = () => endEdit(true);
  const nav = el("span", "ed-nav");
  nav.append(prev, pg, next);
  edBar.append(title, add, nav, addPg, delPg, reset, cancel, save);
  document.body.append(edBar);
}

function cellsReady() {
  if (windowsEl.querySelector(".ed-cell")) return;
  const frag = document.createDocumentFragment();
  for (let y = 0; y < ROWS; y++) {
    for (let x = 0; x < COLS; x++) {
      const c = el("div", "ed-cell");
      c.style.gridColumn = String(x + 1);
      c.style.gridRow = String(y + 1);
      c.dataset.x = x;
      c.dataset.y = y;
      frag.append(c);
    }
  }
  windowsEl.prepend(frag);
}

function cellStep() {
  const a = windowsEl.querySelector('.ed-cell[data-x="0"][data-y="0"]').getBoundingClientRect();
  const b = windowsEl.querySelector('.ed-cell[data-x="1"][data-y="1"]').getBoundingClientRect();
  return { sx: b.left - a.left, sy: b.top - a.top };
}

function decorateEditor() {
  cellsReady();
  const pages = editing.pages;
  edBar.querySelector(".ed-pg").textContent = t("Sayfa {n}/{total}", { n: editing.page + 1, total: pages.length });
  edBar.querySelector(".ed-prev").disabled = editing.page === 0;
  edBar.querySelector(".ed-next").disabled = editing.page >= pages.length - 1;
  for (const id of Object.keys(WIDGETS)) {
    const w = winEl(id);
    if (!w) continue;
    let ov = w.querySelector(":scope > .ed-ov");
    if (!visible.has(id)) { ov?.remove(); continue; }
    if (ov) continue;
    ov = el("div", "ed-ov");
    ov.dataset.w = id;
    const name = el("div", "ed-name");
    name.append(el("span", "ed-ic", WIDGETS[id].icon), el("span", null, WIDGETS[id].name));
    const x = el("button", "ed-x", "×");
    x.setAttribute("aria-label", t("Kaldır"));
    x.onclick = (e) => {
      e.stopPropagation();
      const items = editing.pages[editing.page].items;
      items.splice(items.findIndex((it) => it.w === id), 1);
      applyLayout();
    };
    const rs = el("div", "ed-rs");
    ov.append(name, x, rs);
    ov.addEventListener("pointerdown", onOverlayDown);
    w.append(ov);
  }
}

function onOverlayDown(e) {
  if (e.target.closest(".ed-x")) return;
  e.preventDefault();
  const ov = e.currentTarget;
  const id = ov.dataset.w;
  const items = editing.pages[editing.page].items;
  const it = items.find((i) => i.w === id);
  if (!it) return;
  const resize = !!e.target.closest(".ed-rs");
  const step = cellStep();
  const start = { ...it };
  const sx = e.clientX, sy = e.clientY;
  const w = winEl(id);
  ov.setPointerCapture(e.pointerId);
  w.classList.add("ed-drag");
  const move = (ev) => {
    const dx = Math.round((ev.clientX - sx) / step.sx), dy = Math.round((ev.clientY - sy) / step.sy);
    const n = { ...start };
    if (resize) { n.cw = clamp(start.cw + dx, 2, COLS - start.x); n.ch = clamp(start.ch + dy, 2, ROWS - start.y); }
    else { n.x = clamp(start.x + dx, 0, COLS - start.cw); n.y = clamp(start.y + dy, 0, ROWS - start.ch); }
    Object.assign(it, n);
    place(w, it);
    w.classList.toggle("ed-bad", items.some((o) => o.w !== id && overlap(o, it)));
  };
  const up = () => {
    ov.removeEventListener("pointermove", move);
    ov.removeEventListener("pointerup", up);
    ov.removeEventListener("pointercancel", up);
    if (w.classList.contains("ed-bad")) { Object.assign(it, start); place(w, it); toast(t("Başka bir widget'ın üstüne konamaz.")); }
    w.classList.remove("ed-drag", "ed-bad");
  };
  ov.addEventListener("pointermove", move);
  ov.addEventListener("pointerup", up);
  ov.addEventListener("pointercancel", up);
}

function findSpot(items, size) {
  // Varsayılan boyuttan 2x2'ye kadar bütün boyutları alana göre dene; sığan en büyüğü al
  const sizes = [];
  for (let cw = size[0]; cw >= 2; cw--) for (let ch = size[1]; ch >= 2; ch--) sizes.push([cw, ch]);
  sizes.sort((a, b) => b[0] * b[1] - a[0] * a[1]);
  for (const [cw, ch] of sizes) {
    for (let y = 0; y <= ROWS - ch; y++) {
      for (let x = 0; x <= COLS - cw; x++) {
        const n = { x, y, cw, ch };
        if (!items.some((o) => overlap(o, n))) return n;
      }
    }
  }
  return null;
}

function togglePicker() {
  let pick = $("#ed-pick");
  if (pick) { pick.remove(); return; }
  pick = el("div", "ed-pick");
  pick.id = "ed-pick";
  const used = new Set(editing.pages.flatMap((p) => p.items.map((it) => it.w)));
  const free = Object.entries(WIDGETS).filter(([id, info]) => !used.has(id) && !info.gone);
  if (!free.length) pick.append(el("div", "ed-none", t("Bütün widget'lar bu modda kullanılıyor.")));
  for (const [id, info] of free) {
    const b = el("button", "ed-tile");
    b.append(el("span", "ed-ic", info.icon), el("span", null, info.name));
    if (info.plugin) b.append(el("small", null, t("Eklenti")));
    b.onclick = () => {
      const items = editing.pages[editing.page].items;
      const spot = findSpot(items, info.size || [4, 4]);
      if (!spot) { toast(t("Bu sayfada yer yok. Yeni sayfa ekle ya da bir widget'ı küçült.")); return; }
      items.push({ w: id, ...spot });
      pick.remove();
      applyLayout();
    };
    pick.append(b);
  }
  document.body.append(pick);
}
document.addEventListener("pointerdown", (e) => {
  const pick = $("#ed-pick");
  if (pick && !e.target.closest("#ed-pick, .ed-bar")) pick.remove();
});
narrowMQ.addEventListener("change", () => { if (narrowMQ.matches && editing) endEdit(false); });

$("#sm-edit").onclick = () => { closeStart(); startEdit(); };
