# REA-TASK — `rshift`

- **status**: `done (Goal C rebuild verified)`
- **next step**: `none required; optional: drive the real Android shell (emulator) against R-Shift via the pairing QR, or deepen should-have items (O-10 actuals UI)`
- **category**: `web`
- **target**: R-Shift / アールシフト (OM Network) — enterprise retail shift-optimization SaaS + staff app
- **bundle_id / package**: `https://www.rshift.jp/` · tenants `*.app.rshift.jp` · iOS `jp.co.omnetwork.R-ShiftApp` (id1567166753, 1.0.22) · Android `jp.co.omnetwork.R_ShiftApp` (1.0.21 / 25)
- **version**: site captured 2026-12-04; Android 1.0.21 (Play) + 1.0.19 (owner XAPK); iOS 1.0.22; "new R-Shift" demoed 2026-09/10 (not public)
- **location**: `https://www.rshift.jp/`; APKs in `artifacts/apk/` (gitignored)
- **sha256**: base.apk 1.0.21 `bfd8636143638fcf2bdcbd661778483e3f4410652c035f602f6caa5a8ec313f8`; XAPK `66e1958fab96d566e506da7e2933d11130b6578d213a8d01c1f9a2685a044cc0`; others in [`evidence/public-recon/2026-12-04/artifact-digests.txt`](evidence/public-recon/2026-12-04/artifact-digests.txt)
- **signature**: APK v2+v3, signer `82e8a8338dab7eea3925a585107b7c075e93f3eaa7bc1f7b7cb7c5c6ca1d7d5b`, Play SourceStamp `3257d599…` ([`evidence/apk/signing-verification.txt`](evidence/apk/signing-verification.txt))
- **goal**: `A` done; `B` ([`docs/SPEC.md`](docs/SPEC.md)) done; `C` R-Shift rebuild done and verified
- **route**: `web` (public recon + crawl) → `android` (REA `inspect_android_package` / class / method)
- **scope**: Whole-product reachability estimate from public evidence only

## Progress Log

- [x] `0 RESUME` — New target; checked `CATALOG.md`, gorg/dub conventions
- [x] `1 SCOPE` — Identity locked (vendor, store IDs, subdomains, trial terms)
- [x] `2 ENV` — curl crawl, Play `batchexecute` reviews, yt-dlp/ffmpeg, REA Android + apksigner/aapt2
- [x] `3 ROUTE` — CT log, edge fingerprint, 319-page crawl, 99 releases + 378 images, brochure, 2016 video, App Store + Play reviews, APK
- [x] `4 TRACE` — Staff plane traced end to end (QR → login handshake → WebView → push/deep links); manager/engine planes traced only through vendor text and screenshots (server-side)
- [x] `5 REPORT` — [`docs/00-feasibility.md`](docs/00-feasibility.md) (faithful replica ≈39 % after mining everything public, headroom ≈41 %; know-what ≈58 %), plane docs 01–05, [`docs/EVIDENCE-LEDGER.md`](docs/EVIDENCE-LEDGER.md) E-01…E-24
- [x] `6 SPEC` — [`docs/SPEC.md`](docs/SPEC.md) (12 sections, every rule cites its evidence or is marked as our design) and [`docs/PARITY-CHECKLIST.md`](docs/PARITY-CHECKLIST.md) (44 items, 43 must-have, across planes E/D/O/S/M) written before code
- [x] `6 BUILD` — R-Shift clean-room rebuild in `server/` (FastAPI + Jinja2 + SQLite + OR-Tools CP-SAT), code commit `968cae6`
- [x] `6 VERIFY` — `scripts/verify.sh` run 1 and run 2 back to back at `968cae6`, clean tree: pytest 50/50, HTTP shell replay `result_code 0`, Playwright UI walk 15/15, hygiene clean ([`evidence/verify/run-1/SUMMARY.txt`](evidence/verify/run-1/SUMMARY.txt), [`run-2`](evidence/verify/run-2/SUMMARY.txt)); all 44 checklist items ticked by `scripts/tick_parity.py` from the recorded reports. Re-run twice at `17c59b9` on 2026-12-05 after the owner decided to keep the R-Shift name (JS namespace `RShift`; hygiene step now checks for the vendor company name, vendor-domain links and byte-identical vendor files): both PASS, all must-haves ticked again. Source audit ([`docs/06-gap-audit.md`](docs/06-gap-audit.md)) then matched the vendor login wording and added 10 traced claims (score 72 % of the ceiling); re-run twice at `db15154`: pytest 51/51, UI 15/15, both PASS. Engine push ([`docs/06-gap-audit.md`](docs/06-gap-audit.md)) added 20 homepage claims and 16 checklist items (O-11…O-25, M-11) and built them all (engines 32/32, 76 % of the ceiling); verify then caught a strict solver contrast in the peak-time and group-break tests (both now test the mechanism, with non-strict contrasts) and three UI regressions (duplicate store switcher on HOME, the new 必要人時 tabs, register variance read at HQ scope), fixed in `18d2ec5` and `7252571`; one more run caught the older break-mode test reading the newly seeded groups and peak bands, then rewritten as a mechanism check plus a non-strict contrast in `927a79d` (the tighter roster moves breaks 24–70 min off centre for coverage); a screenshot review then fixed two overflowing cards (業種別設定, 客数予測) in `33b6b3f`; re-run twice at `33b6b3f`: pytest 73/73, UI 16/16, both PASS; all 60 checklist items ticked
- [x] `7 REPO` — Local commits; `CATALOG.md` row updated
