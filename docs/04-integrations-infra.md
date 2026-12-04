# Integrations, infrastructure and operations

## Integrations

| Link | What is public | Format | Status |
| --- | --- | --- | --- |
| Attendance (勤怠) | "Any vendor" link; removes double entry | Not stated | CONFIRMED claim, format UNKNOWN |
| Payroll | "Download the data the payroll system needs; CSV columns can be changed to fit the payroll system" (FAQ). R-Kintai adds rounding settings so its payroll CSV matches the payroll IF spec unchanged (`prtimes`, 2026-09). | CSV, configurable columns | CONFIRMED |
| POS | Hourly sales and item counts → register forecast | Not stated | CONFIRMED claim |
| HR master | Customer HR data updates the employee master | Not stated | CONFIRMED claim |
| Bulk masters | Store master, company org, 担当作業 and 勤務可能シフト uploads | CSV or Excel | CONFIRMED (`prtimes 147, 158`) |
| Past shifts | Upload for AIかんたん設定 | Not stated (Excel/CSV implied) | CONFIRMED feature |
| Export | Shift table and settings | Excel, CSV | CONFIRMED |
| SSO | R-Kintai: SAML 2.0 (Azure AD, Okta, Google Workspace), coexisting with ID/password; "with R-Shift, one ID management". R-Shift's own SSO is not stated. | SAML 2.0 | CONFIRMED for R-Kintai, UNKNOWN for R-Shift |
| R-series | R-Shift + R-Kintai + R-Board (AI BI) + R-Labor (labor-cost budget) share data | Internal | CONFIRMED (`prtimes 052, 059, 166`) |
| Email | Sent through an external mail delivery platform; a 2026-02-24 Microsoft-domain bounce incident was resolved by the provider, and some time-sensitive mails were deliberately not resent | SMTP via SaaS | CONFIRMED (`news/20260225_001`) |

Typical requirements across 300+ customizations: links to existing sales, HR and attendance systems; budget and KPI-linked staffing; complex employment rules. `prtimes 115`

## Infrastructure

| Fact | Evidence | Status |
| --- | --- | --- |
| Tenants on `<tenant>.app.rshift.jp`, plus `*.stg` and `*.dev` | CT log | CONFIRMED |
| Edge tenant gate: CloudFront + Lambda@Edge returns 403 `Invalid Tenant` | Response headers | CONFIRMED |
| App is PHP server-rendered: `frontparts/login_check.php`, `forgot.php`, `staffpage/` | APK constants | CONFIRMED |
| Cloud infra on AWS, scaled up on load ("compared with our former client-server base") | `prtimes 070`, job ads (AWS infra role) | CONFIRMED |
| Languages and frameworks used company-wide: PHP, Python, JS/TS, Swift, Kotlin; Django, Flask, FastAPI, React, Vue, Angular, jQuery; Linux, Docker; GitHub Actions CI; AWS CD | `recruit/entry-info/entry-mid` | CONFIRMED (company-wide, not per product) |
| DB: SQL (the 人時管理表 rewrite is described as an SQL redesign); engine unnamed. Earlier job ads mention SQL Server and PostgreSQL. | `prtimes 103`, E-12 | INFERRED |
| R-Kintai monitored with Datadog | `prtimes` (Datadog release) | CONFIRMED (R-Kintai) |
| Middleware CVEs (CVE-2026-109618/-109619) forced an emergency stop of R-Shift and the site on 2026-10-21 20:30 → site back 10-22 13:59; intrusion investigation ongoing | `news/20261022_001`, Play replies | CONFIRMED |
| Certifications: Privacy Mark, ISMS ISO/IEC 27001 (2026-04, scope: cloud solution services) | `news/20260422_002` | CONFIRMED |
| Client support: Chrome (recommended) or Edge on Windows 10/11; Mac unverified; 2 GB min / 4 GB RAM; 10/1 Mbps min. App: iOS/iPadOS 15+, Android 11+. | `client_spec.php` | CONFIRMED |

## Operations

From `prtimes 070`, 2025-12:

- 5-person dedicated operations team.
- Daytime first response within 15 min of an alert; nights and holidays handled on notification.
- 99.99 % availability over the trailing year (vendor estimate). "No full-service outage to date."
- Example incidents:
  - a runaway batch caused high CPU; it was killed, the instance scaled up overnight, and the service was stable within about 2 h;
  - disk pressure was cleared within 1 h.
- Every incident gets a root-cause review that leads to new monitoring rules and runbook updates.
- Daily 02:00–04:00 maintenance window per tenant (Play replies).
- Support: AI chat (generative-AI help built with Hakky, 2024-06), a weekly 15-min live stream 「週イチLive！いまココR」, a support desk group (2026-06), a user community site R-LABO (beta 2026-03), user meetups, and video manuals on `v-manual.rshift.jp` (restricted).

## Company

- OM Network, founded 2002 in Niigata.
- 73 employees, 100 % in-house development, average age 32 (`recruit/data`).
- Joined the Plus Alpha Consulting group in 2024; Takashi Nakai became representative director in 2026 (`hstory`).
- Scale claims:
  - 25,000+ stores and 690k–700k users (2025-11);
  - 7 consecutive years "No.1" among retailers with 1,000+ IDs (TSR survey).
