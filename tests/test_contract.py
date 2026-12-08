"""Plane E — tenancy, edge and the app contract (PARITY E-1…E-11)."""
from __future__ import annotations

import json
import re
import time

import pytest
from conftest import browser_login, make_client

APP = {"os": "Android15", "varsion": "1.0.21a", "version": "1.0.21a", "build": "25"}


def tid(client):
    return client.get("/frontparts/login_check.php", params={"mode": "get_transactionid"}).json()["transactionid"]


def app_login(client, t, login_id, pw, token="tok-1"):
    return client.post("/frontparts/login_check.php", data={"transactionid": t, "mode": "login_app", "login_id": login_id,
                                                           "login_pass": pw, "device_token": token, **APP}).json()


# E-1
@pytest.mark.parametrize("host", ["nope.localhost", "localhost", "a.b.localhost"])
def test_invalid_tenant(db_path, host):
    r = make_client(host).get("/")
    assert r.status_code == 403
    assert r.text == "Access Denied: Invalid Tenant"
    assert r.headers["x-cache"] == "LambdaGeneratedResponse"


# E-2
def test_transaction_id(client):
    r = client.get("/frontparts/login_check.php?mode=get_transactionid")
    assert r.headers["content-type"].startswith("application/json")
    assert re.fullmatch(r"[0-9a-f]{32}", r.json()["transactionid"])


# E-3
def test_app_login_ok(client, password):
    assert app_login(client, tid(client), "s0001", password)["result_code"] == "0"


def test_app_login_bad_password(client):
    assert app_login(client, tid(client), "s0001", "wrong-password")["result_code"] == "2"


def test_app_login_reused_or_unknown_tid(client, password):
    t = tid(client)
    assert app_login(client, t, "s0001", password)["result_code"] == "0"
    assert app_login(client, t, "s0001", password)["result_code"] == "1"  # already consumed
    assert app_login(client, "0" * 32, "s0001", password)["result_code"] == "1"


def test_app_login_expired_tid(client, password, monkeypatch):
    t = tid(client)
    monkeypatch.setenv("RSHIFT_EPOCH", str(time.time() + 301))
    assert app_login(client, t, "s0001", password)["result_code"] == "1"


def test_app_login_manager_without_employee(client, password):
    assert app_login(client, tid(client), "hq01", password)["result_code"] == "3"


# E-4
def test_ticket_single_use(client, password):
    t = tid(client)
    assert app_login(client, t, "s0001", password)["result_code"] == "0"
    r = client.get(f"/staffpage/?transactionid={t}&is_app=1", follow_redirects=False)
    assert r.status_code == 302 and "KUMISESSID" in r.headers.get("set-cookie", "")
    page = client.get(r.headers["location"])
    assert page.status_code == 200 and "不正なページ" not in page.text
    fresh = make_client()
    again = fresh.get(f"/staffpage/?transactionid={t}&is_app=1")
    assert "不正なページ" in again.text


def test_ticket_expires(client, password, monkeypatch):
    t = tid(client)
    app_login(client, t, "s0001", password)
    monkeypatch.setenv("RSHIFT_EPOCH", str(time.time() + 61))
    assert "不正なページ" in client.get(f"/staffpage/?transactionid={t}&is_app=1").text


# E-5
def test_relogin_marker(client, password, monkeypatch):
    browser_login(client, "s0001", password)
    assert client.get("/staffpage/home").status_code == 200
    monkeypatch.setenv("RSHIFT_EPOCH", str(time.time() + 1801))
    r = client.get("/staffpage/request", follow_redirects=False)
    assert r.status_code == 302 and "?relogin=1" in r.headers["location"]
    mgr = make_client()
    monkeypatch.delenv("RSHIFT_EPOCH")
    browser_login(mgr, "tokyo01", password)
    monkeypatch.setenv("RSHIFT_EPOCH", str(time.time() + 1801))
    m = mgr.get("/mgr/home", follow_redirects=False)  # managers fall back to the login page with the same marker
    assert m.headers["location"] == "/?relogin=1"
    assert "再度ログイン" in mgr.get(m.headers["location"]).text


# E-6
def test_maintenance(client, password, monkeypatch):
    monkeypatch.setenv("RSHIFT_NOW", "2026-12-04T03:00:00")
    r = client.get("/")
    assert r.status_code == 503 and "メンテナンス" in r.text
    assert client.post("/frontparts/login_check.php", data={"mode": "login_app"}).json()["result_code"] == "9"
    monkeypatch.setenv("RSHIFT_NOW", "2026-12-04T04:00:00")
    assert client.get("/").status_code == 200
    monkeypatch.setenv("RSHIFT_NOW", "2026-12-04T01:59:00")
    assert client.get("/").status_code == 200


# E-7
def test_ip_allowlist(client, con, password):
    con.execute("UPDATE tenant SET ip_allowlist='10.0.0.0/8' WHERE slug='demo'")
    con.commit()
    outside = {"x-forwarded-for": "203.0.113.5"}
    browser_login(client, "tokyo01", password)
    r = client.get("/mgr/home", headers=outside)
    assert r.status_code == 403 and "この端末からはアクセス出来ません" in r.text
    assert client.get("/mgr/home", headers={"x-forwarded-for": "10.1.2.3"}).status_code == 200
    app = make_client()
    t = tid(app)
    assert app_login(app, t, "s0001", password)["result_code"] == "0"
    assert app.get(f"/staffpage/?transactionid={t}&is_app=1", headers=outside).status_code == 200
    assert app.get("/staffpage/home", headers=outside).status_code == 200  # app sessions are exempt
    staff_browser = make_client()
    browser_login(staff_browser, "s0001", password)
    r = staff_browser.get("/staffpage/home", headers=outside)
    assert r.status_code == 403 and "この端末からはアクセス出来ません" in r.text


# E-8
def test_portal_switch(db_path, password):
    kita = make_client("kita.localhost")
    browser_login(kita, "k9001", password)
    r = kita.get("/staffpage/home", follow_redirects=False)
    assert r.status_code == 302 and r.headers["location"] == "/staffpage_app/home"
    assert kita.get("/staffpage_app/home").status_code == 200
    demo = make_client()
    browser_login(demo, "s0001", password)
    assert demo.get("/staffpage_app/home", follow_redirects=False).headers["location"] == "/staffpage/home"


# E-9
def test_shell_simulator(client, password, monkeypatch):
    from shell_sim import PROD_URL_RE, Shell
    qr = json.dumps({"name": "デモリテール株式会社", "url": "http://demo.localhost/"}, ensure_ascii=False)
    sh = Shell(client, "s0001", password)
    assert sh.scan(qr)
    assert sh.login()["result_code"] == "0"
    assert sh.log[-1]["step"] == "page" and "/staffpage/" in sh.url
    # idle expiry: the shell sees ?relogin=, auto-logs in with the stored credentials and lands on the page
    monkeypatch.setenv("RSHIFT_EPOCH", str(time.time() + 1801))
    html = sh.tap("/staffpage/messages")
    steps = [x["step"] for x in sh.log]
    assert "relogin" in steps and html and "連絡事項" in html
    # replaying a spent ticket shows 「不正なページ」 → the activity finishes
    spent = next(x for x in sh.log if x["step"] == "page")["url"]
    sh2 = Shell(make_client(), "s0001", password, server="http://demo.localhost/")
    assert sh2.load(f"/staffpage/?transactionid={'f' * 32}&is_app=1", initial=True) == ""
    assert sh2.log[-1]["step"] == "finish" and spent
    # bad credentials and a non-app site
    sh3 = Shell(make_client(), "s0001", "wrong-password", server="http://demo.localhost/")
    assert sh3.login()["result_code"] == "2"
    sh.tap("native://logout")
    assert not sh.client.cookies
    # URL rule: production shape accepts only .jp hosts with a subdomain
    assert PROD_URL_RE.match("https://demo.app.example.jp/")
    assert not PROD_URL_RE.match("https://example.com/")
    assert not Shell(client, "x", "y").scan("https://example.com/", local=False)


# E-10
def test_pairing_qr(client, password):
    from shell_sim import LOCAL_URL_RE
    browser_login(client, "tokyo01", password)
    page = client.get("/mgr/qr").text
    payload = re.search(r'id="qrPayload">(.*?)</code>', page).group(1)
    j = json.loads(payload.replace("&#34;", '"').replace("&quot;", '"'))
    assert set(j) == {"name", "url"} and j["name"] == "デモリテール株式会社"
    assert LOCAL_URL_RE.match(j["url"]) and j["url"] == "http://demo.localhost/"
    svg = client.get("/mgr/qr.svg")
    assert svg.headers["content-type"].startswith("image/svg+xml") and b"<svg" in svg.content[:200]


# E-11
def test_push_outbox(client, con, password):
    t = tid(client)
    assert app_login(client, t, "s0001", password, token="fcm-abc")["result_code"] == "0"
    row = con.execute("SELECT d.os, d.version, d.build FROM device_token d JOIN app_user u ON u.id=d.user_id WHERE u.login_id='s0001' AND d.token='fcm-abc'").fetchone()
    assert tuple(row) == ("Android15", "1.0.21a", "25")
    mgr = make_client()
    browser_login(mgr, "tokyo01", password)
    eid = con.execute("SELECT employee_id FROM app_user WHERE login_id='s0001'").fetchone()[0]
    con.execute("DELETE FROM shift WHERE employee_id=? AND date IN ('2026-12-09','2026-12-10')", (eid,))
    con.execute("DELETE FROM staff_request WHERE employee_id=? AND date='2026-12-10'", (eid,))
    con.commit()
    before = con.execute("SELECT COALESCE(MAX(id), 0) FROM push_outbox").fetchone()[0]
    mgr.post("/mgr/vacancy", data={"date": "2026-12-10", "start": "17:00", "end": "22:00", "task_id": "", "message": "急募"})
    rows = con.execute("SELECT payload, token FROM push_outbox WHERE id > ?", (before,)).fetchall()
    assert len(rows) > 0
    p = json.loads(rows[0][0])
    assert set(p["notification"]) == {"title", "body", "sound"} and p["notification"]["title"] == "欠員募集"
    assert p["data"]["url"].endswith("/staffpage/vacancy")
    assert any(r[1] == "fcm-abc" for r in rows)
    # change push: editing a cell in a confirmed month queues a 変更 notice
    month = con.execute("SELECT month FROM month_status WHERE confirmed_at IS NOT NULL ORDER BY month DESC LIMIT 1").fetchone()[0]
    pat = con.execute("SELECT id FROM shift_pattern WHERE store_id=(SELECT home_store_id FROM employee WHERE id=?) LIMIT 1", (eid,)).fetchone()[0]
    r = mgr.post("/mgr/api/cell", json={"employee_id": eid, "date": f"{month}-15", "pattern_id": pat, "mode": "notify"})
    assert r.json() == {"ok": True, "pushed": 1}
    last = json.loads(con.execute("SELECT payload FROM push_outbox ORDER BY id DESC LIMIT 1").fetchone()[0])
    assert last["notification"]["title"] == "シフトが変更されました" and month in last["data"]["url"]


def test_login_copy_matches_vendor(client):
    """Wording confirmed by the APK login layout and the 2019 vendor FAQ screenshot."""
    r = client.post("/frontparts/login_check.php", data={"mode": "login", "login_id": "nobody", "login_pass": "x"})
    assert "IDまたは、パスワードが間違っています。" in r.text and "閉じる" in r.text
    assert "パスワードを忘れた場合はこちら" in client.get("/").text
