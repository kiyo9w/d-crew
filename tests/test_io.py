"""Plane D — file I/O (PARITY D-4, D-5, D-6, O-10). Uploads go through the real HTTP route."""
from __future__ import annotations

import csv
import io

from conftest import browser_login, store_id
from openpyxl import Workbook, load_workbook


def upload(client, kind, name, data):
    r = client.post("/mgr/files/upload", data={"kind": kind}, files={"file": (name, data)}, follow_redirects=True)
    assert r.status_code == 200
    return r.text


def csv_bytes(rows, enc="utf-8-sig"):
    out = io.StringIO()
    csv.writer(out).writerows(rows)
    return out.getvalue().encode(enc)


def xlsx_bytes(rows):
    wb = Workbook()
    for r in rows:
        wb.active.append(r)
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


# D-4
def test_priority_upload(client, con, password):
    browser_login(client, "tokyo01", password)
    e1, e2 = [r[0] for r in con.execute("SELECT code FROM employee WHERE home_store_id=? ORDER BY code LIMIT 2", (store_id(con),))]
    page = upload(client, "task_priority", "p.csv", csv_bytes([["従業員コード", "作業名", "優先度"], [e1, "レジ", "◎"], [e1, "清掃", "×"], [e2, "品出し", ""], [e2, "レジ", "★"]], enc="cp932"))
    assert "3件を取り込みました" in page and "優先度は ◎○△× または空白です" in page
    sym = dict(con.execute("""SELECT t.name, p.symbol FROM emp_task_priority p JOIN task t ON t.id=p.task_id JOIN employee e ON e.id=p.employee_id
                               WHERE e.code=? AND t.store_id=?""", (e1, store_id(con))).fetchall())
    assert sym["レジ"] == "◎" and sym["清掃"] == "×"
    page = upload(client, "pattern_priority", "p.xlsx", xlsx_bytes([["従業員コード", "シフトコード", "優先度"], [e1, "早", "△"], [e1, "遅", "○"]]))
    assert "2件を取り込みました" in page
    got = dict(con.execute("""SELECT s.code, p.symbol FROM emp_pattern_priority p JOIN shift_pattern s ON s.id=p.pattern_id JOIN employee e ON e.id=p.employee_id
                               WHERE e.code=?""", (e1,)).fetchall())
    assert got["早"] == "△" and got["遅"] == "○"
    assert client.get("/mgr/files/template/task_priority").content.decode("utf-8-sig").startswith("従業員コード,作業名,優先度")


# D-5
def test_master_uploads(client, con, password):
    browser_login(client, "hq01", password)
    assert "1件を取り込みました" in upload(client, "org", "o.csv", csv_bytes([["区分", "コード", "名称", "親コード"], ["サブエリア", "SA9", "千葉", "A01"]]))
    assert "1件を取り込みました" in upload(client, "stores", "s.csv", csv_bytes([["店舗コード", "店舗名", "サブエリアコード", "開店", "閉店", "電話", "レジ台数"], ["S010", "船橋", "SA9", "9:00", "26:00", "047-000-0000", "4"]]))
    st = con.execute("SELECT id, open_min, close_min, register_count FROM org_unit WHERE code='S010'").fetchone()
    assert tuple(st[1:]) == (540, 1560, 4)
    assert con.execute("SELECT COUNT(*) FROM department WHERE store_id=?", (st[0],)).fetchone()[0] == 1
    page = upload(client, "employees", "e.xlsx", xlsx_bytes([
        ["従業員コード", "氏名", "店舗コード", "部門", "雇用区分", "役職", "時給", "生年月日", "月最小時間", "月最大時間", "公休日数", "最大連勤"],
        ["0901", "船橋 一郎", "S010", "共通", "パート", "スタッフ", 1200, "1990-05-01", 60, 120, 10, 4],
        ["0902", "存在 しない", "S999", "", "", "", "", "", "", "", "", ""]]))
    assert "1件を取り込みました" in page and "店舗コードが見つかりません" in page
    e = con.execute("SELECT home_store_id, wage, max_hours, max_consecutive FROM employee WHERE code='0901'").fetchone()
    assert tuple(e) == (st[0], 1200, 120, 4)


# D-6
def test_exports(client, con, password):
    browser_login(client, "tokyo01", password)
    month = "2026-11"
    x = client.get(f"/mgr/export/monthly?month={month}&fmt=xlsx")
    assert x.headers["content-type"].startswith("application/vnd.openxmlformats")
    wb = load_workbook(io.BytesIO(x.content))
    ws = wb.worksheets[0]
    header = [c.value for c in ws[1]]
    assert header[:3] == ["従業員コード", "氏名", "11/1(日)"] and header[-1] == "勤務時間" and len(header) == 2 + 30 + 1
    assert wb.sheetnames[1] == "シフトパターン"
    n_emp = ws.max_row - 1
    assert n_emp >= 20
    c = client.get(f"/mgr/export/monthly?month={month}&fmt=csv").content.decode("utf-8-sig")
    rows = list(csv.reader(io.StringIO(c)))
    assert rows[0] == ["従業員コード", "氏名", "日付", "シフト", "開始", "終了", "休憩(分)", "休日区分"]
    assert len(rows) - 1 == n_emp * 30
    # payroll: column map and rounding (in rounded up, out rounded down)
    con.execute("UPDATE tenant SET payroll_columns='employee_code,date,start,end,work_min', payroll_rounding=15 WHERE slug='demo'")
    e = con.execute("SELECT id, code FROM employee WHERE home_store_id=? ORDER BY code LIMIT 1", (store_id(con),)).fetchone()
    s = con.execute("SELECT date, break_min FROM shift WHERE employee_id=? AND date LIKE ? AND start_min IS NOT NULL ORDER BY date LIMIT 1", (e[0], month + "%")).fetchone()
    con.execute("INSERT OR REPLACE INTO attendance VALUES (?,?,?,?)", (e[0], s[0], 9 * 60 + 2, 17 * 60 + 58))
    con.commit()
    p = list(csv.reader(io.StringIO(client.get(f"/mgr/export/payroll?month={month}").content.decode("utf-8-sig"))))
    assert p[0] == ["employee_code", "date", "start", "end", "work_min"]
    row = next(r for r in p[1:] if r[0] == e[1] and r[1] == s[0])
    assert row[2] == "9:15" and row[3] == "17:45"
    assert int(row[4]) == 17 * 60 + 45 - (9 * 60 + 15) - (s[1] or 0)


# O-10
def test_attendance_actuals(client, con, password):
    browser_login(client, "tokyo01", password)
    e = con.execute("SELECT id, code FROM employee WHERE home_store_id=? ORDER BY code LIMIT 1", (store_id(con),)).fetchone()
    s = con.execute("SELECT date, start_min, end_min FROM shift WHERE employee_id=? AND date LIKE '2026-11%' AND start_min IS NOT NULL ORDER BY date LIMIT 1", (e[0],)).fetchone()
    from kumishift import timeutil as T
    page = upload(client, "attendance", "a.csv", csv_bytes([["従業員コード", "日付", "出勤", "退勤"], [e[1], s[0], T.fmt_hm(s[1]), T.fmt_hm(s[2] + 30)]]))
    assert "1件を取り込みました" in page
    from kumishift.io_files import plan_vs_actual
    row = next(r for r in plan_vs_actual(con, store_id(con), "2026-11") if r["code"] == e[1] and r["date"] == s[0])
    assert row["diff_min"] == 30
    assert "予実管理" in client.get("/mgr/actual?month=2026-11").text
