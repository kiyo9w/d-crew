# Evidence Ledger — `rshift`

| ID | Claim | Evidence | Status |
| --- | --- | --- | --- |
| E-01 | Tenants live at `<tenant>.app.rshift.jp`; stg/dev mirrors exist | `evidence/public-recon/2026-12-04/crt-sh-subdomains.txt` | CONFIRMED (static) |
| E-02 | Tenant gate is Lambda@Edge on CloudFront, rejects unknown tenant before app HTML | `curl -I x.app.rshift.jp` → `403`, `x-cache: LambdaGeneratedResponse`, body `Access Denied: Invalid Tenant` | CONFIRMED (observed response) |
| E-03 | Video manual host is access-restricted | `v-manual.rshift.jp` → nginx 403 | CONFIRMED |
| E-04 | Marketing site = WordPress on Sakura webaccel, REST disabled | headers, `wp-json` → `rest_disabled` | CONFIRMED |
| E-05 | Staff app ≈ 6.9 MB, min iOS 13, v1.0.22, rating 1.86 (229) | `itunes-lookup.json` | CONFIRMED |
| E-06 | Staff app renders server HTML in a WebView shell | REA `inspect_android_package` `ev_a666a1bcf4f9f4da11208331d52543bd3fdd4e3668bf1d8dbed2f0e424f5e18e`; `docs/01-staff-app.md` | CONFIRMED (static APK). Earlier reading of 「スマホアプリに対応していません」 as a tenant switch is CONTRADICTED: it is the generic non-JSON login response |
| E-07 | Daily 02:00–04:00 maintenance window, per tenant with client consent | vendor replies in `play-reviews.json` | CONFIRMED (vendor statement) |
| E-08 | Engine = mathematical optimization; objectives/constraints listed; 2026 rewrite −30 % avg / −90 % max | PR TIMES 130, BrainPad case | CONFIRMED (vendor claim) |
| E-09 | Register lanes: POS hourly sales/items + forecast → lanes/hour → person-hours → lane assignment; hourly rotation | PR TIMES 111, 162 | CONFIRMED (vendor claim) |
| E-10 | Paid trial: real operators only, 2 stores, ≤45 days, 4 subsystems; §14-2 forbids analysis. Free 1-month trial env also offered (FAQ) | `trial_rule.php`, `index.html` FAQ | CONFIRMED |
| E-11 | Brochure PDF, 16 pp., pricing ¥100k+/month, volume discount 20/30/40/50 % at 500/1000/2000/4000 staff (2024-02) | `artifacts/brochure/` (sha in `artifact-digests.txt`) | CONFIRMED |
| E-12 | Company stack: PHP, Python, JS/TS, Swift, Kotlin; Django/Flask/FastAPI; React/Vue/Angular/jQuery; Linux/Docker; AWS; GitHub Actions | `omnetwork.co.jp/recruit/entry-info/entry-mid/` | CONFIRMED (company-wide); per-product mapping INFERRED |
| E-13 | Play APK 1.0.21 and owner XAPK 1.0.19 share signer `82e8a833…7d5b` and Play SourceStamp `3257d599…6bd6d` | `evidence/apk/signing-verification.txt` | CONFIRMED |
| E-14 | Login contract: `frontparts/login_check.php` `get_transactionid` → POST `mode=login_app` (+id, pass, os, device_token, version, build) → JSON `result_code` | REA `ev_e86c330799c17c202d8e78df31a99c3df030c26208f1f1fc7131a854d862a990` | CONFIRMED (static) |
| E-15 | WebView: JS bridge `viewSource`, 「不正なページ」 kill, `?transactionid=`/`?relogin=` re-login, `native://logout|autologin`, `tel:` | REA `ev_692046666c04ba1cb6bfd9d737f2b60eed3f2815e6923ba4c006bb5a3affc099` | CONFIRMED (static) |
| E-16 | `shifucon`/`sc-beta` hosts use `staffpage_app/`; PPIH calls R-Shift 「シフコン」 (100k+ IDs, 1,240 sites) | `Common.getStaffPageUrl`; PR TIMES 162 | CONFIRMED (each); link INFERRED (high) |
| E-17 | 4-level org (ブロック/エリア/サブエリア/店舗) + 部門; 兼務レベル drives permissions/display | PR TIMES 147; screen `103_1` | CONFIRMED |
| E-18 | Priority masters 担当作業 / 勤務可能シフト use ◎○△ blank × ; CSV/Excel bulk upload | PR TIMES 158 | CONFIRMED |
| E-19 | Screens: 人員配置チェック, 必要人時の定義 (15-min, 曜日/イベント日), 作業別人時管理表 (FY from April), AIかんたん設定, skill map, leave popover | `manager-ui-screens-prtimes.jpg` | CONFIRMED (vendor screenshots) |
| E-20 | AIかんたん設定 derives per-slot required headcount, shift patterns, per-employee hours/days off/max consecutive days by statistics | PR TIMES 142, screen `142_1` | CONFIRMED |
| E-21 | Ops: 5-person team, 15-min daytime response, 99.99 % trailing-year uptime, AWS scale-up | PR TIMES 070 | CONFIRMED (vendor claim) |
| E-22 | 2026-10-21 emergency stop of service + site for middleware CVEs | `news/20261022_001`, Play replies | CONFIRMED |
| E-23 | R-Kintai SAML 2.0 SSO (Azure AD, Okta, Google Workspace); payroll CSV columns configurable | PR TIMES 079, FAQ | CONFIRMED; R-Shift SSO UNKNOWN |
| E-24 | 2016 UI: Make Shift + Regi Plan option, by-employee / by-lane views, drag-drop, auto breaks | `youtube-2016-intro-sheet{1,2}.jpg` | CONFIRMED (historical) |

## Open unknowns

- U-01 Engine weights, solver, decomposition, runtime limits, シフト診断 formula.
- U-02 Post-login HTML of staff screens; ~760 of ~800 manager settings; labor-rule catalog; help/vacancy/message dialogs.
- U-03 Integration file layouts (attendance, POS, HR, past-shift upload).
- U-04 「新R-Shift」 UI (demoed 2026-09/10, not public).
- U-05 Whether R-Shift itself supports SAML SSO.
