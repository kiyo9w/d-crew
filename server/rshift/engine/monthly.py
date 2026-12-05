"""月間シフト自動作成 — CP-SAT monthly roster (SPEC §5).

Objective classes follow the vendor's public description (cover demand, minimise surplus, honour requests/days off,
fairness, staff pairings). Weights are our own design [D].

Industry settings from the vendor's archived homepage (WB index, pre-2024), each a term below:
  資格者を常時必須 (skill_requirement.always)       qualified person on shift for every opening slot
  レッスンプログラム (task.lesson)                   staff able to teach a lesson are rostered over its slots
  パワーバランス (org_unit.power_min)                 summed selling power per open slot stays above a floor
  「遅番」均等 + 過去のシフトを基に平等 (pattern.balance) share of burden shifts and weekend days, history included
  当直・夜勤明け (pattern.ake)                       the day after a night duty stays off (明け)
  24時間シフト (open 0:00, close 24:00)              shifts running past 24:00 also cover the next day's early slots
  ピークタイム設定 (peak_band)                       shortage inside a peak costs double
  人件費予算 (labor_budget)                          planned cost above the month's budget is penalised
"""
from __future__ import annotations

import datetime as dt
import time

from ortools.sat.python import cp_model

from .. import timeutil as T
from ..db import all_, one
from ..domain import PRIORITY_WEIGHT, required_counts_for_date, store_employees

W_SHORT, W_SURPLUS, W_REQ, W_OFF, W_UNDER, W_FAIR, W_PAIR = 100, 8, 30, 20, 2, 1, 15
W_SKILL, W_POWER, W_BAL, W_BUDGET = 300, 20, 40, 1
HISTORY_MONTHS = 3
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


def _skills(con, emp_ids) -> dict:
    out: dict = {}
    if emp_ids:
        for r in all_(con, "SELECT * FROM emp_skill WHERE employee_id IN (%s)" % ",".join(map(str, emp_ids))):
            out[r["employee_id"], r["skill_id"]] = r["level"]
    return out


def ake_holiday(con, tenant_id: int) -> int:
    """休日種別 「明」 (day after night duty), created on first use."""
    hid = _hol(con, tenant_id, "明")
    if hid is None:
        con.execute("INSERT INTO holiday_type(tenant_id, code, name, kind) VALUES (?,?,?,?)", (tenant_id, "明", "明け", "ake"))
        hid = _hol(con, tenant_id, "明")
    return hid


def labor_cost_min(wage: int, start: int, end: int, brk: int) -> float:
    """Yen for one shift [D]: base wage, +25 % for 22:00–29:00 minutes, +25 % beyond 8 h of work (Labor Standards Act art. 37)."""
    work = max(0, end - start - (brk or 0))
    night = max(0, min(end, 29 * 60) - max(start, 22 * 60))
    over = max(0, work - 480)
    return wage * (work + 0.25 * night + 0.25 * over) / 60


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
    skill_reqs = [r for r in all_(con, "SELECT * FROM skill_requirement WHERE store_id=? AND always=1", store_id)]
    lesson_tasks = all_(con, "SELECT * FROM task WHERE store_id=? AND lesson=1", store_id)
    task_prio = {(r["employee_id"], r["task_id"]): r["symbol"] for r in all_(
        con, "SELECT p.* FROM emp_task_priority p JOIN task t ON t.id=p.task_id WHERE t.store_id=?", store_id)}
    lesson_need = {(t["id"], d): required_counts_for_date(con, store_id, dept_id, d, t["id"]) for t in lesson_tasks for d in days}
    esk = _skills(con, [e["id"] for e in emps])
    peak_slots = set()
    for b in all_(con, "SELECT * FROM peak_band WHERE store_id=?", store_id):
        peak_slots.update(T.slots(b["start_min"], b["end_min"]))
    full_day = store["open_min"] == 0 and store["close_min"] >= 1440
    budget = one(con, "SELECT amount FROM labor_budget WHERE store_id=? AND month=?", store_id, month)
    day_cap = (rules["R01"]["param"] or 480) if "R01" in rules else None
    week_cap = (rules["R02"]["param"] or 2400) if "R02" in rules else None

    m = cp_model.CpModel()
    x: dict = {}
    work: dict = {}
    pat_min = {p["id"]: p["end_min"] - p["start_min"] - p["break_min"] for p in pats}
    fixed_cover = {d: [0] * 120 for d in days}
    locked_keys = set()
    fixed_skill: dict = {d: [] for d in days}
    skill_gap_vars: list = []
    lesson_gap_vars: list = []
    power_gap_vars: list = []
    for e in emps:
        for di, d in enumerate(days):
            key = (e["id"], d.isoformat())
            ex = existing.get(key)
            if ex and (ex["locked"] or ex["store_id"] != store_id):
                # locked cell or already working at another store that day: fixed, not a decision
                locked_keys.add(key)
                if ex["store_id"] == store_id and ex["start_min"] is not None:
                    fixed_skill[d].append((ex["start_min"] // T.SLOT, ex["end_min"] // T.SLOT, e["id"]))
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
    pmap = {p["id"]: p for p in pats}
    ake_pats = {p["id"] for p in pats if p["ake"]}
    bal_pats = {p["id"] for p in pats if p["balance"]}
    # 当直・夜勤明け: no work the day after a night duty, including one carried in from the previous month
    for e in emps:
        prev = one(con, "SELECT pattern_id FROM shift WHERE employee_id=? AND date=?", e["id"], (days[0] - dt.timedelta(days=1)).isoformat())
        if prev and prev["pattern_id"] in ake_pats and not isinstance(work[e["id"], 0], int):
            m.Add(work[e["id"], 0] == 0)
        for di in range(D - 1):
            nxt = work[e["id"], di + 1]
            for pid in ake_pats:
                v = x.get((e["id"], di, pid))
                if v is None:
                    continue
                if isinstance(nxt, int):
                    if nxt:
                        m.Add(v == 0)
                else:
                    m.Add(v + nxt <= 1)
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

    # 「遅番」均等 and 過去のシフトを基に平等: each person's share of burden days (flagged patterns, weekend days)
    # over the last HISTORY_MONTHS months plus this one; the spread between the highest and lowest share is minimised.
    hist_from = dt.date.fromisoformat(T.month_add(month, -HISTORY_MONTHS) + "-01").isoformat()
    hist_to = (days[0] - dt.timedelta(days=1)).isoformat()
    balance_report = []
    burdens = []
    if bal_pats:
        burdens.append(("遅番", lambda di, pid: pid in bal_pats,
                        "SELECT COUNT(*) AS n FROM shift WHERE employee_id=? AND date BETWEEN ? AND ? AND pattern_id IN (%s)" % ",".join(map(str, bal_pats))))
        burdens.append(("土日", lambda di, pid: days[di].weekday() >= 5,
                        "SELECT COUNT(*) AS n FROM shift WHERE employee_id=? AND date BETWEEN ? AND ? AND start_min IS NOT NULL "
                        "AND strftime('%w', date) IN ('0','6')"))
    for name, hit, past_sql in burdens:
        shares = []
        for e in emps:
            if e["home_store_id"] != store_id:
                continue
            terms = [(di, pid, v) for (eid, di, pid), v in x.items() if eid == e["id"] and hit(di, pid)]
            if not terms:
                continue
            past = one(con, past_sql, e["id"], hist_from, hist_to)["n"]
            past_days = one(con, "SELECT COUNT(*) AS n FROM shift WHERE employee_id=? AND date BETWEEN ? AND ? AND start_min IS NOT NULL",
                            e["id"], hist_from, hist_to)["n"]
            cap = max(1, past_days + D - (e["days_off"] or 8))
            k = max(1, round(1000 / cap))
            sv = m.NewIntVar(0, 1000 * 10, f"share_{name}_{e['id']}")
            m.Add(sv == sum(k * v for _, _, v in terms) + k * past)
            shares.append((e, sv, past, cap, [v for _, _, v in terms]))
        if len(shares) > 1:
            hi, lo = m.NewIntVar(0, 10000, f"hi_{name}"), m.NewIntVar(0, 10000, f"lo_{name}")
            for _, sv, *_ in shares:
                m.Add(hi >= sv)
                m.Add(lo <= sv)
            obj.append((hi - lo) * W_BAL)
            # and everyone toward the average: n·share − Σshares, in both directions
            n = len(shares)
            tot = sum(sv for _, sv, *_ in shares)
            for e, sv, *_ in shares:
                dv = m.NewIntVar(0, 10000 * n, f"dv_{name}_{e['id']}")
                m.Add(dv >= n * sv - tot)
                m.Add(dv >= tot - n * sv)
                obj.append(dv)
        balance_report.append((name, shares))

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
    by_day: dict = {di: [] for di in range(D)}
    for (eid, di, pid), v in x.items():
        p = pmap[pid]
        by_day[di].append((v, p["start_min"] // T.SLOT, p["end_min"] // T.SLOT, eid))
        if full_day and p["end_min"] > 1440 and di + 1 < D:
            # 24時間シフト: the part after 24:00 covers the next business day's first slots
            by_day[di + 1].append((v, 0, (p["end_min"] - 1440) // T.SLOT, eid))
    emp_by_id = {e["id"]: e for e in emps}
    for di, d in enumerate(days):
        for s in S:
            req = need[d][s]
            here = [(v, eid) for v, a, b, eid in by_day[di] if a <= s < b]
            cov_terms = [v for v, _ in here]
            cov = sum(cov_terms) + fixed_cover[d][s]
            if req:
                sh = m.NewIntVar(0, req, f"sh{di}_{s}")
                m.Add(sh >= req - cov)
                obj.append(sh * W_SHORT * T.SLOT * (2 if s in peak_slots else 1))
            # 資格者を常時必須: every opening slot needs the qualified headcount
            for r in skill_reqs:
                q = [v for v, eid in here if esk.get((eid, r["skill_id"]), 0) >= r["min_level"]]
                fixed_q = sum(1 for ex in fixed_skill.get(d, []) if ex[0] <= s < ex[1] and esk.get((ex[2], r["skill_id"]), 0) >= r["min_level"])
                gap = m.NewIntVar(0, r["headcount"], f"sk{r['skill_id']}_{di}_{s}")
                m.Add(gap >= r["headcount"] - sum(q) - fixed_q)
                obj.append(gap * W_SKILL * T.SLOT)
                skill_gap_vars.append(gap)
            # レッスンプログラム: people able to teach the lesson are on shift over its slots
            for lt in lesson_tasks:
                ln = lesson_need[lt["id"], d][s] if s < len(lesson_need[lt["id"], d]) else 0
                if not ln:
                    continue
                able = [v for v, eid in here if task_prio.get((eid, lt["id"]), "") in PRIORITY_WEIGHT
                        and (not lt["skill_id"] or esk.get((eid, lt["skill_id"]), 0) >= (lt["skill_level"] or 1))]
                gap = m.NewIntVar(0, ln, f"ls{lt['id']}_{di}_{s}")
                m.Add(gap >= ln - sum(able))
                obj.append(gap * W_SKILL * T.SLOT)
                lesson_gap_vars.append(gap)
            # パワーバランス: summed selling power while staff are needed
            if store["power_min"] and req:
                pw = sum((emp_by_id[eid]["power"] or 0) * v for v, eid in here)
                gap = m.NewIntVar(0, store["power_min"], f"pw{di}_{s}")
                m.Add(gap >= store["power_min"] - pw)
                obj.append(gap * W_POWER * T.SLOT)
                power_gap_vars.append(gap)
            if cov_terms:
                sp = m.NewIntVar(0, len(cov_terms), f"sp{di}_{s}")
                m.Add(sp >= cov - req)
                obj.append(sp * W_SURPLUS * T.SLOT)

    # 人件費予算: planned labor cost above the month's budget is penalised per 100 yen
    cost_terms = []
    for (eid, di, pid), v in x.items():
        p = pmap[pid]
        e = emp_by_id[eid]
        yen = labor_cost_min(e["wage"] or 0, p["start_min"], p["end_min"], p["break_min"]) + (e["transport"] or 0)
        cost_terms.append(int(round(yen / 100)) * v)
    if budget and cost_terms:
        fixed_yen = sum(labor_cost_min(emp_by_id[k[0]]["wage"] or 0, existing[k]["start_min"], existing[k]["end_min"], existing[k]["break_min"])
                        for k in locked_keys if existing[k]["start_min"] is not None and existing[k]["store_id"] == store_id)
        over = m.NewIntVar(0, 10 ** 7, "over_budget")
        m.Add(over >= sum(cost_terms) + int(fixed_yen / 100) - budget["amount"] // 100)
        obj.append(over * W_BUDGET * 100)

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
    ake_id = ake_holiday(con, tenant["id"]) if ake_pats else None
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
                if ake_id and di > 0 and chosen.get((e["id"], di - 1)) in ake_pats:
                    hid = ake_id
                result_rows.append((store_id, e["dept_id"], e["id"], d.isoformat(), None, None, None, hid, 0))

    # KPIs
    tot_need = tot_cov = surplus = 0
    for di, d in enumerate(days):
        cov = list(fixed_cover[d])
        for (eid, dd), pid in chosen.items():
            p = pmap[pid]
            if dd == di:
                for sl in T.slots(p["start_min"], p["end_min"]):
                    if sl < 120:
                        cov[sl] += 1
            elif full_day and dd == di - 1 and p["end_min"] > 1440:
                for sl in T.slots(0, p["end_min"] - 1440):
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
           "objective": solver.ObjectiveValue(),
           "skill_gap_slots": sum(solver.Value(v) for v in skill_gap_vars),
           "lesson_gap_slots": sum(solver.Value(v) for v in lesson_gap_vars),
           "power_short_slots": sum(1 for v in power_gap_vars if solver.Value(v)), "power_slots": len(power_gap_vars),
           "planned_cost": round(sum(labor_cost_min(emp_by_id[eid]["wage"] or 0, pmap[pid]["start_min"], pmap[pid]["end_min"], pmap[pid]["break_min"])
                                     + (emp_by_id[eid]["transport"] or 0) for (eid, di), pid in chosen.items())),
           "budget": budget["amount"] if budget else None,
           "balance": [{"burden": name, "rows": [{"employee_id": e["id"], "name": e["name"], "past": past, "this": sum(solver.Value(v) for v in vs),
                                                    "share": round(100 * (past + sum(solver.Value(v) for v in vs)) / cap, 1)} for e, sv, past, cap, vs in shares]}
                       for name, shares in balance_report]}
    if write:
        ids = ",".join(str(e["id"]) for e in emps)
        con.execute(f"""DELETE FROM shift WHERE store_id=? AND date BETWEEN ? AND ? AND employee_id IN ({ids}) AND locked=0""",
                    (store_id, days[0].isoformat(), days[-1].isoformat()))
        con.executemany("""INSERT OR REPLACE INTO shift(store_id, dept_id, employee_id, date, pattern_id, start_min, end_min, holiday_type_id, break_min, source)
                           VALUES (?,?,?,?,?,?,?,?,?,'auto')""", result_rows)
        con.commit()
    kpi["written"] = len(result_rows)
    return kpi
