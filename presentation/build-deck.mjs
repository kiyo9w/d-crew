#!/usr/bin/env node
// Builds rshift-reverse-engineering.pptx. Facts live in content-baseline.md; change them there first.
import { createRequire } from "node:module";
import path from "node:path";
import { fileURLToPath } from "node:url";

const require = createRequire(import.meta.url);
const PptxGenJS = require("pptxgenjs");
const sharp = require("sharp");

const HERE = path.dirname(fileURLToPath(import.meta.url));
const A = (n) => path.join(HERE, "assets", n);
const out = process.argv[2] || path.join(HERE, "rshift-reverse-engineering.pptx");

const C = {
  teal: "13968F", tealD: "0D6F6A", deep: "0B3F3D", rail: "24343A", ink: "1D2A30", ink2: "4C5B62",
  mute: "5F6E74", line: "D5DEE1", bg: "F3F6F7", tealL: "DFF2F0", white: "FFFFFF",
  red: "D9534F", orange: "F39A2B", sky: "6FB3EA", blue: "2F7FD8",
};
const F = "Helvetica Neue"; // Latin; Japanese runs are patched to JA below
const JA = "Hiragino Sans";
const W = 10, H = 5.625;

const pres = new PptxGenJS();
pres.layout = "LAYOUT_16x9";
pres.title = "R-Shift, reverse engineered";
pres.author = "reverse-engineer workspace";

const sizes = {};
async function size(file) {
  if (!sizes[file]) { const m = await sharp(A(file)).metadata(); sizes[file] = [m.width, m.height]; }
  return sizes[file];
}

// --- helpers: every call gets a fresh options object -------------------------------------------
function text(s, t, o) {
  s.addText(t, { fontFace: F, color: C.ink, margin: 0, valign: "top", lang: "ja-JP", ...o });
}
function header(s, kicker, title, opts = {}) {
  s.background = { color: opts.dark ? C.deep : C.white };
  text(s, kicker.toUpperCase(), { x: 0.5, y: 0.32, w: 9, h: 0.24, fontSize: 9, bold: true, charSpacing: 1.5, color: opts.dark ? "8FD3CC" : C.teal });
  text(s, title, { x: 0.5, y: 0.56, w: 9, h: 0.62, fontSize: 22, bold: true, color: opts.dark ? C.white : C.ink, valign: "middle" });
}
function foot(s, t, dark = false) {
  text(s, t, { x: 0.5, y: 5.24, w: 9, h: 0.22, fontSize: 8, color: dark ? "A9C9C5" : C.mute });
}
async function img(s, file, x, y, w, h, o = {}) {
  const [iw, ih] = await size(file);
  const r = Math.min(w / iw, h / ih);
  const dw = iw * r, dh = ih * r;
  const dx = x + (o.align === "left" ? 0 : (w - dw) / 2), dy = y + (o.valign === "top" ? 0 : (h - dh) / 2);
  if (o.frame !== false) {
    s.addShape(pres.ShapeType.rect, { x: dx - 0.02, y: dy - 0.02, w: dw + 0.04, h: dh + 0.04, fill: { color: C.white }, line: { color: o.frameColor || C.line, width: 0.75 } });
  }
  s.addImage({ path: A(file), x: dx, y: dy, w: dw, h: dh });
  return { x: dx, y: dy, w: dw, h: dh };
}
function tag(s, t, x, y, w, color, fill) {
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h: 0.24, rectRadius: 0.05, fill: { color: fill }, line: { color: fill, width: 0 } });
  text(s, t, { x, y, w, h: 0.24, fontSize: 9, bold: true, color, align: "center", valign: "middle" });
}
function bullets(s, items, x, y, w, h, o = {}) {
  s.addText(items.map((t) => ({ text: t, options: { bullet: { indent: 12 }, breakLine: true, paraSpaceAfter: o.gap ?? 6 } })),
    { x, y, w, h, fontFace: F, fontSize: o.size || 13, color: o.color || C.ink, margin: 0, valign: "top", lang: "ja-JP", lineSpacingMultiple: 1.15 });
}

// 1 — title -----------------------------------------------------------------------------------
{
  const s = pres.addSlide();
  s.background = { color: C.deep };
  text(s, "REVERSE-ENGINEERING REVIEW  ·  2026-12-05", { x: 0.55, y: 0.6, w: 5, h: 0.25, fontSize: 9, bold: true, charSpacing: 1.5, color: "8FD3CC" });
  text(s, "R-Shift,\nreverse engineered", { x: 0.55, y: 1.0, w: 4.6, h: 1.65, fontSize: 38, bold: true, color: C.white, lineSpacingMultiple: 1.0 });
  text(s, "What public evidence reveals about a Japanese enterprise shift-optimization SaaS, and the clean-room rebuild it made possible.",
    { x: 0.55, y: 3.0, w: 4.3, h: 1.0, fontSize: 14, color: C.tealL, lineSpacingMultiple: 1.25 });
  text(s, "targets/web/rshift  ·  our clean-room rebuild", { x: 0.55, y: 4.95, w: 4.5, h: 0.25, fontSize: 9, color: "A9C9C5" });
  await img(s, "k-monthly-auto.png", 5.25, 1.0, 4.35, 3.6, { frameColor: C.teal });
}

// 2 — three numbers --------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "The short answer", "Three numbers sum it up");
  const cards = [
    ["58 %", "Know what it does", "Workflows, features and the problem class, as described by public sources.", C.bg, C.deep, C.ink2],
    ["39 %", "Replicable from evidence", "The public ceiling: behavior, UI and engine output where each piece cites a source.", C.bg, C.deep, C.ink2],
    ["30 %", "Rebuilt and verified", "Our rebuild today: 76 % of the replicable ceiling, traced claim by claim.", C.teal, C.white, C.white],
  ];
  cards.forEach(([n, label, desc, fill, big, small], i) => {
    const x = 0.5 + i * 3.07;
    s.addShape(pres.ShapeType.rect, { x, y: 1.5, w: 2.86, h: 3.2, fill: { color: fill }, line: { color: fill, width: 0 } });
    text(s, n, { x: x + 0.3, y: 1.8, w: 2.4, h: 0.95, fontSize: 50, bold: true, color: big });
    text(s, label, { x: x + 0.3, y: 2.9, w: 2.4, h: 0.35, fontSize: 15, bold: true, color: big });
    text(s, desc, { x: x + 0.3, y: 3.35, w: 2.3, h: 1.1, fontSize: 11.5, color: small, lineSpacingMultiple: 1.25 });
  });
  foot(s, "Shares of the whole product, weighted by plane.  Sources: docs/00-feasibility.md, docs/TRACEABILITY.md");
}

// 3 — what R-Shift is --------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "The target", "R-Shift: shift optimization for large retail chains");
  bullets(s, [
    "Built by OM Network (Niigata): a manager web app plus a staff phone app.",
    "25,000+ stores and about 700,000 users (vendor claims). Customers include Don Quijote (PPIH), Loft, Round1 and Denny's.",
    "Sales-gated: from ¥100k a month, with 300+ customer-specific customizations.",
    "Core loop: staff request shifts on the phone → the engine builds the month → the manager fixes and confirms → daily tasks get assigned.",
  ], 0.5, 1.45, 4.5, 3.6, { size: 13, gap: 10 });
  text(s, "Share of product value (our weighting)", { x: 5.4, y: 1.45, w: 4.1, h: 0.3, fontSize: 11, bold: true, color: C.ink2 });
  const planes = [["Manager / HQ web", 35], ["Optimization engines", 25], ["Integrations", 15], ["Staff phone app", 12], ["Edge and infra", 5], ["Marketing site", 3]];
  planes.forEach(([name, wt], i) => {
    const y = 1.9 + i * 0.52;
    text(s, name, { x: 5.4, y, w: 1.75, h: 0.36, fontSize: 11, valign: "middle" });
    s.addShape(pres.ShapeType.rect, { x: 7.2, y: y + 0.06, w: 1.9 * wt / 35, h: 0.24, fill: { color: i < 2 ? C.teal : "8CCBC6" }, line: { color: C.white, width: 0 } });
    text(s, `${wt} %`, { x: 7.25 + 1.9 * wt / 35, y, w: 0.6, h: 0.36, fontSize: 11, bold: true, valign: "middle", color: C.ink2 });
  });
  foot(s, "Sources: rshift.jp, brochure (2024-02), docs/00-feasibility.md");
}

// 4 — why the ceiling ------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "The constraint", "Why the ceiling sits near 40 %");
  s.addShape(pres.ShapeType.rect, { x: 0.5, y: 1.45, w: 4.3, h: 2.9, fill: { color: C.tealL }, line: { color: C.tealL, width: 0 } });
  text(s, "What reaches the public", { x: 0.75, y: 1.65, w: 3.9, h: 0.35, fontSize: 14, bold: true, color: C.deep });
  bullets(s, ["Marketing site, brochure, FAQ", "Staff app shell (Android APK)", "Press images: 8 real manager screens", "Store screenshots and 108 reviews"], 0.75, 2.15, 3.9, 2.1, { size: 12.5, gap: 8 });
  s.addShape(pres.ShapeType.rect, { x: 5.2, y: 1.45, w: 4.3, h: 2.9, fill: { color: C.rail }, line: { color: C.rail, width: 0 } });
  text(s, "What never leaves the server", { x: 5.45, y: 1.65, w: 3.9, h: 0.35, fontSize: 14, bold: true, color: C.white });
  bullets(s, ["Manager UI (server-rendered pages)", "Optimization engine: weights, solver, time limits", "300+ customer customizations", "Tenant data and integration file formats"], 5.45, 2.15, 3.9, 2.1, { size: 12.5, gap: 8, color: "E3ECEE" });
  text(s, "Nothing is obfuscated. The code never ships, so even a logged-in user would see only rendered pages. The paid trial that would show more forbids analysis in its terms.",
    { x: 0.5, y: 4.5, w: 9, h: 0.6, fontSize: 12.5, bold: true, color: C.deep, lineSpacingMultiple: 1.2 });
}

// 5 — corpus --------------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "Phase 1: mining", "Every public source, mined");
  const hdr = (t) => ({ text: t, options: { bold: true, color: C.white, fill: { color: C.deep } } });
  const rows = [
    [hdr("Source"), hdr("Volume"), hdr("What it gave")],
    ["Android APK (Play 1.0.21 + owner's XAPK 1.0.19)", "24 first-party classes, same signer", "The full login and session contract"],
    ["Google Play reviews", "35 reviews, 33 vendor replies", "Server rules, stated by the vendor"],
    ["PR TIMES press releases", "99 releases, 378 images", "8 real manager screens, masters, engine I/O"],
    ["Product site crawl", "319 pages", "17-feature list, client spec, trial terms"],
    ["App Store", "73 reviews, 14 screenshots", "Staff screens and complaints that reveal behavior"],
    ["Brochure PDF", "16 pages", "Roles, pricing tiers"],
    ["2016 intro video", "4 min 41 s", "Monthly grid, register views, auto breaks"],
    ["CT log and edge headers", "Tenant hosts", "Tenant-per-subdomain gate (Lambda@Edge)"],
    ["Vendor SEO columns", "~1.4M characters", "Almost nothing"],
  ].map((r, i) => i === 0 ? r : r.map((c) => ({ text: c, options: { fill: { color: i % 2 ? C.white : C.bg } } })));
  s.addTable(rows, { x: 0.5, y: 1.4, w: 9, colW: [3.4, 2.5, 3.1], fontFace: F, fontSize: 10.5, color: C.ink, lang: "ja-JP",
    border: { type: "solid", color: C.line, pt: 0.5 }, rowH: 0.34, margin: [3, 6, 3, 6], valign: "middle" });
  foot(s, "docs/05-public-corpus.md.  Raw files are kept out of Git; reviewer names are stripped.");
}

// 6 — APK handshake -------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "Phase 1: the app", "The staff app: a WebView shell with a strict login contract");
  const L = 0.9, R = 6.4;
  text(s, "Phone app", { x: L - 0.6, y: 1.32, w: 1.2, h: 0.25, fontSize: 10, bold: true, align: "center", color: C.teal });
  text(s, "Tenant server", { x: R - 0.7, y: 1.32, w: 1.4, h: 0.25, fontSize: 10, bold: true, align: "center", color: C.teal });
  s.addShape(pres.ShapeType.line, { x: L, y: 1.6, w: 0, h: 3.5, line: { color: C.line, width: 1.5 } });
  s.addShape(pres.ShapeType.line, { x: R, y: 1.6, w: 0, h: 3.5, line: { color: C.line, width: 1.5 } });
  const steps = [
    ["→", "GET frontparts/login_check.php?mode=get_transactionid"],
    ["←", "{ transactionid }  (32 hex)"],
    ["→", "POST mode=login_app  + id, password, os, device_token, version, build"],
    ["←", "{ result_code: \"0\" } on success; anything else shows result_message"],
    ["→", "Load staffpage/?transactionid=…&is_app=1 in the WebView"],
    ["←", "Any URL with ?relogin= or ?transactionid= → the app logs in again silently"],
    ["←", "Page contains 「不正なページ」 → app drops back to the login screen"],
  ];
  steps.forEach(([dir, label], i) => {
    const y = 1.85 + i * 0.47;
    text(s, label, { x: L + 0.15, y: y - 0.25, w: R - L - 0.3, h: 0.24, fontSize: 9.5, color: C.ink, align: "center" });
    s.addShape(pres.ShapeType.line, { x: L + 0.05, y, w: R - L - 0.1, h: 0, flipH: dir === "←",
      line: { color: dir === "→" ? C.teal : C.ink2, width: 1.5, endArrowType: "triangle" } });
  });
  s.addShape(pres.ShapeType.rect, { x: 7.0, y: 1.45, w: 2.5, h: 3.55, fill: { color: C.bg }, line: { color: C.bg, width: 0 } });
  bullets(s, ["Kotlin WebView shell, 24 first-party classes", "No shift logic on the device", "QR pairing payload {name, url}; only .jp hosts", "Push payload {title, body, sound, url}", "Play copy and owner's XAPK verified vendor-signed"],
    7.2, 1.65, 2.15, 3.2, { size: 10.5, gap: 7 });
  foot(s, "REA static analysis of LoginActivity / WebViewActivity.  docs/01-staff-app.md, ledger E-14, E-15");
}

// 7 — replies are spec ----------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "Phase 1: the best source", "The vendor's own review replies are a server spec");
  text(s, "33", { x: 0.5, y: 1.5, w: 2.6, h: 1.2, fontSize: 72, bold: true, color: C.teal });
  text(s, "developer replies on Google Play, each answering a real complaint with how the server behaves.", { x: 0.5, y: 2.75, w: 2.5, h: 1.3, fontSize: 12.5, color: C.ink2, lineSpacingMultiple: 1.25 });
  const rules = [
    ["Maintenance", "Every night 02:00–04:00, per tenant"],
    ["Requests", "申請する overwrites the last request. There is no draft."],
    ["Defaults", "Request times are prefilled per weekday by the shift creator"],
    ["Hours", "The business day runs past midnight: 5:00–29:00"],
    ["Privacy", "A company flag hides co-workers' requests until 確定"],
    ["Access", "Browsers can be IP-restricted; the app is exempt"],
    ["Errors", "「スマホアプリに対応していません」 means a wrong URL"],
  ];
  rules.forEach(([k, v], i) => {
    const y = 1.45 + i * 0.5;
    tag(s, k, 3.4, y + 0.05, 1.15, C.deep, C.tealL);
    text(s, v, { x: 4.7, y, w: 4.8, h: 0.36, fontSize: 12, valign: "middle" });
  });
  foot(s, "Each rule became a test in the rebuild: E-6, S-2, D-3, S-4, E-7.  Source: play-reviews.json");
}

// 8 — vendor manager screens -----------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "Phase 1: the manager side", "The manager UI is visible only through press-release images");
  await img(s, "v-skill-matrix.png", 0.5, 1.35, 4.4, 1.85);
  await img(s, "v-required.png", 5.1, 1.35, 4.4, 1.85);
  await img(s, "v-task-hours.png", 0.5, 3.3, 4.4, 1.85);
  await img(s, "v-easy-setup.png", 5.1, 3.3, 4.4, 1.85);
  foot(s, "Vendor screenshots from OM Network press releases (PR TIMES), shown as evidence.  8 real screens across 99 releases.");
}

// 9 — R-Shift architecture -----------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "Phase 2: the rebuild", "Our clean-room rebuild of every evidenced plane");
  const box = (t, x, y, w, h, fill, color, size = 11) => {
    s.addShape(pres.ShapeType.rect, { x, y, w, h, fill: { color: fill }, line: { color: fill, width: 0 } });
    text(s, t, { x: x + 0.1, y, w: w - 0.2, h, fontSize: size, bold: true, color, align: "center", valign: "middle" });
  };
  box("Edge: tenant per subdomain · 403 Invalid Tenant · 02:00–04:00 maintenance · IP allow-list", 0.5, 1.4, 6.0, 0.5, C.rail, C.white, 10);
  box("App contract: transaction ID → login_app → single-use ticket → relogin", 0.5, 2.0, 6.0, 0.5, C.deep, C.white, 10);
  box("Staff phone portal\nrequests · shifts · tasks · vacancies", 0.5, 2.6, 2.9, 0.75, C.teal, C.white, 10.5);
  box("Manager / HQ: 28 screens\nmonthly · daily · 予実 · masters", 3.6, 2.6, 2.9, 0.75, C.teal, C.white, 10.5);
  const eng = ["Monthly roster\n(CP-SAT)", "Daily tasks\n(CP-SAT)", "AIかんたん設定\n(statistics)", "Register\nforecast", "Labor rules\nR01–R08", "Shift\ndiagnosis"];
  eng.forEach((t, i) => box(t, 0.5 + i * 1.0, 3.45, 0.95, 0.75, C.tealL, C.deep, 8.5));
  box("SQLite · CSV / Excel import and export · push outbox", 0.5, 4.3, 6.0, 0.45, C.bg, C.ink2, 10);
  s.addShape(pres.ShapeType.rect, { x: 6.8, y: 1.4, w: 2.7, h: 3.35, fill: { color: C.bg }, line: { color: C.bg, width: 0 } });
  bullets(s, [
    "FastAPI + Jinja2, server-rendered like the original",
    "OR-Tools CP-SAT, SQLite, Playwright",
    "~4,600 lines of Python, 42 templates, 73 tests",
    "Spec and parity checklist (now 60 items) written before any code",
    "Own name, mark and palette. No vendor code, assets or text.",
  ], 7.0, 1.6, 2.35, 3.1, { size: 10.5, gap: 7 });
  foot(s, "docs/SPEC.md, docs/PARITY-CHECKLIST.md, server/rshift/");
}

// 10–12 — side by side ------------------------------------------------------------------------
async function pair(kicker, title, rows, note) {
  const s = pres.addSlide();
  header(s, kicker, title);
  text(s, "Vendor (press image)", { x: 0.5, y: 1.3, w: 4.4, h: 0.22, fontSize: 9.5, bold: true, color: C.mute });
  text(s, "Our rebuild", { x: 5.1, y: 1.3, w: 4.4, h: 0.22, fontSize: 9.5, bold: true, color: C.teal });
  const top = 1.58, avail = 3.55, gap = 0.12, rh = (avail - gap * (rows.length - 1)) / rows.length;
  for (const [i, [v, k]] of rows.entries()) {
    const y = top + i * (rh + gap);
    await img(s, v, 0.5, y, 4.4, rh);
    await img(s, k, 5.1, y, 4.4, rh, { frameColor: C.teal });
  }
  foot(s, note);
  return s;
}
await pair("Side by side", "人員配置チェック: staffing fill rate by skill", [["v-skill-matrix.png", "k-skill-check.png"], ["v-skill-drill.png", "k-skill-check-drill.png"]],
  "Same filters, five color bands, monthly average and hourly drill-down with 平均充足率 / 平均人数 / 要注意.");
await pair("Side by side", "必要人時 timeline and AIかんたん設定", [["v-required.png", "k-required.png"], ["v-easy-setup.png", "k-easy-setup.png"]],
  "Rows are staffing slots on a 15-minute grid with 人時計 and copy to other days; easy setup infers settings from past shifts.");
await pair("Side by side", "日別シフト and 作業別人時管理表", [["v-daily-figure.png", "k-daily-emp.png"], ["v-task-hours.png", "k-task-hours.png"]],
  "Tasks per person and time band, colored by task; person-hours per task by fiscal month (April start) across org filters.");

// 13 — staff phone -----------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "Phase 2: the staff side", "The staff phone portal, built to the app's contract");
  const phones = ["k-staff-request.png", "k-staff-shift.png", "k-staff-work.png"];
  for (const [i, f] of phones.entries()) await img(s, f, 0.5 + i * 1.95, 1.4, 1.8, 3.7, { frameColor: C.rail });
  bullets(s, [
    "Opens on next month's request form while requests are open",
    "Two-column list, prefilled from each person's typical weekday shift",
    "申請する overwrites; staff see only confirmed months",
    "Daily task schedule, vacancies with 応募, messages, settings",
    "Inside the app, logout is native://logout, as in the APK",
  ], 6.5, 1.5, 3.0, 3.6, { size: 11.5, gap: 9 });
  foot(s, "Screenshots from verification run 2 (390 px phone viewport).");
}

// 14 — engines ------------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "Phase 2: the engines", "CP-SAT does the scheduling, under the rules the product shows");
  const card = (x, title, stats, list) => {
    s.addShape(pres.ShapeType.rect, { x, y: 1.4, w: 4.4, h: 3.65, fill: { color: C.bg }, line: { color: C.bg, width: 0 } });
    text(s, title, { x: x + 0.25, y: 1.55, w: 3.9, h: 0.32, fontSize: 14, bold: true, color: C.deep });
    stats.forEach(([n, l], i) => {
      text(s, n, { x: x + 0.25 + i * 1.35, y: 1.95, w: 1.3, h: 0.5, fontSize: 24, bold: true, color: C.teal });
      text(s, l, { x: x + 0.25 + i * 1.35, y: 2.45, w: 1.25, h: 0.45, fontSize: 9, color: C.ink2 });
    });
    bullets(s, list, x + 0.25, 3.05, 3.95, 1.95, { size: 11, gap: 6 });
  };
  card(0.5, "Monthly roster", [["10.3 s", "to roster the Tokyo store's month"], ["94 %", "of required hours covered, under the new rules"], ["92 %", "of staff requests honored"]],
    ["Requests, days off, 11 h rest, NG pairs, locked cells; labor rules R01 / R02 / R06 hard (57 + 9 violations to 0)", "Industry rules: licensed person all day, power floor, 明け, labor budget, fairness of 遅番 and weekends"]);
  card(5.1, "Daily task assignment", [["15 min", "slot grid"], ["60 min", "longest register run"], ["◎○△", "task priority"]],
    ["One task per slot, inside the shift, by skill and equipment cap", "Shortage falls on low-priority tasks first", "Breaks away from set peaks, staggered by group; trainees placed by 新人指導 weight"]);
  foot(s, "Objectives and constraint types follow the vendor's published description; the weights are ours (never published).  seed.json, run 2");
}

// 14b — engine push ------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "Phase 2b: the engine push", "Industry settings, a weather-linked forecast and 予実 reports");
  const shots = [["k-engine.png", "業種別設定: peaks, power floor, 24h"], ["k-forecast.png", "客数予測 from the weather forecast"], ["k-register-variance.png", "レジ予実: predicted vs opened lanes"]];
  for (const [i, [f, cap]] of shots.entries()) {
    const x = 0.5 + i * 3.07;
    await img(s, f, x, 1.3, 2.86, 1.75, { frameColor: C.teal });
    text(s, cap, { x, y: 3.1, w: 2.86, h: 0.25, fontSize: 9, color: C.ink2, align: "center" });
  }
  const stats = [
    ["6.5 % vs 11.3 %", "forecast error (MAPE) with and without weather, 3-week holdout"],
    ["14.2 vs 32.5", "spread of 遅番 share across staff, in points, with and without fairness over 3 months"],
    ["+50 %", "Osaka opens more lanes than predicted: flagged 要フォロー at a 10 % threshold"],
  ];
  stats.forEach(([n, l], i) => {
    const x = 0.5 + i * 3.07;
    s.addShape(pres.ShapeType.rect, { x, y: 3.5, w: 2.86, h: 1.55, fill: { color: C.bg }, line: { color: C.bg, width: 0 } });
    text(s, n, { x: x + 0.2, y: 3.62, w: 2.5, h: 0.5, fontSize: 22, bold: true, color: C.teal });
    text(s, l, { x: x + 0.2, y: 4.15, w: 2.5, h: 0.8, fontSize: 10, color: C.ink2, lineSpacingMultiple: 1.2 });
  });
  foot(s, "20 claims from the vendor homepage's feature block, all built; weights and factor formulas are ours.  tests/test_industry.py, docs/06-gap-audit.md");
}

// 15 — verification --------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "Phase 3: proof", "Verified twice in a row, with no edits in between");
  const chips = ["pytest\n73 / 73", "Fresh server,\nseeded demo", "App handshake\nreplayed over HTTP", "Chromium UI walk\n16 / 16", "Clean-room\ncheck: clean"];
  chips.forEach((t, i) => {
    const x = 0.5 + i * 1.86;
    s.addShape(pres.ShapeType.roundRect, { x, y: 1.5, w: 1.6, h: 0.85, rectRadius: 0.08, fill: { color: C.tealL }, line: { color: C.teal, width: 1 } });
    text(s, t, { x, y: 1.5, w: 1.6, h: 0.85, fontSize: 10.5, bold: true, color: C.deep, align: "center", valign: "middle" });
    if (i < chips.length - 1) s.addShape(pres.ShapeType.line, { x: x + 1.62, y: 1.925, w: 0.22, h: 0, line: { color: C.teal, width: 1.5, endArrowType: "triangle" } });
  });
  text(s, "59 / 59", { x: 0.5, y: 2.75, w: 3.4, h: 1.0, fontSize: 54, bold: true, color: C.teal });
  text(s, "must-have checklist items passed in both runs, plus the one should-have.", { x: 0.5, y: 3.8, w: 3.3, h: 0.8, fontSize: 12.5, color: C.ink2, lineSpacingMultiple: 1.25 });
  [["Run 1", "07:22 JST"], ["Run 2", "07:27 JST"]].forEach(([r, t], i) => {
    const x = 4.3 + i * 2.65;
    s.addShape(pres.ShapeType.rect, { x, y: 2.85, w: 2.45, h: 1.75, fill: { color: C.bg }, line: { color: C.bg, width: 0 } });
    text(s, r, { x: x + 0.2, y: 3.0, w: 1.3, h: 0.35, fontSize: 15, bold: true });
    tag(s, "PASS", x + 1.55, 3.05, 0.7, C.white, "1F9D55");
    text(s, `${t}\ncommit 33b6b3f\n0 uncommitted files`, { x: x + 0.2, y: 3.5, w: 2.1, h: 0.95, fontSize: 11, color: C.ink2, lineSpacingMultiple: 1.25 });
  });
  foot(s, "evidence/verify/run-1 and run-2 (SUMMARY.txt, pytest.xml, ui-report.json, screenshots); ticks written by scripts/tick_parity.py");
}

// 16 — traceability -------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "How close is it?", "Every public claim, traced to code");
  const rows = [["Engines", 100], ["Integrations", 88], ["Edge and infra", 88], ["Manager / HQ web", 81], ["Staff app and portal", 62], ["Marketing site", 0]];
  text(s, "Share of public claims rebuilt, by plane", { x: 0.5, y: 1.35, w: 5.4, h: 0.28, fontSize: 11, bold: true, color: C.ink2 });
  rows.forEach(([n, v], i) => {
    const y = 1.75 + i * 0.52;
    text(s, n, { x: 0.5, y, w: 1.85, h: 0.36, fontSize: 11, valign: "middle" });
    s.addShape(pres.ShapeType.rect, { x: 2.4, y: y + 0.06, w: 3.0, h: 0.24, fill: { color: C.bg }, line: { color: C.bg, width: 0 } });
    if (v) s.addShape(pres.ShapeType.rect, { x: 2.4, y: y + 0.06, w: 3.0 * v / 100, h: 0.24, fill: { color: v >= 80 ? C.teal : C.orange }, line: { color: C.white, width: 0 } });
    text(s, v ? `${v} %` : "left out", { x: 5.48, y, w: 0.8, h: 0.36, fontSize: 11, bold: true, valign: "middle", color: C.ink2 });
  });
  s.addShape(pres.ShapeType.rect, { x: 6.5, y: 1.35, w: 3.0, h: 3.7, fill: { color: C.deep }, line: { color: C.deep, width: 0 } });
  text(s, "156", { x: 6.75, y: 1.55, w: 2.5, h: 0.6, fontSize: 32, bold: true, color: C.white });
  text(s, "behavior claims from docs, ledger, vendor replies, reviews, archived pages and app resources", { x: 6.75, y: 2.15, w: 2.5, h: 0.6, fontSize: 10, color: C.tealL });
  text(s, "29.7 % of 38.9 %", { x: 6.75, y: 2.95, w: 2.6, h: 0.45, fontSize: 20, bold: true, color: C.white });
  text(s, "of the real product is rebuilt, out of what public evidence makes replicable: 76 % of the ceiling.", { x: 6.75, y: 3.45, w: 2.5, h: 0.9, fontSize: 10, color: C.tealL, lineSpacingMultiple: 1.2 });
  text(s, "Partial and simulated items count half.", { x: 6.75, y: 4.5, w: 2.5, h: 0.4, fontSize: 9, color: "A9C9C5" });
  foot(s, "The marketing site is left out on purpose: its value is vendor copy.  docs/TRACEABILITY.md, scripts/trace_score.py");
}

// 17 — missing ------------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "Honest gaps", "What is still missing");
  const cols = [
    ["Staff app", ["No native shell yet: QR camera, push dialog, deep links, one device per login", "「明日のシフトと重複しています」 overlap check", "Request comments (申請者 / 管理者)", "Privacy consent screen and notification list", "Forgot-password form with email and name"]],
    ["Manager / HQ", ["AI help chat", "2人制 (two-person) lane instructions", "Both daily views side by side", "A chart per row in 作業別人時管理表", "Help-pool applications (登録制メイト)", "Print-friendly sheets, feature switches"]],
    ["Engines and data", ["Engines: none left; all 32 public engine claims built", "Mail delivery outbox", "In-page guided setup tour (a HOME checklist only today)"]],
  ];
  cols.forEach(([t, items], i) => {
    const x = 0.5 + i * 3.07;
    s.addShape(pres.ShapeType.rect, { x, y: 1.4, w: 2.86, h: 0.06, fill: { color: C.orange }, line: { color: C.orange, width: 0 } });
    text(s, t, { x, y: 1.55, w: 2.86, h: 0.32, fontSize: 13.5, bold: true, color: C.deep });
    bullets(s, items, x, 1.98, 2.8, 3.1, { size: 10.5, gap: 7 });
  });
  foot(s, "24 claims MISSING and 17 PARTIAL or simulated, out of 156.  docs/TRACEABILITY.md");
}

// 18 — boundaries ---------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "Ground rules", "Lines we did not cross");
  const items = [
    ["No logins", "No tenant logins, tenant enumeration or form submissions on vendor sites"],
    ["No trial", "The paid trial's terms forbid analysis and disclosure, so it was not used"],
    ["Static only", "The third-party XAPK was checked by signature and never installed or run"],
    ["No keys", "Encryption key material inside the app was deliberately not inspected"],
    ["Privacy", "Reviewer names are stripped from stored reviews"],
    ["Clean room", "Own code, mark, palette and assets. Name kept by owner decision; a check bars the vendor company name, links and copied files"],
  ];
  items.forEach(([k, v], i) => {
    const x = 0.5 + (i % 2) * 4.6, y = 1.45 + Math.floor(i / 2) * 1.2;
    s.addShape(pres.ShapeType.rect, { x, y, w: 4.4, h: 1.0, fill: { color: C.bg }, line: { color: C.bg, width: 0 } });
    s.addShape(pres.ShapeType.rect, { x, y, w: 0.07, h: 1.0, fill: { color: C.teal }, line: { color: C.teal, width: 0 } });
    text(s, k, { x: x + 0.25, y: y + 0.13, w: 4.0, h: 0.3, fontSize: 12.5, bold: true, color: C.deep });
    text(s, v, { x: x + 0.25, y: y + 0.45, w: 4.0, h: 0.5, fontSize: 10.5, color: C.ink2 });
  });
}

// 19 — next ---------------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "Next", "Next pushes, in order");
  const steps = [
        ["Native shell", "Our own Android app, built from the decoded APK layouts"],
    ["Manager screens", "作業別 view, print-friendly sheets, totals by pattern, feature switches"],
    ["Review-derived rules", "Overlap check, request comments, consent, notifications, forgot password"],
    ["Visual fidelity score", "Score our screens against vendor crops and store screenshots"],
  ];
  steps.forEach(([k, v], i) => {
    const y = 1.4 + i * 0.66;
    s.addShape(pres.ShapeType.ellipse, { x: 0.5, y, w: 0.46, h: 0.46, fill: { color: C.teal }, line: { color: C.teal, width: 0 } });
    text(s, String(i + 1), { x: 0.5, y, w: 0.46, h: 0.46, fontSize: 14, bold: true, color: C.white, align: "center", valign: "middle" });
    text(s, k, { x: 1.15, y: y - 0.02, w: 5.6, h: 0.26, fontSize: 13, bold: true, color: C.deep });
    text(s, v, { x: 1.15, y: y + 0.25, w: 5.6, h: 0.3, fontSize: 10.5, color: C.ink2 });
  });
  s.addShape(pres.ShapeType.rect, { x: 7.1, y: 1.4, w: 2.4, h: 2.6, fill: { color: C.tealL }, line: { color: C.tealL, width: 0 } });
  text(s, "Engine push, 2026-12-05", { x: 7.3, y: 1.55, w: 2.0, h: 0.28, fontSize: 11, bold: true, color: C.deep });
  text(s, "The homepage feature block held 20 engine and report claims we had missed, which dropped the score to 62 %. All were built: weather-linked forecast (MAPE 6.5 % vs 11.3 %), fairness over past months, 予実 reports. Score now 76 %.",
    { x: 7.3, y: 1.9, w: 2.05, h: 2.0, fontSize: 10, color: C.ink2, lineSpacingMultiple: 1.2 });
  foot(s, "The trial's terms forbid analysis (clause 14(2)), so it stays closed.  docs/06-gap-audit.md");
}

// 20 — live demo ----------------------------------------------------------------------------
{
  const s = pres.addSlide();
  header(s, "Live", "Live demo", { dark: true });
  const steps = [
    "Manager at demo.localhost:8077 → 月間シフト表 → シフト自動作成 → 人員配置チェック",
    "日別シフト: drag to repaint, then switch to レジ別",
    "必要人時 timeline and AIかんたん設定",
    "Staff phone: the request form, then 申請する to overwrite",
    "Terminal: the app's login handshake replayed against the server",
  ];
  steps.forEach((t, i) => {
    const y = 1.5 + i * 0.68;
    text(s, String(i + 1), { x: 0.55, y, w: 0.4, h: 0.45, fontSize: 20, bold: true, color: "8FD3CC" });
    text(s, t, { x: 1.05, y: y + 0.05, w: 8.2, h: 0.45, fontSize: 15, color: C.white });
  });
  foot(s, "Runbook: presentation/DEMO.md", true);
}

// pptxgenjs writes one typeface for latin/ea/cs; give East Asian text a Japanese face.
const JSZip = require("jszip");
const zip = await JSZip.loadAsync(await pres.write({ outputType: "nodebuffer" }));
for (const name of Object.keys(zip.files).filter((n) => /^ppt\/slides\/slide\d+\.xml$/.test(n))) {
  const xml = await zip.file(name).async("string");
  zip.file(name, xml.replaceAll(`<a:ea typeface="${F}"`, `<a:ea typeface="${JA}"`).replaceAll(`<a:cs typeface="${F}"`, `<a:cs typeface="${JA}"`));
}
(await import("node:fs")).writeFileSync(out, await zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" }));
console.log(out);
