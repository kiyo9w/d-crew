# Manager / HQ web plane

Sources: `product.php` (17 named features), the brochure `R-Shift_introduction.pdf` (16 pp., 2024-02 pricing), 47 R-Shift PR TIMES releases, the 2016 YouTube intro (`W5zIBJ4D2dM`), `client_spec.php` and the FAQ on `index.html`. UI evidence: `evidence/public-recon/2026-12-04/manager-ui-screens-prtimes.jpg` (8 release images) and `youtube-2016-intro-sheet{1,2}.jpg`.

All facts below are vendor statements or vendor-published screenshots: CONFIRMED (public, static). Nothing was observed live.

## Roles

From brochure p.6:

| Role | Capabilities |
| --- | --- |
| Staff (スタッフ) | Submit requests in the app, view the shift in the app, push notifications, send messages |
| Shift creator (シフト作成者, store manager) | Auto-create (fastest 1 min), skill registration, break settings, vacancy broadcast, cross-store help |
| HQ (本部) | Multi-store management, system integrations, labor-law rule settings, broadcast to stores |

## Organization model

- **Four-level hierarchy**: ブロック (block) → エリア (area) → サブエリア (sub-area) → 店舗 (store), with 部門 (department) inside each store. `prtimes 147`; the filters in the 作業別人時管理表 screen (`103_1`) show 年度 / ブロック / エリア / サブエリア / 店舗 / 部門.
- **兼務 (multi-store assignment)**: a staff member has one 本務 (home) store and any number of 兼任店舗 (secondary stores). An internal 兼務レベル value records which hierarchy level the assignment crosses (same area or cross-area, etc.) and drives permission scope and display range. It is recalculated whenever the org tree changes (store registration screen, org settings screen, store-master bulk upload, company-org bulk upload). The shift appears in both stores' monthly grids. After a transfer, the old 兼務 cells are greyed out. `prtimes 147`
- **Fiscal year starts in April**: 作業別人時管理表 columns run 4月…3月.
- The average customer has **172 stores**. `prtimes 103`

## Master data

| Master | Values / shape | Source |
| --- | --- | --- |
| 担当作業 (assignable tasks per employee) | Priority symbol per employee×task: ◎ high, ○ medium, △ low, blank = excluded from auto-assign, × = never | `prtimes 158` |
| 勤務可能シフト (assignable shift patterns per employee) | Same five-symbol scale per employee×pattern | `prtimes 158` |
| Bulk upload of both (customization) | CSV or Excel, employee×task / employee×pattern rows with the priority, imported by HQ | `prtimes 158` |
| スキル (skills, 2026-06) | Separate from priority: a free-form skill master with levels per employee (e.g. レジ上級者, 新人指導可, 閉店業務可, クレーム一次対応可), grouped by スキル分類 (e.g. ビジネス変革 / パーソナル…) | `prtimes 131`, screens `131_1-3` |
| 休日種別 (holiday types) | Master of leave kinds: 公休, 有給, 希望休, special leave (dozens per company) | `prtimes 159` |
| Shift patterns | Named time ranges, e.g. `7:00〜20:00 13h`, `9:00〜18:00 9h`, `11:00〜14:30 3.5h`, plus codes such as 早番 / 遅番 / 公 | screen `142_2`, `131_2` |
| 必要人時 (required person-hours) | Per store × department × weekday or event day, at 15-minute granularity | screen `142_2` |
| Break rules | e.g. "break at the middle of the shift", "avoid peak hours" | `product.php` |
| 労基ルール (labor rules) | Rule set; violations show as warning marks on the grid; HQ sees a compliance rollup across stores | `product.php` |

## Screens with confirmed layout

### App shell (new UI, 2024-02 renewal; `131_2`)

- A left icon rail with about 10 icons (home, favorites★, two calendars, two settings, folder, transfer ⇄, chart, search) and an expand chevron.
- The top bar has the R-Shift logo, a 「お困りの時はこちら」 help link, and icons for chat/AI, video and manual.
- The monthly-grid page header shows 「月間シフト表 2026/07/01(水)〜07/31(金)」 with ◀▶ period buttons. The right-side actions include 欠員募集 (vacancy) and 連絡事項 (notices).
- Report pages have お気に入り (favorite) and 各種出力 (export) icons at the top right and a 「メニューに戻る」 button.
- The store and department context is global: "switch the target store/department from the HOME screen" (`142_1`).
- Brand color is teal (#16a0a8-ish). Font looks like Noto Sans JP. Screens target Chrome or Edge on Windows 10/11; Mac is "unverified" (`client_spec.php`).

### 月間シフト表 (monthly grid)

- Rows are employees and columns are days. Cells show a shift code or time range (`9:00 18:00`, 早番, 遅番, 公).
- The 2016 video shows per-day 過不足 (over/under) rows at the top and a red-highlighted shortage day. Auto-create runs from a 「シフト自動作成」 button.
- A customization (`159_0`) adds an ⓘ icon beside the employee name; hovering shows a popover with leave days per holiday type for this month and year-to-date.

### 人員配置チェック (staffing-by-skill check, 2026-06; `131_2`, `131_3`)

A modal over the monthly grid.

- **Filters**: スキル分類 (dropdown), スキル名 (search), and 表示項目 checkboxes 充足率 (fill rate) and 人数 (headcount).
- **Matrix**: rows are skill category × skill name, with a 月平均 (monthly average) column; columns are days. Each day header shows `0/0人 64/64人時 平均…`.
- **Color bands**: ~50, 50–79, 80–89, 90–99, 100~ (red → orange → light orange → light blue → blue).
- **Drill-down** to one day and skill: hourly rows, e.g. `12:00〜13:00 55% 6/11人`, with 全体出勤人数 (total on duty). Side cards show 平均充足率, 平均人数 and 要注意 (warnings count).

### 必要人時の定義 (タイムライン) (`142_2`)

- **Tabs**: 曜日 (weekday) | イベント日 (event day). Selectors for store and department, and day buttons 月…日.
- **Controls**: 行数変更 (row count), a 人時計 (total) readout such as `52.5`, and 「表示中の設定を他の日にコピー」 (copy to other days).
- **Grid**: rows are shift patterns with hours; columns run 7時–23時, four 15-minute cells per hour. The top row holds the 必要人数 (required headcount) per slot.

### 作業別人時管理表 (月間データ) (`103_1`)

- Part of the 人時管理 option.
- **Filters**: 年度, ブロック, エリア, サブエリア, 店舗, 部門. 表示項目: 必要人時, 割当人時, 未割当人時, with 「選択した内容に切り替える」.
- **Columns**: 店舗, 部門, 作業分類, 作業名, 人時, 合計, 4月…3月. Each task has three rows (必要 / 割当 / 未割当) plus 合計 rows. A chart icon on each row opens a graph.
- A 2026-03 SQL rewrite made it up to 20× faster (−95 %).

### AIかんたん設定 (`142_1`)

- **Execute panel**: 店舗, 部門, 参照シフト期間 (reference period, e.g. 2025/12/01〜2026/05/31), and buttons 実行履歴 (history) and 実行 (run).
- **Result panel**: 「AIかんたん設定が実行されました (実行日時…)」 followed by a checklist.
  - 従業員の働き方に関する設定: each employee's workable hours, shift patterns, monthly days off and max consecutive workdays.
  - 店舗のシフト作成に関連する設定: per-weekday required person-hours and frequently used shift patterns.

### 日別シフト表 / ワークスケジュール (daily task timeline)

- Rows are employees and columns are time bands; each cell is colored by task (レジ, 品出し, 清掃, 休憩).
- The 2016 video shows two views: 従業員別 (by employee) and レジ別 (by register lane).
- Interactions:
  - drag and drop to adjust;
  - automatic break placement;
  - side-by-side comparison of the two views (相互連携);
  - 2人制 (two-person) instructions per lane.
- Registers rotate staff **every hour** to spread load (天満屋ストア, `prtimes 111`).

## Feature inventory (official, `product.php`)

| # | Feature | Notes |
| --- | --- | --- |
| 1 | 月間シフト自動作成 | Considers work hours, days off and staff pairings; "fastest 1 min" |
| 2 | 作業自動割当 (日別シフト自動作成) | Uses skills and past assignments for fair task allocation |
| 3 | 希望収集 | Collect requests and distribute the final shift in one app |
| 4 | ヘルプ機能 | Borrow staff from other stores |
| 5 | 労基ルール設定 | Warning marks for the creator; HQ compliance rollup |
| 6 | 欠員募集機能 | Broadcast a vacancy to all staff of the store (push → CallDialog) |
| 7 | スキル登録 | Task proficiency and certifications |
| 8 | 勤怠システム連携 | "Any vendor" attendance link |
| 9 | POSレジ連携 (supermarkets) | Predict customer count and the number of open registers from POS history |
| 10 | シフト診断 | Scores each store's monthly shift out of 100; computes 人時生産性 (person-hour productivity) |
| 11 | AIかんたん設定 | Infer settings from past shifts |
| 12 | 人事データ連携 | Update employee master from customer HR data |
| 13 | 休憩設定 | Break placement rules |
| 14 | 分析機能 | Cross-store comparison |
| 15 | メッセージ機能 | HQ → store → staff messages |
| 16 | 各種出力 | Excel / CSV export of shifts and settings |
| 17 | (2026) スキル機能 / 人員配置チェック | See above |

Option or customer-specific modules named in releases:

- 人時管理 (person-hour management)
- レジ自動開設 (auto register opening)
- 登録制メイト応募式 (PPIH: stores post help requests and pooled staff apply; 2025-12)
- 休暇取得日数集計表示
- 担当作業 / 勤務可能シフト bulk upload

## Trial scope

Per `trial_rule.php`, the paid trial covers four "systems":

1. シフト自動作成
2. ワークスケジューリング
3. スマホ連携
4. 欠員募集

Limits: up to 2 stores, up to 45 days, unlimited employees, operated by the customer from the 「アールシフト操作マニュアル」. The FAQ separately offers a free one-month 「お試し環境」.

## Pricing (brochure p.9, as of 2024-02)

- Initial fee: quoted separately.
- Monthly: from ¥100,000, depending on features used and registered employees. This includes pre-meetings, initial setup and verification.
- Volume discount by registered employees: 500+ 20 %, 1,000+ 30 %, 2,000+ 40 %, 4,000+ 50 %.

## History of the UI

| Year | Milestone |
| --- | --- |
| 2014 | R-Customer: visit forecast from weather data |
| 2015 | R-RegiPlan: register plan from the forecast |
| 2016 | R-Shift = Make Shift (base) + Regi Plan / Labor Plan / Customer options. Blue/red 2016 UI. |
| 2018 | "World's fastest optimization engine" version |
| 2024-02 | Full renewal: screen design, settings review, new logo |
| 2026-09/10 | 「新R-Shift」 first shown at the 小売・飲食店DX EXPO. Not public. |

Sources: `omnetwork.co.jp/hstory`, `news/20240219_001`, `prtimes 166`.

## Still UNKNOWN

- About 760 of the ~800 claimed settings.
- Exact labor-rule catalog and warning texts.
- シフト診断 scoring formula.
- Message, help and vacancy screen layouts.
- HQ analytics screens.
- The new 2026 UI.
