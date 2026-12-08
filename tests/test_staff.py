"""Plane S — staff portal behavior (PARITY S-1…S-5)."""
from __future__ import annotations

import re
from urllib.parse import urlencode

import pytest

from rshift import timeutil as T

from conftest import browser_login, make_client, store_id

NEXT = "2027-01"


def staff_without_requests(con, month=NEXT):
    return con.execute("""SELECT u.login_id, e.id FROM app_user u JOIN employee e ON e.id=u.employee_id
                          WHERE u.role='staff' AND e.home_store_id=? AND NOT EXISTS
                          (SELECT 1 FROM staff_request r WHERE r.employee_id=e.id AND r.date LIKE ?) ORDER BY e.code LIMIT 1""",
                       (store_id(con), month + "%")).fetchone()


# S-1
def test_landing(client, password):
    from test_contract import app_login, tid

    dest = browser_login(client, "s0001", password)
    page = client.get(dest)
    assert page.url.path == "/staffpage/home"
    assert f'href="/staffpage/request?month={NEXT}"' in page.text
    client.get("/logout")
    txn = tid(client)
    assert app_login(client, txn, "s0001", password)["result_code"] == "0"
    page = client.get(f"/staffpage/?transactionid={txn}&is_app=1")
    assert page.url.path == "/staffpage/request" and page.url.params["month"] == NEXT


def test_staff_login_normalizes_id_without_changing_exact_matches(client, con, password):
    typed = "　Ｓ０００３ "
    signin = "/frontparts/login_check.php"
    response = client.post(signin, data={"login_id": typed, "login_pass": "wrong"})
    assert response.status_code == 200 and f'value="{typed}"' in response.text
    assert 'autocapitalize="none"' in response.text and 'value="wrong"' not in response.text
    assert client.get(browser_login(client, typed, password)).url.path == "/staffpage/home"
    client.get("/logout")
    con.execute("UPDATE app_user SET login_id='LegacyStaff' WHERE login_id='s0003'")
    con.commit()
    assert client.get(browser_login(client, "LegacyStaff", password)).url.path == "/staffpage/home"
    client.get("/logout")
    assert client.post(signin, data={"login_id": "ＴＯＫＹＯ０１", "login_pass": password}).status_code == 200


@pytest.mark.parametrize(("host", "login", "portal"), [("demo", "s0001", "staffpage"), ("kita", "k9001", "staffpage_app")])
def test_private_staff_pages_are_not_cacheable_after_logout(db_path, password, host, login, portal):
    client = make_client(f"{host}.localhost")
    browser_login(client, login, password)
    for path in ("home", "settings"):
        page = client.get(f"/{portal}/{path}")
        assert page.status_code == 200 and "no-store" in page.headers["cache-control"]
    assert client.get("/logout", follow_redirects=False).status_code == 302
    response = client.get(f"/{portal}/settings", follow_redirects=False)
    assert response.status_code == 302 and response.headers["location"] == "/"
    assert "no-store" in response.headers["cache-control"]


def test_notification_preference_updates_via_autosave_and_plain_form(client, con, password):
    browser_login(client, "s0001", password)
    path = "/staffpage/settings"
    payload = {"action": "notify", "notify": "0"}
    ajax = {"Accept": "application/json"}
    assert client.post(path, data=payload, headers=ajax).status_code == 204
    page = client.get(path).text
    assert 'name="notify" value="0" checked' in page
    assert page.index('href="/logout"') < page.index('id="notifyForm"')
    assert client.post(path, data={**payload, "notify": "invalid"}, headers=ajax).status_code == 400
    notify = "SELECT e.notify FROM employee e JOIN app_user u ON u.employee_id=e.id WHERE u.login_id='s0001'"
    assert con.execute(notify).fetchone()[0] == 0
    result = client.post(path, data={**payload, "notify": "1"})
    assert "通知設定を保存しました。" in result.text and 'name="notify" value="1" checked' in result.text
    assert con.execute(notify).fetchone()[0] == 1


# S-2
def test_request_overwrite(client, con, password):
    login, eid = staff_without_requests(con)
    defaults = {r[0]: r for r in con.execute("SELECT weekday, kind, start_min, end_min FROM weekday_default WHERE employee_id=?", (eid,))}
    assert defaults, "seed gives weekday defaults"
    browser_login(client, login, password)
    page = client.get(f"/staffpage/request?month={NEXT}").text
    assert 'class="req-list"' in page and "曜日ごとのいつもの希望が入っています" in page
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
    form[f"kind_{NEXT}-05"] = "work"; form[f"start_{NEXT}-05"] = "10"; form[f"end_{NEXT}-05"] = "1530"
    form[f"kind_{NEXT}-06"] = "paid"
    r = client.post("/staffpage/request", data=form, follow_redirects=False)
    assert r.status_code == 303
    rows = con.execute("SELECT date, kind, start_min, end_min, holiday_type_id FROM staff_request WHERE employee_id=? AND date LIKE ? ORDER BY date", (eid, NEXT + "%")).fetchall()
    assert len(rows) == 31
    assert tuple(rows[4][1:4]) == ("work", 600, 930)
    paid = con.execute("SELECT id FROM holiday_type WHERE tenant_id=1 AND code='有'").fetchone()[0]
    assert rows[5][4] == paid
    saved = client.get(r.headers["location"]).text
    assert "1月のシフト希望を送りました。 出勤 1日・休み 30日" in saved
    assert 'name="end_2027-01-05" value="15:30"' in saved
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


@pytest.mark.parametrize(("start", "end", "field", "message"), [
    ("abc", "1530", "start", "時刻を入力してください"),
    ("09:60", "1530", "start", "時刻を入力してください"),
    ("12:00", "30:01", "end", "時刻を入力してください"),
    ("12:00", "", "end", "時刻を入力してください"),
    ("15:30", "1530", "end", "終了は開始より後"),
])
def test_invalid_request_keeps_input_and_previous_submission(client, con, password, start, end, field, message):
    browser_login(client, "s0003", password)
    eid = con.execute("SELECT employee_id FROM app_user WHERE login_id='s0003'").fetchone()[0]
    query = "SELECT * FROM staff_request WHERE employee_id=? AND date LIKE ? ORDER BY date"
    args = (eid, NEXT + "%")
    before = con.execute(query, args).fetchall()
    assert before
    path = "/staffpage/request"
    form = {"month": NEXT, **{f"kind_{d}": "off" for d in T.month_days(NEXT)}}
    form.update({f"kind_{NEXT}-04": "work", f"start_{NEXT}-04": "２３：３０", f"end_{NEXT}-04": "3000",
                 f"kind_{NEXT}-07": "work", f"start_{NEXT}-07": start, f"end_{NEXT}-07": end})
    response = client.post(path, data=form)
    assert response.status_code == 400 and "no-store" in response.headers["cache-control"]
    assert "シフト希望はまだ送信されていません。" in response.text
    assert message in re.search(rf'<p[^>]+id="error-{NEXT}-07"[^>]*>([^<]+)</p>', response.text)[1]
    assert re.search(rf'name="{field}_{NEXT}-07"[^>]*aria-invalid="true"', response.text)
    assert f'name="start_{NEXT}-07" value="{start}"' in response.text
    assert f'name="end_{NEXT}-07" value="{end}"' in response.text
    assert f'name="start_{NEXT}-04" value="２３：３０"' in response.text
    assert con.execute(query, args).fetchall() == before
    form[f"kind_{NEXT}-07"] = "off"
    assert client.post(path, data=form, follow_redirects=False).status_code == 303
    assert tuple(con.execute("SELECT start_min, end_min FROM staff_request WHERE employee_id=? AND date=?", (eid, f"{NEXT}-04")).fetchone()) == (1410, 1800)


def test_request_rejects_out_of_contract_form_without_overwriting(client, con, password):
    browser_login(client, "s0003", password)
    query = "SELECT * FROM staff_request WHERE employee_id=(SELECT employee_id FROM app_user WHERE login_id='s0003') ORDER BY date"
    before = con.execute(query).fetchall()
    path = "/staffpage/request"
    assert client.get(path, params={"month": "2027-13"}).status_code == 400
    assert client.post(path, data={"month": "2027-13"}).status_code == 400
    form = {"month": NEXT, **{f"kind_{d}": "off" for d in T.month_days(NEXT)}}
    assert client.post(path, data={**form, f"kind_{NEXT}-05": "unknown"}).status_code == 400
    assert client.post(path, data={**form, "kind_2027-02-01": "off"}).status_code == 400
    del form[f"kind_{NEXT}-05"]
    assert client.post(path, data=form).status_code == 400
    headers = {"content-type": "application/x-www-form-urlencoded"}
    assert client.post(path, content=urlencode(form) + f"&month={NEXT}", headers=headers).status_code == 400
    assert client.post(path, content="a=" + "x" * 16385, headers=headers).status_code == 413
    assert client.post(path, json=form).status_code == 415
    assert before and con.execute(query).fetchall() == before


# S-3
def test_confirm_gate(client, con, password):
    from rshift.engine import monthly
    st = store_id(con)
    monthly.build_and_solve(con, st, NEXT, time_limit=5)
    browser_login(client, "s0001", password)
    assert "まだ確定していません" in client.get(f"/staffpage/shift?month={NEXT}").text
    mgr = make_client()
    browser_login(mgr, "tokyo01", password)
    review = mgr.post("/mgr/monthly/confirm", data={"month": NEXT})
    token = re.search(r'name="review_token" value="([^"]+)"', review.text)[1]
    assert "まだ確定していません" in client.get(f"/staffpage/shift?month={NEXT}").text
    mgr.post("/mgr/monthly/confirm", data={"month": NEXT, "action": "confirm", "review_token": token})
    page = client.get(f"/staffpage/shift?month={NEXT}").text
    assert "まだ確定していません" not in page and re.search(r"\d+:\d\d〜\d+:\d\d", page)
    row = re.search(r'<a class="sp-row [^"]*" href="(/staffpage/work\?date=[\d-]+)"[^>]*><span class="sp-date', page)
    assert row and client.get(row[1]).status_code == 200
    pushes = con.execute("SELECT payload FROM push_outbox WHERE payload LIKE '%シフトが確定しました%'").fetchall()
    assert pushes
    eid = con.execute("SELECT employee_id FROM app_user WHERE login_id='s0001'").fetchone()[0]
    pat = con.execute("SELECT id FROM shift_pattern WHERE store_id=? AND code='中'", (st,)).fetchone()[0]
    r = mgr.post("/mgr/api/cell", json={"employee_id": eid, "date": f"{NEXT}-20", "pattern_id": pat, "mode": "notify"}).json()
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
    eid = con.execute("SELECT employee_id FROM app_user WHERE login_id='s0002'").fetchone()[0]
    con.execute("DELETE FROM staff_request WHERE employee_id=? AND date='2027-01-09'", (eid,))
    con.execute("DELETE FROM shift WHERE employee_id=? AND date IN ('2027-01-08','2027-01-09')", (eid,))
    con.commit()
    mgr.post("/mgr/vacancy", data={"date": "2027-01-09", "start": "17:00", "end": "22:00", "task_id": "", "message": "急募"})
    vid = con.execute("SELECT id FROM vacancy ORDER BY id DESC LIMIT 1").fetchone()[0]
    browser_login(client, "s0002", password)
    page = client.get("/staffpage/vacancy").text
    assert "17:00〜22:00" in page and "応募する" in page
    client.post(f"/staffpage/vacancy/{vid}")
    assert "応募済み" in client.get("/staffpage/vacancy").text
    assert "採用" in mgr.get("/mgr/vacancy").text
    mgr.post(f"/mgr/vacancy/{vid}/hire/{eid}")
    s = con.execute("SELECT start_min, end_min, locked, source FROM shift WHERE employee_id=? AND date='2027-01-09'", (eid,)).fetchone()
    assert tuple(s) == (1020, 1320, 1, "vacancy")
    assert tuple(con.execute("SELECT status, filled_by FROM vacancy WHERE id=?", (vid,)).fetchone()) == ("filled", eid)
    assert "まだ確定していません" in client.get("/staffpage/shift?month=2027-01").text
    review = mgr.post("/mgr/monthly/confirm", data={"month": NEXT})
    token = re.search(r'name="review_token" value="([^"]+)"', review.text)[1]
    mgr.post("/mgr/monthly/confirm", data={"month": NEXT, "action": "confirm_silent", "review_token": token})
    page = client.get("/staffpage/shift?month=2027-01").text
    assert "17:00〜22:00" in page
