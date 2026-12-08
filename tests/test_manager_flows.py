from __future__ import annotations

import json
import re

import pytest
from conftest import browser_login, make_client, store_id


def employee_id(con, login):
    return con.execute("SELECT employee_id FROM app_user WHERE login_id=?", (login,)).fetchone()[0]


@pytest.mark.parametrize("action", ["confirm", "confirm_silent"])
def test_publish_before_deadline_requires_review(client, con, password, action):
    browser_login(client, "tokyo01", password)
    sid = store_id(con)
    eid = employee_id(con, "s0001")
    month = "2027-01"
    form = {"month": month}
    route = "/mgr/monthly/confirm"
    con.execute("DELETE FROM month_status WHERE store_id=? AND month=?", (sid, month))
    con.execute("INSERT OR REPLACE INTO request_period VALUES (?,?,?,?)", (sid, month, "2026-12-01", "2026-12-16"))
    con.execute("DELETE FROM staff_request WHERE employee_id=? AND substr(date,1,7)=?", (eid, month))
    con.execute("INSERT OR REPLACE INTO shift(store_id, employee_id, date, start_min, end_min) VALUES (?,?,?,?,?)",
                (sid, eid, month + "-09", 600, 840))
    next_month = "2027-02"
    con.execute("INSERT OR REPLACE INTO request_period VALUES (?,?,?,?)", (sid, next_month, "2026-12-01", "2026-12-16"))
    con.execute("INSERT OR REPLACE INTO shift(store_id, employee_id, date, start_min, end_min) VALUES (?,?,?,?,?)",
                (sid, eid, next_month + "-09", 600, 840))
    con.commit()
    before = con.execute("SELECT COUNT(*) FROM push_outbox").fetchone()[0]
    staff = make_client()
    browser_login(staff, "s0001", password)

    review = client.post(route, data=form)
    assert 'id="confirm-month"' in review.text and "締切は12/16です" in review.text and "希望を申請していません" in review.text
    first_token = re.search(r'name="review_token" value="([^"]+)"', review.text)[1]
    assert client.post(route, data={**form, "action": "cancel", "review_token": first_token}).status_code == 200
    assert client.post(route, data={**form, "review_token": first_token}).status_code == 409
    review = client.post(route, data=form)
    token = re.search(r'name="review_token" value="([^"]+)"', review.text)[1]
    second = make_client()
    browser_login(second, "tokyo01", password)
    assert second.post(route, data={**form, "action": action, "review_token": token}).status_code == 409
    assert "まだ確定していません" in staff.get(f"/staffpage/shift?month={month}").text
    assert con.execute("SELECT COUNT(*) FROM push_outbox").fetchone()[0] == before
    read_token = lambda response: re.search(r'name="review_token" value="([^"]+)"', response.text)[1]
    stale = read_token(second.post(route, data=form))
    next_token = read_token(client.post(route, data={"month": next_month}))

    result = client.post(route, data={**form, "action": action, "review_token": token})
    assert result.status_code == 200
    assert "10:00〜14:00" in staff.get(f"/staffpage/shift?month={month}").text
    pushed = con.execute("SELECT COUNT(*) FROM push_outbox").fetchone()[0] - before
    assert (pushed > 0) == (action == "confirm")
    assert client.post(route, data={**form, "action": action, "review_token": token}).status_code == 409
    assert second.post(route, data={**form, "action": action, "review_token": stale}).status_code == 409
    assert client.post(route, data={"month": next_month, "action": "confirm_silent", "review_token": next_token}).status_code == 200
    second.post(route, data={**form, "action": "unconfirm"})
    stale = read_token(client.post(route, data=form))
    second.post(route, data={**form, "action": "unconfirm"})
    assert client.post(route, data={**form, "action": action, "review_token": stale}).status_code == 409


def test_auto_create_result_is_private_and_expires(client, con, password, monkeypatch):
    from rshift.engine import monthly

    browser_login(client, "tokyo01", password)
    other = make_client()
    browser_login(other, "tokyo01", password)
    monkeypatch.setattr(monthly, "build_and_solve", lambda *args, **kwargs: {
        "fill_rate": 92.5, "status": "FEASIBLE", "balance": [{"name": "UNIQUE PRIVATE SOLVER NAME"}],
    })
    month = "2027-01"
    response = client.post("/mgr/monthly/auto", data={"month": month}, follow_redirects=False)
    location = response.headers["location"]
    assert location == f"/mgr/monthly?month={month}"
    assert 'id="auto-result"' not in other.get(location).text
    result = client.get(location).text
    assert 'id="auto-result"' in result and "92.5%" in result and "#shortage-fix" in result
    assert "UNIQUE PRIVATE SOLVER NAME" not in result and "FEASIBLE" not in result
    assert 'id="auto-result"' not in client.get(location).text


def test_confirmed_cell_ask_keeps_shift_and_routes_reply_to_asking_store(client, con, password):
    browser_login(client, "yoko01", password)
    tokyo, yoko = store_id(con), store_id(con, "S002")
    eid = employee_id(con, "s0001")
    day = "2026-12-21"
    con.execute("INSERT OR IGNORE INTO concurrent_store(employee_id,store_id) VALUES (?,?)", (eid, yoko))
    con.executemany("INSERT OR REPLACE INTO month_status VALUES (?,?,?)",
                    [(sid, day[:7], "2026-12-04T12:00:00") for sid in (tokyo, yoko)])
    con.execute("UPDATE employee SET notify=1 WHERE id=?", (eid,))
    con.execute("INSERT OR REPLACE INTO shift(store_id, employee_id, date, start_min, end_min) VALUES (?,?,?,?,?)",
                (yoko, eid, day, 600, 840))
    con.commit()
    body = {"employee_id": eid, "date": day, "start": "11:00", "end": "15:00"}
    assert client.post("/mgr/api/cell", json=body).status_code == 409
    asked = client.post("/mgr/api/cell", json={**body, "mode": "ask"}).json()
    assert asked["asked"] and asked["pushed"] == 1
    assert con.execute("SELECT start_min FROM shift WHERE employee_id=? AND date=?", (eid, day)).fetchone()[0] == 600
    staff = make_client()
    browser_login(staff, "s0001", password)
    messages = staff.get("/staffpage/messages").text
    assert "11:00〜15:00" in messages and "まだシフトは変更していません" in messages
    original = re.search(r'name="reply_to" value="([^"]+)"', messages)[1]
    coworker = make_client()
    browser_login(coworker, "s0002", password)
    assert coworker.post("/staffpage/messages", data={"reply_to": original, "body": "not my message"}).status_code == 404
    staff.post("/staffpage/messages", data={"reply_to": original, "body": "I can take this shift."})
    assert "I can take this shift." in client.get("/mgr/messages").text
    assert con.execute("SELECT to_store_id FROM message WHERE body='I can take this shift.'").fetchone()[0] == yoko != tokyo
    notified = client.post("/mgr/api/cell", json={**body, "mode": "notify"}).json()
    assert notified == {"ok": True, "pushed": 1}
    assert "11:00〜15:00" in staff.get(f"/staffpage/shift?month={day[:7]}").text
    notice = json.loads(con.execute("SELECT payload FROM push_outbox ORDER BY id DESC LIMIT 1").fetchone()[0])
    assert notice["notification"]["title"] == "シフトが変更されました"


def test_shortage_panel_and_vacancy_share_available_staff(client, con, password):
    browser_login(client, "tokyo01", password)
    sid, other_store = store_id(con), store_id(con, "S002")
    day = "2026-12-06"
    free, working, off, muted, overnight = [employee_id(con, f"s{i:04}") for i in range(1, 6)]
    con.execute("UPDATE employee SET notify=0 WHERE tenant_id=(SELECT tenant_id FROM org_unit WHERE id=?)", (sid,))
    con.executemany("UPDATE employee SET notify=1 WHERE id=?", [(eid,) for eid in (free, working, off, overnight)])
    con.execute("DELETE FROM staff_request WHERE date=? AND employee_id IN (?,?,?,?,?)", (day, free, working, off, muted, overnight))
    con.execute("DELETE FROM shift WHERE date IN ('2026-12-05',?) AND employee_id IN (?,?,?,?,?)", (day, free, working, off, muted, overnight))
    con.execute("INSERT INTO staff_request(employee_id,date,kind,submitted_at) VALUES (?,?,'off',?)", (off, day, day))
    con.executemany("INSERT OR REPLACE INTO shift(store_id, employee_id, date, start_min, end_min) VALUES (?,?,?,?,?)",
                    [(other_store, working, day, 480, 600), (other_store, overnight, "2026-12-05", 1320, 1560),
                     (sid, employee_id(con, "s0006"), day, 780, 900)])
    dept = con.execute("SELECT id FROM department WHERE store_id=? ORDER BY id LIMIT 1", (sid,)).fetchone()[0]
    con.execute("DELETE FROM required_date_row WHERE store_id=? AND dept_id=? AND date=? AND task_id IS NULL", (sid, dept, day))
    con.executemany("INSERT INTO required_date_row(store_id, dept_id, date, start_min, end_min) VALUES (?,?,?,?,?)",
                    [(sid, dept, day, 1020, 1080)] * 30)
    con.commit()
    before = con.execute("SELECT COALESCE(MAX(id), 0) FROM push_outbox").fetchone()[0]

    home = client.get("/mgr/home").text
    assert f"/mgr/shortage?month=2026-12&amp;date={day}#shortage-fix" in home
    panel = client.get(f"/mgr/shortage?date={day}").text
    assert 'id="shortage-fix"' in panel and f"date={day}&amp;start=17:00" in panel
    assert f"#shift-{free}-{day}" in panel and f"#shift-{muted}-{day}" in panel
    assert all(f"#shift-{eid}-{day}" not in panel for eid in (working, off, overnight))
    assert client.get(f"/mgr/api/vacancy-recipients?date={day}").json() == {"count": 1}
    result = client.post("/mgr/vacancy", data={"date": day, "start": "17:00", "end": "18:00", "message": "Open on Sunday"})
    assert result.status_code == 200
    assert [row[0] for row in con.execute("SELECT employee_id FROM push_outbox WHERE id>?", (before,))] == [free]
    vid = con.execute("SELECT id FROM vacancy WHERE message='Open on Sunday'").fetchone()[0]
    staff = make_client()
    browser_login(staff, "s0002", password)
    assert "Open on Sunday" not in staff.get("/staffpage/vacancy").text
    assert staff.post(f"/staffpage/vacancy/{vid}").status_code == 409
    browser_login(staff, "s0004", password)
    assert "Open on Sunday" in staff.get("/staffpage/vacancy").text


def test_overnight_vacancy_checks_next_day_before_contacting_or_assigning_staff(client, con, password):
    browser_login(client, "tokyo01", password)
    sid, other_store = store_id(con), store_id(con, "S002")
    day, next_day = "2026-12-06", "2026-12-07"
    free, overlapping, off = [employee_id(con, f"s{i:04}") for i in range(1, 4)]
    con.execute("UPDATE employee SET notify=id IN (?,?,?) WHERE home_store_id=? OR id IN (SELECT employee_id FROM concurrent_store WHERE store_id=?)",
                (free, overlapping, off, sid, sid))
    con.execute("DELETE FROM shift WHERE date BETWEEN '2026-12-05' AND ? AND employee_id IN (?,?,?)", (next_day, free, overlapping, off))
    con.execute("DELETE FROM staff_request WHERE date BETWEEN ? AND ? AND employee_id IN (?,?,?)", (day, next_day, free, overlapping, off))
    con.execute("INSERT INTO staff_request(employee_id,date,kind,submitted_at) VALUES (?,?,'off',?)", (off, next_day, day))
    con.executemany("INSERT INTO shift(store_id, employee_id, date, start_min, end_min) VALUES (?,?,?,?,?)",
                    [(other_store, free, next_day, 240, 600), (other_store, overlapping, next_day, 180, 600)])
    con.commit()
    before = con.execute("SELECT COALESCE(MAX(id), 0) FROM push_outbox").fetchone()[0]

    api = "/mgr/api/vacancy-recipients"
    assert client.get(api, params={"date": day, "end": "24:00"}).json() == {"count": 3}
    assert client.get(api, params={"date": day, "end": "28:00"}).json() == {"count": 1}
    prefilled = client.get("/mgr/vacancy", params={"date": day, "start": "22:00", "end": "28:00"})
    assert "プッシュ通知の対象：1人" in prefilled.text
    form = {"date": day, "start": "22:00", "end": "28:00", "message": "Overnight test opening"}
    assert client.post("/mgr/vacancy", data=form).status_code == 200
    assert [row[0] for row in con.execute("SELECT employee_id FROM push_outbox WHERE id>?", (before,))] == [free]
    vid = con.execute("SELECT id FROM vacancy WHERE message=?", (form["message"],)).fetchone()[0]
    staff = make_client()
    for login in ("s0002", "s0003"):
        browser_login(staff, login, password)
        assert form["message"] not in staff.get("/staffpage/vacancy").text
        assert staff.post(f"/staffpage/vacancy/{vid}").status_code == 409
    browser_login(staff, "s0001", password)
    assert form["message"] in staff.get("/staffpage/vacancy").text
    assert staff.post(f"/staffpage/vacancy/{vid}").status_code == 200
    con.execute("UPDATE shift SET start_min=239 WHERE employee_id=? AND date=?", (free, next_day))
    con.commit()
    assert client.post(f"/mgr/vacancy/{vid}/hire/{free}").status_code == 409


def test_shortage_panel_explains_net_shortage_without_a_slot_gap(client, con, password):
    browser_login(client, "tokyo01", password)
    sid, eid = store_id(con), employee_id(con, "s0001")
    day = "2026-12-06"
    dept = con.execute("SELECT id FROM department WHERE store_id=? ORDER BY id LIMIT 1", (sid,)).fetchone()[0]
    con.execute("DELETE FROM required_date_row WHERE store_id=? AND dept_id=? AND date=? AND task_id IS NULL", (sid, dept, day))
    con.execute("INSERT INTO required_date_row(store_id, dept_id, date, start_min, end_min) VALUES (?,?,?,?,?)", (sid, dept, day, 540, 1020))
    con.execute("DELETE FROM shift WHERE store_id=? AND date=?", (sid, day))
    con.execute("DELETE FROM assignment WHERE store_id=? AND date=?", (sid, day))
    con.execute("INSERT OR REPLACE INTO shift(store_id, employee_id, date, start_min, end_min, break_min) VALUES (?,?,?,?,?,?)",
                (sid, eid, day, 540, 1020, 60))
    con.commit()

    assert f"date={day}#shortage-fix" in client.get("/mgr/home").text
    html = client.get(f"/mgr/shortage?date={day}").text
    panel = html.split('id="shortage-fix"', 1)[1].split("</section>", 1)[0]
    assert "この日は1人時足りません" in panel and "不足している時間帯は特定できません" in panel
    assert f"/mgr/daily?date={day}" in panel and "不足はありません" not in panel


def test_hq_queue_lists_all_stores(client, con, password):
    browser_login(client, "hq01", password)
    yoko = store_id(con, "S002")
    con.execute("DELETE FROM staff_request WHERE substr(date,1,7)='2027-01' AND employee_id IN (SELECT id FROM employee WHERE home_store_id=?)", (yoko,))
    con.commit()
    page = client.get("/mgr/home").text
    summary = page.split('id="hq-stores"', 1)[1].split("</section>", 1)[0]
    assert all(f"<b>{name}</b>" in summary for name in ("東京", "横浜", "大阪"))
    assert "0/10人が申請済み" in summary
    browser_login(client, "tokyo01", password)
    assert 'id="hq-stores"' not in client.get("/mgr/home").text
