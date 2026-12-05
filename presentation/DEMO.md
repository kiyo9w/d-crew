# R-Shift live demo

The deck is `presentation/rshift-reverse-engineering.pptx` (20 slides). This is the click path for slide 20.

## Start

From `targets/web/rshift`:

```bash
scripts/run.sh
```

First run seeds `data/rshift.sqlite` and plans the current month (about 40 s). Later runs reuse it. `RESEED=1 scripts/run.sh` rebuilds from scratch.

Server: `http://demo.localhost:8077/` (second tenant: `http://kita.localhost:8077/`). A bare `localhost` host is rejected with `403 Access Denied: Invalid Tenant`.

Password for every login: the `PASSWORD` constant in `server/rshift/seed.py`.

| Login | Role | Lands on |
| --- | --- | --- |
| hq01 | HQ | `/mgr/home` |
| tokyo01 | Store creator, Tokyo | `/mgr/home` |
| s0001 | Staff | `/staffpage/home` |

## Manager (tokyo01)

1. `/mgr/monthly` — 月間シフト表. The 過不足 row counts worked hours only. ⚠ marks a labor-rule flag. Click a leave cell for the ⓘ popover.
2. シフト自動作成 reruns the monthly solver for this store. 確定 locks the month.
3. 人員配置チェック opens on the same page: five color bands, a monthly average, then an hourly drill-down.
4. `/mgr/daily` — 日別シフト表. Drag across cells to repaint a task, then switch 従業員別 / レジ別.
5. `/mgr/required` — 必要人時, 15-minute slots with 人時計.
6. `/mgr/easy-setup` — AIかんたん設定, inferred from past shifts.
7. `/mgr/qr` — the pairing QR. Its payload is the only URL the app shell accepts.

## Engine push: industry settings and 予実 (tokyo01, then hq01)

The demo database must be reseeded after the engine push (`RESEED=1 scripts/run.sh`), because the schema grew.

1. `/mgr/engine` — 業種別設定:
   - パワーバランス floor 8;
   - the 資格 tab shows 登録販売者 常時必須;
   - 遅番 is 均等;
   - two 売場 groups;
   - peaks 11–14 and 17–20;
   - 事務所作業 ↔ 清掃 interval.
2. `/mgr/monthly` — the year-end days carry 繁忙 in the header. Rerun シフト自動作成: no opening slot is left without a 登録販売者.
3. `/mgr/forecast` — 14 days of weather with learned factors (雨 below 1, 晴 above). The accuracy card compares the forecast with and without weather.
4. `/mgr/register-variance` — 大阪 is 要フォロー (it opens more lanes than forecast). The 導入前後 block shows Tokyo after full self-checkout: fewer lane-hours, more items per lane-hour.
5. `/mgr/shortage`, `/mgr/labor-cost` (budget vs cost, night and overtime premiums), and `/mgr/actual` (task 予実 for the last 7 days).
6. Switch the top-bar store to 横浜 as hq01, then open `/mgr/drivers` for next month: 売上予算 bands set the required staff per day.
7. `/mgr/models` as hq01 — 大型店モデル and 標準店モデル. A store applies one.

## Staff (s0001, phone width)

`/staffpage/request` opens on next month. Times are prefilled per weekday from that person's history. 申請する overwrites; there is no draft. Then シフト, 作業, 欠員 (応募), 連絡, 設定. Logout inside the app handshake is `native://logout`.

## The app handshake, from a terminal

```bash
scripts/shell_sim.py \
  --qr '{"name":"デモリテール株式会社","url":"http://demo.localhost:8077/"}' \
  --login s0001 --password "$(.venv/bin/python -c 'import sys; sys.path.insert(0, "server"); from rshift.seed import PASSWORD; print(PASSWORD)')"
```

Expect `result_code` `0`, then a WebView load. A wrong password returns a non-zero code and no page.

## What not to claim while clicking

- The solve weights are our design. The vendor's objective function is not public.
- The UI demo month can still flag a couple of possible labor-rule violations. The engine test month is clean; do not say "zero everywhere".
- The staff app on screen is the web portal. There is no native shell yet.
- Tokyo fill was 97.9 % at verification run 2 (`evidence/verify/run-2/seed.json`). A reseed can move it.
