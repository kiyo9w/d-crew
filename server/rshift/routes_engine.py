"""Screens for the industry settings and the 予実 / forecast reports (WB index pre-2024, prtimes 162).

業種別設定, 客数予測（天気予報連動）, 売上予算・呼量・宿泊予約数, レジ予実, 不足分析, 人件費, 標準作業モデル.
"""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from . import timeutil as T
from .db import all_, one
from .i18n import tr, weekdays
from .domain import (DRIVER_KINDS, apply_model, available_staff, coverage_counts, model_from_store, person_hours,
                     required_counts_for_date, store_employees)
from .engine import forecast, variance
from .routes_mgr import ctx_or_redirect, day_balance, page

router = APIRouter(prefix="/mgr")
EVENT_KINDS = {"event": "イベント日", "busy": "繁忙日", "quiet": "閑散日"}


def _int(v, default=None):
    try:
        return int(v)
    except (TypeError, ValueError):
        return default


# ---------------- 業種別設定 ----------------
@router.get("/engine", response_class=HTMLResponse)
def engine_page(request: Request, tab: str = "store", msg: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st, t = c["con"], c["store"], c["t"]
    data = {
        "tasks": all_(con, "SELECT t.*, k.name AS skill FROM task t LEFT JOIN skill k ON k.id=t.skill_id WHERE t.store_id=? ORDER BY rank, t.id", st["id"]),
        "patterns": all_(con, "SELECT * FROM shift_pattern WHERE store_id=? ORDER BY start_min", st["id"]),
        "peaks": all_(con, "SELECT rowid AS id, * FROM peak_band WHERE store_id=? ORDER BY start_min", st["id"]),
        "intervals": all_(con, """SELECT i.*, a.name AS a_name, b.name AS b_name FROM task_interval i JOIN task a ON a.id=i.task_a
                                  JOIN task b ON b.id=i.task_b WHERE i.store_id=?""", st["id"]),
        "emps": store_employees(con, st["id"], include_concurrent=False),
        "skills": all_(con, "SELECT * FROM skill WHERE tenant_id=? ORDER BY category, id", t["id"]),
        "reqs": all_(con, """SELECT r.rowid AS id, r.*, k.name AS skill, k.category FROM skill_requirement r JOIN skill k ON k.id=r.skill_id
                             WHERE r.store_id=? ORDER BY r.always DESC, k.category, k.name""", st["id"]),
        "events": all_(con, "SELECT * FROM event_day WHERE store_id=? ORDER BY date", st["id"]),
    }
    return page(request, "mgr/engine.html", "settings", tab=tab, msg=msg, kinds=DRIVER_KINDS, event_kinds=EVENT_KINDS, **data)


@router.post("/engine")
async def engine_save(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st = c["con"], c["store"]
    f = await request.form()
    act, tab = f.get("action"), f.get("tab", "store")
    if act == "store":
        con.execute("UPDATE org_unit SET power_min=?, need_mode=?, open_min=?, close_min=? WHERE id=?",
                    (_int(f.get("power_min"), 0), f.get("need_mode") if f.get("need_mode") in DRIVER_KINDS else "pattern",
                     T.parse_hm(f["open"]), T.parse_hm(f["close"]), st["id"]))
    elif act == "peak_add":
        con.execute("INSERT INTO peak_band VALUES (?,?,?)", (st["id"], T.parse_hm(f["start"]), T.parse_hm(f["end"])))
    elif act == "peak_del":
        con.execute("DELETE FROM peak_band WHERE rowid=? AND store_id=?", (_int(f["id"]), st["id"]))
    elif act == "interval_add":
        a, b = _int(f["a"]), _int(f["b"])
        if a and b and a != b:
            con.execute("INSERT OR IGNORE INTO task_interval VALUES (?,?,?)", (st["id"], min(a, b), max(a, b)))
    elif act == "interval_del":
        con.execute("DELETE FROM task_interval WHERE store_id=? AND task_a=? AND task_b=?", (st["id"], _int(f["a"]), _int(f["b"])))
    elif act == "tasks":
        for tk in all_(con, "SELECT id FROM task WHERE store_id=?", st["id"]):
            con.execute("UPDATE task SET lesson=? WHERE id=?", (1 if f.get(f"lesson{tk['id']}") else 0, tk["id"]))
    elif act == "patterns":
        for p in all_(con, "SELECT id FROM shift_pattern WHERE store_id=?", st["id"]):
            con.execute("UPDATE shift_pattern SET balance=?, ake=? WHERE id=?",
                        (1 if f.get(f"balance{p['id']}") else 0, 1 if f.get(f"ake{p['id']}") else 0, p["id"]))
    elif act == "people":
        for e in store_employees(con, st["id"], include_concurrent=False):
            con.execute("UPDATE employee SET power=?, grp=?, transport=? WHERE id=?",
                        (max(0, min(5, _int(f.get(f"power{e['id']}"), 3))), (f.get(f"grp{e['id']}") or "").strip() or None,
                         max(0, _int(f.get(f"transport{e['id']}"), 0)), e["id"]))
    elif act == "req_add":
        always = 1 if f.get("always") else 0
        a = st["open_min"] if always else T.parse_hm(f.get("start"))
        b = st["close_min"] if always else T.parse_hm(f.get("end"))
        con.execute("INSERT INTO skill_requirement(store_id, skill_id, min_level, start_min, end_min, headcount, always) VALUES (?,?,?,?,?,?,?)",
                    (st["id"], _int(f["skill_id"]), _int(f.get("min_level"), 1), a, b, _int(f.get("headcount"), 1), always))
    elif act == "req_del":
        con.execute("DELETE FROM skill_requirement WHERE rowid=? AND store_id=?", (_int(f["id"]), st["id"]))
    elif act == "event_add":
        con.execute("INSERT OR REPLACE INTO event_day VALUES (?,?,?,?)", (st["id"], f["date"], f.get("name"), f.get("kind") if f.get("kind") in EVENT_KINDS else "event"))
    elif act == "event_del":
        con.execute("DELETE FROM event_day WHERE store_id=? AND date=?", (st["id"], f["date"]))
    con.commit()
    return RedirectResponse(f"/mgr/engine?tab={tab}&msg=保存しました", status_code=303)


# ---------------- 客数予測（天気予報連動） ----------------
@router.get("/forecast", response_class=HTMLResponse)
def forecast_page(request: Request, date: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st = c["con"], c["store"]
    d0 = dt.date.fromisoformat(date) if date else T.today()
    plan = forecast.plan_registers(con, st["id"], [d0 + dt.timedelta(days=k) for k in range(14)], write=False)
    start = T.today() - dt.timedelta(days=T.today().weekday() + 21)
    mape_w = forecast.holdout_mape(con, st["id"], start, use_weather=True, weeks=3)
    mape_n = forecast.holdout_mape(con, st["id"], start, use_weather=False, weeks=3)
    factors = plan["days"][0]["factors"] if plan["days"] else None
    return page(request, "mgr/forecast.html", "daily", date=d0.isoformat(), days=plan["days"], mape_w=mape_w, mape_n=mape_n,
                factors=factors, codes=forecast.WEATHER_CODES, holdout_from=start.isoformat())


@router.post("/forecast")
async def forecast_save(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    f = await request.form()
    if f.get("code") not in forecast.WEATHER_CODES:
        return RedirectResponse(f"/mgr/forecast?date={f.get('back', '')}", status_code=303)
    c["con"].execute("INSERT OR REPLACE INTO weather VALUES (?,?,?,?,?,1)",
                     (c["store"]["id"], f["date"], f["code"], float(f["temp"]) if f.get("temp") else None, float(f["precip"]) if f.get("precip") else None))
    c["con"].commit()
    return RedirectResponse(f"/mgr/forecast?date={f.get('back', '')}", status_code=303)


# ---------------- 売上予算・呼量・宿泊予約数 ----------------
@router.get("/drivers", response_class=HTMLResponse)
def drivers_page(request: Request, month: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st, dept = c["con"], c["store"], c["dept"]
    month = month or T.month_add(T.today().strftime("%Y-%m"), 1)
    st = one(con, "SELECT * FROM org_unit WHERE id=?", st["id"])
    mode = st["need_mode"] if st["need_mode"] in DRIVER_KINDS else None
    kind = mode or "budget"
    rules = all_(con, """SELECT r.*, t.name AS task FROM driver_rule r LEFT JOIN task t ON t.id=r.task_id WHERE r.store_id=? AND r.kind=?
                         ORDER BY r.min_value, r.task_id IS NOT NULL, t.name, r.start_min""", st["id"], kind)
    vals = {v["date"]: v["value"] for v in all_(con, "SELECT * FROM driver_value WHERE store_id=? AND kind=? AND substr(date,1,7)=?", st["id"], kind, month)}
    days = []
    for d in T.month_days(month):
        days.append({"date": d.isoformat(), "wd": T.WEEKDAY_JA[d.weekday()], "value": vals.get(d.isoformat()),
                     "ph": person_hours(required_counts_for_date(con, st["id"], dept["id"], d))})
    tasks = all_(con, "SELECT id, name FROM task WHERE store_id=? ORDER BY rank, id", st["id"])
    return page(request, "mgr/drivers.html", "settings", month=month, mode=mode, kind=kind, kinds=DRIVER_KINDS, rules=rules, days=days,
                tasks=tasks, prev=T.month_add(month, -1), next=T.month_add(month, 1))


@router.post("/drivers")
async def drivers_save(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st = c["con"], c["store"]
    f = await request.form()
    act, month = f.get("action"), f.get("month", "")
    kind = f.get("kind") if f.get("kind") in DRIVER_KINDS else "budget"
    if act == "mode":
        con.execute("UPDATE org_unit SET need_mode=? WHERE id=?", (f.get("mode") if f.get("mode") in DRIVER_KINDS else "pattern", st["id"]))
    elif act == "rule_add":
        con.execute("INSERT INTO driver_rule(store_id, kind, min_value, task_id, start_min, end_min, headcount) VALUES (?,?,?,?,?,?,?)",
                    (st["id"], kind, float(f["min_value"]), _int(f.get("task_id")), T.parse_hm(f["start"]), T.parse_hm(f["end"]), _int(f.get("headcount"), 1)))
    elif act == "rule_del":
        con.execute("DELETE FROM driver_rule WHERE id=? AND store_id=?", (_int(f["id"]), st["id"]))
    elif act == "values":
        for k, v in f.items():
            if k.startswith("v_"):
                d = k[2:]
                if (v or "").strip():
                    con.execute("INSERT OR REPLACE INTO driver_value VALUES (?,?,?,?)", (st["id"], d, kind, float(v)))
                else:
                    con.execute("DELETE FROM driver_value WHERE store_id=? AND date=? AND kind=?", (st["id"], d, kind))
    con.commit()
    return RedirectResponse(f"/mgr/drivers?month={month}", status_code=303)


# ---------------- レジ予実 (prtimes 162) ----------------
@router.get("/register-variance", response_class=HTMLResponse)
def register_variance_page(request: Request, d_from: str = "", d_to: str = "", a_from: str = "", a_to: str = "", b_from: str = "", b_to: str = "",
                           threshold: float = variance.FOLLOW_UP_PCT):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st = c["con"], c["store"]
    today = T.today()
    f0 = dt.date.fromisoformat(d_from) if d_from else today - dt.timedelta(days=28)
    f1 = dt.date.fromisoformat(d_to) if d_to else today - dt.timedelta(days=1)
    rows = variance.register_variance(con, c["stores"], f0, f1, threshold)
    mine = next((x for x in rows if x["store_id"] == st["id"]), None)
    a0 = dt.date.fromisoformat(a_from) if a_from else today - dt.timedelta(days=28)
    a1 = dt.date.fromisoformat(a_to) if a_to else today - dt.timedelta(days=15)
    b0 = dt.date.fromisoformat(b_from) if b_from else today - dt.timedelta(days=14)
    b1 = dt.date.fromisoformat(b_to) if b_to else today - dt.timedelta(days=1)
    ba = variance.before_after(con, st["id"], a0, a1, b0, b1)
    return page(request, "mgr/register_variance.html", "analysis", rows=rows, mine=mine, ba=ba, threshold=threshold,
                d_from=f0.isoformat(), d_to=f1.isoformat())


# ---------------- 不足分析 ----------------
@router.get("/shortage", response_class=HTMLResponse)
def shortage_page(request: Request, month: str = "", date: dt.date | None = None):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, sid = c["con"], c["store"]["id"]
    month = date.strftime("%Y-%m") if date else month or T.today().strftime("%Y-%m")
    gaps = []
    net_shortage = 0
    if date:
        need = required_counts_for_date(con, sid, c["dept"]["id"], date)
        net_shortage = max(0, -day_balance(con, sid, date.isoformat(), person_hours(need))["diff"])
        have = coverage_counts(con, sid, date)
        for i, (n, h) in enumerate(zip(need, have)):
            if n <= h:
                continue
            a, b = i * T.SLOT, (i + 1) * T.SLOT
            if gaps and gaps[-1]["end"] == a and gaps[-1]["n"] == n - h:
                gaps[-1]["end"] = b
            else:
                gaps.append({"start": a, "end": b, "n": n - h})
    return page(request, "mgr/shortage.html", "analysis", month=month, s=variance.shortage(con, sid, month),
                wd_ja=weekdays, prev=T.month_add(month, -1), next=T.month_add(month, 1),
                fix_date=date.isoformat() if date else None, gaps=gaps, net_shortage=net_shortage,
                candidates=available_staff(con, sid, date.isoformat()) if gaps or net_shortage else [])


# ---------------- 人件費 ----------------
@router.get("/labor-cost", response_class=HTMLResponse)
def labor_cost_page(request: Request, month: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    month = month or T.today().strftime("%Y-%m")
    return page(request, "mgr/labor_cost.html", "analysis", month=month, lc=variance.labor_cost(c["con"], c["store"]["id"], month),
                prev=T.month_add(month, -1), next=T.month_add(month, 1))


@router.post("/labor-cost")
async def labor_budget_save(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    f = await request.form()
    amount = _int((f.get("amount") or "").replace(",", ""))
    if amount is None:
        c["con"].execute("DELETE FROM labor_budget WHERE store_id=? AND month=?", (c["store"]["id"], f["month"]))
    else:
        c["con"].execute("INSERT OR REPLACE INTO labor_budget VALUES (?,?,?)", (c["store"]["id"], f["month"], amount))
    c["con"].commit()
    return RedirectResponse(f"/mgr/labor-cost?month={f['month']}", status_code=303)


# ---------------- 標準作業モデル ----------------
@router.get("/models", response_class=HTMLResponse)
def models_page(request: Request, msg: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, t = c["con"], c["t"]
    models = all_(con, """SELECT m.*, (SELECT COUNT(*) FROM work_model_row r WHERE r.model_id=m.id) AS n_rows,
                          (SELECT COUNT(*) FROM store_model s WHERE s.model_id=m.id) AS n_stores FROM work_model m WHERE m.tenant_id=? ORDER BY m.id""", t["id"])
    current = one(con, "SELECT s.*, m.name FROM store_model s JOIN work_model m ON m.id=s.model_id WHERE s.store_id=?", c["store"]["id"])
    return page(request, "mgr/models.html", "settings", models=models, current=current, msg=msg)


@router.post("/models")
async def models_save(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, t, st, dept = c["con"], c["t"], c["store"], c["dept"]
    f = await request.form()
    act = f.get("action")
    msg = ""
    if act in ("create", "delete") and not c["is_hq"]:
        return HTMLResponse(tr("標準作業モデルの作成・削除は本部のみ可能です"), status_code=403)
    if act == "create" and (f.get("name") or "").strip():
        model_from_store(con, t["id"], st["id"], dept["id"], f["name"].strip(), f.get("note") or "")
        msg = tr("「{name}」を作成しました", name=f["name"].strip())
    elif act == "apply":
        m = one(con, "SELECT * FROM work_model WHERE id=? AND tenant_id=?", _int(f["id"]), t["id"])
        if m:
            res = apply_model(con, m["id"], st["id"], dept["id"])
            msg = tr("「{model}」を{store}に適用しました（{rows}行）", model=m["name"], store=st["name"], rows=res["rows"]) + (
                tr("。作業マスタにない作業：{tasks}", tasks=tr("、").join(tr(x) for x in res["skipped"])) if res["skipped"] else "")
    elif act == "delete":
        con.execute("DELETE FROM work_model_row WHERE model_id=?", (_int(f["id"]),))
        con.execute("DELETE FROM store_model WHERE model_id=?", (_int(f["id"]),))
        con.execute("DELETE FROM work_model WHERE id=? AND tenant_id=?", (_int(f["id"]), t["id"]))
        con.commit()
    return RedirectResponse(f"/mgr/models?msg={msg}", status_code=303)
