# D-Crew

Retail workforce optimization for multi-store supermarkets: when, where and how many staff to deploy against sales and workload. The working product is a clean-room reconstruction of R-Shift (アールシフト, OM Network), built from public evidence only.

Public evidence supports a faithful replica of **≈39 %** and describes **≈58 %** of what R-Shift does. The rest runs server-side behind per-tenant hosts.

- Start here: [`docs/00-feasibility.md`](docs/00-feasibility.md)
- Planes: [staff app](docs/01-staff-app.md) · [manager](docs/02-manager-plane.md) · [engine](docs/03-engine.md) · [integrations & infra](docs/04-integrations-infra.md) · [corpus](docs/05-public-corpus.md)
- Evidence: [`docs/EVIDENCE-LEDGER.md`](docs/EVIDENCE-LEDGER.md), [`evidence/`](evidence/)
- Raw HTML, release pages, images, brochure and APKs: `artifacts/` (gitignored)

## The rebuild

A clean-room reconstruction written from [`docs/SPEC.md`](docs/SPEC.md) and verified against [`docs/PARITY-CHECKLIST.md`](docs/PARITY-CHECKLIST.md). It reproduces the behavior the public evidence shows, under its own name, mark and palette. No vendor code, assets or text.

| Plane | What runs |
| --- | --- |
| Edge | Tenant-per-subdomain gate (`403 Access Denied: Invalid Tenant`), 02:00–04:00 maintenance window, IP allow-list with the app exemption |
| App contract | The shipped Android shell's exact handshake: `get_transactionid` → `login_app` (`result_code` 0/1/2/3/9) → single-use WebView ticket → `?relogin=` / 「不正なページ」 handling. `scripts/shell_sim.py` replays it |
| Staff portal | Phone-first pages: request form (two-column flow, weekday prefill, overwrite-on-submit), confirmed shifts, daily tasks, vacancies, messages, settings, `native://logout` |
| Manager / HQ | 17 screens behind a 10-item icon rail: 月間シフト表 (過不足 row, ⚠, ⓘ leave popover, cell lock, 自動作成, 確定), 人員配置チェック, 日別シフト表 (従業員別 / レジ別, drag-paint), 必要人時 timeline, 作業別人時管理表, AIかんたん設定, masters, file I/O, 欠員募集, 店舗間ヘルプ, diagnosis, analysis, labor-rule rollup, 予実, register plan, pairing QR |
| Engines | OR-Tools CP-SAT monthly roster (labor rules as hard constraints) and daily task assignment (skills, caps, hourly register rotation, rank-weighted shortage, auto breaks); statistical easy-setup; EWMA register forecast; R01–R08 checks; 100-point diagnosis |

Stack: FastAPI + Jinja2 (server-rendered, like the original), SQLite, OR-Tools, openpyxl, Playwright for the UI walk.

```bash
uv venv .venv && uv pip install -p .venv/bin/python -r requirements.txt && .venv/bin/python -m playwright install chromium
```

```bash
scripts/run.sh
```

Then open `http://demo.localhost:8077/` (second tenant: `kita.localhost`). Demo logins are listed in `server/rshift/seed.py`. `RESEED=1` rebuilds the data; seeding plans and confirms the current month (about 40 s).

```bash
scripts/verify.sh 1
```

Runs pytest (planes E/D/O/S), seeds a fresh server, replays the app handshake over HTTP, walks the UI in Chromium and greps for vendor names. Reports and screenshots land in `evidence/verify/run-1/`. `scripts/tick_parity.py` then ticks [`docs/PARITY-CHECKLIST.md`](docs/PARITY-CHECKLIST.md) from runs 1 and 2.

**Status:** two consecutive runs at commit `33b6b3f` (2026-12-05, after the engine push built the homepage feature block: industry settings, weather-linked forecast and 予実 reports) passed every item (59 must-have + 1 should-have): pytest 73/73, UI walk 16/16. Traceability: 29.7 % of the real product out of a 38.9 % public ceiling (76 %), engines 32/32. Parity here means parity with the public evidence: about 39 % of the real product is publicly knowable well enough to replicate (see [`docs/00-feasibility.md`](docs/00-feasibility.md)). Server-side internals such as the vendor's exact objective weights stay our own design.

## Product direction

D-Crew covers four areas in one weekly cycle: sales forecast → required hours → automatic shifts → substitute matching → productivity review → next plan.

- **Shift management:** requested days off, working conditions, automatic shift creation
- **Staffing adjustments:** sudden absences, substitutes, cross-store support
- **Labor management:** hours, leave, compliance alerts
- **Productivity analytics:** 人時売上, 人時粗利, plan vs. actual

The roadmap runs shift platform → labor management and staffing optimization → productivity analytics → AI-driven store optimization.

- [Original concept memo](docs/proposal/労務管理を考える.md)
- [Strategy review](docs/strategy/strategy-review.md)
- [Flow atlas](atlas/README.md): the interactive map and its viewer. The first version is kept at `atlas/maps/dcrew-v1/`.
- [All docs](docs/README.md)
