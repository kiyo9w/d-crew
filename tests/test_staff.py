"""Plane S — staff portal behavior (PARITY S-1…S-5)."""
from __future__ import annotations

import re

from conftest import browser_login, make_client, store_id

NEXT = "2027-01"


def staff_without_requests(con, month=NEXT):
    return con.execute("""SELECT u.login_id, e.id FROM app_user u JOIN employee e ON e.id=u.employee_id
                          WHERE u.role='staff' AND e.home_store_id=? AND NOT EXISTS
                          (SELECT 1 FROM staff_request r WHERE r.employee_id=e.id AND r.date LIKE ?) ORDER BY e.code LIMIT 1""",
                       (store_id(con), month + "%")).fetchone()


# S-1
def test_landing(client, con, password):
    browser_login(client, "s0001", password)
    r = client.get("/staffpage/", follow_redirects=False)
    assert r.headers["location"] == f"/staffpage/request?month={NEXT}"
    con.execute("UPDATE request_period SET open_to='2026-12-01' WHERE month=?", (NEXT,))
    con.commit()
    assert client.get("/staffpage/", follow_redirects=False).headers["location"] == "/staffpage/home"


# S-2
def test_request_overwrite(client, con, password):
    login, eid = staff_without_requests(con)
    defaults = {r[0]: r for r in con.execute("SELECT weekday, kind, start_min, end_min FROM weekday_default WHERE employee_id=?", (eid,))}
    assert defaults, "seed gives weekday defaults"
    browser_login(client, login, password)
    page = client.get(f"/staffpage/request?month={NEXT}").text
    assert 'class="req-list"' in page and "申請する" in page and "下書き" in page  # the no-draft note
    from kumishift import timeutil as T
    import datetime as dt
    for d in T.month_days(NEXT)[:7]:
        k = d.isoformat()
        df = defaults.get(d.weekday())
        sel = re.search(rf'name="kind_{k}".*?<option value="work" (selected)?', page, re.S).group(1)
        if df and df[1] == "work":
            assert sel == "selected"
            assert f'name="start_{k}" value="{T.fmt_hm(df[2])}"' in page
        else:
            assert sel is None
    form = {"month": NEXT}
    for d in T.month_days(NEXT):
        form[f"kind_{d.isoformat()}"] = "off"
    form[f"kind_{NEXT}-05"] = "work"; form[f"start_{NEXT}-05"] = "10:00"; form[f"end_{NEXT}-05"] = "15:00"
    form[f"kind_{NEXT}-06"] = "paid"
    r = client.post("/staffpage/request", data=form, follow_redirects=False)
    assert r.status_code == 303
    rows = con.execute("SELECT date, kind, start_min, end_min, holiday_type_id FROM staff_request WHERE employee_id=? AND date LIKE ? ORDER BY date", (eid, NEXT + "%")).fetchall()
    assert len(rows) == 31
    assert tuple(rows[4][1:4]) == ("work", 600, 900)
    paid = con.execute("SELECT id FROM holiday_type WHERE tenant_id=1 AND code='有'").fetchone()[0]
    assert rows[5][4] == paid
    # a second 申請する overwrites the whole month (no merge, no draft)
    form[f"kind_{NEXT}-05"] = "off"
    client.post("/staffpage/request", data=form)
    assert con.execute("SELECT COUNT(*) FROM staff_request WHERE employee_id=? AND date LIKE ? AND kind='work'", (eid, NEXT + "%")).fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM staff_request WHERE employee_id=? AND date LIKE ?", (eid, NEXT + "%")).fetchone()[0] == 31
    # bad times are rejected; a closed period returns 409
    form[f"kind_{NEXT}-07"] = "work"; form[f"start_{NEXT}-07"] = "18:00"; form[f"end_{NEXT}-07"] = "10:00"
    assert client.post("/staffpage/request", data=form).status_code == 400
    con.execute("UPDATE request_period SET open_to='2026-12-01' WHERE month=?", (NEXT,))
    con.commit()
    assert client.post("/staffpage/request", data=form).status_code == 409


# S-3
def test_confirm_gate(client, con, password):
    from kumishift.engine import monthly
    st = store_id(con)
    monthly.build_and_solve(con, st, NEXT, time_limit=5)
    browser_login(client, "s0001", password)
    assert "まだ確定していません" in client.get(f"/staffpage/shift?month={NEXT}").text
    mgr = make_client()
    browser_login(mgr, "tokyo01", password)
    mgr.post("/mgr/monthly/confirm", data={"month": NEXT})
    page = client.get(f"/staffpage/shift?month={NEXT}").text
    assert "まだ確定していません" not in page and re.search(r"\d+:\d\d〜\d+:\d\d", page)
    pushes = con.execute("SELECT payload FROM push_outbox WHERE payload LIKE '%シフトが確定しました%'").fetchall()
    assert pushes
    eid = con.execute("SELECT employee_id FROM app_user WHERE login_id='s0001'").fetchone()[0]
    pat = con.execute("SELECT id FROM shift_pattern WHERE store_id=? AND code='中'", (st,)).fetchone()[0]
    r = mgr.post("/mgr/api/cell", json={"employee_id": eid, "date": f"{NEXT}-20", "pattern_id": pat}).json()
    assert r == {"ok": True, "pushed": 1}
    assert tuple(con.execute("SELECT locked, source FROM shift WHERE employee_id=? AND date=?", (eid, f"{NEXT}-20")).fetchone()) == (1, "manual")
    # un-confirm hides it again
    mgr.post("/mgr/monthly/confirm", data={"month": NEXT, "action": "unconfirm"})
    assert "まだ確定していません" in client.get(f"/staffpage/shift?month={NEXT}").text


# S-4
def test_others_visibility(client, con, password):
    browser_login(client, "s0001", password)
    shown = client.get(f"/staffpage/others?month={NEXT}").text      # demo tenant shows them
    assert "確定するまで" not in shown and 'class="sp-row"' in shown
    con.execute("UPDATE tenant SET hide_others_requests=1 WHERE slug='demo'")
    con.commit()
    page = client.get(f"/staffpage/others?month={NEXT}").text
    assert "確定するまで" in page and 'class="sp-row"' not in page
    con.execute("INSERT OR REPLACE INTO month_status VALUES (?,?,?)", (store_id(con), NEXT, "2026-12-04T12:00:00"))
    con.commit()
    assert "確定するまで" not in client.get(f"/staffpage/others?month={NEXT}").text


# S-5
def test_vacancy_flow(client, con, password):
    mgr = make_client()
    browser_login(mgr, "tokyo01", password)
    mgr.post("/mgr/vacancy", data={"date": "2027-01-09", "start": "17:00", "end": "22:00", "task_id": "", "message": "急募"})
    vid = con.execute("SELECT id FROM vacancy ORDER BY id DESC LIMIT 1").fetchone()[0]
    browser_login(client, "s0002", password)
    page = client.get("/staffpage/vacancy").text
    assert "17:00〜22:00" in page and "応募する" in page
    client.post(f"/staffpage/vacancy/{vid}")
    assert "応募済み" in client.get("/staffpage/vacancy").text
    eid = con.execute("SELECT employee_id FROM app_user WHERE login_id='s0002'").fetchone()[0]
    assert "採用" in mgr.get("/mgr/vacancy").text
    mgr.post(f"/mgr/vacancy/{vid}/hire/{eid}")
    s = con.execute("SELECT start_min, end_min, locked, source FROM shift WHERE employee_id=? AND date='2027-01-09'", (eid,)).fetchone()
    assert tuple(s) == (1020, 1320, 1, "vacancy")
    assert tuple(con.execute("SELECT status, filled_by FROM vacancy WHERE id=?", (vid,)).fetchone()) == ("filled", eid)
    page = client.get("/staffpage/shift?month=2027-01").text
    assert "17:00〜22:00" in page
