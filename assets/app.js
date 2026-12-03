// Renders blocks.json (written by build.py) as a filterable card listing.
(() => {
  const $ = (s) => document.querySelector(s);
  const el = (tag, cls, text) => {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text != null) n.textContent = text;
    return n;
  };

  let site = { categories: {}, group_by_year: false };
  let all = [];
  let active = "all";

  function card(b, i) {
    const a = el("a", "card");
    a.href = b.link;
    if (b.external) { a.target = "_blank"; a.rel = "noopener"; }
    a.style.animationDelay = Math.min(i, 12) * 40 + "ms";
    if (b.cover) {
      const thumb = el("div", "thumb");
      const img = el("img");
      img.src = b.cover; img.alt = ""; img.loading = "lazy";
      thumb.appendChild(img);
      a.appendChild(thumb);
    }
    if (b.status && b.cover) a.appendChild(el("span", "badge", b.status));
    const body = el("div", "body");
    const meta = el("div", "meta");
    meta.append(el("span", null, site.categories[b.category] || b.category), el("span", "when", b.date));
    if (b.status && !b.cover) meta.appendChild(el("span", "badge", b.status));
    body.append(meta, el("h2", null, b.title), el("p", null, b.summary));
    if (b.tags.length) {
      const t = el("div", "tags");
      b.tags.forEach((x) => t.appendChild(el("span", null, x)));
      body.appendChild(t);
    }
    a.appendChild(body);
    return a;
  }

  function render() {
    const main = $("#blocks");
    main.replaceChildren();
    const list = all.filter((b) => active === "all" || b.category === active);
    if (!list.length) {
      main.appendChild(el("p", "empty", all.length ? "Nothing of this kind yet." : "Nothing here yet."));
      return;
    }
    let year = null, grid = null;
    list.forEach((b, i) => {
      const y = b.date.slice(0, 4);
      if (!grid || (site.group_by_year && y !== year)) {
        year = y;
        if (site.group_by_year) main.appendChild(el("h2", "year", y));
        grid = main.appendChild(el("div", "grid"));
      }
      grid.appendChild(card(b, i));
    });
  }

  function filters() {
    const nav = $("#filters");
    const present = new Set(all.map((b) => b.category));
    if (present.size < 2) return render();
    const buttons = {};
    const select = (key) => {
      active = key;
      for (const [k, btn] of Object.entries(buttons)) btn.setAttribute("aria-pressed", String(k === key));
      history.replaceState(null, "", key === "all" ? location.pathname : "#" + key);
      render();
    };
    const mk = (key, label) => {
      const btn = el("button", null, label);
      btn.type = "button";
      btn.onclick = () => select(key);
      buttons[key] = nav.appendChild(btn);
    };
    mk("all", "All");
    Object.keys(site.categories).filter((k) => present.has(k)).forEach((k) => mk(k, site.categories[k]));
    const want = location.hash.slice(1);
    select(buttons[want] ? want : "all");
  }

  fetch("blocks.json", { cache: "no-cache" })
    .then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then((d) => { site = d.site; all = d.blocks; filters(); })
    .catch(() => {
      $("#blocks").replaceChildren(el("p", "empty", "The listing would not load. Serve the folder over http (python -m http.server)."));
    });
})();
