"""Plane D — domain model (PARITY D-1, D-2, D-3, D-7)."""
from __future__ import annotations

import datetime as dt

from conftest import store_id


def _unit(con, code):
    return con.execute("SELECT id FROM org_unit WHERE code=?", (code,)).fetchone()[0]


# D-1
def test_kenmu_level(con):
    from kumishift.domain import kenmu_level, recompute_kenmu
    tokyo, yoko, osaka = store_id(con, "S001"), store_id(con, "S002"), store_id(con, "S003")
    assert kenmu_level(con, tokyo, tokyo) == 0
    assert kenmu_level(con, tokyo, yoko) == 2    # 東京 / 神奈川 share the 関東 area
    assert kenmu_level(con, tokyo, osaka) == 4   # different blocks
    # a store in the same subarea as 東京 → level 1
    sub = con.execute("SELECT parent_id FROM org_unit WHERE id=?", (tokyo,)).fetchone()[0]
    con.execute("INSERT INTO org_unit(tenant_id, level, parent_id, code, name) VALUES (1, 4, ?, 'S009', '新宿')", (sub,))
    assert kenmu_level(con, tokyo, _unit(con, "S009")) == 1
    # recompute updates only rows whose stored value differs
    assert recompute_kenmu(con, 1) == 0
    rows = con.execute("SELECT employee_id, store_id, kenmu_level FROM concurrent_store").fetchall()
    assert rows, "seed has 兼任 rows"
    e, s, lvl = rows[0]
    con.execute("UPDATE concurrent_store SET kenmu_level=99 WHERE employee_id=? AND store_id=?", (e, s))
    assert recompute_kenmu(con, 1) == 1
    assert con.execute("SELECT kenmu_level FROM concurrent_store WHERE employee_id=? AND store_id=?", (e, s)).fetchone()[0] == lvl
    # an org move changes the level: move 神奈川's area under the other block → cross-block
    yoko_area = con.execute("SELECT parent_id FROM org_unit WHERE id=(SELECT parent_id FROM org_unit WHERE id=?)", (yoko,)).fetchone()[0]
    west_block = con.execute("SELECT parent_id FROM org_unit WHERE id=(SELECT parent_id FROM org_unit WHERE id=(SELECT parent_id FROM org_unit WHERE id=?))", (osaka,)).fetchone()[0]
    yoko_sub = con.execute("SELECT parent_id FROM org_unit WHERE id=?", (yoko,)).fetchone()[0]
    con.execute("INSERT INTO org_unit(tenant_id, level, parent_id, code, name) VALUES (1, 2, ?, 'A9', '西日本2')", (west_block,))
    con.execute("UPDATE org_unit SET parent_id=? WHERE id=?", (_unit(con, "A9"), yoko_sub))
    assert kenmu_level(con, tokyo, yoko) == 4 and yoko_area


# D-2
def test_required_rows(con):
    from kumishift.domain import counts_to_rows, person_hours, rows_to_counts
    rows = [{"start_min": 540, "end_min": 1080}, {"start_min": 600, "end_min": 780}, {"start_min": 660, "end_min": 720}]
    c = rows_to_counts(rows)
    assert c[540 // 15] == 1 and c[600 // 15] == 2 and c[660 // 15] == 3 and c[720 // 15] == 2 and c[780 // 15] == 1 and c[1080 // 15] == 0
    assert person_hours(c) == 9 + 3 + 1  # 人時計 = Σ slots × 0.25
    # greedy stacking round-trips
    back = counts_to_rows(c)
    assert rows_to_counts([{"start_min": a, "end_min": b} for a, b in back]) == c
    assert len(back) == 3


# D-3
def test_overnight_times(con, client, password):
    from conftest import browser_login
    from kumishift import timeutil as T
    assert T.parse_hm("29:00") == 1740 and T.parse_hm("5:00") == 300
    assert T.fmt_hm(1740) == "29:00" and T.fmt_hm(1395) == "23:15"
    osaka = store_id(con, "S003")
    night = con.execute("SELECT start_min, end_min FROM shift_pattern WHERE store_id=? AND code='夜'", (osaka,)).fetchone()
    assert tuple(night) == (1260, 1740)
    # renders through the manager UI (Osaka context)
    browser_login(client, "osaka01", password)
    page = client.get("/mgr/masters?tab=patterns").text
    assert "21:00〜29:00" in page
    assert "29:00" in client.get("/mgr/masters?tab=store").text


# D-7
def test_leave_counts(con):
    from kumishift.domain import leave_counts
    tokyo = store_id(con, "S001")
    e = con.execute("SELECT id FROM employee WHERE home_store_id=? ORDER BY code LIMIT 1", (tokyo,)).fetchone()[0]
    paid = con.execute("SELECT id FROM holiday_type WHERE tenant_id=1 AND code='有'").fetchone()[0]
    con.execute("DELETE FROM shift WHERE employee_id=? AND date IN ('2026-03-30','2026-04-02','2026-12-01','2026-12-02')", (e,))
    for d in ("2026-03-30", "2026-04-02", "2026-12-01", "2026-12-02"):   # FY2026 starts 2026-04-01
        con.execute("INSERT OR REPLACE INTO shift(store_id, employee_id, date, holiday_type_id) VALUES (?,?,?,?)", (tokyo, e, d, paid))
    rows = {r["code"]: r for r in leave_counts(con, e, "2026-12", 4)}
    assert rows["有"]["month_days"] == 2
    assert rows["有"]["fy_days"] == 3   # 4/2 + 12/1 + 12/2; 3/30 is the previous fiscal year
    assert set(rows) >= {"公", "有", "希", "特"}
