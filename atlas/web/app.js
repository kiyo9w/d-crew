// Flow Atlas viewer: pan and zoom a Tira canvas, click any element to read its note,
// spotlight one colour from the legend, or follow the map's guided tour.
const $ = (id) => document.getElementById(id);
const svg = $("canvas");
const world = $("world");
const layer = $("layer");
const marks = $("marks");

const state = { maps: [], map: null, notes: null, index: null, boards: [], view: { x: 0, y: 0, k: 1 }, tour: -1 };

// Suffixes the canvas builder adds to a card's parts (text overlay, badge, icon, arrow segment...).
// Stripping them finds the card or arrow the note is written for.
const PART = /(_txt|_bg|_bdg|_lbl|_ic(_\d+)?|_s\d+|_frame|_title|_hbar|_mark|_start_tag|_d2tag)$/;

async function loadJson(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`${path}: ${res.status}`);
  return res.json();
}

async function boot() {
  state.maps = await loadJson("../maps/index.json");
  const picker = $("map-picker");
  for (const m of state.maps) picker.append(new Option(m.title, m.id));
  const wanted = new URLSearchParams(location.search).get("map");
  picker.value = state.maps.some((m) => m.id === wanted) ? wanted : state.maps[0].id;
  picker.onchange = () => openMap(picker.value);
  await openMap(picker.value);
}

async function openMap(id) {
  const meta = state.maps.find((m) => m.id === id);
  history.replaceState(null, "", `?map=${id}`);
  const canvas = await loadJson(`../maps/${id}/${meta.canvas}`);
  state.notes = meta.notes ? await loadJson(`../maps/${id}/${meta.notes}`) : { notes: {} };
  state.map = meta;
  state.index = TiraRender.render(layer, canvas.elements);
  state.boards = findBoards();
  state.tour = -1;
  $("map-title").textContent = meta.title;
  $("tour-start").hidden = !state.notes.tour?.length;
  $("tour-bar").hidden = true;
  buildLegend();
  showOverview();
  fit(allBounds(), false);
}

// A board is a "<key>_frame" rect with a "<key>_title" text, as CanvasBuilder.start_board writes them.
function findBoards() {
  const boards = [];
  for (const [id, { el, bbox }] of state.index) {
    if (!id.endsWith("_frame")) continue;
    const key = id.slice(0, -"_frame".length);
    const title = state.index.get(`${key}_title`)?.el.text;
    if (title) boards.push({ key, title, bbox, area: el.w * el.h });
  }
  return boards;
}

function boardAt(bbox) {
  const cx = bbox.x + bbox.w / 2, cy = bbox.y + bbox.h / 2;
  return state.boards
    .filter((b) => cx >= b.bbox.x && cx <= b.bbox.x + b.bbox.w && cy >= b.bbox.y && cy <= b.bbox.y + b.bbox.h)
    .sort((a, b) => a.area - b.area)[0];
}

function allBounds() {
  let x1 = Infinity, y1 = Infinity, x2 = -Infinity, y2 = -Infinity;
  for (const { bbox } of state.index.values()) {
    x1 = Math.min(x1, bbox.x); y1 = Math.min(y1, bbox.y);
    x2 = Math.max(x2, bbox.x + bbox.w); y2 = Math.max(y2, bbox.y + bbox.h);
  }
  return { x: x1, y: y1, w: x2 - x1, h: y2 - y1 };
}

// ---------------------------------------------------------------- view

function apply() {
  const { x, y, k } = state.view;
  world.setAttribute("transform", `translate(${x} ${y}) scale(${k})`);
}

function fit(b, animate = true, pad = 0.08) {
  const r = svg.getBoundingClientRect();
  const k = Math.min(r.width / (b.w * (1 + pad * 2)), r.height / (b.h * (1 + pad * 2)), 1.6);
  const target = { k, x: r.width / 2 - (b.x + b.w / 2) * k, y: r.height / 2 - (b.y + b.h / 2) * k };
  if (!animate) { state.view = target; apply(); return; }
  const from = { ...state.view };
  const t0 = performance.now();
  const step = (now) => {
    const t = Math.min(1, (now - t0) / 380);
    const e = 1 - Math.pow(1 - t, 3);
    state.view = { x: from.x + (target.x - from.x) * e, y: from.y + (target.y - from.y) * e, k: from.k + (target.k - from.k) * e };
    apply();
    if (t < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

svg.addEventListener("wheel", (ev) => {
  ev.preventDefault();
  const r = svg.getBoundingClientRect();
  const px = ev.clientX - r.left, py = ev.clientY - r.top;
  const { x, y, k } = state.view;
  const nk = Math.min(4, Math.max(0.02, k * Math.exp(-ev.deltaY * (ev.ctrlKey ? 0.01 : 0.0015))));
  state.view = { k: nk, x: px - ((px - x) / k) * nk, y: py - ((py - y) / k) * nk };
  apply();
}, { passive: false });

let drag = null;
svg.addEventListener("pointerdown", (ev) => {
  drag = { sx: ev.clientX, sy: ev.clientY, vx: state.view.x, vy: state.view.y, moved: false, target: ev.target };
  svg.setPointerCapture(ev.pointerId);
});
svg.addEventListener("pointermove", (ev) => {
  if (!drag) return;
  const dx = ev.clientX - drag.sx, dy = ev.clientY - drag.sy;
  if (!drag.moved && Math.hypot(dx, dy) < 4) return;
  drag.moved = true;
  svg.classList.add("dragging");
  state.view = { ...state.view, x: drag.vx + dx, y: drag.vy + dy };
  apply();
});
svg.addEventListener("pointerup", () => {
  if (drag && !drag.moved) {
    const id = drag.target.closest?.("[data-id]")?.dataset.id;
    if (id) select(id); else showOverview();
  }
  drag = null;
  svg.classList.remove("dragging");
});

// ---------------------------------------------------------------- notes

// Exact id, then the id with part suffixes stripped, then "prefix*" wildcard keys, then the board.
function resolve(id) {
  const notes = state.notes.notes ?? {};
  let key = id;
  while (key) {
    if (notes[key]) return key;
    const next = key.replace(PART, "");
    if (next === key) break;
    key = next;
  }
  const wild = Object.keys(notes).filter((k) => k.endsWith("*") && id.startsWith(k.slice(0, -1)))
    .sort((a, b) => b.length - a.length)[0];
  if (wild) return wild;
  return null;
}

function baseEntry(id) {
  let key = id;
  while (true) {
    const next = key.replace(PART, "");
    if (next === key || !state.index.has(next)) return state.index.get(key);
    key = next;
  }
}

function select(id, { fly = false } = {}) {
  const entry = baseEntry(id) ?? state.index.get(id);
  const noteKey = resolve(id);
  const board = entry ? boardAt(entry.bbox) : null;
  const key = noteKey ?? (board && state.notes.notes?.[board.key] ? board.key : null);
  mark(entry?.bbox);
  if (fly && entry) fit(padded(entry.bbox), true, 0.15);
  renderNote(key, entry, board);
}

// Frame a picked element with enough of its neighbourhood (at least 1500 x 800 canvas units)
// that the reader still sees what it connects to.
function padded(b) {
  const w = Math.max(b.w * 2.2, 1500), h = Math.max(b.h * 2.2, 800);
  return { x: b.x + b.w / 2 - w / 2, y: b.y + b.h / 2 - h / 2, w, h };
}

function mark(bbox) {
  marks.replaceChildren();
  if (!bbox) return;
  const r = document.createElementNS("http://www.w3.org/2000/svg", "rect");
  for (const [k, v] of Object.entries({ x: bbox.x - 6, y: bbox.y - 6, width: bbox.w + 12, height: bbox.h + 12, rx: 6 })) r.setAttribute(k, v);
  marks.append(r);
}

// Notes allow **bold**, `code`, and blank-line paragraphs; everything else is escaped.
function prose(text) {
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  return text.split(/\n\s*\n/).map((p) =>
    `<p>${esc(p).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/`(.+?)`/g, "<code>$1</code>").replace(/\n/g, "<br>")}</p>`,
  ).join("");
}

function renderNote(key, entry, board) {
  const note = key ? state.notes.notes[key] : null;
  const text = entry ? ownText(entry.el.id) : "";
  const el = $("note");
  el.replaceChildren();
  const h = document.createElement("h2");
  h.textContent = note?.title ?? (text.split("\n")[0] || board?.title || "");
  el.append(h);
  if (board) {
    const w = document.createElement("p");
    w.className = "where";
    w.textContent = `Nằm trong: ${board.title}`;
    el.append(w);
  }
  if (text && note?.quote !== false) {
    const q = document.createElement("blockquote");
    q.textContent = text;
    el.append(q);
  }
  const body = document.createElement("div");
  body.innerHTML = note ? prose(note.body) : '<p class="empty">Chưa có giải thích cho chỗ này. Thêm vào file notes của sơ đồ.</p>';
  el.append(body);
  if (note?.see?.length) {
    const see = document.createElement("div");
    see.className = "see";
    for (const target of note.see) {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = state.notes.notes[target]?.title ?? state.boards.find((x) => x.key === target)?.title ?? target;
      b.onclick = () => goTo(target);
      see.append(b);
    }
    el.append(see);
  }
  $("note").parentElement.scrollTop = 0;
}

// The visible words of a card: its own text or its decoupled "_txt" overlay.
function ownText(id) {
  const el = state.index.get(id)?.el;
  return el?.text ?? state.index.get(`${id}_txt`)?.el.text ?? "";
}

function goTo(target) {
  const board = state.boards.find((b) => b.key === target);
  if (board) {
    mark(board.bbox);
    fit(board.bbox, true, 0.04);
    renderNote(state.notes.notes[target] ? target : null, state.index.get(`${target}_frame`), null);
    return;
  }
  select(target, { fly: true });
}

function showOverview() {
  mark(null);
  const n = state.notes;
  const el = $("note");
  el.innerHTML = `<h2></h2>${prose(n.intro ?? "Bấm vào một ô để xem nó là gì.")}`;
  el.querySelector("h2").textContent = state.map.title;
  const list = document.createElement("ul");
  list.className = "boards";
  for (const b of state.boards) {
    const li = document.createElement("li");
    const btn = document.createElement("button");
    btn.type = "button";
    btn.textContent = b.title;
    btn.onclick = () => goTo(b.key);
    li.append(btn);
    list.append(li);
  }
  el.append(list);
}

// ---------------------------------------------------------------- legend spotlight

function buildLegend() {
  const box = $("legend");
  box.replaceChildren();
  const items = state.notes.legend ?? [];
  box.hidden = !items.length;
  if (!items.length) return;
  const label = document.createElement("span");
  label.textContent = "Chỉ xem:";
  box.append(label);
  for (const item of items) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = item.label;
    b.style.color = TiraRender.hex(item.color) ?? "#1e1e1e";
    b.style.borderColor = b.style.color;
    b.style.background = TiraRender.tint(item.color) ?? "#fff";
    b.setAttribute("aria-pressed", "false");
    b.onclick = () => spotlight(item.color, b);
    box.append(b);
  }
}

function spotlight(colour, button) {
  const on = button.getAttribute("aria-pressed") !== "true";
  for (const b of $("legend").querySelectorAll("button")) b.setAttribute("aria-pressed", "false");
  button.setAttribute("aria-pressed", String(on));
  // A card's parts (text overlay, badge, icon) follow the card they belong to.
  const matches = (e) => e && (e.stroke === colour || e.fill === colour);
  for (const { el, g } of state.index.values()) {
    const hit = matches(el) || matches(baseEntry(el.id)?.el);
    g.classList.toggle("dim", on && !hit);
  }
}

// ---------------------------------------------------------------- tour

function tourGo(i) {
  const stops = state.notes.tour;
  state.tour = Math.max(0, Math.min(stops.length - 1, i));
  $("tour-bar").hidden = false;
  $("tour-pos").textContent = `Bước ${state.tour + 1} / ${stops.length}`;
  $("tour-prev").disabled = state.tour === 0;
  $("tour-next").disabled = state.tour === stops.length - 1;
  goTo(stops[state.tour]);
}

$("tour-start").onclick = () => tourGo(0);
$("tour-prev").onclick = () => tourGo(state.tour - 1);
$("tour-next").onclick = () => tourGo(state.tour + 1);
$("fit").onclick = () => { showOverview(); fit(allBounds()); };
document.addEventListener("keydown", (ev) => {
  if (state.tour < 0 || ev.target.tagName === "SELECT") return;
  if (ev.key === "ArrowRight") tourGo(state.tour + 1);
  if (ev.key === "ArrowLeft") tourGo(state.tour - 1);
});

boot().catch((err) => {
  $("note").innerHTML = `<h2>Không mở được sơ đồ</h2><p></p>`;
  $("note").querySelector("p").textContent = `${err.message}. Chạy "python3 -m http.server" ở thư mục flow-atlas rồi mở /web/.`;
});
