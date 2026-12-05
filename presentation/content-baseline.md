# R-Shift reverse engineering — deck truth ledger

Every number on a slide comes from this table. Update it first, then the deck.

- **Audience:** internal review of the reverse-engineering work. Delivery language: English, with Japanese product terms kept verbatim.
- **Spine:** Public evidence lets us *know* 58 % of R-Shift and *replicate* 39 %. We rebuilt and verified 30 % (29.7), which is 76 % of that ceiling after the engine push on 2026-12-05 (the audit first added 30 claims, which dropped the score to 62 %; building them raised it to 76 %). The rest is either on the next-push list or never leaves the vendor's servers.
- **Visual truth:**
  - R-Shift palette from `server/rshift/static/rshift.css`: teal `#13968f`, deep `#0b3f3d`, rail `#24343a`, ink `#1d2a30`, bands `#d9534f / #f39a2b / #6fb3ea / #2f7fd8`.
  - Vendor screens appear only as evidence crops from PR TIMES images (`evidence/public-recon/2026-12-04/manager-ui-screens-prtimes.jpg`).

## Capability status

| Capability | Status | Wording |
| --- | --- | --- |
| Edge gate, maintenance window, IP allow-list | Built in app | "runs" |
| App login handshake + ticket + relogin | Built; replayed by `scripts/shell_sim.py` | "replayed over HTTP", never "runs on a phone" |
| Staff phone portal | Built in app | |
| 28 manager screens | Built in app | |
| Monthly + daily CP-SAT engines, easy-setup, register forecast, rules, diagnosis | Built in app | weights are our design |
| Industry settings (資格者常時, 新人指導, パワーバランス, 遅番均等, 明け, 24h, ピークタイム, 人件費予算, 作業間隔, グループ休憩), driver modes (売上予算 / 入電数 / 予約数), weather-linked forecast, 予実 reports | Built in app (engine push) | weights and factor formulas are our design |
| Native Android / iOS shell | Planned next | |
| AI help chat, 2人制 lanes, request comments, consent screen, notification list | Planned next | |

## Sourced numbers

| Claim | Scope / date | Source |
| --- | --- | --- |
| Know-what 58 %, replica ceiling 39 % (38.9), first pass 30 % | whole product, weighted, 2026-12-04 | `docs/00-feasibility.md` |
| Plane weights: staff 12, manager 35, engine 25, integrations 15, infra 5, marketing 3 | | same |
| Rebuilt 29.7 % of 38.9 % = 76 % of ceiling; 156 scored claims, 79 % of claims (72 % on 136 claims at `db15154`; 62 % once the homepage feature block added 20 unbuilt claims) | commit `33b6b3f`, 2026-12-05 | `docs/TRACEABILITY.md` via `scripts/trace_score.py` |
| Coverage by plane: staff 62, manager 81, engines 100 (32/32), integrations 88, edge 88, marketing 0 | | same |
| Engine push measurements: weather-linked forecast holdout MAPE 6.5 % vs 11.3 % without weather; 遅番 share spread 14.2 vs 32.5 points without balancing; register variance flags Osaka at +49 % (test seed) / +50 % (live demo seed) at a 10 % threshold | seed demo, 2026-12-05 | `tests/test_industry.py`, `docs/06-gap-audit.md` |
| Audit 2026-12-05: Wayback pull (105 pre-2024 + 189 latest pages, 70 images) and decoded APK resources; vendor login wording confirmed by two sources and matched; trial terms clause 14(2) forbid analysis | | `docs/06-gap-audit.md` |
| Corpus: 319-page crawl, 99 PR TIMES releases + 378 images (8 real UI screens), 16-page brochure, 35 Play reviews / 33 vendor replies, 73 App Store reviews + 14 screenshots, 2016 video, ~1.4M chars of SEO columns with near-zero yield | | `docs/05-public-corpus.md` |
| APK: Play 1.0.21 + owner XAPK 1.0.19, same signer, 24 first-party classes | | `docs/01-staff-app.md`, E-13 |
| 25,000+ stores, ~700k users, from ¥100k / month, 300+ customizations | vendor claims | `docs/00-feasibility.md`, `docs/04` |
| Rebuild size: ~4.6k lines Python, 42 templates (28 manager screens), 73 tests | commit `33b6b3f` | `wc -l`, pytest |
| Verify: pytest 73/73, UI walk 16/16, shell replay `result_code 0`, hygiene clean; runs 1 and 2 at `33b6b3f`, clean tree; 59/59 must-haves plus the one should-have. Hygiene = no vendor company name, vendor-domain link or byte-identical vendor file (the R-Shift name is kept by owner decision) | 2026-12-05 | `evidence/verify/run-{1,2}/SUMMARY.txt` |
| Monthly solve: Tokyo 10.3 s, fill 94.3 %, requests honored 91.7 %, 0 licensed-person gaps, ¥3.07M planned against a ¥3.3M budget; Yokohama 96.2 %; Osaka 92.3 %. Across the last three verify seeds Tokyo fill ran 93.4–94.9 % and requests 91.7–100 % (97.9 % fill before the engine push added the licensed-person, power-floor and budget rules) | seed demo, run 2 at `33b6b3f` | `evidence/verify/run-2/seed.json` |
| Labor-rule violations: 57 R01 + 9 R02 before rules became hard constraints, 0 after in the engine test month (`test_monthly_labor_rules_clean`). The UI demo month still flags 2 possible violations, so never say "zero everywhere" | build log + run-2 `monthly-auto.png` | tests, screenshots |
