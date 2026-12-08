# R-Shift (R-Shift clean-room, Goal C) — Parity Checklist

- **Specification:** [`SPEC.md`](SPEC.md). **Evidence:** [`EVIDENCE-LEDGER.md`](EVIDENCE-LEDGER.md)
- **Completion rule:** every `must-have` passes in **two consecutive verification runs** with no code edits between them.
  - Run command: `scripts/verify.sh` (pytest suite plus the Playwright UI walk).
  - Reports go to `evidence/verify/run-<n>/`.
- **Status:** see the table. A box is ticked only from a recorded run.

## Plane E — Edge, tenancy, contract

| ID | Tier | Behavior → expected | Verification | Run 1 | Run 2 |
| --- | --- | --- | --- | :---: | :---: |
| E-1 | must-have | Unknown or bare tenant host → 403 `Access Denied: Invalid Tenant` + `x-cache: LambdaGeneratedResponse` | `tests/test_contract.py::test_invalid_tenant` | [x] | [x] |
| E-2 | must-have | `GET /frontparts/login_check.php?mode=get_transactionid` → JSON `{transactionid}` (32 hex) | `test_contract::test_transaction_id` | [x] | [x] |
| E-3 | must-have | App login POST with the exact APK field set → `result_code "0"`; bad password → `"2"`; reused or expired tid → `"1"` | `test_contract::test_app_login_*` | [x] | [x] |
| E-4 | must-have | `/staffpage/?transactionid=…&is_app=1` consumes the ticket once, sets the session and lands on staff HTML; a second use → page containing 「不正なページ」 | `test_contract::test_ticket_single_use` | [x] | [x] |
| E-5 | must-have | An idle-expired session on a staff page → redirect containing `?relogin=1` | `test_contract::test_relogin_marker` | [x] | [x] |
| E-6 | must-have | Maintenance window 02:00–04:00 → 503 page; login JSON `"9"`; outside the window normal | `test_contract::test_maintenance` | [x] | [x] |
| E-7 | must-have | IP allow-list: a browser from outside → 「この端末からはアクセス出来ません」; an app session passes | `test_contract::test_ip_allowlist` | [x] | [x] |
| E-8 | must-have | Portal flag `staffpage_app`: the app path works, the other redirects | `test_contract::test_portal_switch` | [x] | [x] |
| E-9 | must-have | APK-sequence simulator (`scripts/shell_sim.py`) replays QR → regex check → tid → login → WebView load → relogin marker handling, end to end | `test_contract::test_shell_simulator` | [x] | [x] |
| E-10 | must-have | Pairing QR encodes JSON `{name,url}` with a URL matching the shell's host rule | `test_contract::test_pairing_qr` | [x] | [x] |
| E-11 | must-have | Device token, os and version are stored on login; vacancy and shift-change pushes are queued with `{title, body, sound, data.url}` | `test_contract::test_push_outbox` | [x] | [x] |

## Plane D — Domain and data

| ID | Tier | Behavior → expected | Verification | Run 1 | Run 2 |
| --- | --- | --- | --- | :---: | :---: |
| D-1 | must-have | 4-level org; 兼務レベル recomputed on org change (same subarea 1 … cross-block 4); only mismatched rows updated | `tests/test_domain.py::test_kenmu_level` | [x] | [x] |
| D-2 | must-have | Required-headcount row model: headcount per slot = rows covering it; 人時計 = Σ slots × 0.25 | `test_domain::test_required_rows` | [x] | [x] |
| D-3 | must-have | Times beyond 24:00 (`5:00–29:00`) parse, store and render | `test_domain::test_overnight_times` | [x] | [x] |
| D-4 | must-have | Priority bulk upload (CSV and Excel) for 担当作業 and 勤務可能シフト with `◎○△×` and blank | `tests/test_io.py::test_priority_upload` | [x] | [x] |
| D-5 | must-have | Uploads for the employee (HR) master, store master and company org | `test_io::test_master_uploads` | [x] | [x] |
| D-6 | must-have | Monthly shift Excel and CSV export; payroll CSV with a column map and rounding | `test_io::test_exports` | [x] | [x] |
| D-7 | must-have | Leave popover data: days per holiday type, this month and fiscal year to date (FY starts April) | `test_domain::test_leave_counts` | [x] | [x] |

## Plane O — Optimization and analytics

| ID | Tier | Behavior → expected | Verification | Run 1 | Run 2 |
| --- | --- | --- | --- | :---: | :---: |
| O-1 | must-have | Monthly auto-create on the seed store (~20 staff, 30 days) finishes in ≤ 60 s. Honors: requested days off; × / blank; max consecutive; 11 h interval; NG pairs; locked cells. Fill rate ≥ 90 % | `tests/test_engine.py::test_monthly_*` | [x] | [x] |
| O-2 | must-have | Daily auto-assign: every on-duty non-break slot gets ≤ 1 task; skills, caps and priority are respected; no register run > 60 min (hourly rotation); higher-priority tasks are filled first under shortage | `test_engine::test_daily_*` | [x] | [x] |
| O-3 | must-have | Auto breaks: > 6 h → 45 min, > 8 h → 60 min; `middle` vs `avoid_peak` placement differs as specified | `test_engine::test_breaks` | [x] | [x] |
| O-4 | must-have | AIかんたん設定 from past shifts writes the required rows, patterns (≥ 5 % share) and per-employee windows, weekdays, days off and max consecutive days; the run is logged with its checklist | `test_engine::test_easy_setup` | [x] | [x] |
| O-5 | must-have | Register forecast from POS: lanes per hour = clamp(ceil(items / throughput), 1, cap); writes register requirements; reports hold-out MAPE | `test_engine::test_register_forecast` | [x] | [x] |
| O-6 | must-have | Labor rules R01–R08 each detected on a crafted fixture; HQ rollup counts per store | `tests/test_rules.py` | [x] | [x] |
| O-7 | must-have | シフト診断 100-point score with 5 components; 人時生産性 = sales / person-hours | `test_engine::test_diagnosis` | [x] | [x] |
| O-8 | must-have | 作業別人時管理表 aggregates required / assigned / unassigned person-hours per task by fiscal month across org filters | `test_engine::test_task_hours_table` | [x] | [x] |
| O-9 | must-have | 人員配置チェック: fill rate per skill × day and hourly drill-down match a hand count | `test_engine::test_skill_check` | [x] | [x] |
| O-10 | should-have | Plan vs actual from an attendance CSV | `test_io::test_attendance_actuals` | [x] | [x] |
| O-11 | must-have | 資格者を常時必須 (WB index): with a qualification marked 常時必須, every opening slot of the month has a qualified person on shift; the engine reports 0 gap slots | `test_industry::test_licensed_person_on_shift_every_opening_slot` | [x] | [x] |
| O-12 | must-have | レッスンプログラム: staff able to teach are rostered over every lesson slot; the daily engine fills lesson slots before any other task | `test_industry::test_lesson_` | [x] | [x] |
| O-13 | must-have | パワーバランス: summed selling power ≥ the store floor on ≥ 95 % of slots that need staff; the engine's own short-slot count matches the roster | `test_industry::test_power_floor_held_while_staff_needed` | [x] | [x] |
| O-14 | must-have | 「遅番」均等 + fairness against past shifts: shares include the last 3 months; the late-shift share spread is narrower than the same solve without the flag | `test_industry::test_late_shift_and_weekend_shares_include_history_and_narrow` | [x] | [x] |
| O-15 | must-have | ピークタイム設定: a set peak band moves breaks out of it, compared with inferred peaks on the same day | `test_industry::test_set_peak_times_drive_break_placement` | [x] | [x] |
| O-16 | must-have | 従業員グループ化: breaks inside one group never overlap, where they did without the group | `test_industry::test_group_breaks_do_not_overlap` | [x] | [x] |
| O-17 | must-have | 作業間インターバル: a far-apart task pair is never back-to-back after the setting, where it was before | `test_industry::test_far_apart_tasks_never_back_to_back` | [x] | [x] |
| O-18 | must-have | 不足分析: shortage person-hours by weekday × hour (sums to the month total) and by position × hour on assigned days | `test_industry::test_shortage_by_time_band_and_position` | [x] | [x] |
| O-19 | must-have | 当直・夜勤明け: the day after a night duty is off with 休日種別 「明」; 24時間営業: shifts past 24:00 cover the next day's early slots | `test_industry::test_day_after_night_duty_is_ake`, `test_24h_store_covers_after_midnight_from_previous_day` | [x] | [x] |
| O-20 | must-have | 売上予算モード / 呼量 / 宿泊予約数: the day's value picks the band; store total and per-task need follow; no value falls back to the weekday | `test_industry::test_sales_budget_sets_required_staff`, `test_call_volume_and_bookings_modes` | [x] | [x] |
| O-21 | must-have | 特殊日: 繁忙日 need > weekday, 閑散日 need < weekday; a 繁忙日 without rows uses the weekday | `test_industry::test_busy_and_quiet_days_change_need` | [x] | [x] |
| O-22 | must-have | 天気予報連動: causal factors learned from history (雨 < 1 < 晴); hold-out MAPE with weather < without; a rain forecast lowers visitors | `test_industry::test_weather_linked_forecast_beats_plain_forecast` | [x] | [x] |
| O-23 | must-have | レジ予実 (prtimes 162): stores whose actual openings deviate > 10 % from the forecast are flagged; before/after comparison of an equipment change | `test_industry::test_register_variance_flags_stores_and_compares_periods` | [x] | [x] |
| O-24 | must-have | 予実管理 for tasks: planned task hours vs logged task actuals; task actuals import from CSV | `test_industry::test_task_plan_vs_actual_and_import` | [x] | [x] |
| O-25 | must-have | 人件費: night (22–29 h) and overtime (> 8 h) premiums, transport; a month budget lowers the planned cost of the solve | `test_industry::test_labor_cost_premiums_and_budget` | [x] | [x] |

## Plane S — Staff portal (mobile)

| ID | Tier | Behavior → expected | Verification | Run 1 | Run 2 |
| --- | --- | --- | --- | :---: | :---: |
| S-1 | must-have | Native ticket opens next month's request screen while the period is open; web login opens staff home | `tests/test_staff.py::test_landing` + browser walk | [x] | [x] |
| S-2 | must-have | Request form prefilled from weekday defaults; 申請する overwrites; no draft; two-column flowing list layout | `test_staff::test_request_overwrite` + `ui/staff-request.png` | [x] | [x] |
| S-3 | must-have | Only confirmed months are visible; editing a confirmed shift queues a change push | `test_staff::test_confirm_gate` | [x] | [x] |
| S-4 | must-have | `hide_others_requests` flag hides co-workers' requests until confirmed | `test_staff::test_others_visibility` | [x] | [x] |
| S-5 | must-have | Vacancy call → staff 応募 → manager 採用 creates a confirmed shift | `test_staff::test_vacancy_flow` | [x] | [x] |
| S-6 | must-have | Daily work schedule, messages, password change, notification toggle and `native://logout` render | UI walk `ui/staff-*.png` | [x] | [x] |

## Plane M — Manager / HQ UI (Playwright, 1440×900)

| ID | Tier | Behavior → expected | Verification | Run 1 | Run 2 |
| --- | --- | --- | --- | :---: | :---: |
| M-1 | must-have | Shell: icon rail (10 items), top bar with 「お困りの時はこちら」, store/department context on HOME | `scripts/verify_ui.py` `ui/home.png` | [x] | [x] |
| M-2 | must-have | 月間シフト表: grid, 過不足 row, ⚠ marks, ⓘ leave popover, cell edit, シフト自動作成 button runs the engine and refreshes, 確定 | `ui/monthly*.png` | [x] | [x] |
| M-3 | must-have | 人員配置チェック modal: bands, matrix, drill-down cards | `ui/skill-check*.png` | [x] | [x] |
| M-4 | must-have | 日別シフト表: 従業員別 / レジ別 views, 自動割当, drag-paint reassignment persists | `ui/daily*.png` | [x] | [x] |
| M-5 | must-have | 必要人時の定義: weekday/event tabs, rows, 人時計, copy to other days | `ui/required.png` | [x] | [x] |
| M-6 | must-have | 作業別人時管理表 with filters and Apr–Mar columns | `ui/task-hours.png` | [x] | [x] |
| M-7 | must-have | AIかんたん設定 panel with result checklist and history | `ui/easy-setup.png` | [x] | [x] |
| M-8 | must-have | Employee detail with priority symbols, skills radar, 兼任, weekday defaults | `ui/employee.png` | [x] | [x] |
| M-9 | must-have | Vacancy, messages, help (店舗間ヘルプ), diagnosis, analysis, rules rollup, QR page, file I/O, register forecast pages render with live data | `ui/*.png` | [x] | [x] |
| M-10 | must-have | Clean-room hygiene. The app shows its own name, D-Crew (owner decision 2026-12-07, replacing the 2026-12-05 decision to keep R-Shift); the server must contain no vendor company name, no link to the vendor domain and no file byte-identical to a collected vendor file (`rg -i "omnetwork\|om network\|オーエムネットワーク\|rshift\.jp" server/` + SHA-256 match against `evidence/public-recon/` and `artifacts/`) | `scripts/verify.sh` step 5 | [x] | [x] |
| M-11 | must-have | 業種別設定, 客数予測, 売上予算・呼量・予約数, レジ予実, 不足分析, 人件費, 標準作業モデル and task 予実 render with live data; a setting saves; HQ creates and a store applies a 標準作業モデル; store / 案件 switcher in the top bar of every page (HOME keeps its in-page switcher); setup tutorial on HOME | `test_industry::test_work_model_`, `test_models_screen_`, `test_context_switch_`, `test_industry_screens_`; UI walk `ui/engine*.png`… | [x] | [x] |

## Out of scope

AI chat (LLM help), R-Kintai / R-Board / R-Labor, SAML SSO, native mobile builds, real FCM and email delivery, the vendor's private settings and customer-specific customizations.
