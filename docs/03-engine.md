# Optimization and forecasting engine

All server-side. No engine code, model or parameter reaches any client (the APK and the marketing site were checked). What follows are vendor descriptions, CONFIRMED as statements, with the internals UNKNOWN.

## Four engine functions

| Function | Input | Output | Method (vendor wording) | Source |
| --- | --- | --- | --- | --- |
| 月間シフト自動作成 | Requests, shift-pattern master, 勤務可能シフト priorities, required person-hours per 15-min slot, per-employee work rules (hours range, monthly days off, max consecutive days), staff pairings, labor rules | Who works which pattern on which day | 数理最適化 ("AI技法"), "fastest 1 min" | `product.php`, brochure p.4–7, `hstory` 2018 |
| 日別シフト自動割当 | Monthly shift, task master, 担当作業 priority (◎○△blank×), skills, equipment caps, required headcount per task per slot | Who does which task / register in each time band | 数理最適化 | `prtimes 130` |
| レジ自動開設 (POS) | Hourly POS sales and item counts, sales forecast | Registers needed per hour → person-hours → lane assignment | Forecast + rule; lane assignment through the daily engine | `prtimes 111, 162` |
| AIかんたん設定 | Uploaded past shifts (reference period) | Required headcount per store × time band, standard shift patterns, per-employee working days / weekdays / time bands | "統計学などの数理技術" (statistics, not ML training) | `prtimes 142`, screen `142_1` |

### Daily task assignment, formulation as published (`prtimes 130`, figures `130_1–130_4`)

- **Decision**: employee × time band → task. Bands are shown as 2-hour columns in the diagram; the timeline grid uses 15-min cells.
- **Objectives**, combined in an unstated way (weights UNKNOWN):
  1. Meet required staffing (必要人員を満たす).
  2. Fill high-priority tasks first (優先度の高い作業から埋める).
  3. Reduce imbalance across staff (作業の偏りを減らす).
- **Constraints**:
  - skill required for the task;
  - only inside the employee's working hours;
  - equipment caps (設備上限, e.g. number of registers);
  - maximum continuous time on one task (連続作業時間の上限);
  - "など" (others).
- **Quality KPIs** reported: 必要人員の充足度 (fill), 優先度 (priority), 分散度 (spread).
- **2026-05 rewrite**: average −30 %, maximum −90 %+; example 120 s → 36 s, with quality equal to the old algorithm. The vendor frames it as an algorithm rewrite, not hardware.
- **Operational behavior**: registers rotate hourly to spread load (`prtimes 111`). Breaks are placed automatically (2016 video, 休憩設定 rules: mid-shift, avoid peak).

### Monthly roster

From the brochure and the BrainPad case:

- **Objective**: minimize surplus staff while honoring peak/off-peak periods, requests, weekdays and labor conditions.
- **Soft goals**: "休み希望が最大限に考慮される" (requests maximally honored), "過去のシフトを基に平等なシフト" (fairness relative to history).
- **User-visible artifact**: staff complain that without consecutive-day requests the roster alternates work/off/work/off (Play review 2026-07-13). This suggests there is no default soft constraint for clustering days off. INFERRED.

### Forecasting lineage

- **2014**: R-Customer forecasts visitor counts from weather forecast data.
- **2015**: R-RegiPlan derives the register plan from that forecast.
- **2016**: both folded into R-Shift.

PPIH compares the predicted register hours with actual openings and POS data after the fact, and a dedicated team follows up with the stores that deviate (`prtimes 162`).

### シフト診断 (shift diagnosis)

Gives each store's monthly shift a score out of 100 and computes 人時生産性 (person-hour productivity), quantifying ムリ・ムラ・ムダ (overload, unevenness, waste). The formula is UNKNOWN.

### Reuse

The same optimization stack generates annual event calendars (Excel in, cloud solve, Excel out) and cinema screening plans. `prtimes 118, 119`

## Stack signals

- Data-scientist role: "数理モデルの考案、試作" (design and prototype mathematical models), then design and development.
- Company languages: PHP, Python, JS/TS, Swift and Kotlin; Python frameworks Django, Flask and FastAPI.

INFERRED (medium): the engine is Python-side, using a MIP/CP solver or a custom heuristic. No solver name has been published, and "世界最高速" (world's fastest, 2018) suggests a proprietary heuristic or decomposition rather than a stock solver. UNKNOWN.

## Rebuild stance

- The problem class and the published objectives and constraints map directly onto CP-SAT or a MIP model:
  - monthly model: employee × day × pattern booleans;
  - daily model: employee × 15-min slot × task booleans with contiguity and max-run constraints.
- Parity with R-Shift's actual outputs cannot be measured: no public instance or output pair exists, the weights are unknown, and 300+ customizations alter rules per tenant.
