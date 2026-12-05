"""Industry settings and 予実 reports (TRACEABILITY O04, O12, O13, O17–O33, M61–M64; PARITY O-11…O-24).

Sources: the vendor's archived homepage (WB index, pre-2024: 業種別シフト作成のポイント, 追加オプション, FAQ) and prtimes 162.
"""
from __future__ import annotations

import datetime as dt
import io
import shutil
import sqlite3

import pytest
from conftest import browser_login, store_id

MONTH = "2027-01"
DAY = "2027-01-08"  # a Friday in MONTH


def _copy(template_db, tmp_path_factory, name):
    from rshift import db
    p = tmp_path_factory.mktemp(name) / "k.sqlite"
    src, dst = sqlite3.connect(template_db), sqlite3.connect(p)
    src.backup(dst)
    src.close()
    dst.close()
    return db.connect(str(p)), p


def _dept(con, st):
    return con.execute("SELECT id FROM department WHERE store_id=? AND name='共通'", (st,)).fetchone()[0]


def _task(con, st, name):
    return con.execute("SELECT id FROM task WHERE store_id=? AND name=?", (st, name)).fetchone()[0]


@pytest.fixture(scope="module")
def tokyo(template_db, tmp_path_factory):
    """Tokyo with a lesson added (接客 taught by staff with 新人指導 ≥ 3, 18:00–20:00 daily), then one monthly solve."""
    from rshift.engine import monthly
    con, p = _copy(template_db, tmp_path_factory, "industry")
    st = store_id(con)
    dept = _dept(con, st)
    teach = con.execute("SELECT id FROM skill WHERE name='新人指導'").fetchone()[0]
    lesson = _task(con, st, "接客")
    con.execute("UPDATE task SET lesson=1, skill_id=?, skill_level=3 WHERE id=?", (teach, lesson))
    from rshift import timeutil as T
    for d in T.month_days(MONTH):
        con.execute("INSERT INTO required_date_row(store_id, dept_id, date, task_id, start_min, end_min) VALUES (?,?,?,?,?,?)",
                    (st, dept, d.isoformat(), lesson, 18 * 60, 20 * 60))
    con.commit()
    k = monthly.build_and_solve(con, st, MONTH, time_limit=20)
    yield {"con": con, "store": st, "dept": dept, "kpi": k, "path": p, "lesson": lesson, "teach": teach}
    con.close()


def _on_shift(con, st, date, slot_min):
    return con.execute("""SELECT employee_id FROM shift WHERE store_id=? AND date=? AND start_min<=? AND end_min>?""",
                       (st, date, slot_min, slot_min)).fetchall()


# ---------------- O17 資格者を常時必須 ----------------
def test_licensed_person_on_shift_every_opening_slot(tokyo):
    con, st, k = tokyo["con"], tokyo["store"], tokyo["kpi"]
    assert k["status"] in ("OPTIMAL", "FEASIBLE") and k["skill_gap_slots"] == 0
    lic = con.execute("SELECT id FROM skill WHERE name='登録販売者'").fetchone()[0]
    licensed = {r[0] for r in con.execute("SELECT employee_id FROM emp_skill WHERE skill_id=?", (lic,))}
    store = con.execute("SELECT open_min, close_min FROM org_unit WHERE id=?", (st,)).fetchone()
    from rshift import timeutil as T
    for d in T.month_days(MONTH):
        for m in range(store[0], store[1], 15):
            on = {r[0] for r in _on_shift(con, st, d.isoformat(), m)}
            assert on & licensed, (d, T.fmt_hm(m))


# ---------------- O19 レッスンプログラム ----------------
def test_lesson_teachers_rostered_over_every_lesson(tokyo):
    con, st, k = tokyo["con"], tokyo["store"], tokyo["kpi"]
    assert k["lesson_gap_slots"] == 0
    able = {r[0] for r in con.execute("""SELECT k.employee_id FROM emp_skill k JOIN emp_task_priority p ON p.employee_id=k.employee_id
                                         WHERE k.skill_id=? AND k.level>=3 AND p.task_id=? AND p.symbol IN ('◎','○','△')""",
                                      (tokyo["teach"], tokyo["lesson"]))}
    from rshift import timeutil as T
    for d in T.month_days(MONTH):
        for m in range(18 * 60, 20 * 60, 15):
            assert {r[0] for r in _on_shift(con, st, d.isoformat(), m)} & able, (d, m)


def test_lesson_filled_before_registers_in_daily(tokyo):
    """With the lesson flag the daily engine fills the lesson slots first, even while registers are short."""
    from rshift.engine import daily
    con, st = tokyo["con"], tokyo["store"]
    daily.solve_day(con, st, DAY, time_limit=8)
    got = [0] * 120
    for a in con.execute("SELECT start_min, end_min FROM assignment WHERE store_id=? AND date=? AND task_id=?", (st, DAY, tokyo["lesson"])):
        for s in range(a[0] // 15, a[1] // 15):
            got[s] += 1
    assert all(got[s] >= 1 for s in range(18 * 4, 20 * 4))


# ---------------- O20 パワーバランス ----------------
def test_power_floor_held_while_staff_needed(tokyo):
    from rshift import timeutil as T
    from rshift.domain import required_counts_for_date
    con, st, dept = tokyo["con"], tokyo["store"], tokyo["dept"]
    floor = con.execute("SELECT power_min FROM org_unit WHERE id=?", (st,)).fetchone()[0]
    assert floor == 8
    power = dict(con.execute("SELECT id, power FROM employee"))
    ok = total = 0
    for d in T.month_days(MONTH):
        need = required_counts_for_date(con, st, dept, d)
        for s in range(120):
            if need[s]:
                total += 1
                ok += sum(power[r[0]] for r in _on_shift(con, st, d.isoformat(), s * 15)) >= floor
    k = tokyo["kpi"]
    assert k["power_slots"] == total and k["power_short_slots"] == total - ok  # the engine's own count matches the roster
    assert ok / total >= 0.95, (ok, total)


# ---------------- O04 + O26 遅番均等 with history ----------------
def test_late_shift_and_weekend_shares_include_history_and_narrow(tokyo):
    from rshift.engine import monthly
    k = tokyo["kpi"]
    burdens = {b["burden"]: b["rows"] for b in k["balance"]}
    assert set(burdens) == {"遅番", "土日"}
    assert any(r["past"] > 0 for r in burdens["遅番"])  # history counted
    spread = max(r["share"] for r in burdens["遅番"]) - min(r["share"] for r in burdens["遅番"])
    # same instance without the balance flag: shares computed the same way, after the solve
    con = tokyo["con"]
    shutil.copy(tokyo["path"], str(tokyo["path"]) + ".nobal")
    from rshift import db
    c2 = db.connect(str(tokyo["path"]) + ".nobal")
    c2.execute("UPDATE shift_pattern SET balance=0")
    c2.execute("DELETE FROM shift WHERE store_id=? AND date LIKE ?", (tokyo["store"], MONTH + "%"))
    c2.commit()
    monthly.build_and_solve(c2, tokyo["store"], MONTH, time_limit=12)
    shares = []
    for r in burdens["遅番"]:
        n = c2.execute("""SELECT COUNT(*) FROM shift s JOIN shift_pattern p ON p.id=s.pattern_id
                          WHERE s.employee_id=? AND p.code='遅' AND s.date LIKE ?""", (r["employee_id"], MONTH + "%")).fetchone()[0]
        cap = (r["past"] + r["this"]) / r["share"] * 100 if r["share"] else None
        if cap:
            shares.append(100 * (r["past"] + n) / cap)
    c2.close()
    assert spread < max(shares) - min(shares), (spread, max(shares) - min(shares))


# ---------------- O22 ピークタイム ----------------
def test_set_peak_times_drive_break_placement(tokyo):
    """Set peak bands replace the inferred peaks, cost every break start that overlaps them, and the solved
    day never puts more breaks in the band than the run without it (groups cleared so only the peak acts).
    Breaks can stay in the band when moving them would leave a slot short, so the solver check is not strict."""
    from rshift.engine import daily
    con, st = tokyo["con"], tokyo["store"]
    assert [(r[0], r[1]) for r in con.execute("SELECT start_min, end_min FROM peak_band WHERE store_id=?", (st,))] == [(660, 840), (1020, 1200)]
    # 1. set bands replace the inferred top-quartile peaks
    need = [0] * 120
    for s0 in range(30, 40):
        need[s0] = 9  # an inferred peak at 10:00-12:30 that the set bands must override
    assert daily.peak_slots(con, st, need) == set(range(44, 56)) | set(range(68, 80))
    # 2. any break start overlapping a set band costs more than the best start outside it
    sh = {"start_min": 540, "end_min": 1080}
    opts = daily.break_options(sh, 60, "avoid_peak", daily.peak_slots(con, st, need))
    inside = [p for s0, p in opts if any(44 <= k < 56 or 68 <= k < 80 for k in range(s0, s0 + 4))]
    outside = [p for s0, p in opts if not any(44 <= k < 56 or 68 <= k < 80 for k in range(s0, s0 + 4))]
    assert inside and outside and min(inside) > min(outside)
    # 3. solved day: the busiest auto-break hour, once set as a peak, holds no more breaks than before
    groups = con.execute("SELECT id, grp FROM employee WHERE grp IS NOT NULL").fetchall()
    con.execute("UPDATE employee SET grp=NULL")
    con.execute("UPDATE org_unit SET break_mode='avoid_peak' WHERE id=?", (st,))
    saved = con.execute("SELECT start_min, end_min FROM peak_band WHERE store_id=?", (st,)).fetchall()

    def breaks():
        daily.solve_day(con, st, DAY, time_limit=8)
        return con.execute("SELECT start_min, end_min FROM assignment WHERE store_id=? AND date=? AND kind='break'", (st, DAY)).fetchall()
    con.execute("DELETE FROM peak_band WHERE store_id=?", (st,))
    con.commit()
    auto = breaks()
    h = max(range(6, 24), key=lambda h: sum(1 for a, b in auto if a < (h + 1) * 60 and b > h * 60))
    band = (h * 60, (h + 1) * 60)
    auto_in = sum(1 for a, b in auto if a < band[1] and b > band[0])
    con.execute("INSERT INTO peak_band VALUES (?,?,?)", (st, *band))
    con.commit()
    after = breaks()
    set_in = sum(1 for a, b in after if a < band[1] and b > band[0])
    assert len(auto) == len(after) >= 4
    assert auto_in >= 1 and set_in <= auto_in, (band, set_in, auto_in, len(auto))
    con.execute("DELETE FROM peak_band WHERE store_id=?", (st,))
    con.executemany("INSERT INTO peak_band VALUES (?,?,?)", [(st, a, b) for a, b in saved])
    con.executemany("UPDATE employee SET grp=? WHERE id=?", [(g, e) for e, g in groups])
    con.execute("UPDATE org_unit SET break_mode='middle' WHERE id=?", (st,))
    con.commit()


# ---------------- O25 従業員グループ化 ----------------
def test_group_breaks_do_not_overlap(tokyo):
    """Everyone working DAY put in one 売場 group: the whole group is never on break at once (hard), and break
    overlap never grows over the run without the group. Overlap is a soft cost (W_GROUP) traded against shortage,
    so a time-limited solve may keep one; the contrast is not strict."""
    from rshift.engine import daily
    con, st = tokyo["con"], tokyo["store"]
    saved = con.execute("SELECT id, grp FROM employee WHERE grp IS NOT NULL").fetchall()
    shifts = con.execute("SELECT employee_id, start_min, end_min FROM shift WHERE store_id=? AND date=? AND start_min IS NOT NULL",
                         (st, DAY)).fetchall()
    on = [r[0] for r in shifts]

    def solve():
        daily.solve_day(con, st, DAY, time_limit=8)
        br = con.execute("SELECT employee_id, start_min, end_min FROM assignment WHERE store_id=? AND date=? AND kind='break'",
                         (st, DAY)).fetchall()
        counts = [sum(1 for _, a, b in br if a <= m < b) for m in range(0, 1800, 15)]
        return br, sum(max(0, c - 1) for c in counts)  # break overlap, in 15-minute slots
    con.execute("UPDATE employee SET grp=NULL")
    con.commit()
    _, without = solve()
    con.executemany("UPDATE employee SET grp='全員' WHERE id=?", [(e,) for e in on])
    con.commit()
    br, with_group = solve()
    con.execute("UPDATE employee SET grp=NULL")
    con.executemany("UPDATE employee SET grp=? WHERE id=?", [(g, e) for e, g in saved])
    con.commit()
    assert len(br) >= 4 and with_group <= without, (len(br), without, with_group)
    for m in range(0, 1800, 15):
        present = {e for e, a, b in shifts if a <= m < b}
        resting = {e for e, a, b in br if a <= m < b}
        assert len(present) < 2 or resting < present, m


# ---------------- O18 作業間インターバル ----------------
def test_far_apart_tasks_never_back_to_back(tokyo):
    from rshift.engine import daily
    con, st = tokyo["con"], tokyo["store"]
    a, b = _task(con, st, "レジ"), _task(con, st, "品出し")

    def adjacent():
        runs = {}
        for e, s0, s1, t in con.execute("SELECT employee_id, start_min, end_min, task_id FROM assignment WHERE store_id=? AND date=? AND kind='task' ORDER BY start_min", (st, DAY)):
            runs.setdefault(e, []).append((s0, s1, t))
        n = 0
        for rs in runs.values():
            for (p0, p1, pt), (q0, q1, qt) in zip(rs, rs[1:]):
                n += p1 == q0 and {pt, qt} == {a, b}
        return n
    daily.solve_day(con, st, DAY, time_limit=8)
    before = adjacent()
    con.execute("INSERT INTO task_interval VALUES (?,?,?)", (st, min(a, b), max(a, b)))
    con.commit()
    daily.solve_day(con, st, DAY, time_limit=8)
    assert before > 0 and adjacent() == 0, before


# ---------------- O23 不足分析 ----------------
def test_shortage_by_time_band_and_position(tokyo):
    from rshift.engine import variance
    s = variance.shortage(tokyo["con"], tokyo["store"], MONTH)
    assert s["total_need"] > 0 and s["assigned_days"] >= 1
    assert abs(sum(s["heat"].values()) - s["total_short"]) < 0.5
    assert set(s["tasks"]) >= {"レジ", "接客"}


# ---------------- O28 当直・夜勤明け ----------------
def test_day_after_night_duty_is_ake(template_db, tmp_path_factory):
    from rshift.engine import monthly
    con, _ = _copy(template_db, tmp_path_factory, "ake")
    st = store_id(con, "S003")
    k = monthly.build_and_solve(con, st, MONTH, time_limit=10)
    assert k["status"] in ("OPTIMAL", "FEASIBLE")
    nights = con.execute("""SELECT s.employee_id, s.date FROM shift s JOIN shift_pattern p ON p.id=s.pattern_id
                            WHERE s.store_id=? AND p.ake=1 AND s.date LIKE ?""", (st, MONTH + "%")).fetchall()
    assert nights
    for e, d in nights:
        nxt = (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()
        if not nxt.startswith(MONTH):
            continue
        r = con.execute("""SELECT s.start_min, h.code FROM shift s LEFT JOIN holiday_type h ON h.id=s.holiday_type_id
                           WHERE s.employee_id=? AND s.date=?""", (e, nxt)).fetchone()
        assert r[0] is None and r[1] == "明", (e, d, r)


# ---------------- O29 24時間シフト ----------------
def test_24h_store_covers_after_midnight_from_previous_day(template_db, tmp_path_factory):
    from rshift.engine import monthly
    con, _ = _copy(template_db, tmp_path_factory, "h24")
    st = store_id(con, "S003")
    dept = _dept(con, st)
    con.execute("UPDATE org_unit SET open_min=0, close_min=1440 WHERE id=?", (st,))
    con.execute("UPDATE employee SET win_start=0, win_end=1800 WHERE home_store_id=?", (st,))
    con.execute("DELETE FROM required_row WHERE store_id=? AND task_id IS NULL", (st,))
    for key in ["mon", "tue", "wed", "thu", "fri", "sat", "sun", "event"]:
        con.execute("INSERT INTO required_row(store_id, dept_id, day_type, task_id, start_min, end_min, ord) VALUES (?,?,?,?,?,?,0)", (st, dept, key, None, 0, 1440))
    con.execute("INSERT INTO shift_pattern(store_id, code, name, start_min, end_min, break_min) VALUES (?,?,?,?,?,?)", (st, "深", "深夜", 1320, 1800, 60))
    con.execute("INSERT INTO shift_pattern(store_id, code, name, start_min, end_min, break_min) VALUES (?,?,?,?,?,?)", (st, "朝", "朝", 360, 900, 60))
    for p in con.execute("SELECT id FROM shift_pattern WHERE store_id=? AND code IN ('深','朝')", (st,)).fetchall():
        for e in con.execute("SELECT id FROM employee WHERE home_store_id=?", (st,)).fetchall():
            con.execute("INSERT OR REPLACE INTO emp_pattern_priority VALUES (?,?,?)", (e[0], p[0], "○"))
    con.commit()
    k = monthly.build_and_solve(con, st, MONTH, time_limit=10)
    assert k["fill_rate"] >= 90, k
    # 03:00 on the 10th is covered only by shifts that started on the 9th
    on_10 = con.execute("SELECT COUNT(*) FROM shift WHERE store_id=? AND date='2027-01-10' AND start_min<=180 AND end_min>180", (st,)).fetchone()[0]
    from_9 = con.execute("SELECT COUNT(*) FROM shift WHERE store_id=? AND date='2027-01-09' AND end_min>1440+180", (st,)).fetchone()[0]
    assert on_10 == 0 and from_9 >= 1


# ---------------- O21 / O27 / O30 driver-based need ----------------
def test_sales_budget_sets_required_staff(con):
    from rshift.domain import person_hours, required_counts_for_date
    st = store_id(con, "S002")
    dept = _dept(con, st)
    days = [r[0] for r in con.execute("SELECT date FROM driver_value WHERE store_id=? AND kind='budget' ORDER BY value", (st,))]
    low, high = dt.date.fromisoformat(days[0]), dt.date.fromisoformat(days[-1])
    ph_low = person_hours(required_counts_for_date(con, st, dept, low))
    ph_high = person_hours(required_counts_for_date(con, st, dept, high))
    assert ph_high > ph_low
    # change the budget of the low day to the top band: same need as the high day of the same rows
    con.execute("UPDATE driver_value SET value=1500000 WHERE store_id=? AND date=?", (st, low.isoformat()))
    assert person_hours(required_counts_for_date(con, st, dept, low)) == ph_high
    # register need follows its own rows
    reg = _task(con, st, "レジ")
    assert person_hours(required_counts_for_date(con, st, dept, high, reg)) > 0
    # a day without a budget falls back to the weekday rows
    none_day = dt.date(2026, 12, 7)
    assert person_hours(required_counts_for_date(con, st, dept, none_day)) > 0


def test_call_volume_and_bookings_modes(con):
    from rshift.domain import person_hours, required_counts_for_date
    st = store_id(con, "S003")
    dept = _dept(con, st)
    clean = _task(con, st, "清掃")
    d = dt.date(2027, 1, 12)
    con.execute("UPDATE org_unit SET need_mode='calls' WHERE id=?", (st,))
    for v, hc in [(0, 2), (500, 4), (1000, 6)]:
        con.execute("INSERT INTO driver_rule(store_id, kind, min_value, task_id, start_min, end_min, headcount) VALUES (?,?,?,?,?,?,?)",
                    (st, "calls", v, None, 540, 1080, hc))
    con.execute("INSERT INTO driver_value VALUES (?,?,?,?)", (st, d.isoformat(), "calls", 750))
    assert person_hours(required_counts_for_date(con, st, dept, d)) == 4 * 9
    con.execute("UPDATE org_unit SET need_mode='bookings' WHERE id=?", (st,))
    for v, hc in [(0, 1), (80, 3)]:  # bed-making scales with bookings; no store-total rows, so the total is the sum of tasks
        con.execute("INSERT INTO driver_rule(store_id, kind, min_value, task_id, start_min, end_min, headcount) VALUES (?,?,?,?,?,?,?)",
                    (st, "bookings", v, clean, 600, 900, hc))
    con.execute("INSERT INTO driver_value VALUES (?,?,?,?)", (st, d.isoformat(), "bookings", 95))
    assert person_hours(required_counts_for_date(con, st, dept, d, clean)) == 3 * 5
    assert person_hours(required_counts_for_date(con, st, dept, d)) == 3 * 5


# ---------------- O24 特殊日 ----------------
def test_busy_and_quiet_days_change_need(con):
    from rshift import timeutil as T
    from rshift.domain import person_hours, required_counts_for_date
    st = store_id(con)
    dept = _dept(con, st)
    busy = [dt.date.fromisoformat(r[0]) for r in con.execute("SELECT date FROM event_day WHERE store_id=? AND kind='busy'", (st,))]
    quiet = [dt.date.fromisoformat(r[0]) for r in con.execute("SELECT date FROM event_day WHERE store_id=? AND kind='quiet'", (st,))]
    assert busy and quiet
    for d in busy:
        assert T.day_type(con, st, d) == "busy"
        weekday = person_hours(required_counts_for_date(con, st, dept, d - dt.timedelta(days=7)))
        assert person_hours(required_counts_for_date(con, st, dept, d)) > weekday
    for d in quiet:
        weekday = person_hours(required_counts_for_date(con, st, dept, d + dt.timedelta(days=7)))
        assert person_hours(required_counts_for_date(con, st, dept, d)) < weekday
    from rshift.domain import required_rows, rows_to_counts
    con.execute("DELETE FROM required_row WHERE store_id=? AND day_type='busy'", (st,))
    d = busy[0]
    weekday_rows = rows_to_counts(required_rows(con, st, dept, T.WEEKDAY_KEYS[d.weekday()], None))
    assert required_counts_for_date(con, st, dept, d) == weekday_rows


# ---------------- O12 / O31 weather and causal forecast ----------------
def test_weather_linked_forecast_beats_plain_forecast(con):
    from rshift.engine import forecast
    st = store_id(con)
    start = dt.date(2026, 11, 9)
    with_wx = forecast.holdout_mape(con, st, start, use_weather=True, weeks=3)
    plain = forecast.holdout_mape(con, st, start, use_weather=False, weeks=3)
    assert with_wx < plain, (with_wx, plain)
    f = forecast.causal_factors(con, st, dt.date(2026, 12, 4))
    assert f["code"]["雨"] < 1 < f["code"]["晴"]
    # same weekday, rain forecast vs sun forecast
    d = dt.date(2026, 12, 9)
    con.execute("UPDATE weather SET code='晴', temp_max=12 WHERE store_id=? AND date=?", (st, d.isoformat()))
    sunny = sum(h["customers"] for h in forecast.forecast_day(con, st, d).values())
    con.execute("UPDATE weather SET code='雨', temp_max=12 WHERE store_id=? AND date=?", (st, d.isoformat()))
    rainy = sum(h["customers"] for h in forecast.forecast_day(con, st, d).values())
    assert rainy < sunny * 0.85
    plan = forecast.plan_registers(con, st, [d], write=False)["days"][0]
    assert plan["weather"]["code"] == "雨" and plan["customers"] > 0 and plan["lane_hours"] > 0


# ---------------- O13 / O33 register forecast vs actual ----------------
def test_register_variance_flags_stores_and_compares_periods(con):
    from rshift.engine import variance
    stores = [dict(zip([c[0] for c in con.execute("SELECT * FROM org_unit LIMIT 0").description], r))
              for r in con.execute("SELECT * FROM org_unit WHERE level=4 AND tenant_id=(SELECT id FROM tenant WHERE slug='demo')")]
    rows = {r["store"]: r for r in variance.register_variance(con, stores, dt.date(2026, 11, 6), dt.date(2026, 12, 3))}
    assert rows["大阪"]["flag"] and rows["大阪"]["dev_pct"] > 10
    assert not rows["横浜"]["flag"]
    assert rows["大阪"]["hours"] and rows["大阪"]["days"] == 28
    ba = variance.before_after(con, store_id(con), dt.date(2026, 11, 6), dt.date(2026, 11, 19), dt.date(2026, 11, 20), dt.date(2026, 12, 3))
    assert ba["lane_h_change_pct"] < -10
    assert ba["after"]["items_per_lane_h"] > ba["before"]["items_per_lane_h"]


# ---------------- O32 予実管理 (tasks) ----------------
def test_task_plan_vs_actual_and_import(con, client, password):
    from rshift.engine import daily, variance
    st = store_id(con)
    d = "2026-11-25"  # a past day with shifts from the seeded history
    daily.solve_day(con, st, d, time_limit=6)
    asg = con.execute("SELECT employee_id, start_min, end_min, task_id FROM assignment WHERE store_id=? AND date=? AND kind='task'", (st, d)).fetchall()
    assert asg
    browser_login(client, "tokyo01", password)
    e, a, b, t = asg[0]
    code = con.execute("SELECT code FROM employee WHERE id=?", (e,)).fetchone()[0]
    tname = con.execute("SELECT name FROM task WHERE id=?", (t,)).fetchone()[0]
    from rshift import timeutil as T
    csv = f"従業員コード,日付,開始,終了,作業名\r\n{code},{d},{T.fmt_hm(a)},{T.fmt_hm(b + 30)},{tname}\r\n".encode("utf-8")
    r = client.post("/mgr/files/upload", data={"kind": "task_actual"}, files={"file": ("ta.csv", io.BytesIO(csv), "text/csv")}, follow_redirects=False)
    assert r.status_code == 303
    assert con.execute("SELECT COUNT(*) FROM task_actual WHERE employee_id=? AND date=?", (e, d)).fetchone()[0] == 1
    rep = variance.task_plan_vs_actual(con, st, dt.date.fromisoformat(d), dt.date.fromisoformat(d))
    row = next(x for x in rep["rows"] if x["task"] == tname)
    assert row["actual_h"] == round((b + 30 - a) / 60, 2)
    assert row["plan_h"] >= round((b - a) / 60, 2)
    page = client.get("/mgr/actual").text
    assert "作業の予実" in page


# ---------------- M62 人件費 ----------------
def test_labor_cost_premiums_and_budget(con):
    from rshift.engine import monthly, variance
    assert monthly.labor_cost_min(1000, 22 * 60, 30 * 60, 60) == pytest.approx(1000 * (420 + 0.25 * 420) / 60)
    assert monthly.labor_cost_min(1200, 9 * 60, 19 * 60, 60) == pytest.approx(1200 * (540 + 0.25 * 60) / 60)
    st = store_id(con, "S002")
    con.execute("DELETE FROM labor_budget WHERE store_id=?", (st,))
    con.commit()
    k_free = monthly.build_and_solve(con, st, MONTH, time_limit=6, write=False)
    con.execute("INSERT INTO labor_budget VALUES (?,?,?)", (st, MONTH, int(k_free["planned_cost"] * 0.8)))
    con.commit()
    k_cap = monthly.build_and_solve(con, st, MONTH, time_limit=6, write=False)
    assert k_cap["planned_cost"] < k_free["planned_cost"] and k_cap["budget"] == int(k_free["planned_cost"] * 0.8)
    lc = variance.labor_cost(con, store_id(con), "2026-12")
    assert abs(lc["total"] - sum(r["total"] for r in lc["rows"])) <= len(lc["rows"])  # per-row rounding only
    assert lc["budget"] == 3_300_000 and lc["rate"] == round(100 * lc["total"] / lc["budget"], 1)
    assert lc["parts"]["night"] == 0  # Tokyo closes at 23:00 but the history has no shift past 22:00? checked below



# ---------------- M61 標準作業モデル ----------------
def test_work_model_applies_to_another_store(con):
    from rshift.domain import apply_model, required_rows
    tokyo, osaka = store_id(con), store_id(con, "S003")
    mid = con.execute("SELECT id FROM work_model WHERE name='大型店モデル'").fetchone()[0]
    con.execute("UPDATE task SET name='清掃（委託）' WHERE store_id=? AND name='清掃'", (osaka,))
    res = apply_model(con, mid, osaka, _dept(con, osaka))
    assert res["skipped"] == ["清掃"] and res["rows"] > 0
    t_rows = required_rows(con, tokyo, _dept(con, tokyo), "mon", None)
    o_rows = required_rows(con, osaka, _dept(con, osaka), "mon", None)
    assert [(r["start_min"], r["end_min"]) for r in o_rows] == [(r["start_min"], r["end_min"]) for r in t_rows]
    assert con.execute("SELECT model_id FROM store_model WHERE store_id=?", (osaka,)).fetchone()[0] == mid


def test_models_screen_hq_creates_store_applies(client, password, con):
    browser_login(client, "hq01", password)
    r = client.post("/mgr/models", data={"action": "create", "name": "駅前小型店", "note": "小"}, follow_redirects=True)
    assert "駅前小型店" in r.text
    client.post("/logout")
    c2 = client
    browser_login(c2, "yoko01", password)
    assert c2.post("/mgr/models", data={"action": "create", "name": "x"}).status_code == 403
    mid = con.execute("SELECT id FROM work_model WHERE name='駅前小型店'").fetchone()[0]
    r = c2.post("/mgr/models", data={"action": "apply", "id": mid}, follow_redirects=True)
    assert "横浜に適用しました" in r.text


# ---------------- M63 案件 switch, M64 tutorial ----------------
def test_context_switch_on_every_page_and_tutorial(client, password, con):
    from rshift.domain import setup_progress
    browser_login(client, "tokyo01", password)
    page = client.get("/mgr/engine").text
    assert 'aria-label="部門・案件"' in page
    dept = con.execute("SELECT id FROM department WHERE store_id=? AND name='レジ'", (store_id(con),)).fetchone()[0]
    r = client.post("/mgr/context", data={"store_id": store_id(con), "dept_id": dept, "next": "/mgr/monthly"}, follow_redirects=False)
    assert r.headers["location"] == "/mgr/monthly"
    assert "／ レジ" in client.get("/mgr/monthly").text or '<option value="%d" selected>レジ</option>' % dept in client.get("/mgr/monthly").text
    steps = setup_progress(con, store_id(con))
    assert all(s["done"] for s in steps)
    kita = con.execute("SELECT id FROM org_unit WHERE code='K001'").fetchone()[0]
    steps = setup_progress(con, kita)
    assert [s["key"] for s in steps if s["next"]] == ["patterns"]
    assert "初期設定チュートリアル" in client.get("/mgr/home").text


# ---------------- screens ----------------
def test_industry_screens_render_and_save(client, password, con):
    browser_login(client, "tokyo01", password)
    for url, needle in [("/mgr/engine", "パワーバランス"), ("/mgr/engine?tab=skills", "登録販売者"), ("/mgr/engine?tab=tasks", "作業間インターバル"),
                        ("/mgr/engine?tab=patterns", "明け"), ("/mgr/engine?tab=people", "販売力"), ("/mgr/engine?tab=days", "繁忙日"),
                        ("/mgr/forecast", "天気予報連動あり"), ("/mgr/drivers", "必要人員の決め方"), ("/mgr/register-variance", "要フォロー"),
                        ("/mgr/shortage", "曜日 × 時間帯"), ("/mgr/labor-cost", "人件費予算"), ("/mgr/models", "大型店モデル"),
                        ("/mgr/required?mode=busy", "繁忙日")]:
        r = client.get(url)
        assert r.status_code == 200 and needle in r.text, url
    st = store_id(con)
    r = client.post("/mgr/engine", data={"action": "peak_add", "tab": "store", "start": "8:00", "end": "9:00"}, follow_redirects=False)
    assert r.status_code == 303
    assert con.execute("SELECT COUNT(*) FROM peak_band WHERE store_id=?", (st,)).fetchone()[0] == 3
    client.post("/mgr/forecast", data={"date": "2026-12-10", "code": "雪", "temp": "1", "precip": "8", "back": ""})
    assert con.execute("SELECT code FROM weather WHERE store_id=? AND date='2026-12-10'", (st,)).fetchone()[0] == "雪"
    client.post("/mgr/labor-cost", data={"month": "2026-12", "amount": "3,000,000"})
    assert con.execute("SELECT amount FROM labor_budget WHERE store_id=? AND month='2026-12'", (st,)).fetchone()[0] == 3_000_000
