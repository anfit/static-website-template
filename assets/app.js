// Renders blocks.json (written by build.py) as a filterable list of cards.
// Loaded as a module: deferred, strict, scoped. Text goes in via textContent only, never HTML.
const $ = (s) => document.querySelector(s);
const el = (tag, cls, text) => {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text != null) n.textContent = text;
  return n;
};
// role="list" restores list semantics that Safari drops from styled lists.
const list = (cls) => {
  const ul = el("ul", cls);
  ul.setAttribute("role", "list");
  return ul;
};

let site = { categories: {}, group_by_year: false };
let all = [];
let active = "all";

function card(b, i, headingLevel) {
  const li = el("li", "card");
  li.style.setProperty("--i", i);
  if (b.cover) {
    const thumb = el("div", "thumb");
    const img = el("img");
    img.src = b.cover;
    img.alt = "";
    img.loading = i < 3 ? "eager" : "lazy";  // the first row may hold the LCP image
    thumb.appendChild(img);
    li.appendChild(thumb);
  }
  const body = el("div", "body");
  const meta = el("p", "meta");
  const when = el("time", null, b.date);
  when.dateTime = b.date;
  meta.append(el("span", null, site.categories[b.category] || b.category), when);
  const badge = b.status ? el("span", "badge", b.status) : null;
  if (badge) (b.cover ? li : meta).appendChild(badge);

  const h = el("h" + headingLevel);
  const a = el("a", null, b.title);
  a.href = b.link;
  if (b.external) { a.target = "_blank"; a.rel = "noopener"; }
  h.appendChild(a);
  body.append(meta, h, el("p", "summary", b.summary));
  if (b.tags.length) {
    const tags = list("tags");
    for (const t of b.tags) tags.appendChild(el("li", null, t));
    body.appendChild(tags);
  }
  li.appendChild(body);
  return li;
}

function render() {
  const main = $("#blocks");
  const shown = all.filter((b) => active === "all" || b.category === active);
  if (!shown.length) {
    main.replaceChildren(el("p", "empty", all.length ? "Nothing of this kind yet." : "Nothing here yet."));
    return;
  }
  // Map.groupBy keeps insertion order; Object.groupBy would reorder numeric keys like "2026" ascending.
  const groups = site.group_by_year ? Map.groupBy(shown, (b) => b.date.slice(0, 4)) : new Map([[null, shown]]);
  const nodes = [];
  let i = 0;
  for (const [year, items] of groups) {
    if (year) nodes.push(el("h2", "year", year));
    const grid = list("grid");
    for (const b of items) grid.appendChild(card(b, i++, year ? 3 : 2));
    nodes.push(grid);
  }
  main.replaceChildren(...nodes);
}

function filters() {
  const bar = $("#filters");
  const present = new Set(all.map((b) => b.category));
  if (present.size < 2) return render();
  const buttons = new Map();
  const select = (key) => {
    active = key;
    for (const [k, btn] of buttons) btn.setAttribute("aria-pressed", String(k === key));
    history.replaceState(null, "", key === "all" ? location.pathname : "#" + key);
    render();
  };
  const add = (key, label) => {
    const btn = el("button", null, label);
    btn.type = "button";
    btn.addEventListener("click", () => select(key));
    buttons.set(key, bar.appendChild(btn));
  };
  add("all", "All");
  for (const k of Object.keys(site.categories)) if (present.has(k)) add(k, site.categories[k]);
  bar.hidden = false;
  const want = decodeURIComponent(location.hash.slice(1));
  select(buttons.has(want) ? want : "all");
}

try {
  const r = await fetch("blocks.json", { cache: "no-cache", signal: AbortSignal.timeout(10_000) });
  if (!r.ok) throw new Error(`blocks.json: HTTP ${r.status}`);
  ({ site, blocks: all } = await r.json());
  filters();
} catch (err) {
  console.error(new Error("listing failed to load", { cause: err }));
  $("#blocks").replaceChildren(el("p", "empty", "The listing would not load. Serve the folder over http (python -m http.server)."));
}
