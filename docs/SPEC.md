# R-Shift — clean-room specification (Goal C)

R-Shift is a clean-room retail shift-optimization SaaS. It reproduces R-Shift's **observable** behavior and contracts as documented in `docs/01–04`. Every rule is tagged by where it comes from:

- `[E-xx]`: evidence ledger entry (vendor-observed behavior).
- `[D]`: our own design choice, used where the vendor's behavior is UNKNOWN.

No vendor code, assets, logos or trademarks are used. Brand: **R-Shift** (組 = crew). Teal palette, original SVG mark.

## 1. Planes

| Plane | Implementation | Source |
| --- | --- | --- |
| Edge / tenancy | Host-based tenant resolution in middleware | E-01, E-02 |
| Server-rendered app | FastAPI + Jinja2 HTML (the vendor app is server-rendered PHP) | E-06, E-14 |
| Staff portal | Mobile HTML under `/staffpage/` and `/staffpage_app/` | E-06, E-16 |
| App contract | `/frontparts/login_check.php`, `/forgot.php`, session markers | E-14, E-15 |
| Manager / HQ UI | Desktop HTML pages with an icon-rail shell | E-19, `02-manager-plane.md` |
| Engine | OR-Tools CP-SAT (monthly roster, daily assignment), statistics (easy setup), forecast (registers) | E-08, E-09, E-20 |
| Persistence | SQLite, one file per deployment, every row keyed by `tenant_id` | [D] |
| Push | Outbox table holding FCM-shaped payloads `{title, body, sound, data.url}` | `01-staff-app.md` §Push |

## 2. Tenancy and edge `[E-01, E-02, E-07]`

- The tenant is the first DNS label of `Host`: `<tenant>.<BASE_DOMAIN>`. Default `BASE_DOMAIN=localhost`, so `demo.localhost:8710` resolves.
- Unknown tenant or bare base host → `403`, body `Access Denied: Invalid Tenant`, header `x-cache: LambdaGeneratedResponse`. No app HTML is served.
- **Maintenance window** per tenant (`maint_enabled`, default 02:00–04:00, tenant timezone `Asia/Tokyo`).
  - Inside the window every tenant route returns `503` with a maintenance page.
  - `login_check.php` instead returns JSON `result_code "9"` [D: vendor code unknown].
  - A clock override (`RSHIFT_NOW`) exists for tests.
- **IP allow-list** per tenant (optional CIDR list). A browser request from outside the list gets `403` with 「この端末からはアクセス出来ません」. Sessions created by the app login (`is_app=1`) are exempt [E-07 vendor reply].

## 3. App and browser login contract `[E-14, E-15]`

| Step | Request | Response |
| --- | --- | --- |
| 1 | `GET /frontparts/login_check.php?mode=get_transactionid` | `200 application/json` `{"transactionid": "<32 hex>"}`. Single use, 300 s TTL [D] |
| 2 | `POST /frontparts/login_check.php` form `transactionid, mode=login_app, login_id, login_pass, os, device_token, varsion, version, build` | `{"result_code":"0","result_message":"..."}` on success. On success the server records the device token (os, version, build) and re-arms the same `transactionid` as a one-time **page ticket** (60 s) |
| 3 | `GET /staffpage/?transactionid=<tid>&is_app=1` (or `/staffpage_app/` for portal tenants) | Consumes the ticket, sets an HttpOnly session cookie, 302 to the staff home |

Failure codes [D]: `1` invalid or expired transaction, `2` bad credentials, `3` account locked or not staff, `9` maintenance.

- `mode=login` (browser form) logs in with the same credential check and redirects to the role home (staff → staff portal, creator/HQ → manager HOME).
- A session idles out after 30 min [D]. An expired session on a staff page redirects to `<portal>?relogin=1`; the app catches that marker and auto-relogs in [E-15].
- A tampered or foreign-tenant ticket, or a page reached without a session in an app context, renders a page containing 「不正なページ」, which makes the shell kill the WebView [E-15].
- `native://logout` is the logout link in the staff menu. `tel:` links point to the store phone.
- `/forgot.php` tells the user their shift creator resets passwords [E-07 vendor reply]. The manager screen can reset a staff member's password.
- Portal selection [E-16]: a tenant flag `staff_portal = staffpage | staffpage_app`. The app derives the path from the host (`shifucon` / `sc-beta` → `staffpage_app/`). Our server serves both paths; requesting the other one redirects to the configured one.
- Tenant pairing QR [E-15]: the manager page renders a QR of JSON `{"name": "<tenant name>", "url": "https://<tenant>.<BASE_DOMAIN>/"}`.

## 4. Domain model `[E-17, E-18, E-19]`

- **Org**: four levels, `block → area → subarea → store` (`org_unit.level` 1..4). A store has departments; 共通 always exists.
- **Employee**:
  - home store and department; employment type (正社員 / パート / アルバイト / 派遣);
  - position, hourly wage, birthdate (minor-labor rules);
  - work rules: monthly min/max hours, monthly days off, max consecutive days, workable window;
  - weekday request defaults;
  - **兼任店舗** list.
- **兼務レベル** is recomputed whenever the org changes, from the lowest common ancestor of the home store and each 兼任 store [E-17]:
  - 0 = none;
  - 1 = same subarea;
  - 2 = same area;
  - 3 = same block;
  - 4 = cross-block.

  The level gates which managers see the person (a manager's scope must contain the LCA) [D].
- **Shift pattern**: code, name, start and end in minutes (may exceed 1440, up to 30:00), break minutes. Display codes such as 早番 / 遅番 [E-19].
- **Priority symbols** for employee×task (担当作業) and employee×pattern (勤務可能シフト): `◎ ○ △ (blank) ×` [E-18].
  - Weights [D]: ◎ 0, ○ 2, △ 6.
  - blank = never auto-assigned (manual allowed); × = never.
- **Skills** [E-19]: categories → skills → levels (1..5). Separate from priority; a task may require skill ≥ level.
- **Holiday types**: 公休, 有給, 希望休, 特別休暇 (and more per tenant).
- **Required person-hours** [E-19]: per store × department × day type (`mon..sun`, `event`) as a set of *rows* (start, end). Headcount per 15-min slot = number of rows covering that slot (the 必要人時タイムライン model). Per-task requirements for the daily plan use the same structure, keyed by task.
- **Event days** per store/date switch the day type to `event`.

## 5. Monthly roster engine (月間シフト自動作成) `[E-08]`

Inputs:
- store, month;
- employees (home + 兼任 + help), allowed patterns with priority;
- requests (希望/休み希望), locked cells (manual or already confirmed);
- required headcount per 15-min slot;
- work rules; NG pairs and must-pair pairs (従業員同士の組合せ).

CP-SAT model [D, formulated from the published objective classes]:

- **Variables**: `x[e,d,p] ∈ {0,1}`.
- **Hard constraints**:
  - ≤ 1 pattern per employee per day;
  - × and blank patterns excluded;
  - requested off → 0;
  - locked cells fixed;
  - max consecutive workdays;
  - monthly hours ≤ max;
  - ≥ 11 h rest between shifts on consecutive days (勤務間インターバル, can be disabled);
  - NG pairs not on the same day;
  - employees already shifted in another store that day are excluded.
- **Soft terms** (weights in brackets):
  - shortage per slot (100) and surplus per slot (8, the vendor's "minimize surplus");
  - priority penalty;
  - request-time mismatch (30 if the requested time band is not honored);
  - days-off target deviation (20/day);
  - monthly-hours under minimum (2/h);
  - fairness (sum |hours − target| / 4);
  - must-pair broken (15).
- **Limits**: 10 s by default, multi-worker.
- **Output**: `shift` rows with `source=auto`, plus KPIs (fill rate, surplus person-hours, request satisfaction).

## 6. Daily task assignment (日別シフト自動割当) `[E-08, E-09]`

- **Inputs**: the day's shifts in a store and department, tasks, per-task required headcount per slot, employee×task priority, skills, equipment caps (e.g. register count), max continuous minutes per task.
- **Breaks** (automatic, Labor Standards Act art. 34) [D]:
  - shift > 6 h → 45 min; > 8 h → 60 min.
  - Placement mode per store: `middle` (closest to the shift midpoint) or `avoid_peak` (minimize overlap with the top-quartile requirement slots).
- **Variables**: `y[e,s,t]`. Exactly one of (tasks ∪ idle) per working slot; none on break slots.
- **Hard constraints**:
  - priority not blank/×;
  - skill requirement;
  - Σ_e y[e,s,t] ≤ cap_t;
  - for each window of `maxrun_t + 1` slots, Σ ≤ maxrun_t. Registers default to 60 min, which gives the **hourly rotation** [E-09].
- **Objective** (lexicographic weights):
  1. shortage weighted by task priority rank: 1000·rank_w (the vendor's "fill high-priority tasks first");
  2. idle while there is shortage elsewhere;
  3. △ use penalty;
  4. switches (fragmentation);
  5. spread: the max−min of register minutes across staff (分散度).
- **KPIs**: 必要人員充足度 (fill), priority-weighted fill, 分散度 (std of per-task minutes across staff).

## 7. AIかんたん設定 (statistical easy setup) `[E-20]`

Input: shifts in the reference period (existing data or an uploaded CSV/Excel).

| Output | Rule [D] |
| --- | --- |
| Required headcount | Per day type per 15-min slot, the median over matching days of on-duty headcount, converted to the row model |
| Shift patterns | Shift (start, end) pairs with share ≥ 5 % of shifts become patterns |
| Per-employee work window | 10th–90th percentile of start/end |
| Per-employee usual weekdays | Weekdays worked ≥ 50 % of weeks |
| Per-employee monthly days off | Median |
| Per-employee max consecutive days | Observed maximum |
| Per-employee monthly hours | Min/max |

- Each run records 店舗 / 部門 / 参照シフト期間 / 実行日時 and a result checklist, plus 実行履歴 [E-19 `142_1`].

## 8. Register forecast (レジ自動開設) `[E-09]`

- **Input**: hourly POS rows (store, date, hour, sales, items, customers), imported as CSV.
- **Forecast** [D]: per weekday×hour, an exponentially weighted mean over the last 8 same-weekday weeks (α = 0.3), times an event-day uplift learned from past event days and the causal factors of §12.4 (weather code, temperature band).
- **Lanes per hour** = clamp(ceil(items / throughput), 1, register_count). Throughput defaults to 450 items/lane/h.
- The forecast writes the register task's requirement rows for the target dates. Accuracy is reported as MAPE on a hold-out week.
- Plan vs actual: actual lane openings (attendance or assignment) are compared with the forecast per store [E-16 PPIH practice].

## 9. Labor rules (労基ルール) and warnings

Default rule set [D, Japanese Labor Standards Act]. All rules are configurable per tenant.

| Code | Rule |
| --- | --- |
| R01 | Daily > 8 h |
| R02 | Weekly > 40 h |
| R03 | Consecutive workdays > the employee's max (default 6) |
| R04 | Fewer than 4 days off in any 28-day window |
| R05 | Rest interval < 11 h |
| R06 | Minor (< 18) working 22:00–05:00 |
| R07 | Monthly hours > contract max |
| R08 | Shift > 6 h without the required break |

- Violations show a ⚠ mark on the grid cell and a per-employee tooltip [E-19 / `product.php`].
- The HQ rollup lists violation counts per store and month across the org.

## 10. Staff portal behavior `[E-07, 01-staff-app.md]`

- **Landing**: web sign-in opens staff home, where the request card links to next month's form. The native app ticket opens that form during the request period and home otherwise.
- **Request screen**:
  - Each day is prefilled from the creator-set weekday defaults (e.g. Mon 9:00–17:00, Tue off).
  - Times may run past 24:00.
  - 「申請する」 saves and overwrites the whole period's request.
  - There is **no draft save** (vendor parity).
  - Leaving the page loses edits.
- **Layout**: a two-column list that flows down the first column, then the second (CSS columns), not a 7-day grid (vendor parity).
- **Visibility of others' requests**: the tenant flag `hide_others_requests` hides co-workers' requests until the month is confirmed.
- **Shift view**: staff see only **confirmed** months. A change to a confirmed shift queues a push ("シフトが変更されました"), without saying what changed (vendor parity).
- **Daily work schedule**: the staff member's own task timeline for a date.
- **Messages and notices**: list and read; send to the store.
- **Vacancy calls**: list open calls and respond 応募. The manager picks a responder, which creates the shift and confirms it.
- **Password change**: allowed for staff. The creator can reset.
- **Notification setting** on/off (`NotificationSettingActivity` analogue).

## 11. Manager / HQ screens `[E-19]`

All screens sit inside the shell.

**Shell**: left icon rail (HOME, お気に入り, 月間シフト, 日別シフト, 設定, マスタ, ファイル入出力, ヘルプ/兼任, 分析, 検索); top bar with logo, 「お困りの時はこちら」, user menu; global store/department context switched on HOME.

1. **HOME**:
   - store/department selector;
   - status cards: request period, unconfirmed month, warnings, open vacancies, unread messages;
   - menu tiles.
2. **月間シフト表**:
   - Employees × days, ◀▶ month.
   - Cells show pattern code or time range, or holiday type.
   - Header rows show day-of-week colors, the 過不足 row (assigned − required person-hours per day), and event-day marks.
   - Rows show monthly hours, days off and ⚠ count.
   - The ⓘ popover shows leave days per holiday type (this month / fiscal year).
   - Cell editor: pattern, custom time, holiday, clear.
   - Toolbar: シフト自動作成, 確定 / 確定解除, 欠員募集, 連絡事項, 人員配置チェック, 出力 (Excel/CSV).
   - Requests overlay toggle. 兼任 and help rows are labeled with their home store.
3. **人員配置チェック** (modal):
   - Skill category filter, skill name search, toggles 充足率 / 人数.
   - Matrix of skill × day with 月平均; color bands ~50 / 50–79 / 80–89 / 90–99 / 100~.
   - Day drill-down: hourly rows with fill %, `n/m人` and 全体出勤人数; side cards 平均充足率 / 平均人数 / 要注意.
4. **日別シフト表**:
   - Views 従業員別 / レジ別; 15-min columns across store hours; task colors; breaks.
   - 自動割当 button; KPI strip.
   - Drag-paint to reassign a range to the selected task, and drag a break block to move it.
5. **必要人時の定義 (タイムライン)**:
   - Tabs 曜日 / イベント日; day buttons 月…日; store/department.
   - Rows of time bands plus the headcount row; 人時計; 行数変更; 「表示中の設定を他の日にコピー」.
   - Per-task mode for the daily requirements.
6. **作業別人時管理表 (月間データ)**:
   - Filters 年度 / ブロック / エリア / サブエリア / 店舗 / 部門; display items 必要 / 割当 / 未割当.
   - Columns 店舗, 部門, 作業分類, 作業名, 人時, 合計, 4月…3月, plus 合計 rows. お気に入り, 各種出力.
7. **AIかんたん設定**: execute panel (店舗, 部門, 参照シフト期間, 実行履歴, 実行) and result checklist.
8. **Masters**:
   - employees (detail tabs 基本情報 / 勤務条件 / 担当作業 / 勤務可能シフト / スキル with radar / 兼任店舗 / 曜日別初期値);
   - patterns, tasks, skills, holiday types, labor rules, org tree, stores and departments, event days, NG/must pairs.
9. **ファイル入出力**:
   - Uploads: employees (HR link), store master, company org, 担当作業, 勤務可能シフト, past shifts, POS hourly, attendance actuals.
   - Downloads: monthly shift (Excel/CSV), settings, payroll CSV with a configurable column map and rounding (1/5/15/30 min).
10. **欠員募集**: create a call (date, time, task, message) → push to every store staff member with notifications on → responses → 採用 (assign).
11. **メッセージ**: HQ → stores (scope by org unit), store → staff; read receipts.
12. **店舗間ヘルプ**: search employees from other stores (same area first) who are free on a date → add a help shift.
13. **シフト診断**: a 100-point score per store and month [D]:
    - coverage fit 40;
    - surplus waste 20;
    - request fulfillment 15;
    - labor compliance 15;
    - fairness 10.

    Also 人時生産性 = POS sales / scheduled person-hours. HQ ranking table.
14. **分析**: cross-store comparison (person-hours, labor cost from wages, productivity, fill rate, warnings).
15. **労基ルール rollup** (HQ).
16. **QR 接続設定**: the pairing QR for the staff app.
17. **予実 (plan vs actual)**: attendance CSV actuals against the plan per employee and day.

## 12. Industry settings, forecast and 予実 `[WB index (pre-2024), prtimes 162]`

Source: the 業種別シフト作成のポイント block, the 追加オプション block and the FAQ of the vendor's pre-2024 homepage (Wayback), plus PR TIMES 162 (PPIH).
The vendor states each feature in one sentence; every rule, weight and formula below is ours `[D]`.

### 12.1 Monthly engine (`engine/monthly.py`)

| Setting | Data | Rule |
| --- | --- | --- |
| 資格者を常時必須 (drugstores) | `skill_requirement.always = 1` | For every opening slot of every day, staff on shift with the skill at ≥ `min_level` ≥ `headcount`. Soft at weight 300 per slot (3 × shortage), so the solve never fails; the KPI `skill_gap_slots` reports any gap. Rows with `always = 0` stay check-only (人員配置チェック). |
| レッスンプログラム (fitness) | `task.lesson = 1` | Monthly: over each slot where the lesson task needs staff, at least that many people who may do the task (priority ◎○△ and the task's skill) are on shift; weight 300. Daily: the lesson's shortage weight is × 10, so it is filled before any other task. |
| パワーバランス (fashion) | `org_unit.power_min`, `employee.power` (0–5) | In every slot that needs staff, Σ power of staff on shift ≥ `power_min`; shortfall weight 20 per unit. |
| 「遅番」均等 + 過去のシフトを基に平等 | `shift_pattern.balance = 1` | Two burdens: flagged patterns, and weekend days worked. Share = (count in the last 3 months + count this month) ÷ (days worked in the last 3 months + days available this month), scaled to integers. The solve minimises the spread (max − min) × 40 plus each person's distance from the average. |
| 当直・夜勤明け (airports) | `shift_pattern.ake = 1` | Hard: no work the day after a flagged pattern, including one on the last day of the previous month. That day is written with 休日種別 「明」 (created on first use, kind `ake`). |
| 24時間シフト (hotels) | store open 0:00, close ≥ 24:00 | The part of a shift after 24:00 also covers the next business day's slots 0:00–(end − 24:00), in the model and in the KPIs. |
| ピークタイム設定 (restaurants) | `peak_band` | Shortage inside a set peak costs double. |
| 人件費予算 (option) | `labor_budget(store, month)` | Planned cost = Σ shift cost (§12.3) + transport. Cost above the budget is penalised at 1 per yen, below the shortage weight, so the budget trims surplus first. |

### 12.2 Daily engine (`engine/daily.py`)

| Setting | Data | Rule |
| --- | --- | --- |
| 作業間インターバル (home centers) | `task_interval(task_a, task_b)` | Hard: for each employee and slot, never `a` at s and `b` at s + 1, or the reverse. |
| 従業員グループ化 (specialty retail) | `employee.grp` | Within a group: overlap of breaks penalised at 400 per extra person; hard, never all present members on break at once. |
| ピークタイム設定 | `peak_band` | When set, it replaces the inferred peak (top quartile of need) in `avoid_peak` break placement. |

### 12.3 Need resolution (`domain.required_counts_for_date`)

Order: rows pinned to the date (register plan, manual edits) → driver mode → day type.

- **Driver modes** (`org_unit.need_mode` = `budget` 売上予算 / `calls` 呼量 / `bookings` 宿泊予約数). `driver_rule` rows hold (threshold, task or store total, time band, headcount). For each task, the band with the largest threshold not above the day's `driver_value` applies. The store total uses rows without a task, or else the sum of every task's rows. A day without a value falls back to the day type.
- **特殊日**: `event_day.kind` ∈ `event` / `busy` (繁忙日) / `quiet` (閑散日) is the day type. A 繁忙日 or 閑散日 without rows of its own uses the weekday's rows.

### 12.4 Forecast with causal data (`engine/forecast.py`)

- `causal_factors`: the store's own history before the target date. Each day's items are divided by the mean of its weekday (event days excluded). A weather-code factor is the mean ratio of its days, shrunk toward 1 by k ÷ (k + 3). A temperature-band factor (≤ 5 °C cold, ≥ 30 °C hot, mild as reference) is fitted on the residual.
- `forecast_day`: history is divided by each day's causal factor, smoothed per (weekday, hour) with α = 0.3 over 8 weeks, then multiplied by the target day's factor and the event uplift. The output is items, sales and customers per hour, so a visitor forecast sits next to the register plan.
- Weather comes from `weather(store, date, code, temp_max, precip, is_forecast)`, entered on 客数予測 or imported (`weather` CSV). The vendor's weather feed is UNKNOWN, and no external API is called.

### 12.5 予実 and analysis (`engine/variance.py`)

- **レジ予実**: predicted lanes per hour come from the applied register plan for the date, or else a forecast made from history before that week. Actual lanes come from `register_actual` (CSV `register_actual`). Deviation % = (actual − predicted) ÷ predicted lane-hours. Stores above the threshold (default 10 %) are 要フォロー. The hourly profile is shown for the current store.
- **導入前後**: two periods, compared on lane-hours per day, items per lane-hour and the hourly profile.
- **不足分析**: max(0, need − coverage) per slot, summed to weekday × hour. By task × hour on days that have a task assignment.
- **作業の予実**: planned task minutes (`assignment`) vs logged minutes (`task_actual`, CSV `task_actual`).
- **人件費**: wage × work hours, + 25 % for minutes between 22:00 and 29:00, + 25 % beyond 8 h of work per day, + transport per worked day. The month total is compared with `labor_budget`, and each day with the budget ÷ days.

### 12.6 Screens

業種別設定 `/mgr/engine` (store, skills, tasks, patterns, people, special days), 客数予測 `/mgr/forecast`, 売上予算・呼量・予約数 `/mgr/drivers`, レジ予実 `/mgr/register-variance`, 不足分析 `/mgr/shortage`, 人件費 `/mgr/labor-cost`, 標準作業モデル `/mgr/models` (HQ creates from a store; a store applies, tasks matched by name), task 予実 on `/mgr/actual`.

Other additions:
- the store / 部門 (案件) switcher in the top bar of every manager page;
- the 初期設定チュートリアル on HOME, whose steps are done when their data exists;
- 繁忙日 / 閑散日 tabs on 必要人時;
- the 繁忙 / 閑散 marks in the monthly header.

## 13. Out of scope

AI chat (LLM), R-Kintai / R-Board / R-Labor, SAML SSO (unknown for R-Shift), the native mobile shells (the contract is verified by a simulator that replays the APK's exact sequence), real FCM delivery, email delivery, and the vendor's private 760 settings.
