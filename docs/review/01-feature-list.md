# D-Crew feature list

Notes for the Tiramisu review, written 2026-12-08. Every line was checked against the running app and the code at commit `183c1f8` on branch `ui-ux-design-system` — not copied from the old KumiShift audit. KumiShift is an older snapshot of this same codebase, so where the two disagree, this list follows what the code does today.

How it was checked: the 123 pytest tests pass, the full `scripts/verify.sh` walk passed twice in a row (evidence in `evidence/verify/`), and three independent reviewers — a manager, a part-timer, and a design-consistency check — walked the app cold on the same day (reports in `evidence/ui-audit-2026-12-08/`).

## How to read

Each feature gets one of four statuses, the same words the old audit used so the differences are easy to spot:

- **implemented** — works end to end from its screen
- **partial** — works, but with a limit written next to it
- **backend only** — the logic exists but no screen uses it
- **mock** — looks real, but nothing actually happens behind it

Japanese words in quotes are the words as they appear on screen, because the app's interface is Japanese. A few need explaining the first time they appear: 明け (ake) is the mandatory day off after a night shift, 共通 is the shared default department every store has, and 兼務 means working at more than one store.

Totals: 82 features. 61 implemented, 19 partial, 1 backend only, 1 mock. 73 come from the KumiShift inventory; 9 were added in D-Crew since the snapshot and are marked with a plus.

## 1.1 Management and Platform — Trung's area, 41 features

### Platform and access — 12

- **Tenant per subdomain** — implemented. Each company gets its own subdomain, and an unknown subdomain gets a 403. This is the foundation everything else sits on.
- **Sign in and sessions** — implemented. Since the round-3 fixes the typed id is normalized, so capitals, full-width digits, and stray spaces all sign in correctly, and the field keeps what you typed after an error.
- **R-Shift-compatible app login** — partial. The server side of the vendor's one-time-ticket login works, but D-Crew has no native app, so only the shell simulator script ever uses it.
- **Nightly maintenance window** — implemented. The site can be blocked between set hours, per company. This exists only because the vendor does it.
- **IP allow-list** — implemented. Browser access can be limited to listed networks; app sessions are exempt.
- **Roles and store scope** — partial. Store lists are correctly filtered by a manager's scope, but nobody has tested whether guessing another store's record ids opens them anyway.
- **Password management** — partial. Changing your password works and a manager can reset one, but the forgot-password page is a dead static page, so a staff member who forgets has no way back in.
- **Push notifications** — mock. This is the biggest honesty gap in the product. Publishing a month, vacancy broadcasts, and help shifts all say they notify staff, but every message just sits in a database table and is never delivered anywhere.
- **Tenant pairing QR** — partial. The QR page works, but no app exists to scan it.
- **Favorites and page search** — implemented. Managers can pin pages and search employees or pages.
- **Staff portal path switch** — implemented. Staff pages can be served at two different URLs because one vendor customer needed that. D-Crew has no such customer.
- **+ Language switch** — implemented. Every screen works in Japanese, English, and Vietnamese. One real defect: the choice is stored in a browser cookie, so on a shared phone the next person inherits the previous person's language.

### Organization and calendar — 7

- **Four-level org hierarchy** — implemented. Block, area, subarea, store. The depth is fixed at four, and manager scope and roll-ups depend on it.
- **Store settings** — implemented. Opening hours (up to 30:00, for overnight businesses), register count, throughput, and break placement mode. Two different screens edit the same opening hours, which is a duplication to watch.
- **Departments** — partial. You can pick a department in the header, but no screen can add one, and the diagnosis and task-hours reports only ever count the shared 共通 department. The feature is half-built.
- **Company settings** — implemented. Hiding others' requests, the 11-hour rest interval, maintenance, the IP list, fiscal start month, payroll columns. One trap: the 11-hour switch here is separate from labor rule R05, and the two control the same concept through different paths.
- **Event-day calendar** — implemented. Days can be marked event, busy, or quiet, and demand then uses that day's rows instead of the weekday's.
- **Request acceptance periods** — implemented. Opens and closes the window in which staff can send requests for a month.
- **+ Public holidays** — implemented. Japanese holidays are marked on the monthly grid. Display only — a holiday does not change the demand calculation, although real retail demand obviously moves on holidays.

### Employee profiles and skills — 9

- **Employee master** — partial. This is a real gap: you cannot add a person on screen or retire anyone. New employees only enter through CSV import, so a store hiring one part-timer needs a spreadsheet.
- **Individual work conditions** — implemented. Monthly minimum and maximum hours, target days off, longest run of workdays, workable time window. The monthly solver genuinely enforces all of these — details in the review document's algorithm study.
- **Task priority matrix** — implemented. Who may do which task, with five grades. The circle symbols ◎ ○ △ are assignable at increasing cost, blank and × exclude the person.
- **Pattern eligibility matrix** — implemented. Which shift patterns each person may work, enforced when the solver builds its model.
- **Skills with levels** — partial. Levels 1–5 are editable per person with a radar chart, but the list of skills itself is fixed in the seed data and no screen can edit it.
- **Skill coverage requirements** — implemented. Rules like "at least 2 people with the cash-register skill at level 3 between 9:00 and 15:00". The old audit said there was no editor, but the 業種別設定 screen has a working one now — a case where the audit snapshot had fallen behind the code.
- **Multi-store employment** — implemented. One person can work at several stores, and the org distance between stores is recorded for the help feature.
- **Weekday request defaults** — implemented. These prefill each person's request form, like "Mondays 9–17, Tuesdays off". Important to understand: they are only prefill. The solver never reads them, so they are not real availability constraints.
- **Pair rules** — implemented. Two people can be marked as never working the same day (a hard rule), or preferably working together (a soft preference).

### Staff self-service — 7

- **Landing after login** — implemented. Browser sessions land on the staff home page; only the app shell jumps straight to the request form while requests are open.
- **Staff home** — implemented. Next shift, request deadline, open vacancies, recent messages. The independent staff reviewer specifically praised this arrangement.
- **Confirmed monthly schedule** — implemented. Staff see only confirmed months; drafts stay hidden.
- **Personal task timeline** — implemented. What tasks the person does, hour by hour, for a day.
- **Vacancy list and apply** — partial. Staff can see open slots and apply, but an application cannot be withdrawn.
- **Staff messages** — implemented. Staff read store messages and can send free text to the store. Managers can see who has read a message; staff cannot.
- **Settings** — implemented. Notification on/off, password change, logout. Remember that notifications are only queued, never sent — see push notifications above.

### Internal communication — 1

- **Messaging** — implemented. Three directions: HQ to stores, a store to its staff, staff back to store managers, with read tracking for managers.

### Data import and export — 5

- **CSV and Excel import** — implemented. Twelve kinds: employees, stores, org, both priority matrices, past shifts, POS data, attendance, weather, demand drivers, register actuals, task actuals. Detects UTF-8, BOM, and CP932 encodings and reports errors row by row. This is the migration path — and currently the only way to create employees at all.
- **Import templates** — implemented. A blank CSV with the right columns for each kind.
- **Monthly shift export** — implemented. Excel grid with a pattern sheet, or long-format CSV. This is how the schedule leaves the building.
- **Settings export** — implemented. The two priority matrices.
- **Payroll CSV** — implemented, but with a caveat worth knowing. Hours per person with configurable columns, but the pay column is plain hours times wage — no night or overtime premiums — while the labor-cost screen does count those premiums. Two parts of the product disagree about money.

## 1.2 Scheduling and Optimization — Duy's area, 41 features

This part is a draft Trung prepared from reading the code. Duy owns the area and should verify each line and correct it.

### Labor rules and compliance — 4

- **Labor-rule catalog R01–R08** — partial. Eight rules (daily and weekly hours, consecutive days, days off per month, rest intervals, minor late-night work, monthly caps, breaks) can be toggled and configured. The checker reads all eight, but the solver enforces them unevenly — the full matrix is in the review document.
- **Violation detection and grid marks** — implemented. Rule breaks are marked with ⚠ on cells and people, with a count on the grid.
- **HQ compliance roll-up** — implemented. Violations counted per store and per rule for a month.
- **Statutory break minimum** — implemented. Forty-five minutes of break for shifts over six hours, sixty over eight.

### Required staff and hours — 9

- **Required-headcount timeline** — implemented. How many people each fifteen-minute slot needs, per store, department, and day type, and it can be split by task.
- **Date-specific override rows** — backend only. The register plan writes these rows, but no screen can edit them by hand.
- **Copy to other weekdays** — implemented. Copies one day type's rows to other days to save typing.
- **POS import and register forecast** — implemented. Forecasts hourly item counts from sales history and turns them into registers needed per hour. Checkout-specific — useful only for register businesses.
- **Easy setup from past shifts** — partial. Fills in demand, common patterns, and each person's usual hours from a past period. It writes immediately with no preview, so one click can clobber careful manual setup.
- **+ Industry settings (業種別設定)** — implemented. One page collecting the solver inputs that KumiShift scattered or never exposed: peak times, skill coverage, lesson tasks, task intervals, workload balance, selling power, transport.
- **+ Weather-linked customer forecast** — partial. The forecast can adjust for weather effects learned from the store's own history and reports its error on held-out days. But weather data only enters through CSV import or typing — there is no live weather feed, so "weather-linked" oversells it a little.
- **+ Staffing from sales, calls, or bookings** — implemented. Rules like "sales over ¥X means N people" turn a driver value into required headcount. This is the demand path for businesses without registers.
- **+ Standard work models** — implemented. Save one store's settings as a model and apply them to other stores. This is how a chain onboards.

### Schedule creation and publication — 11

- **Shift pattern master** — partial. Patterns can be added or deleted but not edited, so a typo means delete and recreate.
- **Leave types** — partial. The four standard types plus the solver-added 明け are fixed in the seed. Mostly harmless because the set is standard, but a store with its own leave types is stuck.
- **Staff shift requests** — implemented. Since round 3, a wrong time shows the form again with the error on the right day, and the success message says exactly what was sent.
- **Request collection status** — implemented. Managers see who has sent requests and can overlay requests on the grid. Missing: nothing distinguishes never-submitted from submitted-empty, and there is no remind button.
- **Others' requests** — implemented. Staff can see coworkers' requests unless the company hides them.
- **Monthly shift grid** — implemented. People times days, with the over/under row, hours and days-off totals, warning marks, and other-store cells. This is the center of the product.
- **Monthly auto-scheduling** — implemented. Builds the month with the CP-SAT solver from demand, requests, priorities, and rules. Two things to know: the seed run hits the ten-second limit with a feasible-but-not-proven-optimal answer, and the engine is far more complete than the old audit believed.
- **Manual cell edit with lock** — implemented. Hand-edited cells are locked and survive the next auto-create. In a confirmed month the manager chooses between asking the person first or confirming with a notification.
- **Confirm and unconfirm** — implemented. Since round 3, publishing before the request deadline is an explicit second step that shows exactly what is unfinished. There is still no approval stage, and notifications are only queued.
- **Skill coverage check** — implemented as a report only. Shows the fill rate per requirement and day with an hourly drill-down, but a manager who sees red has no path to fix it from there.
- **Leave-days popover** — implemented. Days taken per type, this month and this fiscal year. It counts days taken — it is not a paid-leave balance, and the wording should not suggest one.

### Daily operations — 6

- **Task master** — partial. Tasks drive both solvers, but they are fixed in the seed except for the lesson flag. Same class of gap as the skill master.
- **Daily task auto-assignment** — implemented. Assigns each working fifteen-minute slot to a task with CP-SAT. One dangerous behavior: a rerun deletes the whole day's assignments including hand-painted edits, with no warning.
- **Automatic break placement** — implemented. Mid-shift or away from peak times, and members of a group are not sent on break together.
- **Daily timeline views** — implemented. The day by person or by register lane.
- **Drag-paint adjustment** — implemented. Repaint a time range with a task, a break, or nothing.
- **Need versus assigned per task** — implemented. Shortage and surplus per task and slot under the timeline.

### Vacancies and day-of problems — 2

- **Vacancy broadcast** — partial. Since round 3, only free staff of the store are notified and each application is re-checked before hiring. Still missing: no skill or labor-rule check on candidates, the push never really sends, and hiring writes a shift without the person confirming.
- **Cross-store help** — partial. Candidates are listed nearest-in-org first, but the help shift is written without asking the person and without checking skills or rules.

### Analytics and reports — 9

- **Shift diagnosis** — partial. Scores each store-month out of a hundred across five weighted areas. The weights are our own design — fine as a relative signal, but it must never be sold as the vendor's formula. Only the 共通 department counts.
- **Cross-store analysis** — partial. Compares person-hours, cost, sales, and fill rate across stores, but its labor cost is plain hours times wage while the labor-cost screen adds premiums. Same money, two different answers.
- **Task person-hours table** — partial. Required, assigned, and unassigned hours per task and month. Only the 共通 department is counted.
- **Plan versus actual** — implemented once attendance is imported. Worth knowing: there is no clock-in feature in the product at all, so actuals depend entirely on external systems, and there is no workflow for what a manager should do about a discrepancy.
- **Manager home status** — implemented. The decision queue: requests, confirmation, violations, vacancies, unread messages, with HQ seeing every store. The reviewers' strongest praise.
- **Engine result summary** — implemented. After an auto-create, the fill rate, short days, and requests met are shown in plain words. Shown once and not stored, so two runs cannot be compared.
- **+ Shortage analysis** — implemented. Where the month is short, by weekday and hour and by position, and since round 3 a fix panel that lists the short slots and candidate staff for a date.
- **+ Labor cost** — implemented. Planned cost per person with night and overtime premiums plus transport, against a monthly budget. The math is correct — this should become the one cost formula everywhere.
- **+ Register plan versus actual** — implemented. Planned lanes versus actual use with follow-up flags. Checkout-specific, same audience as the register forecast.
