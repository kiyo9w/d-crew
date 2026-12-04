# R-Shift (アールシフト): how far can public reverse engineering reach?

Recon date: 2026-12-04. Mode: public, unauthenticated, static first. No tenant enumeration, no login attempts, no form submissions.

**Update (same day, second pass):** the owner approved mining everything public. The Android APK (Play 1.0.21 + the owner's 1.0.19 XAPK, both verified vendor-signed), the brochure PDF, all 99 PR TIMES releases + 378 images, the full site crawl (319 pages), 35 Play reviews with developer replies and the 2016 intro video are now mined. Per-plane detail: [01 staff app](01-staff-app.md), [02 manager plane](02-manager-plane.md), [03 engine](03-engine.md), [04 integrations & infra](04-integrations-infra.md), [05 corpus inventory](05-public-corpus.md).

## Verdict

Two different questions sit under "how much can we reach". Public text answers the first one well and the second one poorly.

| Axis | First pass | **After mining everything public** | Remaining public headroom | Meaning |
| --- | --- | --- | --- | --- |
| **A. Know what it does** (workflows, features, problem class) | ≈ 50 % | **≈ 58 %** | ≈ 60 % | Enough to write a credible SPEC of the same product category. |
| **B. Replicate it faithfully** (behavior + UI + engine output, each item citable) | ≈ 30 % | **≈ 39 %** | ≈ 41 % | The number for "as close to the live product as possible". |
| Hypothetical paid trial | — | ≈ 65–70 % on B | **Excluded.** Trial is only for real retail/service operators and its terms forbid analysis (§14-2) and disclosure (§9). Even then it is black-box: the server never sends code. |

The second pass landed within 1–2 points of the predicted ceiling: public sources are now essentially exhausted. What moved B by 9 points: the APK's full login/session contract (+1.6), eight real manager screenshots with field names, the org hierarchy and priority masters (+4.2), engine I/O for AIかんたん設定 and register opening (+1.3), CSV/Excel upload and SAML facts (+0.9), and stack/ops/incident facts (+0.8).

The first version of this report quoted ≈ 30 % as "reachable from public evidence". That number really scored axis B **from what had been read**. About 70 of 99 releases, the case-study page and the brochure were unmined, so the public ceiling is ≈ 40 %, not 36–38 %.

### Why axis B stays low despite ~100 press releases

1. **Volume is not specification.** Of 99 live PR TIMES releases, 32 are about R-Shift or its customers. 29 are culture/HR (rice, company trips, scholarships) and 38 cover other products or internal AI work. The R-Shift ones contain about 138 behavior-level sentences, nearly all of them describing *what* and *outcome*: "infers settings from past shifts", "20× faster aggregation", "warns on labor-rule violations". They almost never state *rules*: which thresholds, which formula, what the screen does on edge cases.
2. **No code ever reaches a client.** This was the thing that "blocks" the code: nothing is obfuscated, it simply never ships. The server renders HTML (PHP, inferred), the engine runs server-side, and the mobile app is a thin shell. Imprint's APK shipped its logic (964 classes); Gorg shipped JS chunks, a helper and a skills tarball. Here, even a logged-in user would only receive rendered output.
3. **The main screen is not observable.** The manager UI, where ~60 % of the value lives, is visible only through ~15–20 low-res marketing images. Some of them are explicitly labeled "Sample ※実際のものではありません".
4. **The engine is described by class, not by formulation.** Objectives (coverage, priority, spread) and constraint types are public. The weights, solver, decomposition and time limits are not, and output parity cannot be measured without their data.
5. **Customer-specific behavior is a large, invisible share.** 300+ customizations are claimed, and PPIH's "シフコン" is a heavily tailored instance.

## What R-Shift is (CONFIRMED, public)

- Vendor: オーエムネットワーク株式会社 (OM Network, Niigata; 73 staff per the 2025 recruit page, 100 % in-house development). Sibling products: R-Kintai (attendance), R-Board (AI BI, React + FastAPI, built with Claude Code), R-Base (core; AS/400 legacy). `prtimes 98, 102, 163`
- Claims: 25,000 stores, 700,000 users, 7 years "No.1" among retailers with 1,000+ IDs (TSR survey), average 172 stores per customer. `index.html`, `prtimes 103`
- Pricing: from ¥100k/month; examples include a 500-staff supermarket at ¥350k, 1,500-staff fitness at ¥750k, a 300-seat call center at ¥240k, and 700-staff amusement at ¥500k. The initial fee is quoted separately. `index.html #plan`
- Customers: PPIH/Don Quijote ("シフコン", 100k+ IDs), Loft, Round1, Seijo Ishii, Yamada, Joshin (8,500 staff), Denny's, KDDI Evolva, Tokyu Store, Geo, Alpen and others. `index.html`, `prtimes 162, 154, 174`
- A new R-Shift (new UI and platform) was first demoed in October 2026, and an AWS-based next-gen platform is under validation. The target is mid-migration. `prtimes 166, 66`

## Plane-by-plane reachability

Weights reflect each plane's share of the product a customer pays for.

| # | Plane | Weight | Public evidence | Reach | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Marketing site (WordPress, `www.rshift.jp`) | 3 % | Full HTML, sitemap (175 blog + 48 posts), FAQ, EN LP | 95 % | CONFIRMED. Low value. |
| 2 | Staff app: request shifts, view confirmed shift, daily task schedule, notices, push, vacancy calls, QR tenant pairing | 12 % | Decompiled APK (login handshake, form fields, session markers, push payload, deep links, PPIH portal switch), 14 store screenshots, 73 iOS + 35 Play reviews with vendor replies | 65 → **78 %** | Shell CONFIRMED; post-login HTML screens UNKNOWN |
| 3 | Manager / HQ web app: monthly grid, daily task timeline, labor-law warnings, cross-store help, vacancy broadcast, messages, Excel/CSV export, 800 settings | 35 % | 17 named features, 8 real screenshots with field names (人員配置チェック, 必要人時タイムライン, 作業別人時管理表, AIかんたん設定, skill map, leave popover), 4-level org model, ◎○△×-priority masters, 2016 video, brochure | 20 → **32 %** | Layout of ~8 screens CONFIRMED; ~760 settings, rules, most dialogs UNKNOWN |
| 4 | Optimization engine: monthly auto-create (fastest 1 min), daily task auto-assign, checkout-lane forecast from POS, AIかんたん設定, シフト診断 | 25 % | Objective/constraint classes, I/O of each engine function, hourly register rotation, AIかんたん設定 outputs, timing numbers | 35 → **40 %** | Class + I/O CONFIRMED; weights, solver, formula UNKNOWN |
| 5 | Integrations and tenancy | 15 % | CSV/Excel bulk uploads named, configurable payroll CSV, R-Kintai SAML 2.0, mail platform; still no file layouts | 12 → **18 %** | Mostly UNKNOWN in format |
| 6 | Infra and ops | 5 % | CT log, edge gate, PHP endpoints, AWS, company stack, ops team/SLA, maintenance window, incidents, client spec | 40 → **55 %** | Mostly CONFIRMED |
| | **Weighted total** | 100 % | | 30 → **≈ 39 %** | |

Calculation (axis B, after mining): 0.03×95 + 0.12×78 + 0.35×32 + 0.25×40 + 0.15×18 + 0.05×55 = 2.85 + 9.36 + 11.20 + 10.00 + 2.70 + 2.75 = **38.9 %**.

Remaining public headroom on B (≈ 41 %): staff 80 (store screenshots could be redrawn more carefully), manager 35 (a few case-page images), engine 42, integrations 20, infra 60.

Axis A (know what it does), after mining: marketing 100, staff 90, manager 62, engine 55, integrations 35, infra 60 → 3.0 + 10.8 + 21.7 + 13.75 + 5.25 + 3.0 = **≈ 58 %** (headroom ≈ 60 %).

## Compared with earlier targets

No other target in this catalog was scored on whole-product reach. Their "100 % parity" figures are per-feature within a narrow scope (Dub: dropdown + pricing; Raycast: clipboard history). So "lowest score" cannot be stated as a number. What can be compared is access:

| Access type | Targets | Code readable | Main UI observable live |
| --- | --- | --- | --- |
| Shipped binary or app bundle | Clipo, GaBee, OneNotch, Raycast, Imprint, Epop, language-apps | yes | yes |
| Served JS / downloadable helper | Gorg, Dub, LoveFace, Doodles, Tellstory, Yunit | yes | yes |
| Runtime walkthrough only | Horos, Moonly, Deepstash | no | yes (as a normal user) |
| **Sales-gated server-rendered SaaS** | **R-Shift** | **no** | **no** (staff side only, via store screenshots) |

R-Shift is the only target missing both. On access it is the weakest in the catalog; on a whole-product percentage there is nothing to compare against yet.

## Key findings with evidence

### Infra and tenancy (CONFIRMED static, from public responses)

- CT log (`evidence/public-recon/2026-12-04/crt-sh-subdomains.txt`): `*.app.rshift.jp` (prod tenants), `*.stg.rshift.jp`, `*.dev.rshift.jp`, `v-manual.rshift.jp` + `v-manual-data.rshift.jp` (video manual), `event.rshift.jp` (Studio.Design LP).
- `<anything>.app.rshift.jp` returns `403 Access Denied: Invalid Tenant`, generated by Lambda@Edge on CloudFront (`x-cache: LambdaGeneratedResponse`). The tenant gate sits at the edge before any app HTML, so no app JS is served without a valid tenant name. Staging behaves the same way.
- `v-manual.rshift.jp` returns nginx 403, so the manual is IP- or auth-restricted. The manual is customer-only. (The "R-LABO" user site from `prtimes 43` is gated the same way through `rlabo_form.php`.)
- The marketing site is WordPress on Sakura (`webaccel.jp`). The REST API is disabled (`rest_disabled`).
- Stack per job ads: PHP, JavaScript, Python, SQL Server, PostgreSQL, Windows/Linux, with AWS for new work. INFERRED: the current product is a long-lived PHP server-rendered app on SQL Server or PostgreSQL, behind CloudFront.

### Staff app is a thin shell over server-rendered pages (CONFIRMED by APK, see [01-staff-app.md](01-staff-app.md))

The signals all point the same way:

- Small binary: iOS `jp.co.omnetwork.R-ShiftApp` 1.0.22 is 6.87 MB (min iOS 13); Android `jp.co.omnetwork.R_ShiftApp` is about 7 MB with 100k+ installs. `itunes-lookup.json`
- The store screenshots show Bootstrap-like HTML tables with a "--- PAGE 1 ---" pager. The iPad set shows the same page laid out wide, the same as a browser. `ios-store-screens-1/2.png`
- Review wording:
  - Classic server-side token errors: "不正な移動" and "不正なアクセス" (CSRF/flow tokens).
  - A per-tenant switch: "このサイトは、スマホアプリ機能に対応していません".
  - Daily 02:00–04:00 maintenance.
  - Input lost on session timeout.
  - Password changed in the browser still works but fails in the app.
  - QR code pairing to a company, with only one company per device.
  - Opening the app lands on next month's request screen.
  - White screens. `ios-app-store-reviews.json`
- Overall rating 1.86/5 from 229 reviews. The reviews are a free, detailed behavior and bug spec for the staff plane.

Confirmed by the APK: 24 Kotlin classes, WebView + JS bridge, QR JSON `{name,url}`, FCM, `frontparts/login_check.php` transaction-ID handshake. One correction: 「このサイトは、スマホアプリに対応していません」 is the generic non-JSON-response error (usually a wrong connection URL), not a per-tenant capability switch.

### Engine (class CONFIRMED, internals UNKNOWN; see [03-engine.md](03-engine.md))

- "数理最適化" (mathematical optimization), with a BrainPad PoC. The stated goal is to minimize surplus staff while respecting peak/off-peak periods, days off, weekdays and labor conditions. `brainpad.co.jp case`
- Daily task assignment (`prtimes 130`):
  - Objectives: meet required headcount, fill high-priority tasks first, reduce imbalance.
  - Constraints: skills, inside working hours only, equipment caps, max continuous task time.
  - A 2026 rewrite cut the average solve time 30 % and the maximum 90 %+ (one example went from 120 s to 36 s).
  - Quality KPIs: fill rate, priority and spread.
- Checkout lanes: hourly POS sales and item counts plus a sales forecast give "lanes needed per hour", which gives person-hours, which feeds lane-level assignment. `prtimes 111` diagram.
- AIかんたん設定 learns each person's usual workdays, weekdays and time bands from uploaded past shifts. `prtimes 142`
- The same engine is reused for cinema screening plans and annual event scheduling, with Excel in and Excel out. `prtimes 118, 119`

So a CP-SAT or MIP rebuild can match the **problem class** exactly. Matching R-Shift's **outputs** cannot be measured without their data, and the 300+ customer-specific rules are invisible.

### Manager UI (partial; full detail in [02-manager-plane.md](02-manager-plane.md))

- Named feature inventory (`/product/`): monthly auto-create, task auto-assign, request collection, help (borrow staff from other stores), labor-law rule warnings plus an HQ compliance rollup, vacancy broadcast, skills, attendance link, POS link, シフト診断 100-point score, AIかんたん設定, HR data link, break rules (mid-shift, avoid peak), analytics across stores, messaging, Excel/CSV export.
- UI images (low-res, in `artifacts/raw/prtimg/`):
  - daily task timeline (staff rows × 30-min columns, color per task);
  - monthly grid;
  - skill radar profile;
  - AIかんたん設定 wizard;
  - task person-hours table;
  - leave-gap highlight on the monthly grid.
- About 800 standard functions are claimed; around 40 can be named from public sources (about 5 %). Second pass added 8 real screenshots with field-level detail (人員配置チェック, 必要人時タイムライン, 作業別人時管理表, AIかんたん設定, skill map, leave popover).

## Escalation ladder

| Step | Adds | New total | Cost / gate |
| --- | --- | --- | --- |
| 0. First pass (site, CT, stores, 175 release IDs, reviews) | | ≈ 30 % | done |
| 1. Android APK from Google Play + owner's XAPK, REA decompile | Staff-plane shell contract | +1.6 | **done** |
| 2. Brochure PDF (16 pp.) | Roles, pricing tiers; fewer screens than hoped | +0.5 | **done** |
| 3. All 99 releases + 378 images, 319-page crawl, Play reviews, 2016 video | Manager screens, masters, engine I/O, ops | +6.8 → **≈ 39 %** | **done** |
| 4. Attend the public webinars or "体験会" | Live screen viewing | +5 | Requires registering as a prospective business customer; the owner would be misrepresenting themselves if not one |
| 5. Paid trial (¥50k/30d or ¥100k/45d, 2 stores) | Real UI and engine outputs | → 65–70 % | **Not available**: eligibility is real operators only, and §14-2 bans analysis |
| Hard ceiling (never public) | Engine source, tuning, 300+ customizations, file formats, tenant data | ~30 % of the product | |

## What a rebuild would honestly look like

If the owner wants Goal B/C, the defensible framing is **"a clean-room retail shift-optimization SaaS informed by R-Shift's public surface"**, not "an R-Shift replica":

1. **Staff plane:** rebuild at high fidelity from screenshots and reviews, and fix the review complaints (no 02:00–04:00 outage, draft autosave, current-month landing, multi-employer support, bulk entry, widget).
2. **Manager plane:** build the 16 named features with original UI. The layout cues (monthly grid, 30-min task timeline, warning marks) are public; the exact visuals and interaction details are not.
3. **Engine:** CP-SAT for monthly rostering and for daily task assignment, using the published objective and constraint classes, plus a regression model for checkout lanes from POS. Measure against our own benchmarks; R-Shift's outputs stay UNKNOWN.
4. Exclude the brand, logos and trademarks, and any attempt to reach `*.app.rshift.jp` tenants.

## Boundaries kept

- No tenant names were guessed on `*.app.rshift.jp` or `*.stg/dev`; only the placeholder hosts `x.*`, `demo`, `www` were probed to read the gate response.
- No login pages, no customer data, no forms submitted.
- The APK was installed from Play on an emulator only to pull it; it was never opened against a tenant. The user-supplied XAPK was only inspected statically after its signer matched Play's. CryptService key material was not inspected.
- Third-party review text is stored without author names.
