"""レジ自動開設 — POS-driven register forecast (SPEC §8, E-09), with 天気予報連動 and causal data (WB index, pre-2024).

The vendor's lineage is R-Customer (2014, visitor forecast from weather forecasts) → R-RegiPlan (2015) → R-Shift (2016).
Its model is UNKNOWN. Ours [D]: per (weekday, hour) exponential smoothing on history with causal effects divided out,
then multiplied back for the target day. Causal effects are multiplicative and learned from the store's own history:
weather code (晴/曇/雨/雪), temperature band (≤5 °C, ≥30 °C) and event days.
"""
from __future__ import annotations

import collections
import datetime as dt
import math

from .. import timeutil as T
from ..db import all_, one

ALPHA = 0.3
WEEKS = 8
WEATHER_CODES = ["晴", "曇", "雨", "雪"]


def temp_band(temp: float | None) -> str:
    if temp is None:
        return "mild"
    return "cold" if temp <= 5 else ("hot" if temp >= 30 else "mild")


def _weather(con, store_id: int) -> dict:
    return {r["date"]: r for r in all_(con, "SELECT * FROM weather WHERE store_id=?", store_id)}


def causal_factors(con, store_id: int, before: dt.date) -> dict:
    """Multiplicative effects of weather code and temperature band on daily items, learned from history before `before`.

    Each day is compared with the mean of the same weekday (event days excluded); a factor is the mean ratio of its days,
    shrunk toward 1 when there are few days (k / (k + 3)).
    """
    wx = _weather(con, store_id)
    ev = {r["date"] for r in all_(con, "SELECT date FROM event_day WHERE store_id=? AND kind='event'", store_id)}
    daily = {r["date"]: r["items"] for r in all_(con, "SELECT date, SUM(items) AS items FROM pos_hourly WHERE store_id=? AND date < ? GROUP BY date",
                                                   store_id, before.isoformat())}
    by_wd = collections.defaultdict(list)
    for d, v in daily.items():
        if d not in ev:
            by_wd[dt.date.fromisoformat(d).weekday()].append(v)
    base = {wd: sum(v) / len(v) for wd, v in by_wd.items() if v}
    code_r, band_r = collections.defaultdict(list), collections.defaultdict(list)
    for d, v in daily.items():
        w = wx.get(d)
        b = base.get(dt.date.fromisoformat(d).weekday())
        if not w or not b or d in ev or w["is_forecast"]:
            continue
        code_r[w["code"]].append(v / b)
    out_code = {}
    for c, rs in code_r.items():
        k = len(rs)
        out_code[c] = 1 + (sum(rs) / k - 1) * k / (k + 3)
    # temperature residual after the weather code
    for d, v in daily.items():
        w = wx.get(d)
        b = base.get(dt.date.fromisoformat(d).weekday())
        if not w or not b or d in ev or w["is_forecast"]:
            continue
        band_r[temp_band(w["temp_max"])].append(v / b / out_code.get(w["code"], 1.0))
    out_band = {}
    for c, rs in band_r.items():
        k = len(rs)
        out_band[c] = 1 + (sum(rs) / k - 1) * k / (k + 3)
    mild = out_band.get("mild", 1.0)
    out_band = {k: v / mild for k, v in out_band.items()}  # mild days are the reference
    return {"code": out_code, "band": out_band, "days": sum(len(v) for v in code_r.values())}


def causal_factor(factors: dict | None, w: dict | None) -> float:
    if not factors or not w:
        return 1.0
    return factors["code"].get(w["code"], 1.0) * factors["band"].get(temp_band(w["temp_max"]), 1.0)


def _history(con, store_id: int, before: dt.date) -> dict:
    rows = all_(con, "SELECT * FROM pos_hourly WHERE store_id=? AND date < ? ORDER BY date", store_id, before.isoformat())
    h = collections.defaultdict(list)  # (weekday, hour) -> [(date, items, sales)]
    for r in rows:
        d = dt.date.fromisoformat(r["date"])
        h[d.weekday(), r["hour"]].append((d, r["items"], r["sales"], r["customers"]))
    return h


def _event_uplift(con, store_id: int, before: dt.date) -> float:
    ev = {r["date"] for r in all_(con, "SELECT date FROM event_day WHERE store_id=? AND date < ? AND kind='event'", store_id, before.isoformat())}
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


def forecast_day(con, store_id: int, d: dt.date, hist=None, uplift=None, factors=None, use_weather: bool = True,
                 wx: dict | None = None) -> dict[int, dict]:
    hist = hist if hist is not None else _history(con, store_id, d)
    is_event = one(con, "SELECT 1 AS x FROM event_day WHERE store_id=? AND date=? AND kind='event'", store_id, d.isoformat()) is not None
    up = (uplift if uplift is not None else _event_uplift(con, store_id, d)) if is_event else 1.0
    wx = wx if wx is not None else (_weather(con, store_id) if use_weather else {})
    factors = (factors if factors is not None else causal_factors(con, store_id, d)) if use_weather else None
    target = causal_factor(factors, wx.get(d.isoformat()))
    out = {}
    for hour in range(24):
        series = [x for x in hist.get((d.weekday(), hour), [])][-WEEKS:]
        if not series:
            continue
        norm = [(dd, items / causal_factor(factors, wx.get(dd.isoformat())), sales / causal_factor(factors, wx.get(dd.isoformat())),
                 cust / causal_factor(factors, wx.get(dd.isoformat()))) for dd, items, sales, cust in series]
        lvl_i, lvl_s, lvl_c = norm[0][1], norm[0][2], norm[0][3]
        for _, items, sales, cust in norm[1:]:
            lvl_i = ALPHA * items + (1 - ALPHA) * lvl_i
            lvl_s = ALPHA * sales + (1 - ALPHA) * lvl_s
            lvl_c = ALPHA * cust + (1 - ALPHA) * lvl_c
        k = up * target
        out[hour] = {"items": lvl_i * k, "sales": lvl_s * k, "customers": lvl_c * k}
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
    wx = _weather(con, store_id)
    for d in dates:
        factors = causal_factors(con, store_id, d)
        fc = forecast_day(con, store_id, d, factors=factors, wx=wx)
        hours = []
        for hour in range(store["open_min"] // 60, math.ceil(store["close_min"] / 60)):
            f = fc.get(hour, {"items": 0, "sales": 0, "customers": 0})
            hours.append({"hour": hour, "items": round(f["items"]), "sales": round(f["sales"]), "customers": round(f["customers"]),
                          "lanes": lanes_for(f["items"], thr, cap)})
        w = wx.get(d.isoformat())
        out.append({"date": d.isoformat(), "hours": hours, "weather": w and {"code": w["code"], "temp_max": w["temp_max"], "precip": w["precip"],
                                                                              "is_forecast": w["is_forecast"]},
                    "factor": round(causal_factor(factors, w), 3), "factors": factors,
                    "lane_hours": sum(h["lanes"] for h in hours), "customers": sum(h["customers"] for h in hours)})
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


def holdout_mape(con, store_id: int, week_start: dt.date, use_weather: bool = True, weeks: int = 1) -> float | None:
    """Forecast each day of past weeks from history before the first of them; MAPE of hourly items."""
    hist = _history(con, store_id, week_start)
    up = _event_uplift(con, store_id, week_start)
    factors = causal_factors(con, store_id, week_start) if use_weather else None
    wx = _weather(con, store_id) if use_weather else {}
    errs = []
    for i in range(7 * weeks):
        d = week_start + dt.timedelta(days=i)
        actual = {r["hour"]: r["items"] for r in all_(con, "SELECT * FROM pos_hourly WHERE store_id=? AND date=?", store_id, d.isoformat())}
        fc = forecast_day(con, store_id, d, hist, up, factors=factors, use_weather=use_weather, wx=wx)
        for h, a in actual.items():
            if a > 0 and h in fc:
                errs.append(abs(fc[h]["items"] - a) / a)
    return round(100 * sum(errs) / len(errs), 1) if errs else None
