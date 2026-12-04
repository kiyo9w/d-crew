"""シフト診断, 作業別人時管理表, 分析 (SPEC §11.6, §11.13, §11.14)."""
from __future__ import annotations

import datetime as dt
import statistics

from .. import timeutil as T
from ..db import all_, one
from ..domain import ancestors, coverage_counts, required_counts_for_date, rows_to_counts
from . import rules


def diagnosis(con, store_id: int, month: str) -> dict:
    """100-point score [D]: coverage 40, surplus 20, requests 15, labor compliance 15, fairness 10."""
    store = one(con, "SELECT * FROM org_unit WHERE id=?", store_id)
    dept = one(con, "SELECT id FROM department WHERE store_id=? AND name='共通'", store_id)["id"]
    days = T.month_days(month)
    need = got = surplus = 0
    for d in days:
        req = required_counts_for_date(con, store_id, dept, d)
        cov = coverage_counts(con, store_id, d)
        for s in range(store["open_min"] // T.SLOT, store["close_min"] // T.SLOT):
            need += req[s]
            got += min(req[s], cov[s])
            surplus += max(0, cov[s] - req[s])
    fill = got / need if need else 1.0
    waste = surplus / need if need else 0.0
    reqs = all_(con, """SELECT r.*, s.start_min AS s_start FROM staff_request r JOIN employee e ON e.id=r.employee_id
                        LEFT JOIN shift s ON s.employee_id=r.employee_id AND s.date=r.date
                        WHERE e.home_store_id=? AND r.date BETWEEN ? AND ?""", store_id, days[0].isoformat(), days[-1].isoformat())
    ok = sum(1 for r in reqs if (r["kind"] == "off") == (r["s_start"] is None))
    req_rate = ok / len(reqs) if reqs else 1.0
    viol = rules.check_store_month(con, store_id, month)
    emps = all_(con, "SELECT * FROM employee WHERE home_store_id=? AND active=1", store_id)
    hours = []
    for e in emps:
        tot = one(con, """SELECT COALESCE(SUM(end_min-start_min-COALESCE(break_min,0)),0) AS m FROM shift
                          WHERE employee_id=? AND date BETWEEN ? AND ? AND start_min IS NOT NULL""", e["id"], days[0].isoformat(), days[-1].isoformat())["m"]
        target = ((e["min_hours"] or 0) + (e["max_hours"] or 160)) / 2
        if target:
            hours.append(tot / 60 / target)
    fair = 1 - min(1.0, statistics.pstdev(hours)) if len(hours) > 1 else 1.0
    comp = {
        "coverage": round(40 * fill, 1),
        "surplus": round(20 * max(0.0, 1 - waste * 2), 1),
        "requests": round(15 * req_rate, 1),
        "compliance": round(15 * max(0.0, 1 - len(viol) / max(1, len(emps)) / 2), 1),
        "fairness": round(10 * fair, 1),
    }
    sched_ph = one(con, """SELECT COALESCE(SUM(end_min-start_min-COALESCE(break_min,0)),0)/60.0 AS h FROM shift
                           WHERE store_id=? AND date BETWEEN ? AND ? AND start_min IS NOT NULL""", store_id, days[0].isoformat(), days[-1].isoformat())["h"]
    sales = one(con, "SELECT COALESCE(SUM(sales),0) AS s FROM pos_hourly WHERE store_id=? AND date BETWEEN ? AND ?",
                store_id, days[0].isoformat(), days[-1].isoformat())["s"]
    return {"store_id": store_id, "store": store["name"], "month": month, "score": round(sum(comp.values())), "components": comp,
            "fill_rate": round(100 * fill, 1), "surplus_ph": surplus / 4, "violations": len(viol),
            "person_hours": round(sched_ph, 1), "sales": sales,
            "productivity": round(sales / sched_ph) if sched_ph else None}


def task_hours_table(con, tenant_id: int, fy: int, unit_id: int | None = None, dept_name: str | None = None,
                     items=("need", "assigned", "unassigned")) -> dict:
    """作業別人時管理表 (月間データ): rows store×dept×task, columns fiscal months Apr..Mar (prtimes 103)."""
    t = one(con, "SELECT fiscal_start_month FROM tenant WHERE id=?", tenant_id)
    fs = t["fiscal_start_month"]
    months = [T.month_add(f"{fy:04d}-{fs:02d}", k) for k in range(12)]
    stores_ = [s for s in all_(con, "SELECT * FROM org_unit WHERE tenant_id=? AND level=4 ORDER BY code", tenant_id)
               if unit_id is None or unit_id in ancestors(con, s["id"])]
    rows = []
    for s in stores_:
        depts = all_(con, "SELECT * FROM department WHERE store_id=? ORDER BY id", s["id"])
        if dept_name:
            depts = [d for d in depts if d["name"] == dept_name]
        common = one(con, "SELECT id FROM department WHERE store_id=? AND name='共通'", s["id"])["id"]
        for dpt in depts:
            if dpt["id"] != common:
                continue  # requirements are defined on 共通 in the seed; other departments have none
            events = {r["date"] for r in all_(con, "SELECT date FROM event_day WHERE store_id=?", s["id"])}
            for tk in all_(con, "SELECT * FROM task WHERE store_id=? ORDER BY rank, id", s["id"]):
                per_type = {}
                for dtp in T.WEEKDAY_KEYS + ["event"]:
                    per_type[dtp] = sum(rows_to_counts(all_(con, """SELECT * FROM required_row WHERE store_id=? AND dept_id=?
                                         AND day_type=? AND task_id=?""", s["id"], dpt["id"], dtp, tk["id"]))) / 4
                dated = {}
                for r in all_(con, "SELECT * FROM required_date_row WHERE store_id=? AND dept_id=? AND task_id=?", s["id"], dpt["id"], tk["id"]):
                    dated[r["date"]] = dated.get(r["date"], 0) + (r["end_min"] - r["start_min"]) / 60
                need_m, asg_m = [], []
                for mo in months:
                    nd = 0.0
                    for d in T.month_days(mo):
                        iso = d.isoformat()
                        if iso in dated:
                            nd += dated[iso]
                        else:
                            nd += per_type["event" if iso in events else T.WEEKDAY_KEYS[d.weekday()]]
                    a = one(con, """SELECT COALESCE(SUM(end_min-start_min),0)/60.0 AS h FROM assignment WHERE store_id=? AND task_id=?
                                    AND kind='task' AND substr(date,1,7)=?""", s["id"], tk["id"], mo)["h"]
                    need_m.append(round(nd, 2))
                    asg_m.append(round(a, 2))
                if not any(need_m) and not any(asg_m):
                    continue
                un = [round(max(0.0, n - a), 2) for n, a in zip(need_m, asg_m)]
                rows.append({"store": s["name"], "dept": dpt["name"], "category": tk["category"], "task": tk["name"],
                             "need": need_m, "assigned": asg_m, "unassigned": un,
                             "total": {"need": round(sum(need_m), 2), "assigned": round(sum(asg_m), 2), "unassigned": round(sum(un), 2)}})
    total = {k: [round(sum(r[k][i] for r in rows), 2) for i in range(12)] for k in ("need", "assigned", "unassigned")}
    return {"months": months, "rows": rows, "total": total, "items": list(items)}


def analysis(con, tenant_id: int, month: str) -> list[dict]:
    out = []
    days = T.month_days(month)
    for s in all_(con, "SELECT * FROM org_unit WHERE tenant_id=? AND level=4 ORDER BY code", tenant_id):
        dg = diagnosis(con, s["id"], month)
        cost = one(con, """SELECT COALESCE(SUM((sh.end_min-sh.start_min-COALESCE(sh.break_min,0))/60.0*e.wage),0) AS c
                           FROM shift sh JOIN employee e ON e.id=sh.employee_id WHERE sh.store_id=? AND sh.date BETWEEN ? AND ?
                           AND sh.start_min IS NOT NULL""", s["id"], days[0].isoformat(), days[-1].isoformat())["c"]
        out.append({**dg, "labor_cost": round(cost), "labor_ratio": round(100 * cost / dg["sales"], 1) if dg["sales"] else None})
    return out
