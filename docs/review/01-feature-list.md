# D-Crew feature list

Notes for the Tiramisu review. Written 2026-12-08, checked against the code at commit `8306ca3` (branch `ui-ux-design-system`) and the running app, not copied from the old KumiShift audit. KumiShift is just an older snapshot of this same codebase.

Status meanings (same words as the audit, so diffs are easy):

- **IMPLEMENTED** — works end to end from its screen
- **PARTIAL** — works, with the limit noted
- **BACKEND_ONLY** — logic and data exist, no screen
- **MOCK** — looks like it works, nothing real happens

How it was checked: read the code, ran the 123 pytest tests (all pass), walked the app through `scripts/verify.sh` (passed twice in a row, see `evidence/verify/`), and three independent cold walkthroughs on the same day (`evidence/ui-audit-2026-12-08/`).

Paths are relative to `server/rshift/`. URLs like `/mgr/...` are screens in the app.

Totals: 82 features — 61 implemented, 19 partial, 1 backend-only, 1 mock. 73 come from the KumiShift inventory, 9 are D-Crew additions (marked `+`).

## 1.1 Management and Platform (Trung's area, 41)

### Platform and access (12)

- Tenant per subdomain — IMPLEMENTED — unknown subdomain gets 403; `app.py` EdgeMiddleware.
- Login and sessions — IMPLEMENTED — since round 3 the id is normalized (capitals, full-width, spaces) and the field keeps what you typed after an error; `auth.py`.
- R-Shift-compatible app login — PARTIAL — server side works, but there is no native app; only `scripts/shell_sim.py` uses it.
- Nightly maintenance window — IMPLEMENTED — blocks the site between set hours, on/off per company; vendor imitation.
- IP allow-list — IMPLEMENTED — app sessions exempt; `app.py` `ip_allowed`.
- Roles and store scope — PARTIAL — store lists are filtered by scope; whether you can open another store's record by guessing its id was not tested.
- Password management — PARTIAL — change works, manager can reset, but `/forgot.php` is a dead static page; no self-service reset.
- Push notifications — MOCK — everything lands in `push_outbox` and is never sent.
- Tenant pairing QR — PARTIAL — nothing reads the QR except the simulator; `/mgr/qr`.
- Favorites and page search — IMPLEMENTED — `/mgr/favorites`, `/mgr/search`.
- Staff portal path switch — IMPLEMENTED — `/staffpage/` vs `/staffpage_app/`, a one-customer vendor variant.
- `+` Language switch (ja/en/vi) — IMPLEMENTED — every screen translated; but the choice is a browser cookie, so on a shared phone the next person inherits it.

### Organization and calendar (7)

- Four-level org hierarchy (block → area → subarea → store) — IMPLEMENTED — depth fixed at four; sets manager scope and roll-ups.
- Store settings — IMPLEMENTED — opening hours to 30:00, registers, throughput, break mode; editable on two screens (マスタ設定 and 業種別設定).
- Departments — PARTIAL — selectable in the header but no screen adds one; diagnosis and task-hours count only 共通.
- Company settings — IMPLEMENTED — hide others' requests, 11-hour interval, maintenance, IP list, fiscal month, payroll columns; note the 11-hour switch here is separate from labor rule R05.
- Event-day calendar — IMPLEMENTED — event/busy/quiet days change which demand rows apply; both マスタ設定 and 業種別設定 write the same table.
- Request acceptance periods — IMPLEMENTED — opens/closes the window for staff requests per month.
- `+` Public holidays — IMPLEMENTED — marked on the monthly grid; display only, a holiday does not change demand.

### Employee profiles and skills (9)

- Employee master — PARTIAL — new people come only from CSV import; no screen to add one person or retire anyone.
- Individual work conditions — IMPLEMENTED — monthly min/max hours, target days off, longest run, time window; the solver enforces them (see 2.3 in the review).
- Task priority matrix — IMPLEMENTED — who may do which task, ◎ ○ △ blank ×.
- Pattern eligibility matrix — IMPLEMENTED — which shift patterns each person may work.
- Skills with levels 1–5 — PARTIAL — levels editable per person, but the skill list itself is seed-fixed; radar chart.
- Skill coverage requirements — IMPLEMENTED — "N people with skill X at level L between hh:mm–hh:mm"; the audit said no editor, but 業種別設定 has one now.
- Multi-store employment — IMPLEMENTED — one person at several stores, with org-distance recorded.
- Weekday request defaults — IMPLEMENTED — prefills each person's request form (prefill only, the solver never reads it).
- Pair rules — IMPLEMENTED — two people never on the same day (hard rule) or preferably together (soft).

### Staff self-service (7)

- Landing after login — IMPLEMENTED — browser lands on HOME; only the app shell jumps to the request form while requests are open.
- Staff home — IMPLEMENTED — next shift, request deadline, open vacancies, recent messages.
- Confirmed monthly schedule — IMPLEMENTED — unconfirmed months stay hidden.
- Personal task timeline — IMPLEMENTED — `/staffpage/work`.
- Vacancy list and apply — PARTIAL — an application cannot be withdrawn.
- Staff messages — IMPLEMENTED — read store messages, send free text to the store; managers see read status, staff don't.
- Settings — IMPLEMENTED — notification on/off, password change, logout; notifications are only queued (see push above).

### Internal communication (1)

- Messaging — IMPLEMENTED — HQ to stores, store to staff, staff to managers; read tracking for managers.

### Data import and export (5)

- CSV/Excel import — IMPLEMENTED — 12 kinds (employees, stores, org, task priority, pattern priority, past shifts, POS, attendance, weather, drivers, register actuals, task actuals); detects UTF-8/BOM/CP932, errors reported per row.
- Import templates — IMPLEMENTED — blank CSV per kind.
- Monthly shift export — IMPLEMENTED — Excel grid with pattern sheet, or long CSV.
- Settings export — IMPLEMENTED — the priority matrices.
- Payroll CSV — IMPLEMENTED — hours per person, configurable columns; but pay = net hours × wage only, no night/overtime premium.

## 1.2 Scheduling and Optimization (Duy's area, 41)

Draft prepared by Trung for Duy to check and correct.

### Labor rules and compliance (4)

- Labor-rule catalog R01–R08 — PARTIAL — the checker reads all eight rules, but the solver links only some of them (matrix in 2.3 of the review).
- Violation detection and grid marks — IMPLEMENTED — ⚠ on cells and people, count on the grid.
- HQ compliance roll-up — IMPLEMENTED — violations per store and rule.
- Statutory break minimum — IMPLEMENTED — 45 min over 6 hours, 60 over 8.

### Required staff and hours (9)

- Required-headcount timeline — IMPLEMENTED — per store, department, day type, 15-minute slots; can be split by task.
- Date-specific override rows — BACKEND_ONLY — only the register plan writes them; no screen edits them.
- Copy to other weekdays — IMPLEMENTED — copies one day type's rows.
- POS import and register forecast — IMPLEMENTED — hourly item counts → registers needed per hour.
- Easy setup from past shifts — PARTIAL — fills in demand, patterns, personal windows from history; writes at once with no preview.
- `+` Industry settings (業種別設定) — IMPLEMENTED — one page for peaks, skill coverage, lessons, task intervals, balance, power, transport, special days.
- `+` Weather-linked customer forecast — PARTIAL — adjusts by learned weather effects and shows holdout error; but weather data comes only from CSV or typing, no live feed.
- `+` Staffing from sales/calls/bookings — IMPLEMENTED — driver rules like "¥X or more → N people".
- `+` Standard work models — IMPLEMENTED — save one store's settings, apply to others.

### Schedule creation and publication (11)

- Shift pattern master — PARTIAL — can add or delete a pattern, not edit one.
- Leave types — PARTIAL — 公休/有給/希望休/特別 plus solver-added 明け; seed-fixed, no editor.
- Staff shift requests — IMPLEMENTED — since round 3: per-day validation errors and a success message saying what was sent.
- Request collection status — IMPLEMENTED — who has sent, overlay on the grid.
- Others' requests — IMPLEMENTED — staff can see coworkers' requests unless the company hides them.
- Monthly shift grid — IMPLEMENTED — people × days, over/under row, totals, ⚠ marks, other-store cells.
- Monthly auto-scheduling — IMPLEMENTED — CP-SAT per store; the seed run hits the 10 s limit with a FEASIBLE (not proven-optimal) result.
- Manual cell edit with lock — IMPLEMENTED — locked cells survive re-runs; in a confirmed month the manager chooses ask-first or confirm-with-notification.
- Confirm and unconfirm — IMPLEMENTED — since round 3, confirming before the deadline is an explicit second step showing what is unfinished.
- Skill coverage check — IMPLEMENTED — fill rate per requirement and day, hourly drill-down; report only, no path to fix.
- Leave-days popover — IMPLEMENTED — days taken per type, month and fiscal year; not a paid-leave balance.

### Daily operations (6)

- Task master — PARTIAL — seed-fixed except the lesson flag; no CRUD.
- Daily task auto-assignment — IMPLEMENTED — CP-SAT per 15-minute slot; a rerun deletes the whole day including hand edits.
- Automatic break placement — IMPLEMENTED — mid-shift or away from peaks; a group does not break together.
- Daily timeline views — IMPLEMENTED — by person or by register lane.
- Drag-paint adjustment — IMPLEMENTED — repaint a range with a task, break, or nothing.
- Need vs assigned per task — IMPLEMENTED — shortage/surplus per task and slot.

### Vacancies and day-of problems (2)

- Vacancy broadcast — PARTIAL — since round 3 only free staff are notified and applications are re-checked at hiring; still no skill/labor-rule check, and the push is never really sent.
- Cross-store help — PARTIAL — nearest-in-org candidates, but the shift is added without asking the person, and no skill/rule check.

### Analytics and reports (9)

- Shift diagnosis — PARTIAL — score out of 100 (coverage 40, surplus 20, requests 15, compliance 15, fairness 10); the weights are our own design, only 共通 counts.
- Cross-store analysis — PARTIAL — but its labor cost is net hours × wage while 人件費 adds premiums; the two disagree.
- Task person-hours table — PARTIAL — only the 共通 department.
- Plan vs actual — IMPLEMENTED — once attendance is imported; there is no clock-in feature in the product.
- Manager HOME status — IMPLEMENTED — decision queue: requests, confirmation, violations, vacancies, unread; HQ sees every store.
- Engine result summary — IMPLEMENTED — since round 3 in plain words, no names in the URL; shown once, not stored.
- `+` Shortage analysis — IMPLEMENTED — weekday × hour heatmap, position breakdown, and since round 3 a fix panel with candidates per date.
- `+` Labor cost — IMPLEMENTED — per person: base, 25% night and overtime premiums, transport, against budget.
- `+` Register plan vs actual — IMPLEMENTED — flags days to follow up.
