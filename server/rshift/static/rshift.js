/* D-Crew client behaviors. Plain DOM, no framework; the server renders every page. */
(function () {
  "use strict";
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  async function post(url, body) {
    const r = await fetch(url, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), credentials: "same-origin" });
    let j = {};
    try { j = await r.json(); } catch (e) { /* non-JSON */ }
    return { ok: r.ok && j.ok !== false, status: r.status, ...j };
  }
  const activeRailItem = $(".rail a[aria-current='page']");
  if (activeRailItem && matchMedia("(max-width: 760px)").matches) {
    const rail = activeRailItem.parentElement;
    rail.scrollLeft = activeRailItem.offsetLeft - (rail.clientWidth - activeRailItem.offsetWidth) / 2;
  }
  document.addEventListener("focusin", ({ target }) => {
    if (!target.matches(":focus-visible") || !target.matches(".monthly-grid .cell, .req-day select, .req-day input")) return;
    if (target.closest(".req-day")) document.documentElement.style.setProperty("--req-footer", `${$(".req-submit")?.offsetHeight ?? 0}px`);
    target.scrollIntoView({ block: "nearest", inline: "nearest" });
  });
  function place(pop, anchor) {
    const r = anchor.getBoundingClientRect();
    pop.hidden = false;
    const w = pop.offsetWidth, h = pop.offsetHeight, left = window.scrollX, top = window.scrollY;
    const x = Math.min(r.left + left, left + document.documentElement.clientWidth - w - 8);
    let y = r.bottom + top + 4;
    if (y + h > top + window.innerHeight - 8) y = r.top + top - h - 4;
    pop.style.left = Math.max(left + 8, x) + "px";
    pop.style.top = Math.max(top + 8, y) + "px";
  }
  function closeOnOutside(pop, keep) {
    document.addEventListener("mousedown", (ev) => {
      if (!pop.hidden && !pop.contains(ev.target) && !(keep && keep(ev.target))) pop.hidden = true;
    });
    document.addEventListener("keydown", (ev) => { if (ev.key === "Escape") pop.hidden = true; });
  }
  const I18N = window.RS_I18N || {};
  const t = (key, kw) => { let m = (I18N.msgs && I18N.msgs[key]) || key; if (kw) m = m.replace(/\{(\w+)\}/g, (a, k) => (k in kw ? kw[k] : a)); return m; };
  const fmt = (m) => (m == null ? "" : Math.floor(m / 60) + ":" + String(m % 60).padStart(2, "0"));

  /* ---------------- 月間シフト表 ---------------- */
  function monthly(month) {
    const ed = $("#editor"), lp = $("#leavePop"), grid = $(".monthly-grid");
    const fields = $("#edFields"), decision = $("#edDecision"), message = $("#edMsg");
    const back = $("#edBack"), ask = $("#edAsk"), notify = $("#edNotify");
    let cur, name, pending, saving;
    closeOnOutside(ed, (t) => t.closest && t.closest(".cell"));
    closeOnOutside(lp, (t) => t.closest && t.closest("[data-leave], .w[data-warn]"));
    async function apply(body) {
      if (saving) return;
      const cell = cur;
      saving = true;
      try {
        const res = await post("/mgr/api/cell", { employee_id: cell.dataset.e, date: cell.dataset.d, ...body });
        if (!res.ok) { message.textContent = res.error || t("保存できませんでした"); message.className = "neg"; return; }
        if (res.asked) {
          if (cur === cell && !ed.hidden) {
            reset();
            message.textContent = message.dataset.saved;
            place(ed, cell);
            $("#edClose").focus();
          }
        } else {
          history.replaceState({ monthlyScroll: [grid.scrollLeft, grid.scrollTop] }, "", location.pathname + location.search);
          location.reload();
        }
      } catch {
        message.textContent = t("保存できませんでした");
        message.className = "neg";
      } finally {
        saving = false;
      }
    }
    function reset() {
      pending = null;
      fields.hidden = false;
      if (decision) decision.hidden = back.hidden = true;
      message.className = "muted";
      message.textContent = message.dataset.initial;
    }
    function choose(body, label) {
      if (!decision) { apply(body); return; }
      pending = body;
      fields.hidden = true;
      decision.hidden = back.hidden = false;
      message.textContent = "";
      $("#edChange").textContent = label;
      const recipient = $("#edRecipient");
      recipient.textContent = recipient.dataset.label.replace("{name}", () => name);
      place(ed, cur);
      ask.focus();
    }
    function open(cell) {
      cur = cell;
      name = cell.closest("tr").querySelector(".emp-nm a").textContent;
      $("#edTitle").textContent = `${name}　${cell.dataset.d.replace(/-/g, "/")}`;
      $("#edS").value = $("#edE").value = "";
      reset();
      const warns = (cell.getAttribute("title") || "").split("\n").map((l) => l.trim()).filter((l) => l.startsWith("⚠"));
      const edWarn = $("#edWarn");
      if (warns.length) {
        edWarn.textContent = warns.join(" / ");
        edWarn.hidden = false;
      } else {
        edWarn.hidden = true;
      }
      place(ed, cell);
    }
    $$(".cell[data-e]").forEach((c) => {
      c.addEventListener("click", () => open(c));
      c.addEventListener("keydown", (e) => { if (e.key === "Enter") open(c); });
    });
    const savedScroll = history.state?.monthlyScroll;
    if (savedScroll) {
      history.replaceState(null, "");
      grid.scrollTo(...savedScroll);
    }
    const target = document.getElementById(location.hash.slice(1));
    if (target?.matches(".cell[data-e]")) {
      target.scrollIntoView({ block: "nearest", inline: "nearest" });
      target.focus({ preventScroll: true });
      open(target);
    }
    $$("[data-pattern]", ed).forEach((b) => b.addEventListener("click", () => choose({ pattern_id: b.dataset.pattern }, b.textContent.trim())));
    $$("[data-hol]", ed).forEach((b) => b.addEventListener("click", () => choose({ holiday_type_id: b.dataset.hol }, b.textContent.trim())));
    $("#edSet").addEventListener("click", () => {
      const start = $("#edS").value, end = $("#edE").value;
      choose({ start, end }, `${start}${t("〜")}${end}`);
    });
    const clear = $("#edClear");
    clear.addEventListener("click", () => choose({ op: "clear" }, clear.dataset.label));
    ask?.addEventListener("click", () => { if (pending) apply({ ...pending, mode: "ask" }); });
    notify?.addEventListener("click", () => { if (pending) apply({ ...pending, mode: "notify" }); });
    back?.addEventListener("click", () => { reset(); place(ed, cur); $("button", fields).focus(); });
    $("#edClose").addEventListener("click", () => { ed.hidden = true; cur?.focus(); });

    $$("[data-leave]").forEach((i) => {
      const show = async () => {
        const r = await fetch(`/mgr/api/leave?employee_id=${i.dataset.leave}&month=${month}`, { credentials: "same-origin" }).then((x) => x.json());
        lp.innerHTML = "<h4>" + t("休暇取得日数") + "</h4><table>" +
          r.rows.map((x) => `<tr><td>${esc(x.name_label || x.name)}：</td><td class="num">${t("{n}日", { n: x.month_days })}</td><td class="muted">${t("累計{n}日", { n: x.fy_days })}</td></tr>`).join("") + "</table>";
        place(lp, i);
      };
      i.addEventListener("click", show);
      i.addEventListener("keydown", (e) => { if (e.key === "Enter") show(); });
    });

    $$(".w[data-warn]").forEach((w) => {
      const show = () => {
        lp.innerHTML = "<h4>" + t("労基ルール") + "</h4><table>" +
          w.dataset.warn.split(" / ").map((x) => `<tr><td>${esc(x)}</td></tr>`).join("") + "</table>";
        place(lp, w);
      };
      w.addEventListener("click", show);
      w.addEventListener("keydown", (e) => { if (e.key === "Enter") show(); });
    });

    const modal = $("#skillModal");
    $$("[data-close]", modal).forEach((b) => b.addEventListener("click", () => modal.classList.remove("open")));
    $("#skillBtn").addEventListener("click", async () => {
      modal.classList.add("open");
      const data = await fetch(`/mgr/api/skillcheck?month=${month}`, { credentials: "same-origin" }).then((x) => x.json());
      renderSkill(data);
    });
    function renderSkill(data) {
      const body = $("#skillBody");
      const cats = [...new Set(data.rows.map((r) => r.category))];
      const catLabel = Object.fromEntries(data.rows.map((r) => [r.category, r.category_label || r.category]));
      const wd = I18N.wd || ["月", "火", "水", "木", "金", "土", "日"];
      const head = data.days.map((d) => { const dt = new Date(d + "T00:00:00"); return `<th>${t("{month}/{day}", { month: dt.getMonth() + 1, day: dt.getDate() })}(${wd[(dt.getDay() + 6) % 7]})</th>`; }).join("");
      body.innerHTML = `
        <div class="filters"><span class="lbl">${t("スキル分類")}</span><select id="skCat"><option value="">${t("全て")}</option>${cats.map((c) => `<option value="${esc(c)}">${esc(catLabel[c])}</option>`).join("")}</select>
        <span class="lbl">${t("スキル名称")}</span><input type="text" id="skQ" placeholder="${esc(t("検索"))}" aria-label="${t("スキル名称")}">
        <span class="muted">${t("充足率")}</span><span class="band b0">&lt;50%</span><span class="band b1">50${t("〜")}&lt;80%</span><span class="band b2">80${t("〜")}&lt;90%</span><span class="band b3">90${t("〜")}&lt;100%</span><span class="band b4">100%+</span></div>
        <div class="scroll"><table class="t sk"><thead><tr><th>${t("スキル分類名称")}</th><th>${t("スキル名称")}</th><th>${t("月平均")}</th>${head}</tr></thead><tbody>
        ${data.rows.map((r, i) => `<tr data-cat="${esc(r.category)}" data-name="${esc(r.name)}" data-label="${esc(r.name_label || r.name)}"><td>${esc(r.category_label || r.category)}</td><td><b>${esc(r.name_label || r.name)}</b></td>
          <td class="num ${r.band}">${r.avg == null ? "-" : r.avg + "%"}</td>
          ${r.days.map((d, j) => `<td class="r ${d.band}" data-i="${i}" data-j="${j}" tabindex="0">${d.rate == null ? "-" : d.rate + "%"}</td>`).join("")}</tr>`).join("")}
        </tbody></table></div>`;
      const filt = () => {
        const c = $("#skCat").value, q = $("#skQ").value.trim();
        $$("tbody tr", body).forEach((tr) => { tr.hidden = (c && tr.dataset.cat !== c) || (q && !tr.dataset.name.includes(q) && !tr.dataset.label.toLowerCase().includes(q.toLowerCase())); });
      };
      $("#skCat").addEventListener("change", filt);
      $("#skQ").addEventListener("input", filt);
      $$("td.r", body).forEach((td) => {
        const open = () => drill(data, +td.dataset.i, +td.dataset.j);
        td.addEventListener("click", open);
        td.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); } });
      });
    }
    function drill(data, i, j) {
      const r = data.rows[i], d = r.days[j];
      const hrs = d.hours;
      const avgRate = hrs.length ? Math.round(hrs.reduce((a, h) => a + h.rate, 0) / hrs.length) : 0;
      const avgN = hrs.length ? (hrs.reduce((a, h) => a + h.have, 0) / hrs.length).toFixed(1) : "0";
      const warn = hrs.filter((h) => h.rate < 80).length;
      $("#skillBody").innerHTML = `
        <div class="filters"><span class="muted">${esc(r.category_label || r.category)}</span><b style="font-size:15px">${esc(r.name_label || r.name)}</b><span class="sp" style="flex:1"></span>
        <div class="stepper"><button type="button" id="skPrev" aria-label="${esc(t("前日"))}" ${j === 0 ? "disabled" : ""}>‹</button><b>${d.date.replace(/-/g, "/")}</b><button type="button" id="skNext" aria-label="${esc(t("翌日"))}" ${j === r.days.length - 1 ? "disabled" : ""}>›</button></div>
        <button class="btn sm" id="skBack">${t("戻る")}</button></div>
        <div class="drill"><div>${hrs.map((h) => `<div class="hr-card ${h.rate < 50 ? "lo" : h.rate >= 100 ? "full" : ""}">
          <div style="display:flex"><b style="width:120px">${h.hour}:00${t("〜")}${h.hour + 1}:00</b><span style="flex:1">${h.rate}%　${t("{have}/{need}人", { have: h.have, need: h.need })}</span></div>
          <div class="bar"><i style="width:${Math.min(100, h.rate)}%"></i></div></div>`).join("") || `<p class="muted">${t("この日の必要人数はありません。")}</p>`}</div>
        <div><div class="kpi">${t("平均充足率")}<b style="color:${avgRate >= 100 ? "var(--ink)" : "var(--bad)"}">${avgRate}%</b></div><div class="kpi">${t("平均人数")}<b style="color:var(--accent-ink)">${t("{n}人", { n: avgN })}</b></div><div class="kpi">${t("要注意")}<b style="color:${warn ? "var(--bad)" : "var(--ink-3)"}">${t("{n}件", { n: warn })}</b></div></div></div>`;
      $("#skBack").addEventListener("click", () => renderSkill(data));
      $("#skPrev").addEventListener("click", () => drill(data, i, j - 1));
      $("#skNext").addEventListener("click", () => drill(data, i, j + 1));
    }
  }

  /* ---------------- 日別シフト表: drag-paint ---------------- */
  function daily(date) {
    const sc = $(".scroll");
    const savedScroll = history.state?.dailyScroll;
    if (sc && savedScroll) {
      history.replaceState(null, "");
      sc.scrollTo(...savedScroll);
    }
    let tool = null, start = null, row = null;
    $$(".palette [data-task]").forEach((b) => b.addEventListener("click", () => {
      $$(".palette [data-task]").forEach((x) => x.classList.remove("on"));
      b.classList.add("on");
      tool = b.dataset.task;
    }));
    const cells = (tr) => $$("td.s.paint", tr);
    function mark(tr, a, b) {
      cells(tr).forEach((td) => { const m = +td.dataset.m; td.classList.toggle("sel", m >= Math.min(a, b) && m <= Math.max(a, b)); });
    }
    $$("tr[data-e]").forEach((tr) => {
      cells(tr).forEach((td) => {
        td.addEventListener("mousedown", (e) => { if (!tool) { $("#paintMsg").textContent = t("先に上の作業を選んでください。"); return; } start = +td.dataset.m; row = tr; mark(tr, start, start); e.preventDefault(); });
        td.addEventListener("mouseenter", () => { if (row === tr) mark(tr, start, +td.dataset.m); });
      });
    });
    document.addEventListener("mouseup", async (e) => {
      if (!row) return;
      const sel = cells(row).filter((td) => td.classList.contains("sel")).map((td) => +td.dataset.m);
      const tr = row; row = null;
      if (!sel.length) return;
      const res = await post("/mgr/api/paint", { employee_id: tr.dataset.e, date, start_min: Math.min(...sel), end_min: Math.max(...sel) + 15, task_id: tool === "none" ? null : tool });
      if (!res.ok) { $("#paintMsg").textContent = res.error || t("保存できませんでした"); return; }
      if (sc) history.replaceState({ dailyScroll: [sc.scrollLeft, sc.scrollTop] }, "", location.pathname + location.search);
      location.reload();
    });
  }

  /* ---------------- 必要人時の定義: row editor ---------------- */
  function required(cfg) {
    const tbody = $("#reqRows"), s0 = cfg.s0, s1 = cfg.s1;
    function parse(v) { const m = /^(\d{1,2}):?(\d{2})$/.exec((v || "").trim()); return m ? +m[1] * 60 + +m[2] : null; }
    function redraw() {
      const counts = new Array(s1 - s0).fill(0);
      let total = 0;
      $$("tr[data-row]", tbody).forEach((tr) => {
        const a = parse($("[name=s]", tr).value), b = parse($("[name=e]", tr).value);
        const ok = a != null && b != null && b > a;
        $(".len", tr).textContent = ok ? ((b - a) / 60) + "h" : "-";
        $$("td.s", tr).forEach((td) => {
          const m = +td.dataset.m;
          const on = ok && m >= a && m < b;
          td.classList.toggle("fill", on);
          if (on) counts[m / 15 - s0] += 1;
        });
        if (ok) total += (b - a) / 60;
      });
      $$("#needRow td.s").forEach((td, i) => (td.textContent = counts[i] || ""));
      $("#phTotal").textContent = total.toFixed(2).replace(/\.?0+$/, "");
    }
    function addRow(a = "", b = "") {
      const tr = $("#rowTpl").content.firstElementChild.cloneNode(true);
      $("[name=s]", tr).value = a; $("[name=e]", tr).value = b;
      tbody.appendChild(tr);
      wire(tr);
    }
    function wire(tr) {
      $$("input", tr).forEach((i) => i.addEventListener("input", redraw));
      $(".del", tr).addEventListener("click", () => { tr.remove(); redraw(); });
      // drag across the timeline to set a row's span
      let a0 = null;
      $$("td.s", tr).forEach((td) => {
        td.addEventListener("mousedown", (e) => { a0 = +td.dataset.m; e.preventDefault(); });
        td.addEventListener("mouseenter", () => { if (a0 != null) { const m = +td.dataset.m; $("[name=s]", tr).value = fmt(Math.min(a0, m)); $("[name=e]", tr).value = fmt(Math.max(a0, m) + 15); redraw(); } });
      });
      document.addEventListener("mouseup", () => (a0 = null));
    }
    $$("tr[data-row]", tbody).forEach(wire);
    $("#addRow").addEventListener("click", () => { addRow(); redraw(); });
    $("#saveRows").addEventListener("click", async () => {
      const rows = $$("tr[data-row]", tbody).map((tr) => ({ start: $("[name=s]", tr).value, end: $("[name=e]", tr).value }));
      const copy_to = $$("[name=copy]:checked").map((c) => c.value);
      const res = await post("/mgr/api/required", { day_type: cfg.dayType, task_id: cfg.taskId || null, rows, copy_to });
      $("#reqMsg").textContent = res.ok ? t("保存しました（人時計 {total}{copied}）", { total: res.total, copied: res.copied ? t("・{n}曜日にコピー", { n: res.copied }) : "" }) : t("保存できませんでした");
    });
    redraw();
  }

  /* ---------------- skill radar (SVG) ---------------- */
  function radar(el, labels, values, max) {
    const n = labels.length, cx = 170, cy = 160, R = 120;
    const pt = (i, v) => { const a = -Math.PI / 2 + (2 * Math.PI * i) / n; return [cx + Math.cos(a) * R * v / max, cy + Math.sin(a) * R * v / max]; };
    let s = `<svg class="radar" viewBox="0 0 340 330" width="340" height="330" role="img" aria-label="${t("スキルマップ")}">`;
    for (let k = 1; k <= max; k++) s += `<polygon points="${labels.map((_, i) => pt(i, k).join(",")).join(" ")}" fill="none" stroke="#dde5e7"/>`;
    labels.forEach((l, i) => { const [x, y] = pt(i, max); const [lx, ly] = pt(i, max + 0.9); s += `<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" stroke="#dde5e7"/><text x="${lx}" y="${ly}" text-anchor="middle" dominant-baseline="middle">${esc(l)}</text>`; });
    s += `<polygon points="${values.map((v, i) => pt(i, v).join(",")).join(" ")}" fill="rgba(19,150,143,.25)" stroke="#13968f" stroke-width="2"/>`;
    values.forEach((v, i) => { const [x, y] = pt(i, v); s += `<circle cx="${x}" cy="${y}" r="3.5" fill="#13968f"/>`; });
    el.innerHTML = s + "</svg>";
  }

  function vacancy() {
    const date = $("#vacancy-form input[name='date']"), recipients = $("#vacancy-recipient-count");
    const end = $("#vacancy-form input[name='end']");
    const submit = $("#vacancy-form button[type='submit']");
    let latest = 0;
    async function preview() {
      const seq = ++latest;
      recipients.textContent = "";
      submit.disabled = true;
      if (!date.value) return;
      try {
        const query = new URLSearchParams({ date: date.value });
        if (end.value) query.set("end", end.value);
        const r = await fetch(`/mgr/api/vacancy-recipients?${query}`);
        if (!r.ok || r.redirected) throw new Error();
        const { count } = await r.json();
        if (seq === latest) recipients.textContent = recipients.dataset.label.replace("{n}", count);
      } catch {
        if (seq === latest) recipients.textContent = recipients.dataset.unavailable;
      } finally {
        if (seq === latest) submit.disabled = false;
      }
    }
    date.addEventListener("change", preview);
    end.addEventListener("input", preview);
  }

  function request() {
    const form = $("#reqform"), sum = $("#reqSum"), chg = $("#reqChg"), saved = $("#reqSaved");
    if (!form || !sum || !chg) return;
    const days = $$("[data-day]", form);
    const sig = (d) => [$("select", d).value, ...$$("input", d).map((i) => i.value)].join("|");
    days.forEach((d) => { if (!d.hasAttribute("data-v0")) d.dataset.v0 = sig(d); });
    let dirty = false, sending = false;
    function redraw() {
      let w = 0, o = 0, p = 0;
      const changed = [];
      days.forEach((d) => {
        const v = $("select", d).value, ch = sig(d) !== d.dataset.v0;
        d.classList.toggle("off", v !== "work");
        d.classList.toggle("paid", v === "paid");
        d.classList.toggle("changed", ch);
        if (ch) changed.push($(".sp-date", d).textContent.trim());
        if (v === "work") w++; else { o++; if (v === "paid") p++; }
      });
      sum.innerHTML = esc(t("出勤 {w}日・休み {o}日", { w, o })) + (p ? '<span class="nw">' + esc(t("（うち有休 {p}日）", { p })) + "</span>" : "");
      const shown = changed.slice(0, 4).join(t("、")) + (changed.length > 4 ? t("ほか{n}日", { n: changed.length - 4 }) : "");
      chg.textContent = changed.length ? t("まだ申請していない変更があります：{days}", { days: shown }) : "";
      chg.hidden = !changed.length;
      dirty = changed.length > 0;
      if (saved) saved.hidden = dirty;
    }
    form.addEventListener("change", redraw);
    form.addEventListener("input", redraw);
    form.addEventListener("submit", () => (sending = true));
    window.addEventListener("beforeunload", (e) => { if (dirty && !sending && !document.body.hidden) { e.preventDefault(); e.returnValue = ""; } });
    redraw();
  }

  window.RShift = { monthly, daily, required, radar, post, request, vacancy };
})();
