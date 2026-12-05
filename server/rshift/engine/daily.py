"""日別シフト自動割当 — CP-SAT task assignment with automatic breaks (SPEC §6).

Published objective classes (prtimes 130): meet required staffing, fill high-priority tasks first, reduce imbalance.
Published constraints: skill, inside working hours, equipment caps, max continuous time. Weights are ours [D].
Industry settings (WB index, pre-2024): 作業間インターバル (task_interval: two far-apart tasks never back-to-back),
レッスンプログラム (task.lesson: filled before anything else), 従業員グループ化 (employee.grp: breaks spread inside a group so
someone stays out front), ピークタイム設定 (peak_band: explicit peaks replace the inferred ones for break placement).
"""
from __future__ import annotations

import datetime as dt
import statistics
import time

from ortools.sat.python import cp_model

from .. import timeutil as T
from ..db import all_, one
from ..domain import PRIORITY_WEIGHT, required_counts_for_date

W_IDLE, W_SURPLUS, W_SWITCH, W_SPREAD, W_BREAK, W_GROUP = 50, 2, 3, 1, 1, 400
LESSON_FACTOR = 10
REGISTER_MAX_RUN = 60


def rank_weight(rank: int, lesson: int = 0) -> int:
    """rank 1 = highest priority task -> largest shortage weight; lesson tasks outrank every other task."""
    return 1000 * max(1, 6 - rank) * (LESSON_FACTOR if lesson else 1)


def break_options(sh: dict, brk: int, mode: str, peak: set[int]) -> list[tuple[int, int]]:
    """Return (start_slot, penalty) options for a break of `brk` minutes inside the shift."""
    a, b = sh["start_min"] // T.SLOT, sh["end_min"] // T.SLOT
    n = brk // T.SLOT
    lo, hi = a + 8, b - 8 - n  # not in the first/last 2 hours
    if hi < lo:
        lo, hi = a + 1, b - n - 1
    mid = (a + b) // 2 - n // 2
    opts = []
    for s in range(lo, hi + 1):
        if mode == "avoid_peak":
            pen = 40 * sum(1 for k in range(s, s + n) if k in peak) + abs(s - mid)
        else:  # middle
            pen = 10 * abs(s - mid)
        opts.append((s, pen))
    return opts


def peak_slots(con, store_id: int, total_need: list[int]) -> set[int]:
    """Slots treated as peak for break placement: the store's set bands, else the top quartile of need."""
    set_peaks = all_(con, "SELECT * FROM peak_band WHERE store_id=?", store_id)
    if set_peaks:
        return {s for b in set_peaks for s in T.slots(b["start_min"], b["end_min"])}
    nz = sorted(v for v in total_need if v)
    return {s for s, v in enumerate(total_need) if nz and v >= nz[int(len(nz) * 0.75)]}


def solve_day(con, store_id: int, date: str, dept_id: int | None = None, time_limit: float = 8.0, write: bool = True) -> dict:
    t0 = time.time()
    d = dt.date.fromisoformat(date)
    store = one(con, "SELECT * FROM org_unit WHERE id=?", store_id)
    if dept_id is None:
        dept_id = one(con, "SELECT id FROM department WHERE store_id=? AND name='共通'", store_id)["id"]
    shifts = all_(con, """SELECT s.*, e.name FROM shift s JOIN employee e ON e.id=s.employee_id
                          WHERE s.store_id=? AND s.date=? AND s.start_min IS NOT NULL ORDER BY s.start_min, e.code""", store_id, date)
    tasks = all_(con, "SELECT * FROM task WHERE store_id=? ORDER BY rank, id", store_id)
    prio = {(r["employee_id"], r["task_id"]): r["symbol"] for r in all_(
        con, "SELECT p.* FROM emp_task_priority p JOIN task t ON t.id=p.task_id WHERE t.store_id=?", store_id)}
    skills = {(r["employee_id"], r["skill_id"]): r["level"] for r in all_(con, "SELECT * FROM emp_skill")}
    need = {t["id"]: required_counts_for_date(con, store_id, dept_id, d, t["id"]) for t in tasks}
    caps = {t["id"]: (t["cap"] if t["cap"] is not None else (store["register_count"] if t["is_register"] else None)) for t in tasks}
    maxrun = {t["id"]: (t["max_run_min"] or (REGISTER_MAX_RUN if t["is_register"] else None)) for t in tasks}
    total_need = [sum(need[t["id"]][s] for t in tasks) for s in range(120)]
    peak = peak_slots(con, store_id, total_need)
    intervals = [(r["task_a"], r["task_b"]) for r in all_(con, "SELECT * FROM task_interval WHERE store_id=?", store_id)]
    groups = {r["id"]: r["grp"] for r in all_(con, "SELECT id, grp FROM employee WHERE grp IS NOT NULL AND grp<>''")}
    mode = store["break_mode"] or "middle"

    m = cp_model.CpModel()
    y, idle, brk_vars, brk_slot = {}, {}, {}, {}
    obj = []
    for sh in shifts:
        e = sh["employee_id"]
        sl = list(T.slots(sh["start_min"], sh["end_min"]))
        allowed = []
        for t in tasks:
            sym = prio.get((e, t["id"]), "")
            if sym not in PRIORITY_WEIGHT:
                continue
            if t["skill_id"] and skills.get((e, t["skill_id"]), 0) < (t["skill_level"] or 1):
                continue
            allowed.append(t)
        brk = T.required_break(sh["end_min"] - sh["start_min"])
        bopts = break_options(sh, brk, mode, peak) if brk else []
        bv = []
        for s0, pen in bopts:
            v = m.NewBoolVar(f"b{e}_{s0}")
            brk_vars[e, s0] = (v, brk // T.SLOT)
            bv.append(v)
            obj.append(v * pen * W_BREAK)
        if bv:
            m.AddExactlyOne(bv)
        for s in sl:
            on_break = [brk_vars[e, s0][0] for s0, _ in bopts if s0 <= s < s0 + brk // T.SLOT]
            b_s = sum(on_break) if on_break else 0
            brk_slot[e, s] = b_s
            terms = []
            for t in allowed:
                v = m.NewBoolVar(f"y{e}_{s}_{t['id']}")
                y[e, s, t["id"]] = v
                terms.append(v)
                pw = PRIORITY_WEIGHT[prio[(e, t["id"])]]
                if pw:
                    obj.append(v * pw)
            iv = m.NewBoolVar(f"i{e}_{s}")
            idle[e, s] = iv
            obj.append(iv * W_IDLE)
            m.Add(sum(terms) + iv + b_s == 1)
        # max continuous run per task (hourly register rotation)
        for t in allowed:
            mr = maxrun[t["id"]]
            if mr:
                L = mr // T.SLOT
                for i in range(len(sl) - L):
                    m.Add(sum(y[e, s, t["id"]] for s in sl[i:i + L + 1]) <= L)
            # switches (fragmentation)
            for s in sl[1:]:
                sw = m.NewBoolVar(f"sw{e}_{s}_{t['id']}")
                m.Add(sw >= y[e, s, t["id"]] - y[e, s - 1, t["id"]])
                obj.append(sw * W_SWITCH)
        # 作業間インターバル: never go straight from one task of a far-apart pair to the other
        for a, b in intervals:
            for s in sl[:-1]:
                for p_, q_ in ((a, b), (b, a)):
                    u, w = y.get((e, s, p_)), y.get((e, s + 1, q_))
                    if u is not None and w is not None:
                        m.Add(u + w <= 1)

    # demand, caps, priority-ranked shortage
    by_st: dict = {}
    by_e: dict = {}
    for (e, s, tt), v in y.items():
        by_st.setdefault((s, tt), []).append(v)
        by_e.setdefault((e, tt), []).append(v)
    for t in tasks:
        tid = t["id"]
        for s in range(120):
            terms = by_st.get((s, tid), [])
            req = need[tid][s]
            if caps[tid] is not None and terms:
                m.Add(sum(terms) <= caps[tid])
            if req:
                sh_ = m.NewIntVar(0, req, f"short{tid}_{s}")
                m.Add(sh_ >= req - sum(terms))
                obj.append(sh_ * rank_weight(t["rank"], t["lesson"]))
            if terms:
                sp = m.NewIntVar(0, len(terms), f"sur{tid}_{s}")
                m.Add(sp >= sum(terms) - req)
                obj.append(sp * W_SURPLUS)

    # 従業員グループ化: at most one member of a group on break at a time, and never the whole group while it is on shift
    by_group: dict = {}
    for sh in shifts:
        g = groups.get(sh["employee_id"])
        if g:
            by_group.setdefault(g, []).append(sh)
    for g, members in by_group.items():
        if len(members) < 2:
            continue
        for s in range(120):
            present = [sh for sh in members if sh["start_min"] // T.SLOT <= s < sh["end_min"] // T.SLOT]
            on_break = [brk_slot[sh["employee_id"], s] for sh in present if not isinstance(brk_slot.get((sh["employee_id"], s), 0), int)]
            if len(on_break) < 2:
                continue
            ov = m.NewIntVar(0, len(on_break), f"gov{g}_{s}")
            m.Add(ov >= sum(on_break) - 1)
            obj.append(ov * W_GROUP)
            if len(present) >= 2:
                m.Add(sum(on_break) <= len(present) - 1)

    # spread of register minutes among eligible staff (分散度)
    reg = [t["id"] for t in tasks if t["is_register"]]
    elig = sorted({e for (e, s, tt) in y if tt in reg})
    if len(elig) > 1:
        mx, mn = m.NewIntVar(0, 120, "rmax"), m.NewIntVar(0, 120, "rmin")
        for e in elig:
            tot = sum(v for tt in reg for v in by_e.get((e, tt), []))
            m.Add(mx >= tot)
            m.Add(mn <= tot)
        obj.append((mx - mn) * W_SPREAD)

    m.Minimize(sum(obj))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = 8
    st = solver.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return {"status": solver.StatusName(st)}

    # extract per-slot plan
    plan: dict = {}
    for sh in shifts:
        e = sh["employee_id"]
        for s in T.slots(sh["start_min"], sh["end_min"]):
            b = brk_slot.get((e, s), 0)
            if not isinstance(b, int) and solver.Value(b):
                plan[e, s] = "break"
                continue
            plan[e, s] = None
            for t in tasks:
                v = y.get((e, s, t["id"]))
                if v is not None and solver.Value(v):
                    plan[e, s] = t["id"]
    # lanes for registers: keep a person on the same lane during a run
    lane_of: dict = {}
    for s in range(120):
        used = set()
        cur = [e for (e, ss), v in plan.items() if ss == s and v in reg]
        for e in cur:
            if (e, s - 1) in lane_of and lane_of[e, s - 1] not in used:
                lane_of[e, s] = lane_of[e, s - 1]
                used.add(lane_of[e, s])
        for e in cur:
            if (e, s) not in lane_of:
                ln = next(k for k in range(1, 50) if k not in used)
                lane_of[e, s] = ln
                used.add(ln)

    rows = []
    for sh in shifts:
        e = sh["employee_id"]
        sl = list(T.slots(sh["start_min"], sh["end_min"]))
        run_start, cur = sl[0], (plan[e, sl[0]], lane_of.get((e, sl[0])))
        for s in sl[1:] + [None]:
            nxt = (plan[e, s], lane_of.get((e, s))) if s is not None else None
            if nxt != cur:
                task_id, lane = cur
                if task_id == "break":
                    rows.append((store_id, e, date, run_start * T.SLOT, (s if s is not None else sl[-1] + 1) * T.SLOT, None, "break", None))
                elif task_id is not None:
                    rows.append((store_id, e, date, run_start * T.SLOT, (s if s is not None else sl[-1] + 1) * T.SLOT, task_id, "task", lane))
                run_start, cur = s, nxt

    # KPIs
    tn = tf = wn = wf = 0
    for t in tasks:
        for s in range(120):
            r = need[t["id"]][s]
            if r:
                got = sum(1 for (e, ss), v in plan.items() if ss == s and v == t["id"])
                tn += r
                tf += min(r, got)
                wn += r * rank_weight(t["rank"], t["lesson"])
                wf += min(r, got) * rank_weight(t["rank"], t["lesson"])
    reg_min = [sum(T.SLOT for (ee, s), v in plan.items() if ee == e and v in reg) for e in elig]
    kpi = {"status": solver.StatusName(st), "seconds": round(time.time() - t0, 2),
           "fill_rate": round(100 * tf / tn, 1) if tn else 100.0,
           "priority_fill": round(100 * wf / wn, 1) if wn else 100.0,
           "spread_std_min": round(statistics.pstdev(reg_min), 1) if len(reg_min) > 1 else 0.0,
           "breaks": sum(1 for r in rows if r[6] == "break")}
    if write:
        con.execute("DELETE FROM assignment WHERE store_id=? AND date=?", (store_id, date))
        con.executemany("INSERT INTO assignment(store_id, employee_id, date, start_min, end_min, task_id, kind, lane) VALUES (?,?,?,?,?,?,?,?)", rows)
        for sh in shifts:
            bm = sum(r[4] - r[3] for r in rows if r[1] == sh["employee_id"] and r[6] == "break")
            con.execute("UPDATE shift SET break_min=? WHERE id=?", (bm, sh["id"]))
        con.commit()
    kpi["rows"] = len(rows)
    return kpi
