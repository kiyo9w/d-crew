"""レジ自動開設 — POS-driven register forecast (SPEC §8, E-09)."""
from __future__ import annotations

import collections
import datetime as dt
import math

from .. import timeutil as T
from ..db import all_, one

ALPHA = 0.3
WEEKS = 8


def _history(con, store_id: int, before: dt.date) -> dict:
    rows = all_(con, "SELECT * FROM pos_hourly WHERE store_id=? AND date < ? ORDER BY date", store_id, before.isoformat())
    h = collections.defaultdict(list)  # (weekday, hour) -> [(date, items, sales)]
    for r in rows:
        d = dt.date.fromisoformat(r["date"])
        h[d.weekday(), r["hour"]].append((d, r["items"], r["sales"]))
    return h


def _event_uplift(con, store_id: int, before: dt.date) -> float:
    ev = {r["date"] for r in all_(con, "SELECT date FROM event_day WHERE store_id=? AND date < ?", store_id, before.isoformat())}
    if not ev:
        return 1.0
    daily = {r["date"]: r["items"] for r in all_(con, "SELECT date, SUM(items) AS items FROM pos_hourly WHERE store_id=? AND date < ? GROUP BY date",
                                                   store_id, before.isoformat())}
    by_wd = collections.defaultdict(list)
    for d, v in daily.items():
        if d not in ev:
            by_wd[dt.date.fromisoformat(d).weekday()].append(v)
    ratios = []
    for d in ev:
        if d in daily:
            base = by_wd[dt.date.fromisoformat(d).weekday()]
            if base:
                ratios.append(daily[d] / (sum(base) / len(base)))
    return sum(ratios) / len(ratios) if ratios else 1.0


def forecast_day(con, store_id: int, d: dt.date, hist=None, uplift=None) -> dict[int, dict]:
    hist = hist if hist is not None else _history(con, store_id, d)
    is_event = one(con, "SELECT 1 AS x FROM event_day WHERE store_id=? AND date=?", store_id, d.isoformat()) is not None
    up = (uplift if uplift is not None else _event_uplift(con, store_id, d)) if is_event else 1.0
    out = {}
    for hour in range(24):
        series = [x for x in hist.get((d.weekday(), hour), [])][-WEEKS:]
        if not series:
            continue
        lvl_i, lvl_s = series[0][1], series[0][2]
        for _, items, sales in series[1:]:
            lvl_i = ALPHA * items + (1 - ALPHA) * lvl_i
            lvl_s = ALPHA * sales + (1 - ALPHA) * lvl_s
        out[hour] = {"items": lvl_i * up, "sales": lvl_s * up}
    return out


def lanes_for(items: float, throughput: int, cap: int) -> int:
    return max(1, min(cap, math.ceil(items / throughput))) if items > 0 else 0


def plan_registers(con, store_id: int, dates: list[dt.date], write: bool = True) -> dict:
    store = one(con, "SELECT * FROM org_unit WHERE id=?", store_id)
    reg = one(con, "SELECT * FROM task WHERE store_id=? AND is_register=1 ORDER BY id LIMIT 1", store_id)
    dept = one(con, "SELECT id FROM department WHERE store_id=? AND name='共通'", store_id)["id"]
    cap = store["register_count"] or 1
    thr = store["register_throughput"] or 450
    out = []
    for d in dates:
        fc = forecast_day(con, store_id, d)
        hours = []
        for hour in range(store["open_min"] // 60, math.ceil(store["close_min"] / 60)):
            f = fc.get(hour, {"items": 0, "sales": 0})
            hours.append({"hour": hour, "items": round(f["items"]), "sales": round(f["sales"]), "lanes": lanes_for(f["items"], thr, cap)})
        out.append({"date": d.isoformat(), "hours": hours})
        if write and reg:
            con.execute("DELETE FROM required_date_row WHERE store_id=? AND dept_id=? AND date=? AND task_id=?", (store_id, dept, d.isoformat(), reg["id"]))
            rows = []
            for h in hours:
                for _ in range(h["lanes"]):
                    rows.append((store_id, dept, d.isoformat(), reg["id"], max(h["hour"] * 60, store["open_min"]), min((h["hour"] + 1) * 60, store["close_min"])))
            con.executemany("INSERT INTO required_date_row(store_id, dept_id, date, task_id, start_min, end_min) VALUES (?,?,?,?,?,?)", rows)
    if write:
        con.commit()
    return {"days": out, "throughput": thr, "cap": cap}


def holdout_mape(con, store_id: int, week_start: dt.date) -> float | None:
    """Forecast each day of a past week from history before that week; MAPE of hourly items."""
    hist = _history(con, store_id, week_start)
    up = _event_uplift(con, store_id, week_start)
    errs = []
    for i in range(7):
        d = week_start + dt.timedelta(days=i)
        actual = {r["hour"]: r["items"] for r in all_(con, "SELECT * FROM pos_hourly WHERE store_id=? AND date=?", store_id, d.isoformat())}
        fc = forecast_day(con, store_id, d, hist, up)
        for h, a in actual.items():
            if a > 0 and h in fc:
                errs.append(abs(fc[h]["items"] - a) / a)
    return round(100 * sum(errs) / len(errs), 1) if errs else None
