# R-Shift reverse engineering — deck truth ledger

Every number on a slide comes from this table. Update it first, then the deck.

- **Audience:** internal review of the reverse-engineering work. Delivery language: English, with Japanese product terms kept verbatim.
- **Spine:** Public evidence lets us *know* 58 % of R-Shift and *replicate* 39 %. We rebuilt and verified 28 % (27.8), which is 72 % of that ceiling after the 2026-12-05 audit added 10 claims. The rest is either on the next-push list or never leaves the vendor's servers.
- **Visual truth:**
  - R-Shift palette from `server/rshift/static/rshift.css`: teal `#13968f`, deep `#0b3f3d`, rail `#24343a`, ink `#1d2a30`, bands `#d9534f / #f39a2b / #6fb3ea / #2f7fd8`.
  - Vendor screens appear only as evidence crops from PR TIMES images (`evidence/public-recon/2026-12-04/manager-ui-screens-prtimes.jpg`).

## Capability status

| Capability | Status | Wording |
| --- | --- | --- |
| Edge gate, maintenance window, IP allow-list | Built in app | "runs" |
| App login handshake + ticket + relogin | Built; replayed by `scripts/shell_sim.py` | "replayed over HTTP", never "runs on a phone" |
| Staff phone portal | Built in app | |
| 21 manager screens | Built in app | |
| Monthly + daily CP-SAT engines, easy-setup, register forecast, rules, diagnosis | Built in app | weights are our design |
| Native Android / iOS shell | Planned next | |
| AI help chat, 2人制 lanes, request comments, consent screen, notification list | Planned next | |

## Sourced numbers

| Claim | Scope / date | Source |
| --- | --- | --- |
| Know-what 58 %, replica ceiling 39 % (38.9), first pass 30 % | whole product, weighted, 2026-12-04 | `docs/00-feasibility.md` |
| Plane weights: staff 12, manager 35, engine 25, integrations 15, infra 5, marketing 3 | | same |
| Rebuilt 27.8 % of 38.9 % = 72 % of ceiling; 136 scored claims, 74 % of claims (was 29.1 % / 75 % on 126 claims before the audit) | commit `db15154`, 2026-12-05 | `docs/TRACEABILITY.md` via `scripts/trace_score.py` |
| Coverage by plane: staff 62, manager 81, engines 81, integrations 88, edge 88, marketing 0 | | same |
| Audit 2026-12-05: Wayback pull (105 pre-2024 + 189 latest pages, 70 images) and decoded APK resources; vendor login wording confirmed by two sources and matched; trial terms clause 14(2) forbid analysis | | `docs/06-gap-audit.md` |
| Corpus: 319-page crawl, 99 PR TIMES releases + 378 images (8 real UI screens), 16-page brochure, 35 Play reviews / 33 vendor replies, 73 App Store reviews + 14 screenshots, 2016 video, ~1.4M chars of SEO columns with near-zero yield | | `docs/05-public-corpus.md` |
| APK: Play 1.0.21 + owner XAPK 1.0.19, same signer, 24 first-party classes | | `docs/01-staff-app.md`, E-13 |
| 25,000+ stores, ~700k users, from ¥100k / month, 300+ customizations | vendor claims | `docs/00-feasibility.md`, `docs/04` |
| Rebuild size: ~3.5k lines Python, 35 templates (22 manager), ~1.5k lines JS/CSS, 51 tests | commit `db15154` | `wc -l` |
| Verify: pytest 51/51, UI walk 15/15, shell replay `result_code 0`, hygiene clean; runs 1 and 2 at `db15154`, clean tree; 43/43 must-haves. Hygiene = no vendor company name, vendor-domain link or byte-identical vendor file (the R-Shift name is kept by owner decision) | 2026-12-05 | `evidence/verify/run-{1,2}/SUMMARY.txt` |
| Monthly solve: Tokyo 10.1 s, fill 97.9 %, requests honored 97.9 %; Yokohama 96.2 %; Osaka 92.4 % | seed demo, run 2 | `evidence/verify/run-2/seed.json` |
| Labor-rule violations: 57 R01 + 9 R02 before rules became hard constraints, 0 after in the engine test month (`test_monthly_labor_rules_clean`). The UI demo month still flags 2 possible violations, so never say "zero everywhere" | build log + run-2 `monthly-auto.png` | tests, screenshots |
