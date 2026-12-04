# Evidence Ledger — `rshift`

| ID | Claim | Evidence | Status |
| --- | --- | --- | --- |
| E-01 | Tenants live at `<tenant>.app.rshift.jp`; stg/dev mirrors exist | `evidence/public-recon/2026-12-04/crt-sh-subdomains.txt` | CONFIRMED (static) |
| E-02 | Tenant gate is Lambda@Edge on CloudFront, rejects unknown tenant before app HTML | `curl -I x.app.rshift.jp` → `403`, `x-cache: LambdaGeneratedResponse`, body `Access Denied: Invalid Tenant` | CONFIRMED (observed response) |
| E-03 | Video manual host is access-restricted | `v-manual.rshift.jp` → nginx 403 | CONFIRMED |
| E-04 | Marketing site = WordPress on Sakura webaccel, REST disabled | headers, `wp-json` → `rest_disabled` | CONFIRMED |
| E-05 | Staff app ≈ 6.9 MB, min iOS 13, v1.0.22, rating 1.86 (229) | `itunes-lookup.json` | CONFIRMED |
| E-06 | Staff app renders server HTML in a WebView shell | screenshots + review strings (`不正な移動`, `このサイトは、スマホアプリ機能に対応していません`, QR pairing) | INFERRED (high); confirm via APK |
| E-07 | Daily 02:00–04:00 maintenance window | multiple reviews in `ios-app-store-reviews.json` | INFERRED (user-reported) |
| E-08 | Engine = mathematical optimization; objectives/constraints listed; 2026 rewrite −30 % avg / −90 % max | PR TIMES `000000130.000092212`, BrainPad case | CONFIRMED (vendor claim) |
| E-09 | Checkout-lane forecast POS → forecast → lanes → person-hours | PR TIMES `000000111.000092212` diagram | CONFIRMED (vendor claim) |
| E-10 | Trial: real operators only, ¥50k/¥100k, §14-2 forbids analysis | `trial_rule.php`, `test_apply.php` (digests in `artifact-digests.txt`) | CONFIRMED |
| E-11 | Brochure PDF publicly served, 1,477,582 bytes, last-modified 2026-04-01 | `HEAD wp-content/uploads/2026/04/R-Shift_ご紹介資料.pdf` | CONFIRMED (not downloaded) |
| E-12 | Stack: PHP/JS/Python, SQL Server/PostgreSQL; AWS next-gen platform in validation | job ads (Mynavi/Wantedly), PR TIMES `000000066` | INFERRED |

## Open unknowns

- U-01 Engine formulation, solver, tuning, runtime limits.
- U-02 Manager UI detail beyond ~10 low-res images; ~760 of the claimed 800 functions are unnamed.
- U-03 Integration file formats (attendance, POS, HR, Excel/CSV).
- U-04 "New R-Shift" UI/platform (demoed 2026-10, not public).
