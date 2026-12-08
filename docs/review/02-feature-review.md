# D-Crew feature review

Notes for the Tiramisu review, task 2, written 2026-12-08 at commit `183c1f8`. Section 2.1 is Trung's own verified review. Section 2.2 is a draft for Duy — Trung wrote it from reading the code, and Duy should check each line and replace it with his own judgment. The method follows the review doc: read the code, run the app, check the normal and the error paths, change nothing for the review's sake.

Each feature gets one conclusion. **Keep** means it is fine as it is. **Modify** means it needs a fix or an improvement. **Remove** means cut it. **Defer** means leave it for later. **Discuss** means the two owners have to decide together. These are proposals to align on, not final decisions.

## 2.1 Management and Platform — Trung's conclusions

### Platform and access

- **Tenant per subdomain — keep.** The foundation of the product, small and tested.
- **Sign in and sessions — keep.** Round 3 closed the staff reviewer's worst blocker, an iPhone capitalizing the first letter of the id. Sessions expire cleanly.
- **R-Shift-compatible app login — remove.** No native app exists, so this is a vendor compatibility shim only the simulator uses. Remove it after the staff-login replacement is decided, because the QR pairing and some tests stand on it.
- **Nightly maintenance window — remove.** It exists only because the vendor does it. Nothing in our own operations needs a forced outage, and it costs a middleware check on every request forever.
- **IP allow-list — discuss.** Small and self-contained. Whether any customer needs it is a business question, not an engineering one.
- **Roles and store scope — modify.** This is the one place in the area where a wrong answer leaks data across stores. Store lists are filtered, but object-level access — opening another store's record by guessing its id — was never verified. Add explicit checks and tests before trusting the rest.
- **Password management — modify.** Change works, but a staff member who forgets has no path back. Either build self-service reset, which needs a real delivery channel, or delete the dead forgot-password page and document that managers reset passwords.
- **Push notifications — modify.** The biggest honesty gap in the product. Publishing, vacancies, and help shifts all claim to notify, and nothing is ever delivered. Pick a real channel — web push, LINE, email, or even just an in-app badge — or stop saying 通知しました. Several other features are half-true until this is settled.
- **Tenant pairing QR — discuss.** Its fate follows the mobile decision. If staff stay on the browser it is dead weight; if an app returns, this is the onboarding.
- **Favorites and search — keep.** Small, works, managers actually use it.
- **Staff portal path switch — remove.** One vendor customer's variant. We have no such customer.
- **Language switch — modify.** Genuinely valuable for Vietnamese staff, but storing the choice in a browser cookie means the next person on a shared phone inherits it. Store it on the account and keep the cookie only as a pre-login hint.

### Organization and calendar

- **Org hierarchy — keep.** Fixed four levels match the customer shape, and scope, roll-ups, and help proximity all assume it. Revisit only if a real customer deviates.
- **Store settings — keep.** Works. The overlap with 業種別設定 is a duplication to watch, not a defect.
- **Departments — modify.** Half-built: selectable, but no way to create one, and the solver, diagnosis, and task-hours all collapse onto 共通. Either finish the feature or cut it down to one implicit department. This is the largest joint decision with Duy's area because it touches demand, scheduling, and analytics at once.
- **Company settings — modify.** The tenant-level 11-hour switch and labor rule R05 control the same concept through separate paths. Merge them or separate them clearly.
- **Event-day calendar — keep.** Works.
- **Request acceptance periods — keep.** The monthly cycle depends on it.
- **Public holidays — keep.** Display works. A gap worth recording: holidays do not influence demand, though Japanese retail demand clearly moves on them.

### Employees and skills

- **Employee master — modify.** The lifecycle is incomplete: you can import people but cannot add one person on screen or retire anyone.
- **Individual work conditions — keep.** The solver really enforces them. The audit's open question about which conditions are enforced is answered in the matrix in section 2.3.
- **Task priority matrix — keep.** The symbol semantics are confirmed in code: circles are assignable at cost 0, 2, 6 per slot, blank and × exclude.
- **Pattern eligibility — keep.** Enforced at variable creation in the solver.
- **Skills with levels — modify.** Levels are editable per person, but the skill master is seed-fixed. If skill coverage is a selling point — and the solver weighs it heavily — the master must be editable.
- **Skill coverage requirements — keep.** The audit called this backend-only; that is outdated, because 業種別設定 now has a full editor. The clearest case of the audit snapshot diverging from the live code.
- **Multi-store employment — keep.** Including the org-distance ordering for help candidates.
- **Weekday request defaults — keep.** But write the semantics down once: prefill, not availability. The solver never reads them, so the words around the feature should not promise more.
- **Pair rules — discuss.** Never-together is plausible for family members or conflicts. The soft prefer-together half costs 900 points per day in the objective and can quietly fight coverage. Keep the hard half, question the soft one.

### Staff self-service

- **Landing after login — keep.** Browser sessions land on home since round 3.
- **Staff home — keep.** Praised by the independent reviewer.
- **Confirmed schedule — keep.**
- **Task timeline — keep.** Minor dead ends remain: nothing onward on a day off, and the current task is not highlighted. Polish, not modification.
- **Vacancy apply — modify.** Cannot withdraw an application, and hiring writes a shift without the person confirming. Part of the joint vacancy decision.
- **Staff messages — discuss.** Works, but is in-app messaging needed when stores already use LINE groups? The manager read-tracking is the unique value. One decision covers this and manager messaging — they are the same feature.
- **Settings — keep.** Round 3 closed the reviewer's findings.

### Communication, import, export

- **Messaging — discuss.** Same decision as staff messages.
- **CSV and Excel import — keep.** The migration path, and it stays even after a proper create-person screen exists.
- **Import templates — keep.**
- **Shift export — keep.** How the schedule leaves the building.
- **Settings export — keep.** Small and useful for backup and cross-store review.
- **Payroll CSV — modify.** The pay column ignores the night and overtime premiums that the labor-cost screen counts, so two parts of the product disagree about money. Either export hours only and let the payroll system calculate, or align the formula. The customer's payroll format needs confirming either way.

## 2.2 Scheduling and Optimization — draft conclusions for Duy

### Labor rules

- **Rule catalog R01–R08 — modify.** The solver links the rules unevenly. R01, R02, and R06 are hard constraints; R05 depends on the tenant switch rather than the rule's own toggle; R04 is not enforced at all; and the two sides disagree about the consecutive-days default, five in the solver versus six in the checker. The full matrix is in 2.3.
- **Violation detection — keep.** All eight rules are checked with look-back across the month boundary.
- **HQ roll-up — keep.**
- **Statutory breaks — keep.** Verified in the model and the tests.

### Demand

- **Required-headcount timeline — keep.** The precedence per date is clear: date-specific rows beat driver-converted need, which beats the day type, and busy or quiet days fall back to the weekday when empty.
- **Date-specific rows — modify.** Real and used by the register plan, but no editor exists. Add one, or document the rows as engine-internal.
- **Copy to other weekdays — keep.**
- **POS import and register forecast — defer.** Sound math, but checkout-specific. Whether the pilot customer is a register business decides its fate. Until then it is reference logic for driver-based demand.
- **Easy setup — modify.** Statistics, not machine learning, whatever the AI in its name suggests. It writes at once with no preview and can clobber careful manual setup. Needs a preview-and-confirm step.
- **Industry settings — keep.** The concept is right; the overlap with マスタ設定 should be unified.
- **Weather-linked forecast — modify.** The machinery works, but there is no live feed. Either connect one or present the feature honestly as weather-adjusted history.
- **Driver-based staffing — keep.** The demand path for non-register businesses.
- **Standard work models — keep.** How a chain onboards stores.

### Schedule creation

- **Shift patterns — modify.** Add and delete but no edit. A typo means recreate, and deleting a pattern is risky once cells reference it.
- **Leave types — modify.** Seed-fixed. Mostly harmless because the set is standard; a low-priority editor.
- **Staff requests — keep.** Round 3 added validation and honest feedback. One semantic for Duy to confirm: requests are soft preferences in the objective, not hard unavailability, and one violated request-day costs about as much as one hour of shortage.
- **Collection status — keep.** Minor gaps: no never-submitted badge and no remind action. Worth adding.
- **Others' requests — discuss.** Privacy versus coordination is a policy call, not an engineering one.
- **Monthly grid — keep.** The center of the product, on every reviewer's keep list.
- **Monthly auto-scheduling — modify.** Far more complete than the audit believed, but three things are missing: R04 enforcement, run results that persist so two runs can be compared, and honest display of whether the answer is optimal or just the best found in ten seconds.
- **Cell edit and lock — keep.** Locks survive re-runs, verified by tests.
- **Confirm and unconfirm — modify.** Round 3 closed the accidental-publish blocker. Still missing: an approval stage, and notifications that actually arrive.
- **Skill coverage check — modify.** Accurate but read-only. The round-3 shortage fix panel is the model for what should happen here: see red, get a path to fix it.
- **Leave-days popover — keep.** Counts days taken. Not a balance, and the wording should not imply one.

### Daily operations

- **Task master — modify.** Seed-fixed except the lesson flag. Needs editing, same class of gap as the skill master.
- **Task auto-assignment — modify.** A sound model with one dangerous behavior: a rerun deletes the whole day including hand-painted edits, with no warning and no undo. Either respect painted slots the way the monthly solver respects locks, or confirm destructive reruns explicitly.
- **Break placement — keep.** Options, peak avoidance, and group spread all verified.
- **Timeline views — keep.**
- **Drag-paint — keep.** What reruns destroy is the solver's problem, not this feature's.
- **Need versus assigned — keep.**

### Vacancies and help

- **Vacancy broadcast — modify.** Round 3 fixed the worst part. Still missing: skill and labor-rule checks on candidates, real notification delivery, and consent that runs both directions.
- **Cross-store help — modify.** Proximity ranking works, but shifts are written without the person's consent and without checks. Cross-store consent is a legal-adjacent decision, so it belongs to the joint review.

### Analytics

- **Shift diagnosis — modify.** The weights are explicitly our own design. Fine as a relative signal; never sell it as the vendor's formula. The 共通-only scope hides department gaps.
- **Cross-store analysis — modify.** It disagrees with the labor-cost screen about the same money. Unify on one formula.
- **Task person-hours — modify.** 共通-only, same department question.
- **Plan versus actual — modify.** Works with imported attendance, but there is no clock-in in the product, and no workflow for what a manager does with a two-hour gap.
- **Manager home — keep.** The reviewers' strongest praise.
- **Engine result summary — modify.** Persist the numbers so runs can be compared, and say honestly when the answer is feasible rather than optimal.
- **Shortage analysis — keep.** What a shortage report should be, especially since the fix panel.
- **Labor cost — keep.** Correct premium math. Should become the single cost formula everywhere.
- **Register plan versus actual — keep.** Checkout-specific, same fate as the register forecast.

## 2.3 Algorithm study

What the engine actually does, read from the code in `server/rshift/engine/`. Everything here was confirmed by reading the source, not assumed.

### The monthly roster solver

The business problem: fill one store-month with shift patterns so demand is covered, labor law holds, requests and preferences are respected as much as possible, and cost stays near budget.

**What goes in.** The store's active employees plus anyone working across stores, each with their hours limits, target days off, longest run, workable window, pattern and task preferences, skills, wage, and transport cost. The store's shift patterns. Required headcount per fifteen-minute slot for each date. Staff requests for the month. Cells a manager locked by hand. The labor rules and tenant switches. And the extra inputs from 業種別設定: peaks, skill requirements, lesson tasks, balance groups, selling power, budget.

**How the model is built.** One boolean variable per employee, day, and pattern-or-leave. The important trick is what never becomes a variable: patterns the person may not work, patterns outside their window, late-night patterns for minors, patterns over the daily hours cap, and early patterns the day after a night shift. This filtering is why the model stays small enough to solve.

**What is hard.** At most one assignment per person per day. No early shift the day after a night shift — the 明け rule. At most the configured run of consecutive working days, with the streak carried in from last month. Monthly hours within the person's minimum and maximum. The weekly hours cap counted Monday to Sunday, including look-back outside the window. An eleven-hour rest interval between shifts when the tenant switch is on. Locked cells stay exactly as the manager set them. Never-together pairs never share a day.

**What is soft, and what it costs.** The objective is a sum of penalties, and the sizes of the weights tell you what the product really cares about. One person missing from a fifteen-minute slot costs 1500, doubled in peak times. Uncovered skill requirements cost 4500 per slot — the largest weight in the model, which makes skill coverage nearly a hard rule. A violated request-day costs 1800, roughly one hour of shortage, which means requests are preferences, not promises. Overstaffing costs 120 per slot, so mild over-coverage is acceptable when it buys coverage. Pattern preferences cost a little. Deviating from target days off, working under contracted hours, unfairness between people, workload imbalance across groups, and cost over budget all cost small amounts per minute or per yen. Labor cost uses the same premium formula as the labor-cost screen: wage times minutes, plus twenty-five percent for night work and overtime, plus transport.

**A small example by hand.** One day, one person needed per slot from nine to three, so 24 slots. Two patterns exist, nine to noon and noon to three. Employee A can work both; employee B asked for the day off, so B has no variables at all. A can work at most one pattern, so twelve slots must stay short no matter what. If A works, the cost is twelve short slots at 1500 each plus small change. If A does not work, all 24 slots are short and the cost doubles. So A always works, and the small terms decide which pattern. That is the shape of every real solve: coverage dominates and everything else refines. Which is what you want — and it also means a mis-configured demand row or eligibility matrix quietly outweighs every human preference, because the solver believes the inputs completely.

**Solving and writing back.** CP-SAT with ten seconds and eight workers. On the seed data the answer is feasible but not proven optimal, and the interface should say so honestly. On success the month's unlocked cells are rewritten, the day after a night shift gets 明け automatically, and a summary of the run — fill rate, surplus, requests met, gaps, cost — is shown once and then lost. Nothing is versioned, so you cannot compare two runs.

**What it cannot do.** The four-days-off-per-four-weeks rule is never enforced; only the soft days-off target approximates it. The rest-interval rule follows the tenant switch, not the rule's own toggle. Skill coverage is weighted rather than hard, so a badly written requirement can be silently traded away. And there is no reactive re-solve for the morning someone calls in sick.

### The daily task solver

The business problem: given today's confirmed shifts, decide who does which task in each fifteen-minute slot, including breaks.

One boolean per person, slot, and task. Hard rules: one task per slot per person, the task matrix, required skill levels, per-task caps and longest runs, register lanes pinned for an hour at a time. The soft side keeps people busy rather than idle, avoids over-covering a task, penalizes hopping between tasks, and — at the largest weight — keeps work groups together. Breaks are placed mid-shift or away from peaks, the statutory minimum is written back onto the shift, and members of a group do not break at the same time.

The one big caveat, confirmed in the code: **a rerun deletes the whole day's assignments, including everything a manager painted by hand.** Nothing is locked and nothing is versioned. The monthly solver respects locks; the daily one does not, and there is no warning before it happens.

### The compliance checker versus the solver

The checker implements all eight labor rules with look-back across month boundaries. How the solver treats each one decides whether a clean solve is actually legal. Daily hours and the weekly cap are hard constraints. Maximum consecutive days is hard but the two sides disagree on the default — five in the solver, six in the checker. The four-weeks-off rule is not enforced at all. The rest interval is hard only through the tenant switch, ignoring the rule's own toggle. The monthly cap is hard. Minor late-night is hard. Breaks are enforced on the daily side. So a roster can solve clean and still be flagged afterward — by design for the four-weeks rule, by accident for the two mismatches. Aligning this is the modification the rule catalog needs.

### Demand, forecast, and statistics

The demand resolution is simple and easy to reason about: date-specific rows beat driver-converted need, which beats day-type rows, and busy or quiet days fall back to the weekday. The register forecast is exponential smoothing with weather and event effects learned from the store's own history, and it reports holdout error honestly — but the weather data only arrives by hand. The easy-setup feature is plain statistics, not machine learning: median headcount per day type, patterns with at least five percent share, typical windows per person. One real trap: it derives each person's maximum consecutive days from their longest historical streak, so someone who once worked nine days in a row gets nine as their legal-feeling maximum. The diagnosis score weights are marked in the code as our own design. And one quiet measurement detail: coverage counts people on break as covering, because demand rows are presence rows, so a month can read fully covered while everyone is on break at once.

### What the audit got wrong, and what it got right

Three of the audit's critical findings are outdated or wrong. Skills are not merely checked after scheduling — skill gaps sit in the monthly objective at the highest weight. A labor-cost objective does exist, as a per-yen penalty over budget. And the rule-linkage complaint is half wrong: the monthly cap is linked, and consecutive days and rest interval are linked but with the mismatches above. Only the four-weeks-off rule is genuinely missing.

What it got right, and is still true: the daily rerun is destructive, there is no version history anywhere, there is no reactive solver, reports only count the shared department, departments are half-built, push notifications are never delivered, and breaks count as coverage.

## 2.4 Consolidation and missing features

### Decisions Trung and Duy need to make together

- **Departments.** Finish them — creation, solver scope, report scope — or cut to one implicit shared department. This is the single biggest shared-boundary call because it touches employee setup, demand, scheduling, and analytics at once.
- **The notification channel.** Pick one real delivery mechanism. Until then, publishing, vacancies, help shifts, and the notification setting all pretend. This decision also decides the fate of the app-login shim, the portal-path switch, and the pairing QR.
- **Vacancy and help consent.** One shared policy for when a shift may be written for a person without their explicit yes, and which eligibility checks apply to candidates.
- **Publication flow.** Round 3 made accidental publishing impossible. Whether a second person's sign-off is needed before staff see a month is a product decision.
- **One labor-cost formula.** The labor-cost screen counts premiums and transport; cross-store analysis and the payroll CSV do not. Pick one truth and derive the others from it.
- **In-app messaging versus LINE groups.** One decision covers both messaging features.
- **Rule linkage.** Align solver and checker on the consecutive-days default and the rest-interval switch, and decide whether the four-weeks-off rule becomes a hard solver constraint.

### Vendor-imitation residue to remove

The R-Shift app-login contract, the staff portal path switch, and the nightly maintenance window all exist only to mimic the vendor. Remove them once the notification decision is made, since tests and the simulator stand on them.

### Missing features worth adding

Nothing like these exists today, in order of importance:

- Real notification delivery — the top gap; everything else is refinement by comparison.
- Employee lifecycle on screen: add one person, edit, retire. Today it is CSV or nothing.
- Master-data editors for skills, tasks, leave types, pattern editing, and departments.
- Run history for the solver, so two auto-creates can be compared and a bad one can be undone.
- A non-destructive daily re-solve that respects painted slots the way the monthly solver respects locks.
- Reactive day-of tools: re-solve around a sudden absence instead of only broadcasting a vacancy.
- A live weather feed for the forecast, or honest repositioning as weather-adjusted history.
- Clock-in or a real attendance integration, with a discrepancy workflow.
- A never-submitted badge and a remind button on the request collection status.
- Holiday-aware demand, treating public holidays as a demand day type.
- Object-level permission tests for store scope — security work, not a feature, but it belongs on this list.
- Staff language stored on the account rather than the browser.
