"""月間シフト自動作成 — CP-SAT monthly roster (SPEC §5).

Objective classes follow the vendor's public description (cover demand, minimise surplus, honour requests/days off,
fairness, staff pairings). Weights are our own design [D].
"""
from __future__ import annotations

import datetime as dt
import time

from ortools.sat.python import cp_model

from .. import timeutil as T
from ..db import all_, one
from ..domain import PRIORITY_WEIGHT, required_counts_for_date, store_employees

W_SHORT, W_SURPLUS, W_REQ, W_OFF, W_UNDER, W_FAIR, W_PAIR = 100, 8, 30, 20, 2, 1, 15
INTERVAL_MIN = 11 * 60


def _hol(con, tenant_id, code):
    r = one(con, "SELECT id FROM holiday_type WHERE tenant_id=? AND code=?", tenant_id, code)
    return r["id"] if r else None


def _wmin(r) -> int:
    return r["end_min"] - r["start_min"] - (r["break_min"] or 0) if r["start_min"] is not None else 0


def _minor(e, d: dt.date) -> bool:
    if not e["birthdate"]:
        return False
    b = dt.date.fromisoformat(e["birthdate"])
    return d.year - b.year - ((d.month, d.day) < (b.month, b.day)) < 18


def build_and_solve(con, store_id: int, month: str, dept_id: int | None = None, time_limit: float = 10.0,
                    write: bool = True) -> dict:
    t0 = time.time()
    store = one(con, "SELECT * FROM org_unit WHERE id=?", store_id)
    tenant = one(con, "SELECT * FROM tenant WHERE id=?", store["tenant_id"])
    if dept_id is None:
        dept_id = one(con, "SELECT id FROM department WHERE store_id=? AND name='共通'", store_id)["id"]
    days = T.month_days(month)
    D = len(days)
    emps = store_employees(con, store_id)
    pats = all_(con, "SELECT * FROM shift_pattern WHERE store_id=? ORDER BY start_min", store_id)
    open_s, close_s = store["open_min"] // T.SLOT, store["close_min"] // T.SLOT
    S = range(open_s, close_s)

    existing = {(r["employee_id"], r["date"]): r for r in all_(
        con, "SELECT * FROM shift WHERE date BETWEEN ? AND ? AND employee_id IN (%s)" % ",".join(str(e["id"]) for e in emps) or "0",
        days[0].isoformat(), days[-1].isoformat())} if emps else {}
    requests = {(r["employee_id"], r["date"]): r for r in all_(
        con, "SELECT * FROM staff_request WHERE date BETWEEN ? AND ?", days[0].isoformat(), days[-1].isoformat())}
    prio = {(r["employee_id"], r["pattern_id"]): r["symbol"] for r in all_(
        con, "SELECT p.* FROM emp_pattern_priority p JOIN shift_pattern s ON s.id=p.pattern_id WHERE s.store_id=?", store_id)}
    pairs = all_(con, "SELECT * FROM pair_rule WHERE store_id=?", store_id)
    need = {d: required_counts_for_date(con, store_id, dept_id, d) for d in days}
    rules = {r["code"]: r for r in all_(con, "SELECT * FROM labor_rule WHERE tenant_id=? AND enabled=1", tenant["id"])}
    day_cap = (rules["R01"]["param"] or 480) if "R01" in rules else None
    week_cap = (rules["R02"]["param"] or 2400) if "R02" in rules else None

    m = cp_model.CpModel()
    x: dict = {}
    work: dict = {}
    pat_min = {p["id"]: p["end_min"] - p["start_min"] - p["break_min"] for p in pats}
    fixed_cover = {d: [0] * 120 for d in days}
    locked_keys = set()
    for e in emps:
        for di, d in enumerate(days):
            key = (e["id"], d.isoformat())
            ex = existing.get(key)
            if ex and (ex["locked"] or ex["store_id"] != store_id):
                # locked cell or already working at another store that day: fixed, not a decision
                locked_keys.add(key)
                if ex["store_id"] == store_id and ex["start_min"] is not None:
                    for sl in T.slots(ex["start_min"], ex["end_min"]):
                        if sl < 120:
                            fixed_cover[d][sl] += 1
                work[e["id"], di] = 1 if ex["start_min"] is not None else 0
                continue
            req = requests.get(key)
            vs = []
            for p in pats:
                sym = prio.get((e["id"], p["id"]), "")
                if sym not in PRIORITY_WEIGHT:
                    continue
                if req and req["kind"] == "off":
                    continue
                if p["start_min"] < e["win_start"] or p["end_min"] > e["win_end"]:
                    continue
                if day_cap is not None and pat_min[p["id"]] > day_cap:
                    continue  # R01: never plan a day over the statutory daily cap
                if "R06" in rules and _minor(e, d) and (p["end_min"] > 22 * 60 or p["start_min"] < 5 * 60):
                    continue  # R06: no late-night work for under-18s
                v = m.NewBoolVar(f"x{e['id']}_{di}_{p['id']}")
                x[e["id"], di, p["id"]] = v
                vs.append(v)
            w = m.NewBoolVar(f"w{e['id']}_{di}")
            m.Add(sum(vs) == w) if vs else m.Add(w == 0)
            work[e["id"], di] = w

    obj = []
    # consecutive-day limit, including the streak carried in from the previous month
    for e in emps:
        mc = e["max_consecutive"] or 5
        prev = all_(con, "SELECT date, start_min FROM shift WHERE employee_id=? AND date BETWEEN ? AND ? ORDER BY date",
                    e["id"], (days[0] - dt.timedelta(days=mc)).isoformat(), (days[0] - dt.timedelta(days=1)).isoformat())
        prev_work = {r["date"] for r in prev if r["start_min"] is not None}
        seq = [1 if (days[0] - dt.timedelta(days=k)).isoformat() in prev_work else 0 for k in range(mc, 0, -1)]
        series = seq + [work[e["id"], di] for di in range(D)]
        for i in range(len(series) - mc):
            win = series[i:i + mc + 1]
            if any(not isinstance(v, int) for v in win):
                m.Add(sum(win) <= mc)
        # monthly hours
        hours = []
        for di in range(D):
            for p in pats:
                v = x.get((e["id"], di, p["id"]))
                if v is not None:
                    hours.append(pat_min[p["id"]] * v)
        fixed_min = sum(_wmin(existing[(e["id"], d.isoformat())])
                        for d in days if (e["id"], d.isoformat()) in locked_keys and existing[(e["id"], d.isoformat())]["start_min"] is not None)
        tot = m.NewIntVar(0, 400 * 60, f"tot{e['id']}")
        m.Add(tot == sum(hours) + fixed_min)
        m.Add(tot <= (e["max_hours"] or 400) * 60)
        under = m.NewIntVar(0, 400 * 60, f"under{e['id']}")
        m.Add(under >= (e["min_hours"] or 0) * 60 - tot)
        obj.append(under * W_UNDER)
        target = ((e["min_hours"] or 0) + (e["max_hours"] or 160)) * 30
        dev = m.NewIntVar(0, 400 * 60, f"dev{e['id']}")
        m.AddAbsEquality(dev, tot - target)
        obj.append(dev * W_FAIR)
        # R02: weekly cap over Mon-Sun weeks, counting days of the week that fall outside this month
        if week_cap is not None:
            wk_start = days[0] - dt.timedelta(days=days[0].weekday())
            outside = {r["date"]: _wmin(r) for r in all_(
                con, "SELECT * FROM shift WHERE employee_id=? AND date BETWEEN ? AND ? AND start_min IS NOT NULL",
                e["id"], wk_start.isoformat(), (days[-1] + dt.timedelta(days=6)).isoformat()) if not (days[0].isoformat() <= r["date"] <= days[-1].isoformat())}
            while wk_start <= days[-1]:
                terms, fixed = [], 0
                for k in range(7):
                    dd = wk_start + dt.timedelta(days=k)
                    if dd.isoformat() in outside:
                        fixed += outside[dd.isoformat()]
                        continue
                    if not (days[0] <= dd <= days[-1]):
                        continue
                    di = (dd - days[0]).days
                    key = (e["id"], dd.isoformat())
                    if key in locked_keys:
                        fixed += _wmin(existing[key]) if existing[key]["start_min"] is not None else 0
                    for p in pats:
                        v = x.get((e["id"], di, p["id"]))
                        if v is not None:
                            terms.append(pat_min[p["id"]] * v)
                if terms:
                    m.Add(sum(terms) + fixed <= max(week_cap, fixed))
                wk_start += dt.timedelta(days=7)
        # days off target
        offs = D - sum(work[e["id"], di] for di in range(D))
        offdev = m.NewIntVar(0, D, f"offdev{e['id']}")
        m.AddAbsEquality(offdev, offs - (e["days_off"] or 8))
        obj.append(offdev * W_OFF * 60)
        # 勤務間インターバル (11h)
        if tenant["interval_rule"]:
            for di in range(D - 1):
                for p in pats:
                    a = x.get((e["id"], di, p["id"]))
                    if a is None:
                        continue
                    for q in pats:
                        b = x.get((e["id"], di + 1, q["id"]))
                        if b is not None and q["start_min"] + 1440 - p["end_min"] < INTERVAL_MIN:
                            m.Add(a + b <= 1)
        # priority + request mismatch
        for di, d in enumerate(days):
            req = requests.get((e["id"], d.isoformat()))
            for p in pats:
                v = x.get((e["id"], di, p["id"]))
                if v is None:
                    continue
                pw = PRIORITY_WEIGHT[prio[(e["id"], p["id"])]]
                if pw:
                    obj.append(v * pw * 60)
                if req and req["kind"] == "work" and req["start_min"] is not None:
                    if not (p["start_min"] >= req["start_min"] and p["end_min"] <= req["end_min"]):
                        obj.append(v * W_REQ * 60)
            if req and req["kind"] == "work" and not isinstance(work[e["id"], di], int):
                obj.append((1 - work[e["id"], di]) * W_REQ * 60)

    # staff pairings
    emp_ids = {e["id"] for e in emps}
    for pr in pairs:
        if pr["emp_a"] not in emp_ids or pr["emp_b"] not in emp_ids:
            continue
        for di in range(D):
            a, b = work[pr["emp_a"], di], work[pr["emp_b"], di]
            if pr["kind"] == "ng":
                m.Add(a + b <= 1)
            else:
                diff = m.NewBoolVar(f"pair{pr['id']}_{di}")
                m.Add(a - b <= diff)
                m.Add(b - a <= diff)
                obj.append(diff * W_PAIR * 60)

    # coverage per 15-min slot
    pmap = {p["id"]: p for p in pats}
    by_day: dict = {di: [] for di in range(D)}
    for (eid, di, pid), v in x.items():
        p = pmap[pid]
        by_day[di].append((v, p["start_min"] // T.SLOT, p["end_min"] // T.SLOT))
    for di, d in enumerate(days):
        for s in S:
            req = need[d][s]
            cov_terms = [v for v, a, b in by_day[di] if a <= s < b]
            cov = sum(cov_terms) + fixed_cover[d][s]
            if req:
                sh = m.NewIntVar(0, req, f"sh{di}_{s}")
                m.Add(sh >= req - cov)
                obj.append(sh * W_SHORT * T.SLOT)
            if cov_terms:
                sp = m.NewIntVar(0, len(cov_terms), f"sp{di}_{s}")
                m.Add(sp >= cov - req)
                obj.append(sp * W_SURPLUS * T.SLOT)

    m.Minimize(sum(obj))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = 8
    st = solver.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"status": solver.StatusName(st), "written": 0}

    chosen = {}
    for (eid, di, pid), v in x.items():
        if solver.Value(v):
            chosen[eid, di] = pid
    result_rows = []
    kokyu = _hol(con, tenant["id"], "公")
    for e in emps:
        for di, d in enumerate(days):
            key = (e["id"], d.isoformat())
            if key in locked_keys:
                continue
            pid = chosen.get((e["id"], di))
            req = requests.get(key)
            if pid:
                p = pmap[pid]
                result_rows.append((store_id, e["dept_id"], e["id"], d.isoformat(), pid, p["start_min"], p["end_min"], None, p["break_min"]))
            else:
                hid = (req["holiday_type_id"] if req and req["kind"] == "off" and req["holiday_type_id"] else kokyu)
                result_rows.append((store_id, e["dept_id"], e["id"], d.isoformat(), None, None, None, hid, 0))

    # KPIs
    tot_need = tot_cov = surplus = 0
    for di, d in enumerate(days):
        cov = list(fixed_cover[d])
        for (eid, dd), pid in chosen.items():
            if dd == di:
                p = pmap[pid]
                for sl in T.slots(p["start_min"], p["end_min"]):
                    cov[sl] += 1
        for s in S:
            tot_need += need[d][s]
            tot_cov += min(cov[s], need[d][s])
            surplus += max(0, cov[s] - need[d][s])
    home_ids = {e["id"] for e in emps if e["home_store_id"] == store_id}  # concurrent staff are judged at their home store
    reqs = [r for k, r in requests.items() if k[0] in home_ids]
    honored = 0
    for r in reqs:
        di = (dt.date.fromisoformat(r["date"]) - days[0]).days
        pid = chosen.get((r["employee_id"], di))
        if r["kind"] == "off":
            honored += pid is None
        else:
            honored += pid is not None
    kpi = {"status": solver.StatusName(st), "seconds": round(time.time() - t0, 2),
           "fill_rate": round(100 * tot_cov / tot_need, 1) if tot_need else 100.0,
           "surplus_ph": surplus * T.SLOT / 60, "request_rate": round(100 * honored / len(reqs), 1) if reqs else 100.0,
           "objective": solver.ObjectiveValue()}
    if write:
        ids = ",".join(str(e["id"]) for e in emps)
        con.execute(f"""DELETE FROM shift WHERE store_id=? AND date BETWEEN ? AND ? AND employee_id IN ({ids}) AND locked=0""",
                    (store_id, days[0].isoformat(), days[-1].isoformat()))
        con.executemany("""INSERT OR REPLACE INTO shift(store_id, dept_id, employee_id, date, pattern_id, start_min, end_min, holiday_type_id, break_min, source)
                           VALUES (?,?,?,?,?,?,?,?,?,'auto')""", result_rows)
        con.commit()
    kpi["written"] = len(result_rows)
    return kpi
