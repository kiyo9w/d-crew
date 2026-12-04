# Public corpus inventory (mined 2026-12-04)

Raw copies are in gitignored `artifacts/` or the working dirs. Tools used: `curl` crawl (`crawl.py`), the Play web `batchexecute` RPC `UsvDTd` for reviews, `yt-dlp` + `ffmpeg` for the video, and REA + `apksigner` + `aapt2` for the APK.

| Source | Volume | Behavior-level yield | Notes |
| --- | --- | --- | --- |
| `www.rshift.jp` product pages | `index`, `product.php`, `client_spec.php`, `trial_rule.php`, FAQ, EN LP, `cases` | High | The official 17-feature list, client spec, trial scope, pricing range, case studies |
| `www.rshift.jp` news | 44 posts | Medium | Renewal (2024-02), AI chat (2024-06), outages (2025-11, 2026-02 mail, 2026-10 CVE), ISMS |
| `www.rshift.jp` SEO columns | ~110 blog + ~70 `*.php` columns, ~1.4M chars | **Near zero** | Generic "how to make shifts" content; product mentions are marketing paraphrases of `product.php` |
| PR TIMES (OM Network) | 99 live releases: 47 R-Shift/customer, 23 other products / AI work, 29 culture/HR | High for ~15 | Technical releases: 070 ops, 103 SQL, 111 registers, 115 customizations, 119 reuse, 130 engine, 131 skills, 142 AIかんたん設定, 147 兼務, 158 priority upload, 159 leave popover, 162 PPIH/シフコン, 166 new UI |
| PR TIMES images | 378 files | 8 real UI screenshots, ~6 diagrams | Montage: `evidence/public-recon/2026-12-04/manager-ui-screens-prtimes.jpg` |
| Brochure PDF | 16 pp. | Medium | Roles, pricing tiers, effect claims (creation time 100 → 25 %) |
| YouTube 2016 intro | 1 video (`W5zIBJ4D2dM`) | Medium | Old UI: monthly grid, auto-create button, smartphone requests, Regi Plan by-employee and by-lane views, drag-drop, auto breaks. Sheets in `evidence/`. |
| Google Play reviews | 35 reviews, 33 developer replies | **High** | Developer replies state server rules (maintenance, finalize gate, defaults, IP limits, URL rules). Names stripped. |
| App Store | 73 reviews, 14 screenshots, lookup metadata | Medium | From the first pass |
| Android APK 1.0.21 (Play) + 1.0.19 (user XAPK) | 24 first-party classes | **High** for the staff shell | Full login and session contract; `docs/01-staff-app.md` |
| `omnetwork.co.jp` | Company, history, recruit (job posts, role pages, numbers) | Medium | Product lineage 2006–2026; company-wide tech stack; data-scientist role |
| CT log, headers | — | Medium | Tenant layout, edge gate |

Not used, by boundary:

- Tenant hosts.
- `v-manual.rshift.jp`.
- R-LABO.
- Webinars and 体験会 (attending them requires posing as a prospect).
- The paid trial (§14-2 forbids analysis).
- APK mirror sites behind Cloudflare checks.
