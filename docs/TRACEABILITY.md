# Evidence → rebuild traceability (R-Shift vs public R-Shift evidence)

Measured 2026-12-04 at commit `9acbb35`; re-measured 2026-12-05 after the source audit in [06-gap-audit](06-gap-audit.md), which added 10 claims from archived vendor pages and decoded APK resources; re-measured again the same day after the engine push, which first added 20 claims from the pre-2024 homepage's industry and option blocks (score 62 % before building) and then built them (O17–O33, M61–M64). Every behavior-level claim in the public evidence is listed once and checked against the rebuild code. The score is computed by [`scripts/trace_score.py`](../scripts/trace_score.py) from this table, so re-run it after each change.

**Sources of claims:**
- [01 staff app](01-staff-app.md), [02 manager](02-manager-plane.md), [03 engine](03-engine.md), [04 integrations](04-integrations-infra.md);
- the [ledger](EVIDENCE-LEDGER.md);
- 33 developer replies in `evidence/public-recon/2026-12-04/play-reviews.json` (`P..`);
- 73 App Store reviews in `ios-app-store-reviews.json` (`I..`);
- archived vendor pages from the Wayback Machine (`WB`, pulled by `scripts/wayback_pull.py`, 2026-12-05 audit);
- decoded APK resources (`APK res`, `apktool d -s` of 1.0.21 `base.apk`, 2026-12-05 audit).

User reviews count as evidence only for what the user observed on screen.

**Status codes:**

| Code | Meaning | Credit |
| --- | --- | --- |
| `BUILT` | Implemented and covered by a test or the UI walk | 1 |
| `PARTIAL` | Implemented, but part of the claim is missing or differs (the gap is named) | 0.5 |
| `SHELL` | Native-shell behavior that `scripts/shell_sim.py` replays but no real app runs | 0.5 |
| `MISSING` | Buildable from the evidence, not built | 0 |
| `N/A` | Not reproducible product behavior (company facts, pricing, ops claims, history, unknown formats). Excluded from the denominator. | — |

## Plane S — staff app and portal (weight 12 %, public reach 78 %)

| ID | Claim | Source | Status | Where / gap |
| --- | --- | --- | --- | --- |
| S01 | QR pairing payload `{"name","url"}`, raw-URL fallback | 01 §1 | SHELL | `mgr/qr`, `shell_sim.scan` |
| S02 | URL rule `^(http://\|https://)(.+)\.(.+)\.(jp)([/\|]?)` | 01 §1 | SHELL | `shell_sim.PROD_URL_RE` |
| S03 | A connection URL with a path after the domain breaks login (non-JSON) | P26 | PARTIAL | sim prints the message on non-JSON; no test with a trailing path |
| S04 | Several connections stored (`access_list.dat`), switched from 設定 at the top right of login; only one logs in | 01 §1, P26, I57 | MISSING | sim holds one connection |
| S05 | `get_transactionid` → `{transactionid}` | E-14 | BUILT | E-2 |
| S06 | `login_app` with the exact APK field set incl. `varsion` | E-14 | BUILT | E-3 |
| S07 | `{result_code, result_message}`; non-zero shows the message | E-14 | BUILT | E-3 |
| S08 | Non-JSON → 「このサイトは、スマホアプリに対応していません。」 (iOS adds 「ご利用開始までしばらくお待ちください。」) | 01 §2, I19, I53 | PARTIAL | Android text only |
| S09 | Credentials kept (encrypted) for silent re-login | 01 §2 | SHELL | sim keeps them in memory |
| S10 | WebView loads `staffpage/?transactionid=…&is_app=1`, ticket single-use | E-14 | BUILT | E-4 |
| S11 | `staffpage_app/` chosen by the app when the host contains `shifucon` / `sc-beta` | E-16 | PARTIAL | ours is a tenant flag; the host-substring rule is not in the sim |
| S12 | Page containing 「不正なページ」 closes the WebView | E-15 | BUILT | E-4, sim |
| S13 | Off-host links open in the external browser | E-15 | MISSING | |
| S14 | `?transactionid=` / `?relogin=` → toast 「通信が途絶えたため再度ログインします」 + re-login | E-15 | BUILT | E-5, sim |
| S15 | `native://logout` clears credentials | E-15 | BUILT | S-6 |
| S16 | `native://autologin`, `tel:` dialer, `staffpage_install/` special case | E-15 | MISSING | |
| S17 | Push payload `title, body, sound, data.url` | 01 §4 | BUILT | E-11 |
| S18 | Foreground push → in-app call dialog (vacancy); background → notification → login → deep link | 01 §4 | MISSING | no native shell |
| S19 | `sound == "1"` plays sound; notification on/off setting | 01 §4 | PARTIAL | toggle stored; no device honors it |
| S20 | Deep links `r-shift-scheme://host/?Shift` / `?Login` | 01 §5 | MISSING | |
| S21 | 02:00–04:00 maintenance, per tenant | E-07, P28 | BUILT | E-6, per-tenant columns |
| S22 | 申請する saves and overwrites; no draft save | P27, P29 | BUILT | S-2 |
| S23 | Request defaults per weekday, set by the creator | P14, P29–P31 | BUILT | S-2 |
| S24 | Business hours past 24:00 (`5:00–29:00`, `9:00–30:00`) | P29, P31, I48 | BUILT | D-3 |
| S25 | Overnight request that overlaps the next day → 「明日のシフトと重複しています」 | P29 | MISSING | |
| S26 | Company flag hides co-workers' requests until confirmed | P25 | BUILT | S-4 |
| S27 | Staff see a shift only after 確定 | P20 | BUILT | S-3 |
| S28 | Creator resets staff ID and password | P10 | BUILT | employee › アカウント |
| S29 | 「パスワードを忘れた方へ」 form asks registered email and name | I23 | MISSING | ours says "ask your manager": **contradicts** |
| S30 | One device per login; a new phone needs data clear + QR rescan | P10 | MISSING | |
| S31 | Browser from outside the allow-list → 「この端末からはアクセス出来ません」; app exempt | P03 | BUILT | E-7 |
| S32 | Calendar is a two-column list running down, then wrapping | P13 | BUILT | S-2 |
| S33 | Push on a confirmed-shift change without saying what changed | P19 | BUILT | S-3 |
| S34 | App opens on next month's request screen during the request period | I28, I29 | BUILT | S-1 |
| S35 | In-app notification list (通知内容一覧), 確認する per item, back to top after each, no bulk read | I20, I39, I40 | MISSING | |
| S36 | 「個人情報の取り扱いについて」 consent before first use | I30 | MISSING | |
| S37 | 申請者コメント / 管理者コメント on requests; staff cannot comment after 確定 | I61, I63 | MISSING | |
| S38 | After submitting, a day can only become a time or 休み希望, not blank again | I38 | BUILT | form has no blank option |
| S39 | Staff can view other staff's 日別 and 月間 shifts | I00, I17, I62 | PARTIAL | others' requests only; no all-staff daily/monthly view |
| S40 | Vacancy list and 応募 | brochure, S-5 | BUILT | S-5 |
| S41 | Daily task schedule from tomorrow on | I16 | BUILT | S-6 `work` |
| S42 | Staff send messages | brochure p.6 | BUILT | `messages` POST |
| S43 | Password change, notification toggle in settings | 01 §4 | BUILT | S-6 |
| S44 | Session idle expiry forces re-login; unsaved input lost | I28, I43 | BUILT | E-5 |
| S45 | Layout of the 14 App Store screenshots | E-05 | PARTIAL | not compared screen by screen |
| S46 | Web login wording: 「パスワードを忘れた場合はこちら」 link; failed login shows 「IDまたは、パスワードが間違っています。」 with a 閉じる button | WB `related/20191225_001` screenshot, APK `activity_login.xml` | BUILT | `login.html`, `test_login_copy_matches_vendor` |
| S47 | Native login screen: 設定 button top right, ID / パスワード fields, ログイン button, forgot-password link, background `#ffe9ef` | APK res `activity_login.xml` | MISSING | no native UI; `shell_sim.py` is headless |
| S48 | Native 接続先リスト (rows with a selection checkbox, ＋ add, 完了) and 接続先設定 (接続先名, 接続先URL, 接続先選択, QRコード読み取り, 保存) | APK res `activity_access_list.xml`, `access_list_row.xml`, `activity_access_register.xml` | MISSING | layout of S04 |
| S49 | Native 通知許可 setting screen and the in-app call dialog for vacancy pushes | APK res `activity_notification_setting.xml`, `activity_call_dialog.xml` | MISSING | no native UI |

## Plane M — manager / HQ web (weight 35 %, public reach 32 %)

| ID | Claim | Source | Status | Where / gap |
| --- | --- | --- | --- | --- |
| M01 | Three roles: staff, shift creator, HQ, with the listed capabilities | brochure p.6 | BUILT | `creator` / `hq` roles |
| M02 | 4-level org + 部門 | E-17 | BUILT | D-1 |
| M03 | 兼務: home + secondary stores; 兼務レベル recomputed on org changes | E-17 | BUILT | D-1 |
| M04 | 兼務 shift appears in both stores' grids | 02 org | BUILT | monthly grid 他店勤務 |
| M05 | After a transfer, old 兼務 cells are greyed out | prtimes 147 | MISSING | |
| M06 | Fiscal year starts in April | 103_1 | BUILT | D-7, O-8 |
| M07 | 担当作業 priority ◎○△ blank × | E-18 | BUILT | D-4 |
| M08 | 勤務可能シフト priority, same scale | E-18 | BUILT | D-4 |
| M09 | Bulk upload of both, CSV or Excel | E-18 | BUILT | D-4 |
| M10 | Skill master with levels and スキル分類 | prtimes 131 | BUILT | masters › skills |
| M11 | 休日種別 master | prtimes 159 | BUILT | masters |
| M12 | Shift patterns with times and codes (早番 / 遅番 / 公) | 142_2, 131_2 | BUILT | masters |
| M13 | 必要人時 per store × dept × weekday / event day, 15-min | 142_2 | BUILT | M-5 |
| M14 | Break rules: middle / avoid peak | product.php | BUILT | O-3 |
| M15 | Labor rules with grid warnings and HQ rollup | product.php | BUILT | O-6, M-2 |
| M16 | Left icon rail, ~10 icons | 131_2 | BUILT | M-1 |
| M17 | Top bar: help link plus chat/AI, video, manual icons | 131_2 | PARTIAL | help link only |
| M18 | Monthly header 「月間シフト表 2026/07/01(水)〜07/31(金)」 ◀▶; actions 欠員募集 + 連絡事項 | 131_2 | PARTIAL | no weekday in the range; no 連絡事項 action |
| M19 | Report pages: お気に入り, 各種出力 icon, 「メニューに戻る」 | 103_1 | PARTIAL | favorites everywhere; export icon and back button not on every report |
| M20 | Store / dept context switched on HOME | 142_1 | BUILT | M-1 |
| M21 | Teal brand, Noto Sans JP, Chrome / Edge | 131_2, client_spec | BUILT | own teal palette |
| M22 | Monthly cells show a code or time range | 2016, 131_2 | BUILT | M-2 |
| M23 | 過不足 rows, red shortage days | 2016 | BUILT | M-2 |
| M24 | 「シフト自動作成」 button | 2016 | BUILT | M-2 |
| M25 | ⓘ leave popover, month + FY to date | 159_0 | BUILT | D-7, M-2 |
| M26 | Manager grid shows requests (希望休 in red, [希]) | I15 | BUILT | シフト希望を表示 overlay |
| M27 | 人員配置チェック filters: スキル分類, スキル名, 表示項目 充足率 / 人数 | 131_2 | BUILT | M-3 |
| M28 | Matrix rows category × skill, 月平均 column, day header `0/0人 64/64人時` | 131_2 | BUILT | M-3 |
| M29 | Five color bands | 131_2 | BUILT | M-3 |
| M30 | Drill-down hourly rows + 平均充足率 / 平均人数 / 要注意 cards | 131_3 | BUILT | M-3 |
| M31 | 必要人時: 曜日 / イベント日 tabs, store / dept, day buttons | 142_2 | BUILT | M-5 |
| M32 | 行数変更 control | 142_2 | PARTIAL | add / delete rows instead |
| M33 | 人時計 readout, copy to other days | 142_2 | BUILT | M-5 |
| M34 | Rows = patterns with hours, 7時–23時, 4 cells/hour, 必要人数 row | 142_2 | BUILT | M-5 |
| M35 | 作業別人時管理表 filters and 表示項目, 「選択した内容に切り替える」 | 103_1 | BUILT | M-6 |
| M36 | Columns 店舗…4月…3月; 必要 / 割当 / 未割当 rows + 合計 | 103_1 | BUILT | M-6, O-8 |
| M37 | Chart icon on each row opens a graph | 103_1 | MISSING | |
| M38 | AIかんたん設定 execute panel: 店舗, 部門, 参照期間, 実行履歴, 実行 | 142_1 | BUILT | M-7 |
| M39 | Result message + two-part checklist | 142_1 | BUILT | M-7 |
| M40 | Daily timeline: employees × time, colored by task | 2016 | BUILT | M-4 |
| M41 | 従業員別 / レジ別 views | 2016 | BUILT | M-4 |
| M42 | Drag-and-drop adjustment | 2016 | BUILT | M-4 |
| M43 | Both views side by side (相互連携) | 2016 | MISSING | toggle only |
| M44 | 2人制 (two-person) instruction per lane | 2016 | MISSING | |
| M45 | ヘルプ: borrow staff from other stores | product.php | BUILT | help page, push |
| M46 | 欠員募集 broadcast to the store's staff | product.php | BUILT | S-5 |
| M47 | シフト診断 100 points + 人時生産性 | product.php | BUILT | O-7 |
| M48 | 分析: cross-store comparison | product.php | BUILT | M-9 |
| M49 | メッセージ: HQ → store → staff | product.php | BUILT | M-9 |
| M50 | 各種出力: shifts and settings, Excel / CSV | product.php | BUILT | D-6 |
| M51 | 登録制メイト応募式: stores post help requests, pooled staff apply | prtimes (2025-12) | MISSING | |
| M52 | AI help chat (generative, 2024-06) | 04 ops | MISSING | |
| M53 | Creator edits / locks cells; 確定 | 2016, P20 | BUILT | M-2 |
| M54 | ~800 settings | brochure | N/A | ~40 known |
| M55 | Pricing, trial scope, 2016 UI, new 2026 UI | 02 | N/A | |
| M56 | 公休 and 有休 colour-coded in the monthly grid | WB `product.php` (pre-2024) | BUILT | `.cell.off` / `.cell.paid` + legend |
| M57 | Sheets that stay readable when printed in black and white | WB `product.php` (pre-2024) | MISSING | no print stylesheet |
| M58 | Daily 作業別 view (task bands with 必要 / 投入 / 過不足 people per hour) next to 従業員別; an edit in either shows at once in the other | WB `product.php` (pre-2024) | PARTIAL | 従業員別 and レジ別 only |
| M59 | 月間勤務内訳: per employee 出勤日数, 休み日数, 勤務時間, count of each shift pattern | WB `product.php` (pre-2024) | PARTIAL | hours and days off only |
| M60 | 機能ON/OFF設定: tenant switches features on and off | WB `lite.php` | MISSING | |
| M61 | 標準作業モデル: HQ builds task models by sales size and location; a store just picks one | WB `index` (pre-2024), drugstores | BUILT | M-11: HQ creates, store applies |
| M62 | Option: labor cost computed on the shift, with allowances, transport and overtime; re-adjust to the labor budget | WB `index` options | BUILT | O-25, M-11: premiums, transport, budget in the solve |
| M63 | Call centers: switch 案件 (project) to see its shift at once | WB `index` (pre-2024) | BUILT | M-11: store / 部門 switcher in the top bar of every page except HOME, which has its own in-page switcher |
| M64 | Tutorial during master setup | WB `index` FAQ | PARTIAL | M-11: setup checklist with the next step on HOME; no in-page guided tour |

## Plane O — engines (weight 25 %, public reach 40 %)

| ID | Claim | Source | Status | Where / gap |
| --- | --- | --- | --- | --- |
| O01 | Monthly inputs: requests, patterns, priorities, 15-min need, per-employee rules, pairings, labor rules | 03 | BUILT | O-1 |
| O02 | "Fastest 1 min" monthly solve | product.php | BUILT | O-1 (≤ 60 s) |
| O03 | Minimize surplus staff while honoring requests | BrainPad | BUILT | O-1 |
| O04 | Fairness relative to **past** shifts | brochure | BUILT | O-14: shares include the last 3 months (遅番 and weekend days) |
| O05 | Daily: employee × band → task | prtimes 130 | BUILT | O-2 |
| O06 | Objectives: coverage, priority first, less imbalance | prtimes 130 | BUILT | O-2 |
| O07 | Constraints: skill, inside hours, equipment caps, max continuous time | prtimes 130 | BUILT | O-2 |
| O08 | KPIs: fill, priority, spread | prtimes 130 | BUILT | O-2 |
| O09 | Registers rotate hourly | prtimes 111 | BUILT | O-2 |
| O10 | Auto breaks: middle / avoid peak | 2016, product.php | BUILT | O-3 |
| O11 | POS hourly sales / items → lanes / hour → person-hours → lanes | E-09 | BUILT | O-5 |
| O12 | Visitor forecast from weather (R-Customer lineage; 天気予報連動 listed as a standard feature) | 03 lineage, WB `index` (pre-2024) | BUILT | O-22: causal factors from the store's weather history; vendor model UNKNOWN |
| O13 | Predicted vs actual register hours compared afterward; stores with large gaps are followed up | prtimes 162 | BUILT | O-23: レジ予実 per store, 要フォロー above 10 % |
| O14 | AIかんたん設定 outputs by statistics | E-20 | BUILT | O-4 |
| O15 | Diagnosis: ムリ・ムラ・ムダ, 100 points, 人時生産性 | 03 | BUILT | O-7 (formula ours) |
| O16 | 2026 speedup, engine reuse for calendars | prtimes 118, 119, 130 | N/A | |
| O17 | A qualified (licensed) person must be on shift for all opening hours, enforced by the monthly solve | WB `r-shift-en` (drugstore case) | BUILT | O-11: `skill_requirement.always`, 0 gap slots |
| O18 | 作業間インターバル: tasks far apart on the floor are never given to one person back-to-back | WB `index` (pre-2024), home centers | BUILT | O-17 |
| O19 | レッスンプログラム設定: lesson tasks are assigned first, instructors are rostered around the lessons and other staff around them | WB `index` (pre-2024), fitness | BUILT | O-12: monthly coverage + daily ×10 |
| O20 | パワーバランス: the roster balances selling power (販売力) across the day | WB `index` (pre-2024), fashion | BUILT | O-13 |
| O21 | 売上予算モード: a daily sales budget sets the required staff automatically | WB `index` (pre-2024), fashion | BUILT | O-20: driver mode `budget` |
| O22 | ピークタイム設定: peak times are set per store, and required staff per position | WB `index` (pre-2024), restaurants | BUILT | O-15: `peak_band` |
| O23 | Shortage by time band and position, measured from the result (hiring input) | WB `index` (pre-2024), restaurants | BUILT | O-18: 不足分析 |
| O24 | 特殊日: seasonal busy and quiet days, plus events, change the required staff beyond the weekday | WB `index` (pre-2024), amusement | BUILT | O-21: 繁忙日 / 閑散日 / イベント日 |
| O25 | 従業員グループ化: floors grouped, breaks spread within a group so someone stays out front | WB `index` (pre-2024), specialty retail | BUILT | O-16 |
| O26 | 「遅番」均等: each person gets a burden shift (late shift) about equally often | WB `index` (pre-2024), specialty retail | BUILT | O-14 |
| O27 | 呼量に応じたシフト作成: staffing defined per call volume; entering the day's forecast sets the need | WB `index` (pre-2024), call centers | BUILT | O-20: driver mode `calls` |
| O28 | 当直 / 夜勤 rostered automatically, with the day after night duty (明け) kept off | WB `index` (pre-2024), airports | BUILT | O-19: 「明」 after flagged patterns |
| O29 | 24時間シフト | WB `index` (pre-2024), hotels | BUILT | O-19: 24h stores carry shifts past 24:00 into the next day; one shift still ends by 30:00 |
| O30 | 宿泊予約数に応じたシフト作成: positions such as bed-making scale with the number of bookings | WB `index` (pre-2024), hotels | BUILT | O-20: driver mode `bookings`, per task |
| O31 | Option: sales and visitor forecast from POS and causal data, turned into a person-hour forecast | WB `index` options | BUILT | O-22: weather code, temperature band, events; customers forecast |
| O32 | Option: 予実管理, plan vs actual for both attendance and tasks | WB `index` options | BUILT | O-24 + O-10: tasks and attendance |
| O33 | Register operation compared before and after an equipment change (e.g. full self-checkout) | prtimes 162 | BUILT | O-23: 導入前後 |

## Plane I — integrations (weight 15 %, public reach 18 %)

| ID | Claim | Source | Status | Where / gap |
| --- | --- | --- | --- | --- |
| I01 | Attendance link | product.php | BUILT | O-10 (format ours) |
| I02 | Payroll CSV with configurable columns and rounding | FAQ, E-23 | BUILT | D-6 |
| I03 | POS import | product.php | BUILT | O-5 |
| I04 | HR master updates the employee master | product.php | BUILT | D-5 |
| I05 | Store master, company org, priority uploads | prtimes 147, 158 | BUILT | D-4, D-5 |
| I06 | Past-shift upload for AIかんたん設定 | prtimes 142 | BUILT | shift import in `io_files` |
| I07 | Export of shift table and settings | product.php | BUILT | D-6 |
| I08 | Mail via an external delivery platform (password reset, notices) | news 20260225 | MISSING | no mail outbox |
| I09 | SSO, R-series data sharing | E-23 | N/A | unknown for R-Shift |

## Plane F — edge and infra (weight 5 %, public reach 55 %)

| ID | Claim | Source | Status | Where / gap |
| --- | --- | --- | --- | --- |
| F01 | Tenant per subdomain | E-01 | BUILT | E-1 |
| F02 | Unknown tenant → 403 `Access Denied: Invalid Tenant`, `x-cache: LambdaGeneratedResponse` | E-02 | BUILT | E-1 |
| F03 | PHP-style paths `frontparts/login_check.php`, `forgot.php`, `staffpage/` | 01 constants | BUILT | E-2…E-4 |
| F04 | Login fails cleanly during an emergency stop | P01, P02 | PARTIAL | maintenance path only |
| F05 | AWS, stg/dev hosts, ops team, ISMS, client spec | 04 | N/A | |

## Plane W — marketing site (weight 3 %, public reach 95 %)

| ID | Claim | Source | Status | Where / gap |
| --- | --- | --- | --- | --- |
| W01 | Public product site | E-04 | MISSING | not rebuilt by design: its value is vendor copy, which the clean-room rule excludes |

## Score

<!-- trace_score:start -->

| Plane | Built | Partial | Shell | Missing | N/A | Coverage of public evidence | Public reach | Share of real product |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Staff app and portal | 26 | 6 | 3 | 14 | 0 | 62 % | 78 % | 5.8 of 9.4 |
| Manager / HQ web | 47 | 7 | 0 | 8 | 2 | 81 % | 32 % | 9.1 of 11.2 |
| Engines | 32 | 0 | 0 | 0 | 1 | 100 % | 40 % | 10.0 of 10.0 |
| Integrations | 7 | 0 | 0 | 1 | 1 | 88 % | 18 % | 2.4 of 2.7 |
| Edge and infra | 3 | 1 | 0 | 0 | 1 | 88 % | 55 % | 2.4 of 2.8 |
| Marketing site | 0 | 0 | 0 | 1 | 0 | 0 % | 95 % | 0.0 of 2.8 |
| **Total** | | | | | | **79 %** of claims | | **29.7 % of 38.9 %** |

- Claims scored: 156 (N/A excluded). Unweighted coverage: **79 %**.
- Weighted: the rebuild reproduces **29.7 %** of the real product, out of the **38.9 %** that public evidence makes replicable, i.e. **76 %** of the public ceiling.
- MISSING: S04, S13, S16, S18, S20, S25, S29, S30, S35, S36, S37, S47, S48, S49, M05, M37, M43, M44, M51, M52, M57, M60, I08, W01.
- PARTIAL: S03, S08, S11, S19, S39, S45, M17, M18, M19, M32, M58, M59, M64, F04. SHELL: S01, S02, S09.

<!-- trace_score:end -->
