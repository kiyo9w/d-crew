# REA-TASK — `rshift`

- **status**: `paused (public sources exhausted)`
- **next step**: `owner decision: Goal B/C clean-room rebuild (staff shell + manager screens + CP-SAT engine) from docs/01–04, or stop at Goal A`
- **category**: `web`
- **target**: R-Shift / アールシフト (OM Network) — enterprise retail shift-optimization SaaS + staff app
- **bundle_id / package**: `https://www.rshift.jp/` · tenants `*.app.rshift.jp` · iOS `jp.co.omnetwork.R-ShiftApp` (id1567166753, 1.0.22) · Android `jp.co.omnetwork.R_ShiftApp` (1.0.21 / 25)
- **version**: site captured 2026-12-04; Android 1.0.21 (Play) + 1.0.19 (owner XAPK); iOS 1.0.22; "new R-Shift" demoed 2026-09/10 (not public)
- **location**: `https://www.rshift.jp/`; APKs in `artifacts/apk/` (gitignored)
- **sha256**: base.apk 1.0.21 `bfd8636143638fcf2bdcbd661778483e3f4410652c035f602f6caa5a8ec313f8`; XAPK `66e1958fab96d566e506da7e2933d11130b6578d213a8d01c1f9a2685a044cc0`; others in [`evidence/public-recon/2026-12-04/artifact-digests.txt`](evidence/public-recon/2026-12-04/artifact-digests.txt)
- **signature**: APK v2+v3, signer `82e8a8338dab7eea3925a585107b7c075e93f3eaa7bc1f7b7cb7c5c6ca1d7d5b`, Play SourceStamp `3257d599…` ([`evidence/apk/signing-verification.txt`](evidence/apk/signing-verification.txt))
- **goal**: `A` done; B/C pending owner decision
- **route**: `web` (public recon + crawl) → `android` (REA `inspect_android_package` / class / method)
- **scope**: Whole-product reachability estimate from public evidence only

## Progress Log

- [x] `0 RESUME` — New target; checked `CATALOG.md`, gorg/dub conventions
- [x] `1 SCOPE` — Identity locked (vendor, store IDs, subdomains, trial terms)
- [x] `2 ENV` — curl crawl, Play `batchexecute` reviews, yt-dlp/ffmpeg, REA Android + apksigner/aapt2
- [x] `3 ROUTE` — CT log, edge fingerprint, 319-page crawl, 99 releases + 378 images, brochure, 2016 video, App Store + Play reviews, APK
- [x] `4 TRACE` — Staff plane traced end to end (QR → login handshake → WebView → push/deep links); manager/engine planes traced only through vendor text and screenshots (server-side)
- [x] `5 REPORT` — [`docs/00-feasibility.md`](docs/00-feasibility.md) (faithful replica ≈39 % after mining everything public, headroom ≈41 %; know-what ≈58 %), plane docs 01–05, [`docs/EVIDENCE-LEDGER.md`](docs/EVIDENCE-LEDGER.md) E-01…E-24
- [ ] `6 BUILD` — Not started
- [x] `7 REPO` — Local commits; `CATALOG.md` row updated
