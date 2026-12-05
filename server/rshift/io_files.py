"""ファイル入出力: CSV/Excel uploads and exports (SPEC §11.9). Column layouts are our design [D]; vendor formats are UNKNOWN."""
from __future__ import annotations

import csv
import datetime as dt
import io

from openpyxl import Workbook, load_workbook

from . import timeutil as T
from .db import all_, one
from .domain import SYMBOLS, recompute_kenmu

LAYOUTS = {
    "employees": ["従業員コード", "氏名", "店舗コード", "部門", "雇用区分", "役職", "時給", "生年月日", "月最小時間", "月最大時間", "公休日数", "最大連勤"],
    "stores": ["店舗コード", "店舗名", "サブエリアコード", "開店", "閉店", "電話", "レジ台数"],
    "org": ["区分", "コード", "名称", "親コード"],
    "task_priority": ["従業員コード", "作業名", "優先度"],
    "pattern_priority": ["従業員コード", "シフトコード", "優先度"],
    "past_shifts": ["従業員コード", "日付", "開始", "終了", "休憩", "休日区分"],
    "pos": ["店舗コード", "日付", "時", "売上", "点数", "客数"],
    "attendance": ["従業員コード", "日付", "出勤", "退勤"],
    "weather": ["店舗コード", "日付", "天気", "最高気温", "降水量", "予報"],
    "drivers": ["店舗コード", "日付", "区分", "値"],
    "register_actual": ["店舗コード", "日付", "時", "開設台数"],
    "task_actual": ["従業員コード", "日付", "開始", "終了", "作業名"],
}
DRIVER_LABEL = {"売上予算": "budget", "呼量": "calls", "宿泊予約数": "bookings", "budget": "budget", "calls": "calls", "bookings": "bookings"}
LEVEL = {"ブロック": 1, "エリア": 2, "サブエリア": 3}


def read_rows(filename: str, data: bytes) -> list[dict]:
    if filename.lower().endswith((".xlsx", ".xlsm")):
        ws = load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[0]
        it = ws.iter_rows(values_only=True)
        head = [str(h).strip() if h is not None else "" for h in next(it)]
        out = []
        for r in it:
            if r is None or all(v is None for v in r):
                continue
            out.append({h: ("" if v is None else (v.strftime("%Y-%m-%d") if isinstance(v, (dt.date, dt.datetime)) else
                                                    (v.strftime("%H:%M") if isinstance(v, dt.time) else str(v)).strip()))
                        for h, v in zip(head, r)})
        return out
    text = data.decode("utf-8-sig") if data[:3] == b"\xef\xbb\xbf" else _decode(data)
    return [{(k or "").strip(): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(io.StringIO(text))]


def _decode(data: bytes) -> str:
    for enc in ("utf-8", "cp932"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


def _emp(con, tenant_id, code):
    return one(con, "SELECT * FROM employee WHERE tenant_id=? AND code=?", tenant_id, code)


def import_kind(con, tenant_id: int, kind: str, rows: list[dict]) -> dict:
    ok, errors = 0, []
    for i, r in enumerate(rows, start=2):
        try:
            if kind == "task_priority" or kind == "pattern_priority":
                e = _emp(con, tenant_id, r["従業員コード"])
                sym = r.get("優先度", "")
                if not e:
                    raise ValueError("従業員コードが見つかりません")
                if sym not in SYMBOLS:
                    raise ValueError(f"優先度は ◎○△× または空白です: {sym}")
                if kind == "task_priority":
                    t = one(con, "SELECT id FROM task WHERE store_id=? AND name=?", e["home_store_id"], r["作業名"])
                    if not t:
                        raise ValueError("作業名が見つかりません")
                    con.execute("INSERT OR REPLACE INTO emp_task_priority VALUES (?,?,?)", (e["id"], t["id"], sym))
                else:
                    p = one(con, "SELECT id FROM shift_pattern WHERE store_id=? AND code=?", e["home_store_id"], r["シフトコード"])
                    if not p:
                        raise ValueError("シフトコードが見つかりません")
                    con.execute("INSERT OR REPLACE INTO emp_pattern_priority VALUES (?,?,?)", (e["id"], p["id"], sym))
            elif kind == "employees":
                st = one(con, "SELECT id FROM org_unit WHERE tenant_id=? AND code=? AND level=4", tenant_id, r["店舗コード"])
                if not st:
                    raise ValueError("店舗コードが見つかりません")
                dpt = one(con, "SELECT id FROM department WHERE store_id=? AND name=?", st["id"], r.get("部門") or "共通")
                vals = (r["氏名"], st["id"], dpt["id"] if dpt else None, r.get("雇用区分") or "パート", r.get("役職") or "スタッフ",
                        int(r.get("時給") or 1100), r.get("生年月日") or None, int(r.get("月最小時間") or 0), int(r.get("月最大時間") or 160),
                        int(r.get("公休日数") or 9), int(r.get("最大連勤") or 5))
                if _emp(con, tenant_id, r["従業員コード"]):
                    con.execute("""UPDATE employee SET name=?, home_store_id=?, dept_id=?, emp_type=?, position=?, wage=?, birthdate=?,
                                   min_hours=?, max_hours=?, days_off=?, max_consecutive=? WHERE tenant_id=? AND code=?""",
                                (*vals, tenant_id, r["従業員コード"]))
                else:
                    con.execute("""INSERT INTO employee(name, home_store_id, dept_id, emp_type, position, wage, birthdate, min_hours, max_hours,
                                   days_off, max_consecutive, tenant_id, code) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""", (*vals, tenant_id, r["従業員コード"]))
            elif kind == "org":
                lvl = LEVEL[r["区分"]]
                parent = one(con, "SELECT id FROM org_unit WHERE tenant_id=? AND code=?", tenant_id, r["親コード"]) if r.get("親コード") else None
                if lvl > 1 and not parent:
                    raise ValueError("親コードが見つかりません")
                con.execute("""INSERT INTO org_unit(tenant_id, level, parent_id, code, name) VALUES (?,?,?,?,?)
                               ON CONFLICT(tenant_id, code) DO UPDATE SET name=excluded.name, parent_id=excluded.parent_id, level=excluded.level""",
                            (tenant_id, lvl, parent["id"] if parent else None, r["コード"], r["名称"]))
            elif kind == "stores":
                parent = one(con, "SELECT id FROM org_unit WHERE tenant_id=? AND code=? AND level=3", tenant_id, r["サブエリアコード"])
                if not parent:
                    raise ValueError("サブエリアコードが見つかりません")
                con.execute("""INSERT INTO org_unit(tenant_id, level, parent_id, code, name, open_min, close_min, phone, register_count)
                               VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(tenant_id, code) DO UPDATE SET name=excluded.name, parent_id=excluded.parent_id,
                               open_min=excluded.open_min, close_min=excluded.close_min, phone=excluded.phone, register_count=excluded.register_count""",
                            (tenant_id, 4, parent["id"], r["店舗コード"], r["店舗名"], T.parse_hm(r.get("開店") or "9:00"),
                             T.parse_hm(r.get("閉店") or "21:00"), r.get("電話"), int(r.get("レジ台数") or 0)))
                sid = one(con, "SELECT id FROM org_unit WHERE tenant_id=? AND code=?", tenant_id, r["店舗コード"])["id"]
                con.execute("INSERT OR IGNORE INTO department(store_id, name) VALUES (?, '共通')", (sid,))
            elif kind == "past_shifts":
                e = _emp(con, tenant_id, r["従業員コード"])
                if not e:
                    raise ValueError("従業員コードが見つかりません")
                a, b = T.parse_hm(r.get("開始")), T.parse_hm(r.get("終了"))
                hol = None
                if a is None:
                    h = one(con, "SELECT id FROM holiday_type WHERE tenant_id=? AND (code=? OR name=?)", tenant_id, r.get("休日区分") or "公", r.get("休日区分") or "公休")
                    hol = h["id"] if h else None
                con.execute("""INSERT OR REPLACE INTO shift(store_id, dept_id, employee_id, date, start_min, end_min, break_min, holiday_type_id, source, locked)
                               VALUES (?,?,?,?,?,?,?,?, 'import', 1)""",
                            (e["home_store_id"], e["dept_id"], e["id"], r["日付"], a, b, int(r.get("休憩") or 0), hol))
            elif kind == "pos":
                st = one(con, "SELECT id FROM org_unit WHERE tenant_id=? AND code=?", tenant_id, r["店舗コード"])
                if not st:
                    raise ValueError("店舗コードが見つかりません")
                con.execute("INSERT OR REPLACE INTO pos_hourly VALUES (?,?,?,?,?,?)",
                            (st["id"], r["日付"], int(r["時"]), int(float(r["売上"])), int(float(r["点数"])), int(float(r.get("客数") or 0))))
            elif kind == "attendance":
                e = _emp(con, tenant_id, r["従業員コード"])
                if not e:
                    raise ValueError("従業員コードが見つかりません")
                con.execute("INSERT OR REPLACE INTO attendance VALUES (?,?,?,?)", (e["id"], r["日付"], T.parse_hm(r.get("出勤")), T.parse_hm(r.get("退勤"))))
            elif kind in ("weather", "drivers", "register_actual"):
                st = one(con, "SELECT id FROM org_unit WHERE tenant_id=? AND code=? AND level=4", tenant_id, r["店舗コード"])
                if not st:
                    raise ValueError("店舗コードが見つかりません")
                dt.date.fromisoformat(r["日付"])
                if kind == "weather":
                    if r["天気"] not in ("晴", "曇", "雨", "雪"):
                        raise ValueError(f"天気は 晴・曇・雨・雪 のいずれかです: {r['天気']}")
                    con.execute("INSERT OR REPLACE INTO weather VALUES (?,?,?,?,?,?)",
                                (st["id"], r["日付"], r["天気"], float(r["最高気温"]) if r.get("最高気温") else None,
                                 float(r["降水量"]) if r.get("降水量") else None, 1 if r.get("予報") in ("1", "予報", "○") else 0))
                elif kind == "drivers":
                    k = DRIVER_LABEL.get(r["区分"])
                    if not k:
                        raise ValueError(f"区分は 売上予算・呼量・宿泊予約数 のいずれかです: {r['区分']}")
                    con.execute("INSERT OR REPLACE INTO driver_value VALUES (?,?,?,?)", (st["id"], r["日付"], k, float(r["値"])))
                else:
                    con.execute("INSERT OR REPLACE INTO register_actual VALUES (?,?,?,?)", (st["id"], r["日付"], int(r["時"]), int(r["開設台数"])))
            elif kind == "task_actual":
                e = _emp(con, tenant_id, r["従業員コード"])
                if not e:
                    raise ValueError("従業員コードが見つかりません")
                tk = one(con, "SELECT id FROM task WHERE store_id=? AND name=?", e["home_store_id"], r["作業名"])
                if not tk:
                    raise ValueError("作業名が見つかりません")
                a, b = T.parse_hm(r["開始"]), T.parse_hm(r["終了"])
                if a is None or b is None or b <= a:
                    raise ValueError("開始・終了の時刻が正しくありません")
                con.execute("INSERT INTO task_actual(store_id, employee_id, date, start_min, end_min, task_id) VALUES (?,?,?,?,?,?)",
                            (e["home_store_id"], e["id"], r["日付"], a, b, tk["id"]))
            else:
                raise ValueError(f"unknown kind {kind}")
            ok += 1
        except (KeyError, ValueError) as ex:
            errors.append(f"{i}行目: {ex}")
    if kind in ("org", "stores", "employees"):
        recompute_kenmu(con, tenant_id)
    con.commit()
    return {"ok": ok, "errors": errors}


def template_csv(kind: str) -> bytes:
    return ("﻿" + ",".join(LAYOUTS[kind]) + "\r\n").encode("utf-8")


def _cell_text(s: dict | None) -> str:
    if not s:
        return ""
    if s.get("start_min") is not None:
        return s.get("pcode") or f"{T.fmt_hm(s['start_min'])}-{T.fmt_hm(s['end_min'])}"
    return s.get("hcode") or ""


def monthly_export(con, store_id: int, month: str, fmt: str = "xlsx") -> bytes:
    from .domain import month_shifts, store_employees
    emps = store_employees(con, store_id)
    days = T.month_days(month)
    by = {(s["employee_id"], s["date"]): s for s in month_shifts(con, store_id, month)}
    if fmt == "csv":
        out = io.StringIO()
        w = csv.writer(out)
        w.writerow(["従業員コード", "氏名", "日付", "シフト", "開始", "終了", "休憩(分)", "休日区分"])
        for e in emps:
            for d in days:
                s = by.get((e["id"], d.isoformat()))
                w.writerow([e["code"], e["name"], d.isoformat(), (s or {}).get("pcode") or "", T.fmt_hm((s or {}).get("start_min")),
                            T.fmt_hm((s or {}).get("end_min")), (s or {}).get("break_min") or 0, (s or {}).get("hname") or ""])
        return ("﻿" + out.getvalue()).encode("utf-8")
    wb = Workbook()
    ws = wb.active
    ws.title = f"月間シフト表 {month}"
    ws.append(["従業員コード", "氏名"] + [f"{d.month}/{d.day}({T.WEEKDAY_JA[d.weekday()]})" for d in days] + ["勤務時間"])
    for e in emps:
        mins = 0
        row = [e["code"], e["name"]]
        for d in days:
            s = by.get((e["id"], d.isoformat()))
            row.append(_cell_text(s))
            if s and s.get("start_min") is not None:
                mins += s["end_min"] - s["start_min"] - (s["break_min"] or 0)
        ws.append(row + [round(mins / 60, 2)])
    pats = wb.create_sheet("シフトパターン")
    pats.append(["コード", "名称", "開始", "終了", "休憩"])
    for p in all_(con, "SELECT * FROM shift_pattern WHERE store_id=? ORDER BY start_min", store_id):
        pats.append([p["code"], p["name"], T.fmt_hm(p["start_min"]), T.fmt_hm(p["end_min"]), p["break_min"]])
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


def settings_export(con, store_id: int) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "担当作業"
    tasks = all_(con, "SELECT * FROM task WHERE store_id=? ORDER BY rank, id", store_id)
    ws.append(["従業員コード", "氏名"] + [t["name"] for t in tasks])
    pr = {(r["employee_id"], r["task_id"]): r["symbol"] for r in all_(con, "SELECT * FROM emp_task_priority")}
    emps = all_(con, "SELECT * FROM employee WHERE home_store_id=? ORDER BY code", store_id)
    for e in emps:
        ws.append([e["code"], e["name"]] + [pr.get((e["id"], t["id"]), "") for t in tasks])
    ws2 = wb.create_sheet("勤務可能シフト")
    pats = all_(con, "SELECT * FROM shift_pattern WHERE store_id=? ORDER BY start_min", store_id)
    pp = {(r["employee_id"], r["pattern_id"]): r["symbol"] for r in all_(con, "SELECT * FROM emp_pattern_priority")}
    ws2.append(["従業員コード", "氏名"] + [p["code"] for p in pats])
    for e in emps:
        ws2.append([e["code"], e["name"]] + [pp.get((e["id"], p["id"]), "") for p in pats])
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


def _round(v: int | None, unit: int, up: bool) -> int | None:
    if v is None or unit <= 1:
        return v
    return -(-v // unit) * unit if up else (v // unit) * unit


def payroll_csv(con, tenant_id: int, store_id: int, month: str) -> bytes:
    """Payroll link CSV: configurable columns + rounding (clock-in rounded up, clock-out rounded down)."""
    t = one(con, "SELECT * FROM tenant WHERE id=?", tenant_id)
    cols = [c.strip() for c in t["payroll_columns"].split(",") if c.strip()]
    unit = t["payroll_rounding"] or 1
    days = T.month_days(month)
    rows = all_(con, """SELECT s.*, e.code AS employee_code, e.name, e.wage, a.clock_in, a.clock_out FROM shift s JOIN employee e ON e.id=s.employee_id
                        LEFT JOIN attendance a ON a.employee_id=s.employee_id AND a.date=s.date
                        WHERE s.store_id=? AND s.date BETWEEN ? AND ? AND s.start_min IS NOT NULL ORDER BY e.code, s.date""",
                    store_id, days[0].isoformat(), days[-1].isoformat())
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(cols)
    for r in rows:
        a = _round(r["clock_in"] if r["clock_in"] is not None else r["start_min"], unit, True)
        b = _round(r["clock_out"] if r["clock_out"] is not None else r["end_min"], unit, False)
        rec = {"employee_code": r["employee_code"], "name": r["name"], "date": r["date"], "start": T.fmt_hm(a), "end": T.fmt_hm(b),
               "break_min": r["break_min"] or 0, "work_min": max(0, b - a - (r["break_min"] or 0)),
               "wage": r["wage"], "pay": round(max(0, b - a - (r["break_min"] or 0)) / 60 * r["wage"])}
        w.writerow([rec.get(c, "") for c in cols])
    return ("﻿" + out.getvalue()).encode("utf-8")


def plan_vs_actual(con, store_id: int, month: str) -> list[dict]:
    days = T.month_days(month)
    rows = all_(con, """SELECT s.date, s.start_min, s.end_min, e.code, e.name, a.clock_in, a.clock_out FROM shift s
                        JOIN employee e ON e.id=s.employee_id LEFT JOIN attendance a ON a.employee_id=s.employee_id AND a.date=s.date
                        WHERE s.store_id=? AND s.date BETWEEN ? AND ? AND s.start_min IS NOT NULL ORDER BY s.date, e.code""",
                    store_id, days[0].isoformat(), days[-1].isoformat())
    for r in rows:
        r["plan_min"] = r["end_min"] - r["start_min"]
        r["actual_min"] = (r["clock_out"] - r["clock_in"]) if r["clock_in"] is not None and r["clock_out"] is not None else None
        r["diff_min"] = (r["actual_min"] - r["plan_min"]) if r["actual_min"] is not None else None
    return rows
