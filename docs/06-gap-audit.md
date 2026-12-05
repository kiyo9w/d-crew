# 06 — Gap audit: what is still unused, unbuilt or unmeasured (2026-12-05)

The owner asked what we still have not used, built or exploited on the way to the closest possible copy. This audit re-read the two sources collected but never mined, the Wayback pull and the APK resources, then re-scored the rebuild.

## Two sources that were collected but never read

| Source | What it held | Status |
| --- | --- | --- |
| Wayback pull (`scripts/wayback_pull.py`; 105 pre-2024 pages, 189 latest pages, 70 images; `artifacts/wayback/`, gitignored) | **A real vendor login screen** (2019 FAQ image `img/naka/related/rshift_login_failed.png`): light-blue page, R-Shift logo, error dialog 「IDまたは、パスワードが間違っています。」 with 閉じる, link 「パスワードを忘れた場合はこちら」. The pre-2024 `product.php` numbered feature lists for the 月間, 日別 and 作業別 screens. The R-Shift Lite page (`lite.php`). The trial terms (`trial_rule.php`). The English landing page (`r-shift-en.php`). The client spec (`client_spec.php`). | Mined in this audit. 10 new claims were added to [TRACEABILITY](TRACEABILITY.md) (S46–S49, M56–M60, O17) |
| APK resources (1.0.21 `base.apk` + `split_config.ja.apk`, decoded with `apktool d -s` into `artifacts/apk/res-1.0.21/`, gitignored) | The whole native shell screen set: `activity_login` (設定 top right, ID / パスワード, ログイン, 「パスワードを忘れた場合はこちら」, background `#ffe9ef`); `activity_access_list` + `access_list_row` (接続先リスト, selection checkbox, ＋, 完了); `activity_access_register` (接続先名, 接続先URL, 接続先選択, QRコード読み取り, 保存); `activity_notification_setting` (通知許可); `activity_call_dialog`; `custom_dialog` (Ok). App strings: アールシフト, QRコードスキャナー. | Mined. This is enough to build the native shell screen by screen |

## Fixed during the audit

- **CONTRADICTED → BUILT (S46):** the two vendor sources agree on the login wording, and ours differed. The login now uses the vendor text for the link and for the failed-login message, and the error has a 閉じる button. `test_login_copy_matches_vendor` covers it.

## New facts that are not product behavior (recorded, not scored)

- **Trial terms** (`trial_rule.php`):
  - The paid 体験 includes four systems: ①シフト自動作成, ②ワークスケジューリング, ③スマホ連携, ④欠員募集. It runs for up to 45 days on at most 2 stores.
  - Clause 14(2) forbids 解析 (analysis) of the software.
  - **The trial is therefore closed as a route by contract, not just by our boundary.** Even a paid trial could not be used to reverse engineer the product.
- **Major version-up:** a dedicated contact form (`verup-faq.php`) asks about 移行作業 and 移行スケジュール. The new 2026 UI (M55) is a migration customers are being moved onto. Our rebuild follows the evidence for the older UI.
- **R-Shift Lite:**
  - pricing: initial ¥100,000; ¥30,000 / month up to 100 people, ¥300 per extra person;
  - free until the end of the month after sign-up; billing by ROBOT PAYMENT;
  - features: monthly auto-build, phone requests, MH plan vs actual, quick edit, tablet support, feature ON/OFF.
- **English landing page:**
  - "75 % less admin workload";
  - schedules "in as little as 1 minute" with staff pairings;
  - supermarket POS-based register openings;
  - drugstore "licensed staff at all times";
  - amusement-park seasonality.
- **Client spec:**
  - Chrome (recommended), Firefox or Edge on Windows 8.1 / 10; Safari and Mac not verified;
  - 2 GB RAM minimum, 4 GB recommended; 10 Mbps down.

## Re-score

The 10 new claims (2 BUILT, 2 PARTIAL, 6 MISSING) grew the scored claims from 126 to 136 (141 listed, 5 N/A). Weighted coverage moved from **75 %** to **72 %** of the public ceiling (27.8 % of 38.9 %). The drop comes from measuring more claims, not from losing any behavior.

## What is left, by expected gain

Value of one claim = plane weight × public reach ÷ claims in the plane, as computed by `scripts/trace_score.py`. One engine claim is worth about three staff or manager claims.

| # | Push | Claims it closes | Expected gain (share of ceiling) | Cost | Notes |
| --- | --- | --- | --- | --- | --- |
| 1 | **Native Android shell** (Kotlin, built from the decoded layouts, run on the emulator) | S01, S02, S09 (SHELL→BUILT); S04, S13, S16, S18, S19, S20, S30, S47, S48, S49; S08 | **≈ +5–6 pts** | high (1–2 days) | Every screen and string is now known. The emulator is already running. |
| 2 | **Engine gaps** | O17 (qualified person on shift all day: a monthly constraint); O04 (fairness against past months); O13 (per-store forecast vs actual screen); O12 (weather-driven visitor forecast; the vendor's model is unknown, so ours would be a design) | **≈ +4–6 pts** | low–medium | Best gain per hour. O17 and O04 are small constraint additions. |
| 3 | **Manager screens** | M57 print stylesheet; M58 作業別 view; M43 side-by-side sync; M59 monthly totals by pattern; M60 feature switches; M37 row charts; M05 greyed 兼務 cells; M44 two-person lanes; M17–M19, M32 polish | ≈ +3 pts | medium | M57 and M59 are cheap. |
| 4 | **Staff portal** | S25 overnight overlap message; S29 forgot-password form (ours **contradicts**: it says "ask your manager"); S35 notification list; S36 consent screen; S37 request comments; S39 all-staff views | ≈ +2 pts | low–medium | S29 is a contradiction, so fix it first. |
| 5 | **Integrations** | I08 mail outbox (password reset, notices) | ≈ +1 pt | low | |
| 6 | **Visual fidelity axis** (not scored yet) | Compare our screens with the 8 PR TIMES crops, the 14 App Store screenshots (S45), the 2016 video frames and the 2019 login screenshot, using `compare_web_screenshots` | adds a second score | medium | The present score measures behavior, not looks. |
| 7 | W01 marketing site | W01 | 7 % of the ceiling on paper | — | Rebuilding it means copying vendor copy, so it stays excluded. **The ceiling would be fairer with W01 removed** (score would then read ≈ 77 %). Owner call. |

## Sources still unused, and why

| Source | Status | What it could add | Blocker |
| --- | --- | --- | --- |
| R-Kintai screenshots in the Wayback images (`img/naka/rkintai/func*`, 13 files) | Not mined | The sister attendance product: plan-vs-actual screens, approval flows, punch clock | Different product. Only O-10 (actuals) overlaps. It would be a new plane. |
| ~110 SEO columns in the latest Wayback pages | Skimmed | Near-zero yield, as with the 2026-12-04 crawl | — |
| Older APK versions (APKMirror and similar) | Not pulled | Version diff of the shell (Goal D) | Third-party download: needs owner OK |
| Customer manuals posted publicly, staff screenshots on X / Instagram | Not searched | Real tenant screens | Privacy and gray-area: needs owner decision. Do not enumerate tenants. |
| Paid trial / demo | Excluded | — | Trial terms forbid analysis (clause 14(2)) |

## Engine push (2026-12-05, same day)

The owner chose the engine push first and asked for the fullest version.

**A missed source first.** This audit had marked the Wayback pull as mined, but the pre-2024 homepage (`index.html`) was only skimmed. Its 「業種別シフト作成のポイント」 block lists one or two engine features for each of ten industries, tagged 「おすすめ標準機能」. The 「追加オプション」 block lists three paid options, and the FAQ adds the master-setup tutorial and a cross-store comparison. That is 20 behavior claims nobody had counted.

The push in four steps:

1. **Measure first.** The 20 claims went into [TRACEABILITY](TRACEABILITY.md) as O18–O33 and M61–M64, and the score dropped from 72 % to **62 %** of the public ceiling before any code.
2. **Build.** Every engine claim was built (spec in [SPEC §12](SPEC.md)):
   - 資格者常時必須, レッスン, パワーバランス;
   - 遅番 and weekend fairness against the last 3 months (O04);
   - 明け after night duty, 24h carry-over, peak times, a labor budget in the solve;
   - 作業間インターバル, staggered group breaks;
   - 売上予算 / 呼量 / 宿泊予約数 need;
   - 繁忙日 / 閑散日;
   - a weather-linked causal forecast (O12);
   - レジ予実 with before/after (O13, O33), 不足分析, task 予実, 人件費;
   - 標準作業モデル, a store / 案件 switcher on every page, and a setup checklist.
3. **Test.** 22 tests in `tests/test_industry.py`. Where the solver is time-limited, each test compares the same day or month with and without the setting, not one absolute outcome.
4. **Result.** Engines went from 50 % to **100 %** of their 32 scored claims. The product moved to **76 %** of the public ceiling (29.7 % of 38.9 %). M64 stays PARTIAL: the tutorial is a checklist, not a guided tour.

Two numbers from the seed:

| Measure | Result |
| --- | --- |
| Weather-linked forecast, hold-out MAPE over 3 weeks of hourly items (Tokyo) | 6.5 % with weather vs 11.3 % without |
| 遅番 share spread across Tokyo staff, with the last 3 months counted | 14.2 points with balancing vs 32.5 without |

## Next step

Push 2 (engines) is done. Push 1 (native shell, ≈ +5–6 pts) is now the largest single gain and is fully specified by the decoded layouts; after it come the manager screens (push 3) and the staff portal (push 4, S29 first).
