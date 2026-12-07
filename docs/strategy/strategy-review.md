# Strategy review: Retail Workforce Optimization

> Status: working analysis, not a decision. It critiques the [original proposal](../proposal/労務管理を考える.md) and weighs a second critique produced with Gemini. The market facts and figures come from research done in the claude.ai Project session around Nov 30–Dec 1, 2026, and have not been re-checked here. Verify them before they go in front of customers or Haru-san.

## Summary

The core idea is sound. Labor is now one of the biggest cost pressures on supermarkets, and Datacom already sits inside customers with sales data (d3) and deli production plans (D-PLAN).

Two risks matter most:

1. **The roadmap contradicts the memo.** The memo says not to compete on automatic shift creation, then makes that Phase 1. The differentiated parts (sales-linked staffing, 人時粗利) only arrive in Phase 3.
2. **"Zombie SIer" is the likeliest failure.** A few loyal D-PLAN customers sign PoCs, each wants its own integrations and rules, and the team ends up in open-ended custom development (受託開発の沼) rather than building a product.

Whether to start with shifts or with an analytics overlay depends on one fact we don't have yet: what D-PLAN customers' 惣菜 departments use for shifts today (see [Next checks](#next-checks)).

## Key facts

- **D-PLAN covers デリカ (惣菜) only.** Datacom describes it as デリカ業務支援システム, covering production planning through ordering. The memo's 全店・全部門 vision reaches well past what D-PLAN can feed.
- **Profit leverage.** 2025 industry figures: gross margin about 26.5%, labor about 48% of gross profit (roughly 12.6% of sales), operating margin about 1.38%. Labor costs about 9× operating profit, so a 1% labor saving lifts operating profit by about 9%.
- **Labor is scarce, not surplus.** Minimum wage rose ¥56 to an average of ¥1,177 in 2026, after +¥66 the year before. Frame the product as "put scarce hours where they earn the most margin", not as cutting hours. Cutting part-timers' hours can also push them to quit.
- **年収の壁 is shifting toward an hours limit.** The income-tax threshold rose to ¥1.6M in 2025 and ¥1.78M in 2026. The ¥1.06M wage test for social insurance was scheduled to be abolished in October 2026. The 20-hours-per-week test and the ¥1.3M threshold remain. A scheduler can enforce a weekly-hours limit easily, and part-timers who cut hours in Nov–Dec cause a predictable year-end shortage.
- **Labor law reform is a dated buying trigger.** The proposed 労基法 changes would ban 14+ consecutive work days, require an 11-hour rest interval, and require legal holidays to be fixed in advance. The bill was held back in December 2025 and is now expected in 2027 or later.
- **Subsidy.** デジタル化・AI導入補助金2026 (formerly IT導入補助金) covers up to ¥4.5M in its standard track. That needs Datacom to be registered as an IT導入支援事業者.
- **Datacom may already sell attendance and payroll.** Its product list on IPROS includes 勤怠管理システム and 人事給与システム. If they are current, Phase 2 is partly an internal integration, and the memo's advice not to build attendance and payroll changes.

## Competitive landscape

Competitors validate demand. They are not a reason to stop.

| Player | What it does | Implication |
|---|---|---|
| R-Shift | Retail shift management, auto-generation, multi-store | Incumbent for shifts; integrate or overlay, don't fight head-on |
| ガルフCSM | Attendance, leave, alerts, auto-shifts, 人時売上 | Broad suite |
| CYTIS Shift for Retail (Panasonic) | Shifts from sales targets, production plans, customer forecasts, skills | Already uses production plans, so "sales-linked" alone isn't unique |
| sinops-WLMS WORK / LOG | Demand-forecast shifts and task schedules; LOG records task times on smartphones | Published 60% less shift-creation time and +4.5% 人時売上 |
| Summit × PKSHA | L.S.P. + AI automating task assignment | Large chains build or co-develop their own |
| NSSOL Delifit AI | 惣菜 sales planning, recipes, ingredient ordering | Competes directly with D-PLAN |
| Attendance/HR SaaS (KING OF TIME, ジョブカン, SmartHR) | Adding cheap shift features | Treat as data sources |
| Timee (spot work) | Large worker pool, reported 0.2% no-show rate | Hand off uncovered shifts to it rather than compete |

Knowing the production plan is not a moat by itself. Datacom's real advantages are the installed base and the fact that 惣菜 chiefs already work in D-PLAN every week. That is a distribution and workflow advantage, which is how many markets are won.

**Realistic first market:** regional chains of roughly 15–80 stores that already use d3 or D-PLAN. The largest chains tend to build their own or work with PKSHA, Hitachi and similar partners.

**Pricing precedent:** sinops runs a PoC where it covers extra markdown and waste losses caused by its automatic ordering, so buyers here accept risk-sharing pricing. Value-based framing: for a 30-store chain with about ¥15bn in sales, labor is roughly ¥1.5bn+, so a 1% saving is about ¥15M a year. That supports roughly ¥3–6M a year in fees.

## Assessment of the Gemini critique

**Right:**

- The zombie-SIer failure mode (above). This was the most useful point.
- D-PLAN only covers 惣菜.
- Sales-to-hours is coarse: ¥450k of sashimi and ¥450k of korokke take very different labor. Per-item standard times (LSP-level data) are needed.
- KPI gaming: if HQ uses the dashboard to punish stores, managers hide hours (off-the-clock work, hours moved to other departments).
- The roadmap contradiction and switching costs.
- The test question: will 3 D-PLAN customers pay for this before we build it?

**Overconfident or wrong:**

| Claim | Problem |
|---|---|
| "85% failure", "60–65% win", "90% dead in 12 months" | Invented percentages. Don't present them. |
| "4 MH over = ¥480k/month; 6 MH short = ¥1.2M lost gross profit" | Arithmetic is off. 4 MH × ~¥1,200 ≈ ¥4,800/day, about ¥144k/month even if daily. ¥1.2M exceeds the department's whole day of sales in the memo's example (¥450k). |
| 扶養の壁 "103/106/130" | Out of date (see Key facts). |
| Cross-store matching is fantasy | True for part-timers on the same day. Planned 応援 for full-timers is normal, and spot-work handoff covers the rest. Redesign, don't drop. |
| Shift solving is the hardest problem | Real but solved in practice: soft constraints, pair exclusions, infeasibility explanations. |
| "Dagger vs. tank" against sinops | sinops is ordering-led; D-PLAN sits in production planning, and chains often run several vendors. |
| Thin margins mean app-level prices | Half true; thin margins also make labor savings very valuable. |
| The ● marks are the author pre-ticking answers | More likely the requester's own selections in an AI-chat style option list. If so, leadership already chose full end-to-end scope (一気通貫) and reusing existing products. Unconfirmed; check. |

## Sanity check: would this logic kill a winner?

Yes, if applied blindly, including the earlier "reverse the roadmap" advice. Rippling started with payroll and Toast with POS. A commodity product can win when it becomes the system of record and a daily habit, backed by distribution. The memo's "win users and data with shifts first" is a legitimate strategy.

An analytics-first wedge has its own failure mode: dashboards nobody opens. HQ looks monthly, and renewal gets hard to justify. A shift app plus an employee app gets used every day.

So the starting point depends on what 惣菜 departments use today:

- **Excel or paper:** no switching cost. Build 惣菜-only shift generation inside D-PLAN, driven by the same weekly production plan. The chief plans production and staffing on one screen. This is still Phase 1, but scoped to one department and fed by D-PLAN from day one.
- **R-Shift or similar:** import their shifts and add the required-hours gap check on top (overlay).

## Fatal risks vs. solvable problems

| Risk | Fatal? | How to win anyway |
|---|---|---|
| D-PLAN customers won't pay for labor features (labor sits in HR's budget) | Potentially | Pre-sell a paid 2–3 store diagnostic (about 8 weeks, with comparison stores). Pitch profit leverage to whoever owns operating profit. |
| No per-item labor standards, and customers won't measure them | Potentially, for differentiation | Chiefs estimate minutes per recipe batch in D-PLAN; correct against attendance actuals. Rough is fine for V1. |
| Endless custom requests (zombie SIer) | Fatal unless handled early; an internal choice | Commit up front: one standard CSV/API import spec, no per-customer rule engines in year one. |
| Department-level hours data doesn't exist (応援 not recorded, only clock-in/out) | Blocks the KPIs | Audit one customer's data before promising any KPI. |
| Solver infeasibility, pair conflicts, labor-law complexity | Solvable | Constraint solver (e.g. OR-Tools CP-SAT) with soft constraints, plus LLM explanations of conflicts. |
| sinops, Delifit and other competitors | Solvable | Win on installed base and workflow; integrate rather than replace. |
| KPI gaming and pushback from chiefs or unions (UAゼンセン) | Solvable | Department and store-level KPIs for coaching, not individual ranking. Support the chief's judgment, don't override it. |
| Same-day cross-store matching rarely works | Solvable | Plan 応援 for full-timers; send uncovered shifts to spot-work platforms. |

## Product notes

- **Where an LLM helps:** entering constraints in plain language ("Tanaka-san can't work Friday evenings until March"), explaining results ("why is Tuesday over-staffed?"), drafting substitute requests. The solver stays the core.
- **Employee UX:** many 惣菜 staff are older part-timers or foreign workers. Multilingual, large text, very few taps.
- **Bundle with D-PLAN:** D-PLAN plus 惣菜 labor planning is easier to sell than a standalone product and reduces churn on both.
- **Team reality:** two people cannot build a four-phase suite. A narrow 惣菜 labor engine plus a dashboard is buildable.

## Next checks

1. **Internal:** is Datacom's attendance/payroll product current, and how many D-PLAN customers use it?
2. **Customers:** interview 5–8 D-PLAN or d3 customers. How is 惣菜 scheduling done today (Excel or a tool)? Who owns the labor budget? Would they pay for a 2–3 store diagnostic?
3. **Data:** audit one customer's data. Can we get labor hours by department and by hour?
4. **Decision for Haru-san:** based on 1–3, choose between 惣菜 shifts inside D-PLAN and an overlay on an existing shift tool.

## Sources

Cited in the original session; URLs were not carried over.

- IPROS: データコム product list (D-PLAN, d3, 勤怠管理, 人事給与)
- CREX: スーパー年次統計2025 profit structure
- JILPT: 2026年度 最低賃金改定
- Money Forward: 労基法改正の検討状況（法案提出見送り）; 106万円の壁 abolition and 20h rule; 160万→178万円の壁
- Panasonic: 14日連続勤務禁止・勤務間インターバル
- IT Leaders: ハローデイ 人時生産性8.4%向上; トライアル 264店舗にAI発注
- Impress: NSSOL Delifit AI
- PR TIMES: sinops-WLMS service lineup
- DIME: sinops 自動納品 PoC
- Nikkei BP: タイミー 導入事業者数・ワーカー数
- Chusho METI: Timee no-show rate
- J-Net21: デジタル化・AI導入補助金2026
- AI Revolution: スーパーのAI活用事例とベンダー
