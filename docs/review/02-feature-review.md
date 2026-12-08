# D-Crew feature review

Notes for the Tiramisu review, task 2, written 2026-12-08 at commit `183c1f8`. Read `01-feature-list.md` first — it explains what the product is, the monthly rhythm of a store, and the meaning of words like shift pattern, solver, and publishing. This document builds on those.

Section 2.1 is Trung's own verified review. Section 2.2 is a draft for Duy — Trung wrote it from reading the code, and Duy should check each line and replace it with his own judgment. The method follows the review doc: read the code, run the app, check the normal and the error paths, change nothing for the review's sake.

Each feature gets one conclusion. **Keep** means it is fine as it is. **Modify** means it needs a fix or an improvement. **Remove** means cut it. **Defer** means leave it for later. **Discuss** means the two owners have to decide together because the answer depends on business direction, not engineering. These are proposals to align on, not final decisions.

## 2.1 Management and Platform — Trung's conclusions

### Platform and access

- **Tenant per subdomain — keep.** The foundation of the product, small and tested.
- **Sign in and sessions — keep.** Round 3 closed the worst blocker the staff reviewer hit: an iPhone automatically capitalizes the first letter, and the old code treated that as a different person. Sessions expire cleanly.
- **R-Shift-compatible app login — remove.** No native app exists, so this is a leftover compatibility shim only the testing script uses. Remove it after the staff-login replacement is decided, because the QR pairing page and some tests stand on it.
- **Nightly maintenance window — remove.** It exists only because the vendor does it. Nothing in our own operations needs a forced outage, and it costs a check on every request forever.
- **IP allow-list — discuss.** Small and self-contained. Whether any customer needs it is a business question, not an engineering one.
- **Roles and store scope — modify.** This is the one place in the area where a wrong answer leaks one store's data to another store's manager. The visible lists are filtered correctly, but opening a record by guessing its id was never tested. Add explicit checks and automated tests before trusting the rest.
- **Password management — modify.** Changing works, but a worker who forgets has no way back. Either build self-service reset — which needs a real delivery channel, the same missing piece as push notifications — or delete the dead forgot-password page and write down that managers reset passwords for their staff.
- **Push notifications — modify.** The biggest honesty gap in the product. Publishing a schedule, posting a vacancy, and offering help all claim to notify workers, and nothing ever arrives. Pick one real channel — web push, LINE, email, or even just an unread badge inside the app — or stop claiming notification happens. Several other features are half-true until this is settled, which is why this decision comes first in the consolidation section.
- **Tenant pairing QR — discuss.** Its fate follows the mobile decision. If workers stay on the browser it is dead weight; if an app returns, this is the onboarding.
- **Favorites and search — keep.** Small, works, managers actually use it.
- **Staff portal path switch — remove.** One vendor customer's special case. We have no such customer.
- **Language switch — modify.** Genuinely valuable for Vietnamese workers in Japan, but storing the choice in the browser means the next person using a shared phone inherits the previous person's language. Store it on the account and keep the browser cookie only as a hint before login.

### Organization and calendar

- **Org hierarchy — keep.** Fixed four levels match how the target chains are actually shaped, and manager scope, roll-ups, and help-candidate distance all assume it. Revisit only if a real customer deviates.
- **Store settings — keep.** Works. The overlap with the industry-settings screen is a duplication to watch, not a defect.
- **Departments — modify.** Half-built: you can select one, but cannot create one, and the solver, diagnosis, and task-hours reports all collapse onto the shared default department. Either finish the feature or cut it down to one implicit department. This is the largest joint decision with Duy's area, because departments touch demand definition, scheduling, and analytics all at once.
- **Company settings — modify.** The company-level eleven-hour switch and labor rule R05 control the same legal concept through two separate paths. Merge them or separate them clearly, because today nobody can say which one actually applies.
- **Event-day calendar — keep.** Works.
- **Request acceptance periods — keep.** The monthly cycle depends on it.
- **Public holidays — keep.** Display works. A gap worth recording for later: holidays do not influence demand, though Japanese retail traffic clearly moves on them.

### Employees and skills

- **Employee master — modify.** The lifecycle is incomplete: you can import people in bulk but cannot add one person on screen or mark someone as having quit.
- **Individual work conditions — keep.** The solver really enforces these limits — the audit's open question about which ones are enforced is answered in the matrix in section 2.3.
- **Task priority matrix — keep.** The meaning of the marks is confirmed in code: circles are assignable at rising cost, blank and cross exclude the person.
- **Pattern eligibility — keep.** Enforced from the first step of model building.
- **Skills with levels — modify.** Levels are editable per person, but the skill list itself is fixed in the seed data. If skill coverage is a selling point — and the solver weighs it more heavily than anything else — the list must be editable.
- **Skill coverage requirements — keep.** The audit called this backend-only; that is outdated, because the industry-settings screen now has a full editor. The clearest case of the audit snapshot having fallen behind the live code.
- **Multi-store employment — keep.** Including the distance ordering used to find help candidates.
- **Weekday request defaults — keep.** But write the meaning down once: these prefill the form, they are not availability. The solver never reads them, so nothing around the feature should promise more.
- **Pair rules — discuss.** Never-together is plausible — family members, conflicts. The prefer-together half is a soft preference strong enough to quietly fight staffing coverage. Keep the hard half, question the soft one.

### Staff self-service

- **Landing after login — keep.** Browser sessions land on home since round 3.
- **Staff home — keep.** Praised by the independent reviewer.
- **Confirmed schedule — keep.**
- **Task timeline — keep.** Small dead ends remain: nothing leads onward on a day off, and the current task is not highlighted. Polish, not modification.
- **Vacancy apply — modify.** An application cannot be withdrawn, and being hired writes a shift into your calendar without asking you. Part of the joint vacancy decision.
- **Staff messages — discuss.** It works, but stores in Japan already coordinate in LINE group chats, so the honest question is whether in-app messaging earns its place. The one thing LINE cannot do is the manager's read-tracking. One decision covers this and manager messaging — they are the same feature.
- **Settings — keep.** Round 3 closed the reviewer's findings here.

### Communication, import, export

- **Messaging — discuss.** Same decision as staff messages.
- **CSV and Excel import — keep.** The migration path, and it stays even after a proper add-person screen exists.
- **Import templates — keep.**
- **Shift export — keep.** How the schedule leaves the building.
- **Settings export — keep.** Small and useful for backup and cross-store comparison.
- **Payroll CSV — modify.** The pay column ignores the night and overtime premiums that the labor-cost screen counts, so two parts of the product disagree about money. Either export hours only and let the payroll system do pay math, or align the formula. The customer's payroll format needs confirming either way.

## 2.2 Scheduling and Optimization — draft conclusions for Duy

### Labor rules

- **Rule catalog R01–R08 — modify.** The solver enforces the rules unevenly. Daily hours, weekly hours, and minor late-night work are hard constraints. The rest interval depends on the company switch rather than the rule's own toggle. The four-weeks-off rule is not enforced at all. And the two sides disagree about the default consecutive-days limit — five in the solver, six in the checker — so a schedule can pass the solver and still be flagged. The full matrix is in 2.3.
- **Violation detection — keep.** All eight rules are checked, including look-back into the previous month, because a streak does not reset on the first.
- **HQ roll-up — keep.**
- **Statutory breaks — keep.** Verified in the model and the tests.

### Demand

- **Required-headcount timeline — keep.** The order in which competing definitions win is clear: rows for one exact date beat driver-converted need, which beats the day type, and busy or quiet days fall back to the plain weekday when empty.
- **Date-specific rows — modify.** Real and used by the register plan, but no human can edit them. Add an editor, or write down that they are engine-internal.
- **Copy to other weekdays — keep.**
- **POS import and register forecast — defer.** Sound mathematics, but it only makes sense for businesses with checkout lanes. Whether the pilot customer is one decides its fate; until then it is reference logic for driver-based demand.
- **Easy setup — modify.** Despite the AI in its screen name, it is plain statistics — medians and frequency counts, no machine learning anywhere. It writes at once with no preview and can destroy careful manual setup. Needs a preview-and-confirm step.
- **Industry settings — keep.** The concept is right: one page for the extra solver inputs. The overlap with store settings should be unified.
- **Weather-linked forecast — modify.** The machinery works, but there is no live weather feed. Either connect one, or present the feature honestly as weather-adjusted history.
- **Driver-based staffing — keep.** The demand path for businesses without registers.
- **Standard work models — keep.** How a chain onboards stores.

### Schedule creation

- **Shift patterns — modify.** Add and delete but no edit, and deleting is risky once schedule cells reference the pattern.
- **Leave types — modify.** Fixed in the seed data. Mostly harmless because the set is standard Japanese practice; a low-priority editor.
- **Staff requests — keep.** Round 3 added validation and honest feedback. One semantic for Duy to confirm consciously: requests are soft preferences in the solver, not hard unavailability. One violated request costs about as much as one hour of missing staff, so the solver will sacrifice a request whenever coverage is tight. That is a defensible product choice — but it should be a choice, not an accident.
- **Collection status — keep.** Small gaps worth adding: a badge for people who never submitted, and a remind button.
- **Others' requests — discuss.** Whether workers should see each other's requests is a privacy-versus-coordination policy call.
- **Monthly grid — keep.** The center of the product, on every reviewer's keep list.
- **Monthly auto-scheduling — modify.** Far more complete than the audit believed, but three things are missing: the four-weeks-off rule, results that persist so two runs can be compared, and honest display of whether the answer is the best found or proven best.
- **Cell edit and lock — keep.** Locks survive re-runs, verified by tests.
- **Confirm and unconfirm — modify.** Round 3 closed the accidental-publishing hole. Still missing: a second person's approval before workers see the month, and notifications that actually arrive.
- **Skill coverage check — modify.** Accurate but a dead end. The round-3 shortage fix panel is the model for what should happen here: you see red, you get a path to fix it.
- **Leave-days popover — keep.** It counts days taken. Not a balance, and the words around it should not imply one.

### Daily operations

- **Task master — modify.** Fixed in the seed data except one flag. Needs editing, same class of gap as the skill list.
- **Task auto-assignment — modify.** A sound model with one dangerous behavior: running it again deletes the whole day including everything painted by hand, with no warning and no undo. Either respect painted slots the way the monthly solver respects locked cells, or confirm destructive reruns explicitly.
- **Break placement — keep.** Break options, peak avoidance, and group spread all verified.
- **Timeline views — keep.**
- **Drag-paint — keep.** What reruns destroy is the solver's problem, not this feature's.
- **Need versus assigned — keep.**

### Vacancies and help

- **Vacancy broadcast — modify.** Round 3 fixed the worst part: only free workers are notified now, and applications are re-checked when hiring. Still missing: no skill or labor-rule check on candidates, no real delivery, and consent that runs both directions.
- **Cross-store help — modify.** The distance ranking works, but shifts are written without the worker's consent and without checking skills or hour limits. In a chain, writing a shift at another store without consent is a legal-adjacent decision, so it belongs in the joint review.

### Analytics

- **Shift diagnosis — modify.** The weights are explicitly our own invention. Fine as a relative signal; never sell it as the vendor's formula. The shared-department-only scope hides gaps.
- **Cross-store analysis — modify.** It disagrees with the labor-cost screen about the same money. Unify on one formula.
- **Task person-hours — modify.** Shared-department-only, same question.
- **Plan versus actual — modify.** Works with imported attendance, but there is no clock-in in the product and no workflow for what a manager does with a two-hour gap.
- **Manager home — keep.** The reviewers' strongest praise.
- **Engine result summary — modify.** Keep the numbers so runs can be compared, and say honestly when the answer is good-but-unproven.
- **Shortage analysis — keep.** What a shortage report should be, especially since the fix panel arrived.
- **Labor cost — keep.** Correct premium math. Should become the single cost formula everywhere.
- **Register plan versus actual — keep.** Checkout-specific, same fate as the register forecast.

## 2.3 Algorithm study

This section explains how the automatic scheduling actually works, for a reader who has never met an optimization solver. Everything was confirmed by reading the source in `server/rshift/engine/`.

### First, what kind of machine the solver is

Building a schedule by hand means juggling dozens of rules at once: the law, each person's availability, the store's needs, fairness between workers. Computers solve this kind of puzzle with a **constraint solver** — here CP-SAT from Google's OR-Tools library. The idea is simple to say. You describe every possible choice as yes-or-no questions — "does Hana work the early shift on the 5th?" — and then two kinds of rules over those questions. **Hard rules** must hold no matter what: a person cannot work two shifts at once, a minor cannot work late at night. **Soft rules** are preferences with a price tag: the solver may break them, but each break adds cost, and the solver searches for the arrangement with the lowest total cost. The prices are the product's real priorities written as numbers — they decide what gets sacrificed first when everything cannot be perfect.

CP-SAT does not try arrangements at random. It reasons about the rules to eliminate impossible combinations, then improves its best answer step by step until time runs out. With a time limit, the answer is usually "the best found so far", not a proven optimum — and honest software should say which one it is showing.

### The monthly roster solver — building the month

**The input.** Everything the schedule is allowed to depend on: the workers with their limits and preferences, the shift patterns, how many people each fifteen minutes needs, the workers' requests for the month, cells the manager already fixed by hand, the labor rules, and the extra inputs from the industry-settings screen like peaks, skill coverage, and budget.

**The clever first step — throwing away impossible choices before solving.** The naive model would ask yes-or-no for every person, every day, every pattern — tens of thousands of questions. Instead, the code first deletes every choice that is impossible from the start: patterns a person is not allowed to work, patterns outside their hours window, late nights for minors, anything over the daily legal cap, early mornings right after a night shift. What remains is small enough for CP-SAT to handle well. This is the most important design decision in the whole engine, and it is invisible in the interface.

**The hard rules.** One assignment per person per day. No early shift the day after a night shift — the legal rest day called 明け. At most the configured number of consecutive working days, and the count correctly continues a streak that started last month instead of resetting on the first. Monthly hours inside the person's minimum and maximum. The weekly cap counted Monday to Sunday. Eleven hours of rest between two shifts, when the company switch is on. Locked cells stay exactly as the manager set them. Never-together pairs never share a day.

**The price tags.** Reading the weights tells you what the product truly cares about, in order. Uncovered skill requirements cost the most — 4500 per missing person-slot — so the solver treats skill coverage almost as a hard rule. Missing plain staff costs 1500 per slot, doubled during peak hours. A violated worker request costs 1800 per day — roughly one hour of missing staff, which means the solver will sacrifice a request whenever coverage is tight, and that is a product decision whether or not anyone ever stated it as one. Overstaffing costs only 120 per slot, so the solver prefers a little too much over a little too little. Below those sit small costs for disliked patterns, unfairness between workers, imbalance across work groups, deviating from the target days off, and finally money: labor cost over budget, counted per yen with correct night and overtime premiums.

**A small example by hand, to see the shape of every solve.** Imagine one day, the store needs exactly one person at all times from nine to three — that is 24 fifteen-minute slots. Only two patterns exist: nine to noon, and noon to three. Hana can work both; her coworker asked for the day off, so he has no variables at all. Hana can legally work only one pattern per day, so twelve slots must go uncovered no matter what anyone does. If she works, the cost is twelve short slots at 1500 each, plus small change. If she does not work, all 24 are short and the cost doubles. So the solver always puts her in, and the small prices — her pattern preferences, fairness — only decide *which* pattern. Every real solve has this shape: coverage dominates, everything else refines. That is what you want — and it is also the warning: if someone configures demand or eligibility wrong, the solver believes the wrong inputs completely, and every human preference silently loses.

**What happens after solving.** The month's unlocked cells are rewritten with the answer, the day after each night shift automatically becomes 明け, and a summary is shown once — coverage percentage, short days, requests met — and then thrown away. Nothing is stored, so two runs can never be compared, and there is no undo.

**What the solver cannot do.** The rule requiring four days off in every four weeks is never enforced — only a soft days-off target approximates it. The rest-interval rule listens to the company switch rather than the rule's own toggle. Skill coverage is a price, not a wall, so a badly written requirement can be silently traded away. And there is no reactive mode: when someone calls in sick in the morning, nothing re-plans the day around it.

### The daily task solver — who does what, hour by hour

Same machine, different puzzle: given today's confirmed shifts, decide which task each person performs in each fifteen-minute slot, including when they break. Hard rules keep one task per slot per person, respect who may do what, enforce skill levels and how long someone may run a register. The soft side keeps people busy instead of idle, avoids pointless task hopping, and — at the heaviest price — keeps work groups together, because a team that scatters across the store stops being a team. Breaks land mid-shift or away from peaks, the legal minimum is written back onto the shift, and group members do not all break at once.

One behavior here is genuinely dangerous and confirmed in the code: **running the assignment again deletes the entire day, including every adjustment a manager painted by hand.** No lock, no warning, no undo. The monthly solver respects hand-fixed cells; this one respects nothing.

### The compliance checker versus the solver — two machines that must agree

A separate checker reads finished schedules and flags labor-rule breaks. For the product to be trustworthy, the solver must never produce what the checker would flag. Today they disagree in three ways. The consecutive-days default is five in the solver but six in the checker. The rest interval follows the company switch in the solver but the rule's own toggle in the checker. And the four-weeks-off rule exists only in the checker — the solver cannot even see it, so it happily produces schedules the checker then flags. Whether each gap is design or accident, the fix is the same: one rulebook, read by both sides.

### Supporting machinery, in plain words

**Demand resolution** — deciding which need applies to a date — is refreshingly simple: a row written for the exact date wins; otherwise a driver rule like sales volume converts into headcount; otherwise the day type applies. Easy to reason about, easy to debug.

**The customer forecast** is exponential smoothing — a weighted average where recent weeks count more — adjusted for weather and events learned from the store's own history, and it honestly reports how wrong it was on held-out days. Solid statistics; the only overreach is the word "linked", since weather data arrives by hand.

**Easy setup** is also plain statistics despite the AI branding: medians and frequency counts over past shifts. It contains one real trap worth knowing: each person's maximum consecutive working days is copied from their longest historical streak, so someone who once survived nine days in a row gets nine recorded as their normal limit.

**The diagnosis score** weights its five areas by numbers the code itself marks as invented, and the coverage measurement counts people on break as covering — so a month can read fully staffed at the exact hour everyone is on break at once. Minor in practice, but worth knowing before trusting either number.

### What the audit got wrong, and what it got right

Reading the code fresh, three of the audit's critical claims are outdated or wrong. Skills are not merely checked after scheduling — they sit in the objective at the highest price. A labor-cost objective does exist, penalizing every yen over budget. And most rules are linked after all, just with the mismatches above; only the four-weeks-off rule is truly missing.

What it got right, still true today: the daily rerun is destructive, nothing is versioned, there is no reactive solver, reports ignore all departments but the default, departments are half-built, push notifications never arrive, and breaks count as coverage.

## 2.4 Consolidation and missing features

### Decisions Trung and Duy need to make together

- **Departments.** Finish them — creation screen, solver scope, report scope — or cut down to one implicit shared department. The biggest shared-boundary call, because it touches setup, demand, scheduling, and analytics at once.
- **The notification channel.** Pick one real delivery mechanism. Until then, publishing, vacancies, help shifts, and the notification settings toggle all pretend. This decision also decides what happens to the app-login shim, the portal-path switch, and the pairing QR.
- **Vacancy and help consent.** One shared policy for when the system may write a shift into someone's calendar without their explicit yes, and which checks — skills, labor rules — candidates must pass first.
- **Publication flow.** Round 3 made accidental publishing impossible. Whether a second person's approval is needed before workers see a month is a product decision.
- **One labor-cost formula.** The labor-cost screen counts premiums and transport; cross-store analysis and payroll export do not. Pick one truth and derive the others from it.
- **In-app messaging versus LINE groups.** One decision covers both messaging features.
- **One rulebook.** Align solver and checker on the consecutive-days default and the rest-interval switch, and decide whether the four-weeks-off rule becomes a hard solver constraint.

### Vendor-imitation residue to remove

The R-Shift app-login contract, the portal-path switch, and the nightly maintenance window all exist only to mimic the vendor. Remove them once the notification decision is made, since tests and the simulator stand on them.

### Missing features worth adding

Nothing like these exists today, in order of importance:

- Real notification delivery — the top gap; everything else is refinement by comparison.
- Employee lifecycle on screen: add one person, edit, retire. Today it is spreadsheet or nothing.
- Master-data editors for skills, tasks, leave types, patterns, and departments.
- Solver run history, so two auto-creates can be compared and a bad one undone.
- A non-destructive daily re-solve that respects hand-painted slots the way the monthly solver respects locks.
- Reactive day-of tools: re-plan around a sudden absence instead of only broadcasting a vacancy.
- A live weather feed, or honest repositioning of the forecast as weather-adjusted history.
- Clock-in or a real attendance integration, with a workflow for discrepancies.
- A never-submitted badge and a remind button on the request collection status.
- Holiday-aware demand, treating public holidays as their own day type.
- Object-level permission tests for store scope — security work, not a feature, but it belongs on this list.
- Staff language stored on the account rather than the browser.
