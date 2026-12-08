# D-Crew feature list

Notes for the Tiramisu review, written 2026-12-08. Every line was checked against the running app and the code at commit `183c1f8` on branch `ui-ux-design-system` — not copied from the old KumiShift audit. KumiShift is an older snapshot of this same codebase, so where the two disagree, this list follows what the code does today.

How it was checked: the 123 automated tests pass, the full verification walk passed twice in a row (evidence in `evidence/verify/`), and three independent reviewers — one acting as a store manager, one as a part-time worker, one checking design consistency — used the app cold on the same day (reports in `evidence/ui-audit-2026-12-08/`).

## First, what this product is

D-Crew is a work-scheduling tool for retail chains — think convenience stores or supermarkets with many locations and many part-time workers. The problem it solves is one every store manager knows by pain: each month, dozens of workers with different availability, skills, and legal working-hour limits have to be arranged into shifts so the store always has enough people, without breaking labor law and without blowing the wage budget.

The product follows the rhythm of a real store's month:

1. The store defines how many people it needs at each time of day — more at lunch rush, fewer in the afternoon.
2. Workers send in their requests for next month: which days they can work, which days they want off.
3. The manager presses a button and the computer builds a draft schedule for the whole month, trying to cover the needs, respect the requests, and obey the labor rules. The manager then fixes things by hand.
4. When the schedule is good enough, the manager publishes it, and workers see their shifts on their phones.
5. Each day, the manager also decides who does which task hour by hour — who is on the register, who is stocking shelves, who is on break.
6. Reality interferes: someone calls in sick, so the store posts a vacancy and other workers can apply, or a nearby store lends help.

Head office sits above the stores and watches everything: which stores are short-staffed, which are breaking labor rules, what labor costs look like across the chain.

A few words keep appearing in these notes, so here they are once, in plain language:

- A **shift pattern** is a named template like "early shift, 9:00 to 17:00 with one hour of break". Schedules are built by placing patterns onto days, not by typing times from scratch.
- **Demand** or **required headcount** means how many people the store needs working in each fifteen-minute slice of the day.
- The **solver** is the optimization engine that builds draft schedules automatically. It is CP-SAT, a constraint solver from Google's OR-Tools library: you describe what must be true and what is merely preferred, and it searches for the best arrangement it can find in the time given. A rule that must hold is called a **hard constraint**; a preference that can be traded away at a price is a **soft constraint**, and the prices decide what the solver sacrifices first when it cannot have everything.
- **Confirming** or **publishing** a month means making it visible to workers. Before that moment the schedule is a private draft.
- Japanese words appear because the app's interface is Japanese. 明け (ake) is the mandatory rest day after a night shift. 兼務 means one person employed at several stores. 共通 is the default "shared" department every store has. 有給 is paid leave, 公休 is a regular day off, 希望休 is a requested day off.

## How to read the list

Each feature gets one of four statuses, the same words the old audit used so differences are easy to spot:

- **implemented** — works end to end from its screen
- **partial** — works, but with a limit written next to it
- **backend only** — the machinery exists but no screen uses it
- **mock** — looks real, but nothing actually happens behind it

Totals: 82 features — 61 implemented, 19 partial, 1 backend only, 1 mock. 73 come from the KumiShift inventory; 9 were added in D-Crew after the snapshot and are marked with a plus.

## 1.1 Management and Platform — Trung's area, 41 features

### Platform and access — the plumbing every other feature depends on, 12

- **Tenant per subdomain** — implemented. Each customer company gets its own subdomain, like `demo.localhost`, and its data is invisible to every other company. An unknown subdomain gets a 403 error. This separation is the foundation everything else sits on.
- **Sign in and sessions** — implemented. Managers and workers sign in with an id and password, and each role lands on its own screens. Since the round-3 fixes the typed id is cleaned up first — capitals, full-width digits, and stray spaces all work — and the field keeps what you typed after an error. This matters because workers often sign in on phones, where the first letter is auto-capitalized.
- **R-Shift-compatible app login** — partial. R-Shift is the vendor product D-Crew was modeled on, and it had a phone app that signed in with a one-time ticket. Our server still speaks that ticket language, but D-Crew has no native app, so only a testing script ever uses it.
- **Nightly maintenance window** — implemented. The whole site can be blocked between set hours, such as 2am to 4am. This exists only because the vendor does it; nothing in our own operations needs it.
- **IP allow-list** — implemented. Browser access can be limited to office networks. App sessions are exempt.
- **Roles and store scope** — partial. An area manager should only see their own stores, and the store lists are indeed filtered that way. But nobody has tested the stronger attack: typing another store's record id into the URL directly. Until that is checked, scope is only skin deep.
- **Password management** — partial. Workers can change their password and a manager can set a new one for them. But the forgot-password page is a dead page with no function behind it, so a worker who forgets their password has no way back in except asking the manager.
- **Push notifications** — mock. This is the biggest honesty gap in the product. Publishing a schedule, broadcasting a vacancy, and offering a help shift all claim to notify workers — but every notification just lands in a database table called `push_outbox` and stays there forever. Nothing is ever delivered to any phone.
- **Tenant pairing QR** — partial. A page shows a QR code meant to set up the worker's phone app in one scan. Since there is no app, nothing scans it.
- **Favorites and page search** — implemented. Managers can pin frequently used pages and search for employees or pages.
- **Staff portal path switch** — implemented. Workers' pages can be served at two different web addresses, because one of the vendor's customers once needed that. D-Crew has no such customer.
- **+ Language switch** — implemented. Every screen works in Japanese, English, and Vietnamese — important because many convenience-store workers in Japan are Vietnamese. One real defect: the choice is stored in the browser, not on the account, so on a shared phone the next person inherits the previous person's language.

### Organization and calendar — the shape of the company, 7

- **Four-level org hierarchy** — implemented. A chain is modeled as block, then area, then subarea, then store. This tree decides which stores a manager can see and how head office rolls numbers up. The depth is fixed at four levels.
- **Store settings** — implemented. Each store's opening hours (which can run past midnight, written as hours up to 30:00), how many registers it has, how fast a cashier scans items, and how breaks should be placed. Two different screens edit the same opening hours — a duplication to watch, not a bug.
- **Departments** — partial. A store can in principle be split into departments, and you can pick one in the header. But no screen can create a department, and the important reports only ever count the default shared one. The feature is half-built.
- **Company settings** — implemented. Company-wide switches: whether workers can see each other's requests, the eleven-hour rest rule, maintenance hours, the IP list, which month the fiscal year starts, payroll export columns. One trap: the rest-interval switch here is separate from labor rule R05, yet both control the same idea through different paths.
- **Event-day calendar** — implemented. Special days like a local festival or a sale can be marked as event, busy, or quiet days, and the store's staffing need for those days then uses special rows instead of the normal weekday rows.
- **Request acceptance periods** — implemented. The window in which workers may send next month's requests opens and closes on set dates, just like in the real vendor product.
- **+ Public holidays** — implemented. Japanese public holidays are marked on the monthly grid. Display only — a holiday does not yet change how many people the store thinks it needs, although real customer traffic obviously moves on holidays.

### Employee profiles and skills — what the system knows about each worker, 9

- **Employee master** — partial. A real gap: there is no screen to add one new person or to retire someone. New workers only enter the system through CSV spreadsheet import, so a store hiring a single part-timer has to prepare a spreadsheet for it.
- **Individual work conditions** — implemented. Per person: monthly minimum and maximum hours, how many days off they want, the longest run of consecutive workdays allowed, and the time window they can work within. The solver genuinely enforces all of these when it builds the schedule — the details are in the review document's algorithm study.
- **Task priority matrix** — implemented. For each person and each task, one of five grades says whether they may do it and how willingly. The circle marks ◎ ○ △ mean yes with increasing reluctance, which the solver reads as increasing cost; blank and × mean no.
- **Pattern eligibility matrix** — implemented. The same idea for shift patterns: which ones each person may work. The solver respects this from the first step of building its model.
- **Skills with levels** — partial. Each person has skills at levels 1 to 5, drawn as a radar chart — things like register operation or food preparation. The levels are editable, but the list of skills itself is baked into the seed data and no screen can change it.
- **Skill coverage requirements** — implemented. Rules like "at least two people with register skill at level 3 or higher must be present between 9:00 and 15:00". The old audit claimed there was no editor for these; in fact the industry-settings screen has a working one now. A clear case where the audit snapshot had fallen behind the code.
- **Multi-store employment** — implemented. One person can be employed at several stores, and the system records how far apart those stores sit in the org tree, which the help feature uses to find the nearest lenders.
- **Weekday request defaults** — implemented. Per person, the usual weekly rhythm, like "Mondays 9–17, Tuesdays off". These prefill the request form so workers type less. Important to understand: they are only prefill. The solver never reads them, so they are not real availability constraints.
- **Pair rules** — implemented. Two people can be marked as never working the same day — a hard rule, useful for family members or conflicts — or as preferring to work together, which is only a soft preference.

### Staff self-service — what workers see on their phones, 7

- **Landing after login** — implemented. Browser sessions land on the worker's home page. Only the app shell jumps straight into the request form while requests are open.
- **Staff home** — implemented. The worker's next shift, the request deadline, open vacancies they could pick up, recent messages. The independent reviewer playing a part-timer specifically praised having the next shift first.
- **Confirmed monthly schedule** — implemented. Workers see only published months. Drafts stay invisible, so a manager can experiment safely.
- **Personal task timeline** — implemented. For one day, which tasks the worker does hour by hour.
- **Vacancy list and apply** — partial. Workers see open slots and can apply, but once applied there is no way to withdraw.
- **Staff messages** — implemented. Workers read store announcements and can send free-text messages to the store. Managers can see who has read a message; workers cannot see that.
- **Settings** — implemented. Notifications on or off, password change, logout. Remember that notifications never actually arrive anywhere, since push delivery is a mock — the toggle is honest as a preference but empty in effect.

### Internal communication — 1

- **Messaging** — implemented. Three directions: head office to its stores, a store to its workers, workers back to their managers, with read tracking for managers.

### Data import and export — how data enters and leaves, 5

- **CSV and Excel import** — implemented. Twelve kinds of data: employees, stores, the org tree, both priority matrices, past shifts, sales history, attendance, weather, demand drivers, register actuals, task actuals. The importer detects the encoding Japanese businesses actually use and reports problems row by row. This is the migration path from other systems — and currently the only way to create employees at all.
- **Import templates** — implemented. A blank spreadsheet with the right columns for each kind.
- **Monthly shift export** — implemented. The month as an Excel grid or as long-format CSV. This is how the schedule leaves the building — printed on the wall or sent around.
- **Settings export** — implemented. The two priority matrices.
- **Payroll CSV** — implemented, with a caveat worth knowing. Hours per person with configurable columns, but the pay column is plain hours times wage — no extra money for night or overtime work — while the labor-cost screen does count those extras. Two parts of the product disagree about money, and payroll is the worst place to disagree.

## 1.2 Scheduling and Optimization — Duy's area, 41 features

This part is a draft Trung prepared from reading the code. Duy owns the area and should verify each line and correct it.

### Labor rules and compliance — Japan's working-hour law as software, 4

- **Labor-rule catalog R01–R08** — partial. Eight rules the law or the company cares about: daily and weekly hour caps, consecutive working days, minimum days off per month, rest time between shifts, late-night work by minors, monthly caps, and required breaks. Each can be turned on or off and configured. The checker that flags violations reads all eight, but the solver that builds schedules enforces them unevenly — the full matrix of who enforces what is in the review document.
- **Violation detection and grid marks** — implemented. Rule breaks are marked with a ⚠ on the affected cells and people, with a count shown on the grid.
- **HQ compliance roll-up** — implemented. Head office sees violations counted per store and per rule for a month.
- **Statutory break minimum** — implemented. Japanese law requires 45 minutes of break for work over six hours and 60 minutes over eight, and the product applies exactly that.

### Required staff and hours — how the store says what it needs, 9

- **Required-headcount timeline** — implemented. The core input to everything: how many people the store needs in each fifteen-minute slice, drawn per day type — Mondays look like other Mondays, but event days can differ. It can even be split by task, like needing one person specifically on registers.
- **Date-specific override rows** — backend only. Needs for one exact date, overriding the weekday pattern. The register-planning feature writes these rows automatically, but no screen lets a human edit them.
- **Copy to other weekdays** — implemented. Copies one day type's rows onto other days to save typing.
- **POS import and register forecast** — implemented. From sales history, the system forecasts how many items will be scanned each hour and converts that into how many register lanes need staffing. Clearly built for register businesses like supermarkets.
- **Easy setup from past shifts** — partial. Feeds a past period's actual shifts into statistics and fills in the demand rows, common patterns, and each person's usual hours automatically. The catch: it writes immediately with no preview, so one click can overwrite careful manual setup.
- **+ Industry settings** — implemented. One page collecting the extra inputs the solver understands: peak hours, skill coverage rules, lesson tasks for juniors, workload balancing, selling power of experienced staff, transport costs. KumiShift scattered these or never exposed them.
- **+ Weather-linked customer forecast** — partial. The forecast can adjust for weather effects learned from the store's own history, and it honestly reports its prediction error on held-out days. But weather data only enters by hand or spreadsheet — there is no live weather feed, so the "linked" part oversells it.
- **+ Staffing from sales, calls, or bookings** — implemented. For businesses without registers: rules like "sales over this much means this many people" turn a business forecast into staffing need.
- **+ Standard work models** — implemented. Save one well-configured store as a model and apply its settings to other stores. This is how a chain onboards new locations without re-typing everything.

### Schedule creation and publication — the monthly rhythm, 11

- **Shift pattern master** — partial. New patterns can be added and old ones deleted, but a pattern cannot be edited — a typo means delete and recreate.
- **Leave types** — partial. The standard Japanese set — regular days off, paid leave, requested leave, special leave — plus the automatic rest day after night shifts. Fixed in the seed data; mostly harmless because the set is standard, but a store with its own leave types is stuck.
- **Staff shift requests** — implemented. Workers send next month's availability through a form prefilled from their usual rhythm. Since round 3, a mistyped time shows the form again with the error on the right day, and the confirmation says exactly what was sent.
- **Request collection status** — implemented. Managers see who has and has not sent requests, and can overlay the requests on the schedule grid. Missing small things: nothing distinguishes never-submitted from submitted-empty, and there is no remind button.
- **Others' requests** — implemented. Workers can see coworkers' requests, useful for coordinating swaps, unless the company hides them.
- **Monthly shift grid** — implemented. The center of the product: people down the side, days across the top, each cell showing that person's pattern that day. Along the top row, the over-or-under staffing for each day; warning marks where labor rules break; gray cells for days someone works at another store.
- **Monthly auto-scheduling** — implemented. The button that builds the month. The solver is far more complete than the old audit believed — it considers skills, workload balance, selling power, and budget, not just coverage. Two things to know: on the seed data it stops at the ten-second limit with a good-but-not-proven-best answer, and the result summary is shown once and then lost.
- **Manual cell edit with lock** — implemented. A manager can set any cell by hand, and hand-set cells are locked so the next auto-create does not overwrite them. In a published month, changing someone's shift offers a choice: ask the worker first, or change it and notify them.
- **Confirm and unconfirm** — implemented. Publishing makes the month visible to workers. Since round 3, publishing before the request deadline is a deliberate second step that shows exactly what is still unfinished — before that fix, one accidental click exposed the draft. Still missing: no approval step involving a second person, and the notifications are only queued, never sent.
- **Skill coverage check** — implemented as a report only. Shows, per skill requirement and day, how well the schedule covers it, with an hour-by-hour drill-down. But it is a dead end: a manager who sees red has no path from there to fixing it.
- **Leave-days popover** — implemented. Clicking next to a name shows days off taken per type, this month and this fiscal year. It counts days taken — it is not a remaining-paid-leave balance, and nothing should suggest it is.

### Daily operations — who does what, hour by hour, 6

- **Task master** — partial. The list of tasks — register, stocking, cleaning — drives both solvers, but it is fixed in the seed data except for one flag. Same class of gap as the skill list.
- **Daily task auto-assignment** — implemented. The solver assigns each working fifteen-minute slice to a task for each person. One dangerous behavior: pressing the button again deletes the whole day's assignments, including everything a manager fixed by hand, with no warning and no undo.
- **Automatic break placement** — implemented. Breaks land mid-shift or away from peak hours, and members of the same work group are not all sent on break at once.
- **Daily timeline views** — implemented. The day shown person by person, or register lane by register lane.
- **Drag-paint adjustment** — implemented. The manager drags across a time range to paint it with a task, a break, or nothing.
- **Need versus assigned per task** — implemented. Under the timeline, per task and slot, whether enough people are assigned — the same red and blue language as the monthly grid.

### Vacancies and day-of problems — 2

- **Vacancy broadcast** — partial. When someone is missing, the store posts the open slot, workers see it and apply, and the manager hires one. Since round 3, only workers actually free that day are notified, and each application is re-checked at hiring time. Still missing: no check of skills or labor rules on candidates, the notification never really arrives, and hiring writes the shift without the worker confirming.
- **Cross-store help** — partial. Lists free workers from other stores, nearest first by org distance, and adds a help shift. But it is added without asking the person and without checking their skills or hour limits.

### Analytics and reports — 9

- **Shift diagnosis** — partial. Each store-month gets a score out of a hundred across five weighted areas: coverage, overstaffing, requests honored, compliance, fairness. The weights are our own invention — fine as a relative signal, but it must never be presented as the vendor's formula. Only the shared department is counted.
- **Cross-store analysis** — partial. Compares stores on person-hours, cost, sales, and coverage. Its labor cost is plain hours times wage while the labor-cost screen adds night and overtime extras — same money, two different answers.
- **Task person-hours table** — partial. Required, assigned, and unassigned hours per task per month. Only the shared department counted again.
- **Plan versus actual** — implemented once attendance data is imported. Worth knowing: the product has no clock-in feature at all, so "actual" always depends on some external system, and there is no workflow for what a manager should do when plan and reality disagree.
- **Manager home status** — implemented. The opening page is a decision queue: whose requests are missing, what needs publishing, violations, open vacancies, unread messages. Head office sees every store at once. The reviewers' strongest praise.
- **Engine result summary** — implemented. After an auto-create, a plain-words banner says how much of the need was covered, which days are still short, and how many requests were met. Shown once and not stored, so you cannot compare two attempts.
- **+ Shortage analysis** — implemented. Shows where the month is short by weekday and hour and by task, and since round 3 includes a fix panel: pick a short day and see the exact short slots plus which workers could fill them.
- **+ Labor cost** — implemented. Planned cost per person with correct night and overtime premiums plus transport, against the monthly budget. The math is right, and this should become the one cost formula used everywhere.
- **+ Register plan versus actual** — implemented. Planned register lanes versus what really happened, flagging days to look into. For register businesses only.
