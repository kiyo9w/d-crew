# D-Crew feature review

Notes for the Tiramisu review, task 2. Written 2026-12-08 at commit `8306ca3` on branch `ui-ux-design-system`. Section 2.1 is Trung's own verified review. Section 2.2 is a draft Trung prepared from reading the code — Duy owns that area and should check and correct each line. Method follows the review doc: read the code, run the app, check normal and error paths, no deleting or editing anything for the review.

Conclusion words: **KEEP** — fine as is, **MODIFY** — needs a fix or improvement, **REMOVE** — cut it, **DEFER** — later, **DISCUSS** — needs a joint decision. These are proposals to align on, not final calls.

## 2.1 Management and Platform — conclusions (Trung)

### Platform and access

- Tenant per subdomain — KEEP — foundation of the product, small and tested.
- Login and sessions — KEEP — round 3 closed the staff critic's blocker (iPhone capitalization, full-width digits); sessions expire cleanly.
- R-Shift-compatible app login — REMOVE — no native app exists, only the simulator uses it; vendor shim. Remove after the staff-login replacement is decided, since the QR pairing and some tests stand on it.
- Nightly maintenance window — REMOVE — exists only because the vendor does it; nothing in our own operations needs a forced outage.
- IP allow-list — DISCUSS — small and self-contained; whether any customer needs it is a business question.
- Roles and store scope — MODIFY — store lists are filtered, but object-level checks (guessing another store's ids) were never verified; this is the one spot where a wrong answer leaks data across stores. Needs explicit checks and tests.
- Password management — MODIFY — change works, but `/forgot.php` is a dead page and a staff member who forgets has no path. Either build reset (needs a delivery channel) or delete the page and document manager-reset.
- Push notifications — MODIFY — the biggest honesty gap in the product: publish, vacancy and help all say they notify, and nothing is ever delivered. Decide a real channel (web push, LINE, email, in-app badge) or stop claiming it. Several other features are half-true until this is settled.
- Tenant pairing QR — DISCUSS — its fate follows the mobile question above; if staff stay on the browser it is dead weight.
- Favorites and search — KEEP — small, works, managers actually use it. The audit's DEFER was about release scope, not a defect.
- Staff portal path switch — REMOVE — one vendor customer's variant; we have no such customer. Remove together with the app login shim.
- Language switch — MODIFY — genuinely valuable (Vietnamese staff), but storing it in a browser cookie means the next person on a shared phone inherits it. Store per account, cookie only as a pre-login hint.

### Organization and calendar

- Org hierarchy — KEEP — fixed four levels match the customer shape; scope, roll-ups and help proximity all assume it. Revisit only if a real customer deviates.
- Store settings — KEEP — works; the two editors writing the same opening hours is a duplication to watch, not a defect.
- Departments — MODIFY — half-built: selectable but no CRUD, and solver/diagnosis/task-hours all collapse onto 共通. Either finish it or cut to one implicit department. Biggest joint decision with Duy's area.
- Company settings — MODIFY — the tenant 11-hour switch and labor rule R05 control the same concept through separate paths. Merge or clearly separate.
- Event-day calendar — KEEP — works.
- Request acceptance periods — KEEP — works, the monthly cycle depends on it.
- Public holidays — KEEP — display works. Gap worth an ADD: a holiday does not influence demand, though Japanese retail demand clearly moves on holidays.

### Employees and skills

- Employee master — MODIFY — you can import people but cannot add one person on screen or retire anyone. A store hiring one part-timer should not need a CSV.
- Individual work conditions — KEEP — the solver really enforces them (matrix in 2.3); the audit's open question is answered there.
- Task priority matrix — KEEP — symbol semantics confirmed in code: ◎/○/△ assignable with cost 0/2/6 per slot, blank and × exclude.
- Pattern eligibility — KEEP — enforced at variable creation in the monthly solver.
- Skills with levels — MODIFY — levels editable per person, but the skill master is seed-fixed. If skill coverage is a selling point (and the solver now weighs it heavily), the master must be editable.
- Skill coverage requirements — KEEP — the audit called it BACKEND_ONLY; that is outdated, 業種別設定 now has a full editor. Clearest case of the audit snapshot diverging from the live code.
- Multi-store employment — KEEP — including org-distance ordering for help candidates.
- Weekday request defaults — KEEP — but write down the semantics once: prefill, not availability. The solver never reads them.
- Pair rules — DISCUSS — NG pairs are plausible (family, conflicts); the soft "prefer together" at weight 900/day can fight coverage. Keep NG, question the soft half.

### Staff self-service

- Landing after login — KEEP — browser lands on home since round 3.
- Staff home — KEEP — the staff critic praised exactly this arrangement.
- Confirmed schedule — KEEP.
- Task timeline — KEEP — minor dead ends remain (nothing onward on a day off, current task not highlighted); polish, not modification.
- Vacancy apply — MODIFY — cannot withdraw an application; hiring writes a shift without the person confirming. Part of the joint vacancy decision.
- Staff messages — DISCUSS — works, but is in-app messaging needed when stores already use LINE groups? The manager read-tracking is the unique value. One decision covers this and manager messaging.
- Settings — KEEP — round 3 closed the critic's findings (logout placement, save-on-change, page title).

### Communication, import/export

- Messaging — DISCUSS — same decision as staff messages; they are one feature.
- CSV/Excel import — KEEP — the migration path and currently the only employee-creation route; stays even after a proper create screen exists.
- Import templates — KEEP.
- Shift export — KEEP — how the schedule leaves the building.
- Settings export — KEEP — small, useful for backup and cross-store review.
- Payroll CSV — MODIFY — pay column ignores the 25% night/overtime premiums that the labor-cost screen counts, so two parts of the product disagree about money. Either export hours only, or align the formula. The customer's payroll format needs confirming either way.

## 2.2 Scheduling and Optimization — draft conclusions for Duy

Trung's proposals from reading the code; Duy verifies and replaces with his own.

### Labor rules

- Rule catalog R01–R08 — MODIFY — solver links the rules unevenly: R01/R02/R06 hard, R05 via tenant switch not the rule toggle, R04 not enforced at all, and the two sides disagree on the consecutive-days default (solver 5, checker 6). Matrix in 2.3.
- Violation detection — KEEP — all eight rules checked with look-back across the month boundary.
- HQ roll-up — KEEP — round 3 fixed the table header misalignment.
- Statutory breaks — KEEP — verified in the model and tests.

### Demand

- Required-headcount timeline — KEEP — precedence per date is clear: date rows > driver mode > day type, busy/quiet fall back to weekday.
- Date-specific rows — MODIFY — real and used by the register plan, but no editor; add one or document as engine-internal.
- Copy to other weekdays — KEEP.
- POS import and register forecast — DEFER — sound math, but checkout-specific; whether the pilot customer is a register business decides its fate.
- Easy setup — MODIFY — statistics, not ML; writes at once with no preview and can clobber careful manual setup. Needs a preview-confirm step.
- Industry settings — KEEP — collects the solver inputs KumiShift scattered or never exposed; unify the overlap with マスタ設定.
- Weather-linked forecast — MODIFY — machinery works, but no live weather feed; either connect one or present it honestly as weather-adjusted history.
- Driver-based staffing — KEEP — the demand path for non-register businesses.
- Standard work models — KEEP — how a chain onboards stores.

### Schedule creation

- Shift patterns — MODIFY — add and delete but no edit; a typo means recreate, and deletion is risky once cells reference it.
- Leave types — MODIFY — seed-fixed; mostly harmless since the set is standard, low-priority editor.
- Staff requests — KEEP — round 3 added validation and honest feedback; staff critic measured 5 taps for a change. Semantics to confirm: requests are soft preferences in the objective, not hard unavailability.
- Collection status — KEEP — minor gaps: no never-submitted badge, no remind action (ADD candidate).
- Others' requests — DISCUSS — privacy vs coordination is a policy call.
- Monthly grid — KEEP — the center of the product, on all critics' keep lists.
- Monthly auto-scheduling — MODIFY — far more complete than the audit believed (2.3), but: R04 not enforced, run results shown once and lost, FEASIBLE vs OPTIMAL not surfaced honestly.
- Cell edit and lock — KEEP — locks survive re-runs, verified.
- Confirm/unconfirm — MODIFY — round 3 closed the accidental-publish blocker; still no approval stage and notifications are only queued.
- Skill coverage check — MODIFY — accurate but read-only; connect it to the round-3 shortage fix panel as the model for "see red → fix it".
- Leave-days popover — KEEP — counts days taken; not a balance, wording should not imply one.

### Daily operations

- Task master — MODIFY — seed-fixed except lesson flag; needs CRUD, same class of gap as the skill master.
- Task auto-assignment — MODIFY — sound model, but a rerun deletes the whole day including hand-painted edits; either lock painted slots like monthly locks or confirm destructive reruns explicitly.
- Break placement — KEEP — options, peak avoidance, group spread all verified.
- Timeline views — KEEP.
- Drag-paint — KEEP — what re-runs destroy is the solver's problem, not this feature's.
- Need vs assigned — KEEP.

### Vacancies and help

- Vacancy broadcast — MODIFY — round 3 fixed the worst (only free staff notified, re-check at hiring); still no skill/rule check on candidates, no real delivery, one-directional consent.
- Cross-store help — MODIFY — proximity ranking works, but shifts are written without consent and without skill/rule checks; cross-store consent is a legal-adjacent decision.

### Analytics

- Shift diagnosis — MODIFY — weights explicitly our own design; fine as a relative signal, never sell it as the vendor's formula; 共通-only scope hides gaps.
- Cross-store analysis — MODIFY — disagrees with 人件費 about the same money; unify on one formula.
- Task person-hours — MODIFY — 共通-only.
- Plan vs actual — MODIFY — works with imported attendance, but no clock-in exists in the product, and there is no discrepancy workflow (what does a manager do with a 2-hour gap?).
- Manager HOME — KEEP — the critics' strongest praise.
- Engine result summary — MODIFY — persist KPIs so runs can be compared; show FEASIBLE vs OPTIMAL honestly.
- Shortage analysis — KEEP — what a shortage report should be, especially since the round-3 fix panel.
- Labor cost — KEEP — correct premium math; should become the single labor-cost formula.
- Register plan vs actual — KEEP — checkout-specific, same fate as the register forecast.

## 2.3 Algorithm study

What the engine actually does, read from `server/rshift/engine/`. All file references are confirmed by reading the code at `8306ca3`; tests cited exist in `tests/`.

### Monthly roster solver (`engine/monthly.py`)

Business problem: fill one store-month with shift patterns so that demand is covered, labor law holds, requests and preferences are respected as much as possible, and cost stays near budget.

**Inputs.** Active employees of the store (plus 兼任 staff), each with min/max monthly hours, target days off, max consecutive days, workable window, pattern and task priorities, skills, wage, transport. Shift patterns of the store. Required headcount per 15-min slot resolved per date. Staff requests for the month. Locked cells from hand edits. Labor rules and tenant switches. Solver inputs from 業種別設定: peaks, skill requirements, lesson tasks, balance groups, power, budget.

**Variables.** One boolean per (employee, day, pattern-or-leave). Patterns that violate hard eligibility never become variables: not in the person's pattern matrix or ×, outside their workable window, minor + late night, over the daily-hours rule cap, or the day after an incompatible night pattern (明け). This filtering is why the model stays small enough for CP-SAT.

**Hard constraints.**

- At most one assignment per person-day; leave kinds are mutually exclusive.
- 明け: no early pattern the day after a night pattern.
- Consecutive working days ≤ max (default 5 in the solver — note the checker defaults to 6), with the streak carried in from the end of last month (HISTORY_MONTHS look-back).
- Monthly hours within [min, max] when set.
- Weekly hours cap Mon–Sun from rule R02, including look-back outside the window.
- 11-hour rest interval between shifts when the tenant switch is on.
- Locked cells fixed to their chosen value.
- NG pairs never work the same day.

**Objective** (minimize, all terms integer-scaled):

- shortage per slot × 100 × 15 — the dominant term, doubled in peak slots
- surplus per slot × 8 × 15 — covering need is worth mild overstaffing
- skill requirement gap per slot × 300 × 15 — the largest weight; effectively hard
- lesson-task and power-balance gaps × 20 × 15
- violated request day × 30 × 60 — one person's request for one day costs 1800, roughly one hour of shortage; requests are preferences, not unavailability
- pattern priority ○/△ cost 2/6 per slot × 15
- deviation from target days off × 20 × 60 per day
- under-min-hours minutes × 2, fairness deviation × 1
- balance-group share spread × 40, pair-together mismatch × 15 × 60
- cost over budget × 1 per yen — labor cost itself is wage × (minutes + 25% night 22:00–29:00 + 25% overtime past 8h)/60 + transport, so the same premium formula as the 人件費 screen

**Hand example.** One day, need 1 person per slot 9:00–15:00 (24 slots). Patterns P1 9–12 and P2 12–15, both 3h no break. Employee A can do both, B asked the day off. B has no variables that day. A can work at most one pattern, so 12 slots must stay short whatever happens. Working either pattern costs 12 × 1500 = 18000 shortage + priority; not working costs 24 × 1500 = 36000. So A always works; which of P1/P2 is symmetric and broken by the smaller terms (priority, fairness). This is the shape of every real solve: coverage dominates, everything else is tie-breaking and refinement — which is exactly what you want, and also why mis-set demand or eligibility quietly outweighs every preference.

**Solve and write-back.** CP-SAT, 10 s limit, 8 workers; the seed data ends FEASIBLE (incumbent, not proven optimal) — the UI should say so. On success the month's non-locked cells are rewritten: chosen patterns become shifts, days off get their leave type, and the day after a night shift gets 明け automatically. KPIs returned: fill rate, surplus person-hours, request fulfillment, skill/lesson/power gaps, planned cost, balance shares. Shown once in the result banner, not stored.

**Limitations.** R04 (4 days off per 28 days) is never enforced — only the soft days-off target approximates it. R05 depends on the tenant switch, not the rule toggle. Skill coverage is weighted, not hard, so a badly configured requirement can be silently traded against coverage. Results are not versioned; you cannot compare two runs. No reactive re-solve for day-of absence.

### Daily task solver (`engine/daily.py`)

Business problem: given today's confirmed shifts, decide who does which task in each 15-min slot, including breaks.

**Model.** Boolean per (person, slot, task). Hard: one task per slot per person; task matrix × excluded; required skill level; per-task caps and longest runs (register lanes pinned per run of REGISTER_MAX_RUN 60 min); headcount per task per slot within need. Objective weights: idle slot × 50 (keeps people busy), over-need × 2, task-switch × 3 (fewer hops), spread × 1, lesson tasks × 10 factor, group coherence × 400 — the dominant term, keeps work groups together. Breaks: options generated mid-shift or away from peaks (peak band table or top-quartile need), statutory minimum from `timeutil.required_break`, group members not on break together; the chosen break is written back onto the shift's `break_min`.

**The one big caveat: a rerun deletes the whole day's assignments, including hand-painted edits.** Nothing is locked. Confirmed in `routes_mgr.py` — the auto route deletes then re-solves. This is the audit's "destructive regeneration" point and it is still true for the daily solver (the monthly solver respects locks).

### Compliance checker vs solver linkage (`engine/rules.py`)

The checker implements R01–R08 with look-back across month boundaries. How the solver treats each:

- R01 8h/day — linked: patterns over the cap never become variables.
- R02 40h/week — linked: hard weekly cap constraint with look-back.
- R03 max consecutive — partial: hard in solver but defaults differ (solver 5, checker 6).
- R04 4 off per 28 days — not linked: checker flags it, solver cannot enforce it; only the soft target approximates.
- R05 11h interval — partial: hard in solver only via the tenant switch, ignoring the rule toggle; two switches for one concept.
- R06 minor late-night — linked: hard filter at variable creation.
- R07 monthly cap — linked: hard monthly max.
- R08 break minimum — linked on the daily side (breaks placed, `break_min` written back).

So a roster can solve "clean" and still be flagged afterward — by design for R04, by accident for the R03/R05 mismatches. Aligning this is a MODIFY on the rule catalog.

### Demand resolution and statistics

- `domain.required_counts_for_date`: precedence per date — date-specific rows > driver-converted need > day-type rows; 繁忙/閑散 fall back to the weekday when empty. Simple and easy to reason about.
- `engine/forecast.py`: exponential smoothing of POS history with multiplicative causal factors (weather, temperature, events) learned from the store's own history; register lanes = items / throughput per hour; reports holdout MAPE. Sound, but no live weather feed — "weather-linked" currently means weather-adjusted history.
- `engine/easy_setup.py`: plain statistics, not ML — median headcount per day type, patterns with ≥ 5% share, per-person typical windows and weekdays. One real trap: it derives each person's max consecutive days from their longest historical streak, so someone who once worked 9 in a row gets 9 as their legal-feeling maximum. Writes immediately, no preview.
- `engine/reports.py` diagnosis: score /100 = coverage 40 + surplus 20 + requests 15 + compliance 15 + fairness 10, weights marked `[D]` in the code as our own design; 共通 department only.
- `engine/variance.py`: shortage heatmap (weekday × hour from need vs coverage, position × hour where assignments exist), labor cost per person with premiums and transport vs budget, register plan vs actual. The coverage used here counts breaks as covered — demand rows are person-presence rows, so a month can read fully covered while everyone is simultaneously on break. Minor in practice, worth knowing.

### What the audit got wrong, and what it got right

Reading the code fresh, three of the audit's "critical checks" are outdated or wrong:

- "Skills are only checked after scheduling" — wrong now: skill gaps are in the monthly objective at the highest weight (300/slot), same for lessons and power balance.
- "No labor-cost objective" — wrong now: over-budget cost is penalized per yen.
- "R04 missing, R03/R05/R07 unlinked" — half right: R04 genuinely missing; R07 linked; R03/R05 linked but with the mismatches above.

Confirmed as still true: destructive daily regeneration, no version history, no reactive solver, 共通-only reporting, department half-built, push never delivered, breaks counted as coverage.

## 2.4 Consolidation and missing features

### Joint decisions T and D need to make together

- Departments: finish them (CRUD, solver and report scope) or cut to one implicit 共通. Affects EMP, DEM, SCH, ANL at once — the single biggest shared-boundary call.
- Notification channel: pick one real delivery mechanism (web push, LINE, email, or in-app inbox). Until then publish, vacancy, help and staff settings all pretend. This decision also decides the fate of the app-login shim, the portal-path switch and the pairing QR.
- Vacancy and help consent: one shared policy for when a shift may be written for a person without their explicit yes, and what eligibility checks (skills, labor rules) apply to candidates. Covers KS-COV-01, KS-COV-02, KS-STF-05.
- Publication flow: confirm → notify → approval stage or not. Round 3 made accidental publish impossible; whether a second person's sign-off is needed is a product decision.
- One labor-cost formula: 人件費 (premiums + transport) vs cross-store analysis (net × wage) vs payroll CSV (net × wage). Pick one truth and make the others derive from it.
- In-app messaging vs external tools (LINE groups): one decision covers MSG and staff messages.
- Rule linkage: align solver and checker on R03 default, R05 switch source, and decide whether R04 becomes a hard solver constraint.

### Vendor-imitation residue to remove (agreed in both areas)

- R-Shift app login contract, staff portal path switch, nightly maintenance window — all exist only to mimic the vendor. Remove once the notification/mobile decision is made, since tests and the simulator stand on them.

### Missing features worth adding (none exist in any form today)

- Real notification delivery — the top gap; everything else is refinement.
- Employee lifecycle UI: add one person, edit, retire — currently CSV-only.
- Master-data editors: skills, tasks, leave types, pattern editing, departments.
- Schedule run history: store solver KPIs per run so runs can be compared and undo is possible.
- Non-destructive daily re-solve: respect painted slots the way monthly respects locks.
- Reactive/day-of tools: re-solve around a sudden absence instead of only vacancy broadcast.
- Live weather feed for the forecast, or honest repositioning as weather-adjusted history.
- Clock-in or a real attendance integration path; today actuals are import-only with no discrepancy workflow.
- Never-submitted badge and remind action on the request collection status.
- Holiday-aware demand: public holidays as a demand day type.
- Object-level permission tests for store scope (security, not a feature, but belongs on this list).
- Staff language stored per account.
