"""Plane O — optimization and analytics engines (PARITY O-1…O-5, O-7…O-9)."""
from __future__ import annotations

import collections
import datetime as dt
import math
import sqlite3
import time

import pytest
from conftest import store_id

MONTH = "2027-01"          # next month: requests are open, nothing planned yet
DAY = "2027-01-08"         # a Friday


@pytest.fixture(scope="module")
def planned(template_db, tmp_path_factory):
    """Copy of the seed with a locked manual cell, then one monthly solve of Tokyo for MONTH."""
    from rshift import db
    from rshift.engine import monthly
    p = tmp_path_factory.mktemp("planned") / "k.sqlite"
    src, dst = sqlite3.connect(template_db), sqlite3.connect(p)
    src.backup(dst)
    src.close()
    dst.close()
    con = db.connect(str(p))
    st = store_id(con)
    lock_emp = con.execute("SELECT id FROM employee WHERE home_store_id=? ORDER BY code LIMIT 1 OFFSET 5", (st,)).fetchone()[0]
    con.execute("""INSERT INTO shift(store_id, employee_id, date, start_min, end_min, break_min, source, locked)
                   VALUES (?,?,?,?,?,?, 'manual', 1)""", (st, lock_emp, "2027-01-12", 13 * 60 + 30, 18 * 60 + 15, 0))
    con.commit()
    t0 = time.time()
    k = monthly.build_and_solve(con, st, MONTH, time_limit=20)
    k["wall"] = time.time() - t0
    yield {"con": con, "store": st, "kpi": k, "lock": (lock_emp, "2027-01-12")}
    con.close()


def month_rows(con, st):
    return [dict(r) for r in con.execute("SELECT * FROM shift WHERE store_id=? AND date LIKE ?", (st, MONTH + "%"))]


# ---------------- O-1 monthly ----------------
def test_monthly_kpis(planned):
    k = planned["kpi"]
    assert k["status"] in ("OPTIMAL", "FEASIBLE")
    assert k["wall"] <= 60
    assert k["fill_rate"] >= 90.0, k


def test_monthly_requests_and_priorities(planned):
    con, st = planned["con"], planned["store"]
    rows = {(r["employee_id"], r["date"]): r for r in month_rows(con, st)}
    offs = con.execute("""SELECT r.employee_id, r.date FROM staff_request r JOIN employee e ON e.id=r.employee_id
                          WHERE e.home_store_id=? AND r.kind='off' AND r.date LIKE ?""", (st, MONTH + "%")).fetchall()
    assert offs
    for e, d in offs:
        assert rows[(e, d)]["start_min"] is None, (e, d)
        assert rows[(e, d)]["holiday_type_id"] is not None
    prio = {(r[0], r[1]): r[2] for r in con.execute("SELECT employee_id, pattern_id, symbol FROM emp_pattern_priority")}
    for r in rows.values():
        if r["pattern_id"] and r["source"] == "auto":
            assert prio.get((r["employee_id"], r["pattern_id"]), "") in ("◎", "○", "△"), r


def test_monthly_consecutive_interval_pairs_locked(planned):
    con, st = planned["con"], planned["store"]
    work = collections.defaultdict(dict)
    for r in con.execute("SELECT employee_id, date, start_min, end_min FROM shift WHERE date BETWEEN '2026-12-20' AND '2027-01-31' AND start_min IS NOT NULL"):
        work[r[0]][r[1]] = (r[2], r[3])
    emps = {r[0]: r[1] for r in con.execute("SELECT id, max_consecutive FROM employee WHERE home_store_id=?", (st,))}
    first = dt.date(2027, 1, 1)
    for e, mc in emps.items():
        streak, d = 0, dt.date(2026, 12, 20)
        while d <= dt.date(2027, 1, 31):
            streak = streak + 1 if d.isoformat() in work[e] else 0
            if d >= first:
                assert streak <= (mc or 5), (e, d, streak)
            d += dt.timedelta(days=1)
        for iso, (a, b) in work[e].items():
            nxt = (dt.date.fromisoformat(iso) + dt.timedelta(days=1)).isoformat()
            if iso >= MONTH and nxt in work[e] and nxt.startswith(MONTH):
                assert work[e][nxt][0] + 1440 - b >= 11 * 60, (e, iso)
    for a, b in con.execute("SELECT emp_a, emp_b FROM pair_rule WHERE store_id=? AND kind='ng'", (st,)):
        both = set(k for k in work[a] if k.startswith(MONTH)) & set(k for k in work[b] if k.startswith(MONTH))
        assert not both
    e, d = planned["lock"]
    r = con.execute("SELECT start_min, end_min, locked, source FROM shift WHERE employee_id=? AND date=?", (e, d)).fetchone()
    assert tuple(r) == (13 * 60 + 30, 18 * 60 + 15, 1, "manual")


def test_monthly_labor_rules_clean(planned):
    from rshift.engine import rules
    v = rules.check_store_month(planned["con"], planned["store"], MONTH)
    assert not [x for x in v if x["code"] in ("R01", "R02", "R03", "R05", "R06", "R07")], v[:5]


def test_monthly_http_button(client, con, password):
    """The シフト自動作成 button runs the engine and shows the result in the monthly grid (M-2 backend)."""
    from conftest import browser_login
    browser_login(client, "yoko01", password)
    r = client.post("/mgr/monthly/auto", data={"month": MONTH, "limit": "5"}, follow_redirects=True)
    assert r.status_code == 200 and "シフトを作成しました" in r.text
    assert con.execute("SELECT COUNT(*) FROM shift WHERE store_id=? AND date LIKE ? AND source='auto'", (store_id(con, "S002"), MONTH + "%")).fetchone()[0] > 100


# ---------------- O-2 / O-3 daily ----------------
@pytest.fixture(scope="module")
def daily_run(planned):
    from rshift.engine import daily
    k = daily.solve_day(planned["con"], planned["store"], DAY, time_limit=10)
    return k


def _asg(con, st, date):
    return [dict(r) for r in con.execute("""SELECT a.*, t.name AS task, t.is_register, t.cap, t.skill_id, t.skill_level FROM assignment a
                                            LEFT JOIN task t ON t.id=a.task_id WHERE a.store_id=? AND a.date=? ORDER BY a.employee_id, a.start_min""", (st, date))]


def test_daily_single_task_per_slot_and_inside_shift(planned, daily_run):
    con, st = planned["con"], planned["store"]
    assert daily_run["status"] in ("OPTIMAL", "FEASIBLE")
    shifts = {r[0]: (r[1], r[2]) for r in con.execute("SELECT employee_id, start_min, end_min FROM shift WHERE store_id=? AND date=? AND start_min IS NOT NULL", (st, DAY))}
    by = collections.defaultdict(list)
    for a in _asg(con, st, DAY):
        by[a["employee_id"]].append(a)
        s, e = shifts[a["employee_id"]]
        assert s <= a["start_min"] < a["end_min"] <= e
    for e, xs in by.items():
        for p, q in zip(xs, xs[1:]):
            assert p["end_min"] <= q["start_min"], (e, p, q)


def test_daily_skills_caps_priority(planned, daily_run):
    con, st = planned["con"], planned["store"]
    asg = _asg(con, st, DAY)
    skill = {(r[0], r[1]): r[2] for r in con.execute("SELECT employee_id, skill_id, level FROM emp_skill")}
    prio = {(r[0], r[1]): r[2] for r in con.execute("SELECT employee_id, task_id, symbol FROM emp_task_priority")}
    regs = con.execute("SELECT register_count FROM org_unit WHERE id=?", (st,)).fetchone()[0]
    per_slot = collections.Counter()
    for a in asg:
        if a["kind"] != "task":
            continue
        assert prio.get((a["employee_id"], a["task_id"]), "") in ("◎", "○", "△")
        if a["skill_id"]:
            assert skill.get((a["employee_id"], a["skill_id"]), 0) >= (a["skill_level"] or 1)
        for m in range(a["start_min"], a["end_min"], 15):
            per_slot[a["task_id"], m] += 1
    caps = {r[0]: (r[1] if r[1] is not None else (regs if r[2] else None)) for r in con.execute("SELECT id, cap, is_register FROM task WHERE store_id=?", (st,))}
    for (t, m), n in per_slot.items():
        if caps[t] is not None:
            assert n <= caps[t], (t, m, n)


def test_daily_register_rotation(planned, daily_run):
    con, st = planned["con"], planned["store"]
    runs = collections.defaultdict(list)
    for a in _asg(con, st, DAY):
        if a["kind"] == "task" and a["is_register"]:
            runs[a["employee_id"]].append((a["start_min"], a["end_min"]))
    assert runs
    for e, xs in runs.items():
        xs.sort()
        cur_s, cur_e = xs[0]
        for s, t in xs[1:] + [(None, None)]:
            if s is not None and s == cur_e:  # contiguous across lane changes still counts as one run
                cur_e = t
                continue
            assert cur_e - cur_s <= 60, (e, cur_s, cur_e)
            if s is not None:
                cur_s, cur_e = s, t


def test_daily_priority_under_shortage(planned):
    """Remove 40 % of the day's staff; the rank-1 task must keep a higher fill rate than the rank-3 task."""
    from rshift.domain import required_counts_for_date
    from rshift.engine import daily
    con, st = planned["con"], planned["store"]
    date = "2027-01-15"
    ids = [r[0] for r in con.execute("SELECT id FROM shift WHERE store_id=? AND date=? AND start_min IS NOT NULL ORDER BY id", (st, date))]
    for i in ids[::5] + ids[1::5]:
        con.execute("UPDATE shift SET start_min=NULL, end_min=NULL WHERE id=?", (i,))
    con.commit()
    k = daily.solve_day(con, st, date, time_limit=10)
    dept = con.execute("SELECT id FROM department WHERE store_id=? AND name='共通'", (st,)).fetchone()[0]
    fills = {}
    for tid, name, rank in con.execute("SELECT id, name, rank FROM task WHERE store_id=? AND name IN ('レジ','品出し')", (st,)).fetchall():
        need = required_counts_for_date(con, st, dept, dt.date.fromisoformat(date), tid)
        got = [0] * 120
        for a in con.execute("SELECT start_min, end_min FROM assignment WHERE store_id=? AND date=? AND task_id=?", (st, date, tid)):
            for m in range(a[0], a[1], 15):
                got[m // 15] += 1
        fills[name] = sum(min(n, g) for n, g in zip(need, got)) / max(1, sum(need))
    assert k["fill_rate"] < 100, "the scenario must actually be short-staffed"
    assert fills["レジ"] >= fills["品出し"], fills
    assert k["priority_fill"] >= k["fill_rate"]


def test_breaks(planned, daily_run):
    from rshift import timeutil as T
    from rshift.engine import daily
    con, st = planned["con"], planned["store"]
    shifts = {r[0]: (r[1], r[2], r[3]) for r in con.execute("SELECT employee_id, start_min, end_min, break_min FROM shift WHERE store_id=? AND date=? AND start_min IS NOT NULL", (st, DAY))}
    brk = {a["employee_id"]: a for a in _asg(con, st, DAY) if a["kind"] == "break"}
    for e, (s, t, bm) in shifts.items():
        need = T.required_break(t - s)
        assert bm == need, (e, s, t, bm)
        if need:
            assert brk[e]["end_min"] - brk[e]["start_min"] == need
    # placement: `middle` centres the break; `avoid_peak` keeps breaks out of peak slots more than `middle` does.
    # The seed's 売場 groups and set peak bands also move breaks (tested in test_industry), so clear them here.
    groups = con.execute("SELECT id, grp FROM employee WHERE grp IS NOT NULL").fetchall()
    bands = con.execute("SELECT store_id, start_min, end_min FROM peak_band").fetchall()
    gaps = con.execute("SELECT * FROM task_interval").fetchall()
    con.execute("UPDATE employee SET grp=NULL")
    con.execute("DELETE FROM peak_band")
    con.execute("DELETE FROM task_interval")

    def peak_slots(mode):
        con.execute("UPDATE org_unit SET break_mode=? WHERE id=?", (mode, st))
        con.commit()
        daily.solve_day(con, st, DAY, time_limit=8)
        rows = _asg(con, st, DAY)
        dept = con.execute("SELECT id FROM department WHERE store_id=? AND name='共通'", (st,)).fetchone()[0]
        from rshift.domain import required_counts_for_date
        tasks = [r[0] for r in con.execute("SELECT id FROM task WHERE store_id=?", (st,))]
        tot = [sum(required_counts_for_date(con, st, dept, dt.date.fromisoformat(DAY), t)[s] for t in tasks) for s in range(120)]
        nz = sorted(v for v in tot if v)
        peak = {s for s, v in enumerate(tot) if v >= nz[int(len(nz) * 0.75)]}
        in_peak = sum(1 for a in rows if a["kind"] == "break" for m in range(a["start_min"], a["end_min"], 15) if m // 15 in peak)
        offc = [abs((a["start_min"] + a["end_min"]) / 2 - (shifts[a["employee_id"]][0] + shifts[a["employee_id"]][1]) / 2) for a in rows if a["kind"] == "break"]
        return in_peak, sum(offc) / len(offc)
    mid_peak, mid_off = peak_slots("middle")
    av_peak, av_off = peak_slots("avoid_peak")
    con.execute("UPDATE org_unit SET break_mode='middle' WHERE id=?", (st,))
    con.executemany("UPDATE employee SET grp=? WHERE id=?", [(g, e) for e, g in groups])
    con.executemany("INSERT INTO peak_band VALUES (?,?,?)", bands)
    con.executemany("INSERT INTO task_interval VALUES (%s)" % ",".join("?" * len(gaps[0])), gaps) if gaps else None
    con.commit()
    # mechanism: `middle` costs least at the shift's midpoint and more with each slot away from it
    sh = {"start_min": 540, "end_min": 1080}
    opts = dict(daily.break_options(sh, 60, "middle", set()))
    best = min(opts, key=opts.get)
    assert best * 15 == 780 and opts[best] == 0  # 09:00-18:00 with a 60-min break: 13:00-14:00
    assert all(opts[s0] > opts[s1] for s0, s1 in zip(sorted(opts), sorted(opts)[1:]) if s1 <= best)
    # solver: breaks cost little next to a short slot, so on a tight roster they move for coverage
    # (24-70 min off centre over four runs); the contrast between modes holds, non-strict
    assert av_off >= mid_off, (av_off, mid_off)
    assert av_peak <= mid_peak, (av_peak, mid_peak)


# ---------------- O-4 easy setup ----------------
def test_easy_setup(con):
    from rshift.engine import easy_setup
    st = store_id(con)
    dept = con.execute("SELECT id FROM department WHERE store_id=? AND name='共通'", (st,)).fetchone()[0]
    con.execute("DELETE FROM required_row WHERE store_id=? AND task_id IS NULL", (st,))
    con.commit()
    res = easy_setup.run(con, st, dept, "2026-09-01", "2026-11-30")
    assert res["ok"]
    assert set(res["required_day_types"]) >= {"mon", "tue", "wed", "thu", "fri", "sat", "sun"}
    for dtp in res["required_day_types"]:
        assert con.execute("SELECT COUNT(*) FROM required_row WHERE store_id=? AND day_type=? AND task_id IS NULL", (st, dtp)).fetchone()[0] > 0
    assert res["patterns"] and all(p["share"] >= 5 for p in res["patterns"])
    from rshift import timeutil as T
    have = {(r[0], r[1]) for r in con.execute("SELECT start_min, end_min FROM shift_pattern WHERE store_id=?", (st,))}
    for p in res["patterns"]:
        assert (T.parse_hm(p["start"]), T.parse_hm(p["end"])) in have
    assert res["employees"] >= 15
    n = con.execute("SELECT COUNT(DISTINCT employee_id) FROM weekday_default w JOIN employee e ON e.id=w.employee_id WHERE e.home_store_id=?", (st,)).fetchone()[0]
    assert n >= 15
    run = con.execute("SELECT ref_from, ref_to, result FROM setup_run WHERE store_id=? ORDER BY id DESC", (st,)).fetchone()
    assert run[:2] == ("2026-09-01", "2026-11-30")
    import json
    titles = [c["title"] for c in json.loads(run[2])["checklist"]]
    assert titles == ["従業員の働き方に関する設定を登録しました。", "店舗のシフト作成に関連する設定を登録しました。"]


# ---------------- O-5 register forecast ----------------
def test_register_forecast(con):
    from rshift.engine import forecast
    st = store_id(con)
    d = dt.date(2026, 12, 11)
    plan = forecast.plan_registers(con, st, [d])
    thr, cap = plan["throughput"], plan["cap"]
    total_lanes = 0
    for h in plan["days"][0]["hours"]:
        if h["items"] > 0:
            assert h["lanes"] == max(1, min(cap, math.ceil(h["items"] / thr)))
        total_lanes += h["lanes"]
    rows = con.execute("SELECT COUNT(*) FROM required_date_row WHERE store_id=? AND date=?", (st, d.isoformat())).fetchone()[0]
    assert rows == total_lanes > 0
    mape = forecast.holdout_mape(con, st, dt.date(2026, 11, 23))
    assert mape is not None and 0 <= mape < 25
    assert forecast.lanes_for(0, thr, cap) == 0 and forecast.lanes_for(10 ** 9, thr, cap) == cap


# ---------------- O-7 diagnosis ----------------
def test_diagnosis(con):
    from rshift.engine import reports
    st = store_id(con)
    r = reports.diagnosis(con, st, "2026-11")
    assert set(r["components"]) == {"coverage", "surplus", "requests", "compliance", "fairness"}
    maxes = {"coverage": 40, "surplus": 20, "requests": 15, "compliance": 15, "fairness": 10}
    for k, v in r["components"].items():
        assert 0 <= v <= maxes[k]
    assert r["score"] == round(sum(r["components"].values()))
    assert r["sales"] > 0 and r["productivity"] == round(r["sales"] / r["person_hours"])


# ---------------- O-8 task-hours table ----------------
def test_task_hours_table(con):
    from rshift.domain import person_hours, required_counts_for_date
    from rshift.engine import daily, reports
    from rshift import timeutil as T
    st = store_id(con)
    day = "2026-11-20"
    daily.solve_day(con, st, day, time_limit=5)
    tbl = reports.task_hours_table(con, 1, 2026)
    assert tbl["months"][0] == "2026-04" and tbl["months"][-1] == "2027-03"
    dept = con.execute("SELECT id FROM department WHERE store_id=? AND name='共通'", (st,)).fetchone()[0]
    reg = con.execute("SELECT id FROM task WHERE store_id=? AND name='レジ'", (st,)).fetchone()[0]
    row = next(r for r in tbl["rows"] if r["store"] == "東京" and r["task"] == "レジ")
    i = tbl["months"].index("2026-11")
    hand_need = sum(person_hours(required_counts_for_date(con, st, dept, d, reg)) for d in T.month_days("2026-11"))
    assert abs(row["need"][i] - hand_need) < 0.01
    hand_asg = con.execute("SELECT COALESCE(SUM(end_min-start_min),0)/60.0 FROM assignment WHERE store_id=? AND task_id=? AND kind='task' AND date LIKE '2026-11%'", (st, reg)).fetchone()[0]
    assert abs(row["assigned"][i] - hand_asg) < 0.01 and hand_asg > 0
    assert abs(row["unassigned"][i] - max(0, hand_need - hand_asg)) < 0.01
    # org filter: the 関西 area holds only 大阪
    kansai = con.execute("SELECT id FROM org_unit WHERE code='A02'").fetchone()[0]
    assert {r["store"] for r in reports.task_hours_table(con, 1, 2026, kansai)["rows"]} == {"大阪"}


# ---------------- O-9 skill check ----------------
def test_skill_check(con):
    from rshift.domain import band, skill_check
    st = store_id(con)
    sc = skill_check(con, st, "2026-11")
    assert sc["rows"] and len(sc["days"]) == 30
    row = sc["rows"][0]
    reqs = con.execute("SELECT min_level, start_min, end_min, headcount FROM skill_requirement WHERE store_id=? AND skill_id=?", (st, row["skill_id"])).fetchall()
    day = row["days"][9]
    need = [0] * 120
    for lv, a, b, n in reqs:
        for m in range(a, b, 15):
            need[m // 15] += n
    have = [0] * 120
    q = """SELECT s.start_min, s.end_min FROM shift s JOIN emp_skill k ON k.employee_id=s.employee_id
           WHERE s.store_id=? AND s.date=? AND s.start_min IS NOT NULL AND k.skill_id=? AND k.level>=?"""
    for a, b in con.execute(q, (st, day["date"], row["skill_id"], min(r[0] for r in reqs))):
        for m in range(a, b, 15):
            have[m // 15] += 1
    assert day["need_ph"] == sum(need) / 4
    assert day["have_ph"] == sum(min(h, n) for h, n in zip(have, need)) / 4
    for h in day["hours"]:
        n = max(need[h["hour"] * 4:h["hour"] * 4 + 4])
        assert h["need"] == n and h["have"] == min(have[h["hour"] * 4:h["hour"] * 4 + 4])
    assert [band(x) for x in (None, 10, 60, 85, 95, 100, 130)] == ["none", "b0", "b1", "b2", "b3", "b4", "b4"]
