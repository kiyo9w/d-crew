"""予実: forecast and plan against what actually happened (prtimes 162; WB index options).

- register_variance: predicted register operating hours vs actual openings (レジ開設実績) per store; stores whose gap passes
  a threshold are flagged for follow-up, as the 適正化 team does at PPIH (prtimes 162).
- before_after: register operation in two periods, e.g. before and after full self-checkout (prtimes 162).
- shortage: where the finished roster still falls short, by time band × weekday and by position (WB index, restaurants).
- task_plan_vs_actual: planned task minutes (daily assignment) vs logged task minutes (WB index option 予実管理).
- labor_cost: cost of the roster with night and overtime premiums and transport, against the month's budget (WB index option).
Thresholds, premiums and formulas are ours [D].
"""
from __future__ import annotations

import collections
import datetime as dt
import math

from .. import timeutil as T
from ..db import all_, one
from ..domain import coverage_counts, required_counts_for_date
from . import forecast
from .monthly import labor_cost_min

FOLLOW_UP_PCT = 10.0


def _predicted_lanes(con, store: dict, d: dt.date, cache: dict) -> dict[int, int]:
    """Lanes the plan asked for: the applied register plan for the date if any, else a forecast made from history before the date."""
    reg = one(con, "SELECT id FROM task WHERE store_id=? AND is_register=1 ORDER BY id LIMIT 1", store["id"])
    out: dict[int, int] = collections.Counter()
    if reg:
        rows = all_(con, "SELECT * FROM required_date_row WHERE store_id=? AND date=? AND task_id=?", store["id"], d.isoformat(), reg["id"])
        if rows:
            for r in rows:
                for h in range(r["start_min"] // 60, math.ceil(r["end_min"] / 60)):
                    out[h] += 1
            return dict(out)
    week = d - dt.timedelta(days=d.weekday())
    if week not in cache:
        cache[week] = (forecast._history(con, store["id"], week), forecast._event_uplift(con, store["id"], week),
                       forecast.causal_factors(con, store["id"], week), forecast._weather(con, store["id"]))
    hist, up, fac, wx = cache[week]
    fc = forecast.forecast_day(con, store["id"], d, hist, up, factors=fac, wx=wx)
    thr, cap = store["register_throughput"] or 450, store["register_count"] or 1
    for h, f in fc.items():
        if store["open_min"] // 60 <= h < math.ceil(store["close_min"] / 60):
            out[h] = forecast.lanes_for(f["items"], thr, cap)
    return dict(out)


def register_variance(con, stores: list[dict], d_from: dt.date, d_to: dt.date, threshold: float = FOLLOW_UP_PCT) -> list[dict]:
    rows = []
    for st in stores:
        actual = collections.defaultdict(dict)
        for r in all_(con, "SELECT * FROM register_actual WHERE store_id=? AND date BETWEEN ? AND ?", st["id"], d_from.isoformat(), d_to.isoformat()):
            actual[r["date"]][r["hour"]] = r["lanes"]
        if not actual:
            continue
        cache: dict = {}
        pred_h = act_h = abs_err = 0
        hourly = collections.defaultdict(lambda: [0, 0, 0])  # hour -> [pred, actual, days]
        days = 0
        d = d_from
        while d <= d_to:
            a = actual.get(d.isoformat())
            if a:
                days += 1
                p = _predicted_lanes(con, st, d, cache)
                for h in sorted(set(p) | set(a)):
                    pv, av = p.get(h, 0), a.get(h, 0)
                    pred_h += pv
                    act_h += av
                    abs_err += abs(av - pv)
                    hourly[h][0] += pv
                    hourly[h][1] += av
                    hourly[h][2] += 1
            d += dt.timedelta(days=1)
        dev = 100 * (act_h - pred_h) / pred_h if pred_h else None
        rows.append({"store_id": st["id"], "store": st["name"], "days": days, "pred_h": pred_h, "actual_h": act_h,
                     "dev_pct": round(dev, 1) if dev is not None else None, "mae": round(abs_err / max(1, sum(v[2] for v in hourly.values())), 2),
                     "flag": dev is not None and abs(dev) > threshold,
                     "hours": [{"hour": h, "pred": round(v[0] / v[2], 2), "actual": round(v[1] / v[2], 2)} for h, v in sorted(hourly.items())]})
    rows.sort(key=lambda r: -abs(r["dev_pct"] or 0))
    return rows


def before_after(con, store_id: int, a_from: dt.date, a_to: dt.date, b_from: dt.date, b_to: dt.date) -> dict:
    """Register operation in two periods: lane-hours per day, items per lane-hour, hourly profile."""
    def period(d0, d1):
        lanes = all_(con, "SELECT * FROM register_actual WHERE store_id=? AND date BETWEEN ? AND ?", store_id, d0.isoformat(), d1.isoformat())
        items = one(con, "SELECT COALESCE(SUM(items),0) AS n FROM pos_hourly WHERE store_id=? AND date BETWEEN ? AND ?",
                    store_id, d0.isoformat(), d1.isoformat())["n"]
        days = len({r["date"] for r in lanes})
        lh = sum(r["lanes"] for r in lanes)
        prof = collections.defaultdict(list)
        for r in lanes:
            prof[r["hour"]].append(r["lanes"])
        return {"from": d0.isoformat(), "to": d1.isoformat(), "days": days, "lane_h_per_day": round(lh / days, 1) if days else None,
                "items_per_lane_h": round(items / lh, 1) if lh else None,
                "profile": {h: round(sum(v) / len(v), 2) for h, v in sorted(prof.items())}}
    a, b = period(a_from, a_to), period(b_from, b_to)
    chg = None
    if a["lane_h_per_day"] and b["lane_h_per_day"]:
        chg = round(100 * (b["lane_h_per_day"] - a["lane_h_per_day"]) / a["lane_h_per_day"], 1)
    return {"before": a, "after": b, "lane_h_change_pct": chg,
            "hours": sorted(set(a["profile"]) | set(b["profile"]))}


def shortage(con, store_id: int, month: str) -> dict:
    """Shortage person-hours left in the roster: weekday × hour heatmap (all staff) and position × hour (days with task assignment)."""
    store = one(con, "SELECT * FROM org_unit WHERE id=?", store_id)
    dept = one(con, "SELECT id FROM department WHERE store_id=? AND name='共通'", store_id)["id"]
    tasks = all_(con, "SELECT * FROM task WHERE store_id=? ORDER BY rank, id", store_id)
    heat = collections.defaultdict(float)
    pos = collections.defaultdict(float)
    total_need = total_short = 0.0
    assigned_days = 0
    for d in T.month_days(month):
        need = required_counts_for_date(con, store_id, dept, d)
        cov = coverage_counts(con, store_id, d)
        for s in range(store["open_min"] // T.SLOT, min(120, store["close_min"] // T.SLOT)):
            total_need += need[s] / 4
            gap = max(0, need[s] - cov[s]) / 4
            total_short += gap
            heat[d.weekday(), s // 4] += gap
        asg = all_(con, "SELECT * FROM assignment WHERE store_id=? AND date=? AND kind='task'", store_id, d.isoformat())
        if not asg:
            continue
        assigned_days += 1
        for t in tasks:
            tn = required_counts_for_date(con, store_id, dept, d, t["id"])
            got = [0] * 120
            for a in asg:
                if a["task_id"] == t["id"]:
                    for s in T.slots(a["start_min"], a["end_min"]):
                        if s < 120:
                            got[s] += 1
            for s in range(120):
                if tn[s] > got[s]:
                    pos[t["name"], s // 4] += (tn[s] - got[s]) / 4
    hours = sorted({h for _, h in heat} | {h for _, h in pos})
    top = sorted(({"weekday": T.WEEKDAY_JA[wd], "hour": h, "ph": round(v, 2)} for (wd, h), v in heat.items() if v > 0), key=lambda r: -r["ph"])[:8]
    top_pos = sorted(({"task": tk, "hour": h, "ph": round(v, 2)} for (tk, h), v in pos.items() if v > 0), key=lambda r: -r["ph"])[:8]
    return {"hours": hours, "heat": {f"{wd}-{h}": round(v, 2) for (wd, h), v in heat.items()},
            "pos": {f"{tk}-{h}": round(v, 2) for (tk, h), v in pos.items()}, "tasks": [t["name"] for t in tasks],
            "total_need": round(total_need, 1), "total_short": round(total_short, 1), "assigned_days": assigned_days,
            "top": top, "top_pos": top_pos}


def task_plan_vs_actual(con, store_id: int, d_from: dt.date, d_to: dt.date) -> dict:
    tasks = {t["id"]: t for t in all_(con, "SELECT * FROM task WHERE store_id=?", store_id)}
    plan = collections.Counter()
    act = collections.Counter()
    for r in all_(con, "SELECT * FROM assignment WHERE store_id=? AND kind='task' AND date BETWEEN ? AND ?", store_id, d_from.isoformat(), d_to.isoformat()):
        plan[r["task_id"]] += r["end_min"] - r["start_min"]
    for r in all_(con, "SELECT * FROM task_actual WHERE store_id=? AND date BETWEEN ? AND ?", store_id, d_from.isoformat(), d_to.isoformat()):
        act[r["task_id"]] += r["end_min"] - r["start_min"]
    rows = []
    for tid in sorted(set(plan) | set(act), key=lambda k: (tasks.get(k, {}).get("rank", 9), k or 0)):
        t = tasks.get(tid, {"name": "未分類", "color": "#999"})
        p, a = plan[tid], act[tid]
        rows.append({"task": t["name"], "color": t["color"], "plan_h": round(p / 60, 2), "actual_h": round(a / 60, 2),
                     "diff_h": round((a - p) / 60, 2), "rate": round(100 * a / p, 1) if p else None})
    return {"rows": rows, "plan_h": round(sum(plan.values()) / 60, 2), "actual_h": round(sum(act.values()) / 60, 2)}


def labor_cost(con, store_id: int, month: str) -> dict:
    days = T.month_days(month)
    shifts = all_(con, """SELECT s.*, e.name, e.code, e.wage, e.transport FROM shift s JOIN employee e ON e.id=s.employee_id
                          WHERE s.store_id=? AND s.date BETWEEN ? AND ? AND s.start_min IS NOT NULL ORDER BY e.code, s.date""",
                  store_id, days[0].isoformat(), days[-1].isoformat())
    per_emp: dict = collections.OrderedDict()
    per_day = collections.Counter()
    for s in shifts:
        work = max(0, s["end_min"] - s["start_min"] - (s["break_min"] or 0))
        night = max(0, min(s["end_min"], 29 * 60) - max(s["start_min"], 22 * 60))
        over = max(0, work - 480)
        wage = s["wage"] or 0
        e = per_emp.setdefault(s["employee_id"], {"code": s["code"], "name": s["name"], "days": 0, "work_h": 0.0, "base": 0.0,
                                                  "night": 0.0, "overtime": 0.0, "transport": 0, "total": 0.0})
        e["days"] += 1
        e["work_h"] += work / 60
        e["base"] += wage * work / 60
        e["night"] += wage * 0.25 * night / 60
        e["overtime"] += wage * 0.25 * over / 60
        e["transport"] += s["transport"] or 0
        cost = labor_cost_min(wage, s["start_min"], s["end_min"], s["break_min"]) + (s["transport"] or 0)
        e["total"] += cost
        per_day[s["date"]] += cost
    rows = [{k: (round(v) if isinstance(v, float) and k != "work_h" else (round(v, 1) if k == "work_h" else v)) for k, v in e.items()}
            for e in per_emp.values()]
    total = round(sum(r["total"] for r in rows))
    b = one(con, "SELECT amount FROM labor_budget WHERE store_id=? AND month=?", store_id, month)
    budget = b["amount"] if b else None
    daily_budget = budget / len(days) if budget else None
    day_rows = [{"date": d.isoformat(), "wd": T.WEEKDAY_JA[d.weekday()], "cost": round(per_day[d.isoformat()]),
                 "over": bool(daily_budget and per_day[d.isoformat()] > daily_budget)} for d in days]
    return {"rows": rows, "days": day_rows, "total": total, "budget": budget,
            "over": total - budget if budget else None, "rate": round(100 * total / budget, 1) if budget else None,
            "parts": {k: round(sum(r[k] for r in rows)) for k in ("base", "night", "overtime", "transport")}}
