"""Plane O — labor rules R01–R08 on a crafted fixture, and the HQ rollup (PARITY O-6)."""
from __future__ import annotations

import datetime as dt

from conftest import store_id

MONTH = "2027-02"


def put(con, st, e, date, a=None, b=None, brk=0):
    con.execute("""INSERT OR REPLACE INTO shift(store_id, employee_id, date, start_min, end_min, break_min, holiday_type_id)
                   VALUES (?,?,?,?,?,?,?)""", (st, e, date, a, b, brk, None if a is not None else 1))


def fixture(con):
    st = store_id(con)
    emps = [r[0] for r in con.execute("SELECT id FROM employee WHERE home_store_id=? ORDER BY code LIMIT 8", (st,))]
    con.execute("DELETE FROM shift WHERE date LIKE ? OR date LIKE '2027-01-%'", (MONTH + "%",))
    e1, e2, e3, e4, e5, e6, e7, e8 = emps
    put(con, st, e1, "2027-02-02", 540, 1140, 60)                 # R01: 9h of work
    con.execute("UPDATE employee SET max_consecutive=6 WHERE id=?", (e2,))
    for d in range(1, 7):                                          # R02: 6 × 7h = 42h in the week of 2/1 (each day ≤ 8h)
        put(con, st, e2, f"2027-02-0{d}", 540, 1020, 60)
    con.execute("UPDATE employee SET max_consecutive=5 WHERE id=?", (e3,))
    for d in range(8, 14):                                         # R03: 6 days in a row (limit 5), 4h each
        put(con, st, e3, f"2027-02-{d:02d}", 540, 780, 0)
    con.execute("UPDATE employee SET max_consecutive=31 WHERE id=?", (e4,))   # isolate R04 from R03
    for d in range(1, 29):                                         # R04: 26 of 28 days worked, 3h each
        if d not in (10, 20):
            put(con, st, e4, f"2027-02-{d:02d}", 600, 780, 0)
    put(con, st, e5, "2027-02-03", 840, 1380, 60)                  # R05: 23:00 → 07:00 next day = 8h rest
    put(con, st, e5, "2027-02-04", 420, 720, 0)
    con.execute("UPDATE employee SET birthdate='2010-06-01' WHERE id=?", (e6,))
    put(con, st, e6, "2027-02-05", 1020, 1350, 45)                 # R06: minor until 22:30
    con.execute("UPDATE employee SET max_hours=20 WHERE id=?", (e7,))
    for d in (2, 9, 16, 23):                                       # R07: 4 × 6h = 24h > 20h cap
        put(con, st, e7, f"2027-02-{d:02d}", 540, 900, 0)
    put(con, st, e8, "2027-02-06", 540, 960, 0)                    # R08: 7h span with no break
    con.commit()
    return st, emps


def test_each_rule_detected(con):
    from kumishift.engine import rules
    st, (e1, e2, e3, e4, e5, e6, e7, e8) = fixture(con)
    v = rules.check_store_month(con, st, MONTH)
    got = {(x["code"], x["employee_id"]) for x in v}
    want = {("R01", e1), ("R02", e2), ("R03", e3), ("R04", e4), ("R05", e5), ("R06", e6), ("R07", e7), ("R08", e8)}
    assert want <= got, want - got
    # nothing else fires: every violation belongs to the employee crafted for it
    assert got == want, got - want
    r05 = next(x for x in v if x["code"] == "R05")
    assert r05["date"] == "2027-02-04"
    assert next(x for x in v if x["code"] == "R07")["date"] is None   # monthly rule


def test_rule_toggle_and_param(con):
    from kumishift.engine import rules
    st, (e1, *_rest) = fixture(con)
    con.execute("UPDATE labor_rule SET enabled=0 WHERE tenant_id=1 AND code='R08'")
    con.execute("UPDATE labor_rule SET param=600 WHERE tenant_id=1 AND code='R01'")   # 10h daily cap
    codes = {x["code"] for x in rules.check_store_month(con, st, MONTH)}
    assert "R08" not in codes and "R01" not in codes


def test_rollup(con):
    from kumishift.engine import rules
    st, _ = fixture(con)
    roll = {r["store"]: r for r in rules.rollup(con, 1, MONTH)}
    assert set(roll) == {"東京", "横浜", "大阪"}
    assert roll["東京"]["total"] == sum(roll["東京"]["by_code"].values()) >= 8
    assert all(roll["東京"]["by_code"].get(f"R0{k}") for k in range(1, 9))
    assert roll["横浜"]["total"] == 0


def test_rules_page(client, con, password):
    from conftest import browser_login
    fixture(con)
    browser_login(client, "hq01", password)
    page = client.get(f"/mgr/rules?month={MONTH}").text
    assert "労基ルール遵守状況" in page and "勤務間インターバルが11時間未満です" in page
