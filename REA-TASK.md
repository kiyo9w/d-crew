# REA-TASK — `rshift`

- **status**: `paused (feasibility complete)`
- **next step**: `owner decision: approve APK download (step 1) and brochure PDF fetch (step 2) from docs/00-feasibility.md escalation ladder`
- **category**: `web`
- **target**: R-Shift / アールシフト (OM Network) — enterprise retail shift-optimization SaaS + staff app
- **bundle_id / package**: `https://www.rshift.jp/` · tenants `*.app.rshift.jp` · iOS `jp.co.omnetwork.R-ShiftApp` (id1567166753, 1.0.22) · Android `jp.co.omnetwork.R_ShiftApp`
- **version**: marketing site captured 2026-12-04; iOS 1.0.22 (2026-11-30); "new R-Shift" demoed 2026-10 (not public)
- **location**: `https://www.rshift.jp/`
- **sha256**: see [`evidence/public-recon/2026-12-04/artifact-digests.txt`](evidence/public-recon/2026-12-04/artifact-digests.txt)
- **signature**: `n/a` (HTTPS; app binaries not yet acquired)
- **goal**: `A` (feasibility + public-surface proof); B/C pending owner decision
- **route**: `web` (static public recon) → `android` (pending APK)
- **scope**: Whole-product reachability estimate from public evidence only

## Progress Log

- [x] `0 RESUME` — New target; checked `CATALOG.md`, gorg/dub conventions
- [x] `1 SCOPE` — Identity locked (vendor, store IDs, subdomains, trial terms)
- [x] `2 ENV` — curl/WebSearch only; REA not needed yet (no client artifact acquired)
- [x] `3 ROUTE` — CT log, edge fingerprint, WP sitemap, 175 PR TIMES IDs (≈100 live), App Store metadata/screens/73 reviews
- [ ] `4 TRACE` — Blocked: product planes are server-side behind tenant gate; staff app APK pending approval
- [x] `5 REPORT` — [`docs/00-feasibility.md`](docs/00-feasibility.md) (faithful replica ≈30 % now / ≈40 % public ceiling; know-what ≈58 %), [`docs/EVIDENCE-LEDGER.md`](docs/EVIDENCE-LEDGER.md)
- [ ] `6 BUILD` — Not started
- [x] `7 REPO` — Local commit; `CATALOG.md` row added
