// Notes plugin — tablet side. See docs/PLUGINS.md for the widget API.
MiniDesktop.widget("notes", {
  title: (api) => api.t({ en: "Notes", tr: "Notlar" }),

  mount(root, api) {
    root.innerHTML = `
      <form class="nt-add"><input maxlength="500" enterkeyhint="done"><button type="submit">+</button></form>
      <div class="nt-list"></div>
      <button class="nt-clear" hidden></button>`;
    const input = root.querySelector("input");
    input.placeholder = api.t({ en: "Add a note…", tr: "Not ekle…" });
    root.querySelector(".nt-add").onsubmit = (e) => {
      e.preventDefault();
      if (input.value.trim()) api.send("add", input.value);
      input.value = "";
      input.blur();
    };
    const clear = root.querySelector(".nt-clear");
    clear.textContent = api.t({ en: "Clear completed", tr: "Bitenleri temizle" });
    clear.onclick = () => api.send("clear_done");
  },

  render(data, root, api) {
    if (!data) return;
    if (data.title) api.setTitle(data.title);
    const list = root.querySelector(".nt-list");
    const sig = JSON.stringify(data.items);
    if (list.dataset.sig === sig) return;
    list.dataset.sig = sig;
    list.replaceChildren();
    if (!data.items.length) {
      list.append(api.el("div", "nt-empty", api.t({ en: "Nothing here yet.", tr: "Henüz not yok." })));
    }
    for (const it of data.items) {
      const row = api.el("div", "nt-row" + (it.done ? " done" : ""));
      const check = api.el("button", "nt-check", it.done ? "✓" : "");
      check.onclick = () => api.send("toggle", it.id);
      const text = api.el("span", "nt-text", it.text);
      text.onclick = () => api.send("toggle", it.id);
      const del = api.el("button", "nt-del", "×");
      del.onclick = () => api.send("delete", it.id);
      row.append(check, text, del);
      list.append(row);
    }
    root.querySelector(".nt-clear").hidden = !data.items.some((x) => x.done);
  },
});
