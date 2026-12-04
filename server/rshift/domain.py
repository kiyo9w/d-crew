"""Domain services shared by routes and engines (SPEC §4)."""
from __future__ import annotations

import collections
import datetime as dt
import json

from . import timeutil as T
from .db import all_, one

PRIORITY_WEIGHT = {"◎": 0, "○": 2, "△": 6}
ASSIGNABLE = set(PRIORITY_WEIGHT)
SYMBOLS = ["◎", "○", "△", "", "×"]


# ---------- org & 兼務レベル (E-17) ----------
def ancestors(con, unit_id: int) -> list[int]:
    out, cur = [], unit_id
    while cur is not None:
        out.append(cur)
        r = one(con, "SELECT parent_id FROM org_unit WHERE id=?", cur)
        cur = r["parent_id"] if r else None
    return out


def kenmu_level(con, home_store: int, other_store: int) -> int:
    """0 none, 1 same subarea, 2 same area, 3 same block, 4 cross-block."""
    if home_store == other_store:
        return 0
    a, b = ancestors(con, home_store), set(ancestors(con, other_store))
    for u in a[1:]:
        if u in b:
            lvl = one(con, "SELECT level FROM org_unit WHERE id=?", u)["level"]
            return {3: 1, 2: 2, 1: 3}.get(lvl, 4)
    return 4


def recompute_kenmu(con, tenant_id: int) -> int:
    """Recalculate and update only rows whose stored value differs (prtimes 147). Returns rows changed."""
    changed = 0
    rows = all_(con, """SELECT c.employee_id, c.store_id, c.kenmu_level, e.home_store_id FROM concurrent_store c
                       JOIN employee e ON e.id=c.employee_id WHERE e.tenant_id=?""", tenant_id)
    for r in rows:
        want = kenmu_level(con, r["home_store_id"], r["store_id"])
        if want != r["kenmu_level"]:
            con.execute("UPDATE concurrent_store SET kenmu_level=? WHERE employee_id=? AND store_id=?",
                        (want, r["employee_id"], r["store_id"]))
            changed += 1
    con.commit()
    return changed


def stores(con, tenant_id: int, under: int | None = None) -> list[dict]:
    rows = all_(con, "SELECT * FROM org_unit WHERE tenant_id=? AND level=4 ORDER BY code", tenant_id)
    if under:
        rows = [r for r in rows if under in ancestors(con, r["id"])]
    return rows


def org_path(con, store_id: int) -> dict:
    out = {}
    for u in ancestors(con, store_id):
        r = one(con, "SELECT level,name,id FROM org_unit WHERE id=?", u)
        out[{1: "block", 2: "area", 3: "subarea", 4: "store"}[r["level"]]] = r
    return out


def store_employees(con, store_id: int, dept_id: int | None = None, include_concurrent=True) -> list[dict]:
    q = "SELECT e.*, 0 AS is_concurrent, NULL AS kenmu_level FROM employee e WHERE e.home_store_id=? AND e.active=1"
    args: list = [store_id]
    if dept_id:
        q += " AND (e.dept_id=? OR e.dept_id IS NULL)"
        args.append(dept_id)
    rows = all_(con, q + " ORDER BY e.code", *args)
    if include_concurrent:
        rows += all_(con, """SELECT e.*, 1 AS is_concurrent, c.kenmu_level FROM employee e
                             JOIN concurrent_store c ON c.employee_id=e.id WHERE c.store_id=? AND e.active=1 ORDER BY e.code""",
                     store_id)
    return rows


# ---------- required person-hours row model (E-19, D-2) ----------
def required_rows(con, store_id: int, dept_id: int, day_type: str, task_id: int | None = None) -> list[dict]:
    q = "SELECT * FROM required_row WHERE store_id=? AND dept_id=? AND day_type=? AND task_id IS ? ORDER BY ord, start_min"
    return all_(con, q, store_id, dept_id, day_type, task_id)


def rows_to_counts(rows: list[dict], n_slots: int = 30 * 4) -> list[int]:
    c = [0] * n_slots
    for r in rows:
        for s in T.slots(r["start_min"], r["end_min"]):
            if 0 <= s < n_slots:
                c[s] += 1
    return c


def counts_to_rows(counts: list[int]) -> list[tuple[int, int]]:
    """Greedy stacking: convert a per-slot headcount curve into the fewest (start,end) rows."""
    rows, open_ = [], []
    for s, need in enumerate(counts + [0]):
        while len(open_) > need:
            st = open_.pop()
            rows.append((st * T.SLOT, s * T.SLOT))
        while len(open_) < need:
            open_.append(s)
    return sorted(rows)


def person_hours(counts: list[int]) -> float:
    return sum(counts) * T.SLOT / 60


def required_counts_for_date(con, store_id: int, dept_id: int, d: dt.date, task_id: int | None = None) -> list[int]:
    dated = all_(con, "SELECT * FROM required_date_row WHERE store_id=? AND dept_id=? AND date=? AND task_id IS ?",
                 store_id, dept_id, d.isoformat(), task_id)
    if dated:
        return rows_to_counts(dated)
    return rows_to_counts(required_rows(con, store_id, dept_id, T.day_type(con, store_id, d), task_id))


# ---------- shifts ----------
def shift_work_min(s: dict) -> int:
    if s.get("start_min") is None or s.get("end_min") is None:
        return 0
    return max(0, s["end_min"] - s["start_min"] - (s.get("break_min") or 0))


def month_shifts(con, store_id: int, month: str) -> list[dict]:
    days = T.month_days(month)
    return all_(con, """SELECT s.*, p.code AS pcode, p.name AS pname, h.code AS hcode, h.name AS hname, h.kind AS hkind
                        FROM shift s LEFT JOIN shift_pattern p ON p.id=s.pattern_id LEFT JOIN holiday_type h ON h.id=s.holiday_type_id
                        WHERE s.store_id=? AND s.date BETWEEN ? AND ?""", store_id, days[0].isoformat(), days[-1].isoformat())


def employee_shifts(con, emp_id: int, d_from: str, d_to: str) -> list[dict]:
    return all_(con, """SELECT s.*, p.code AS pcode, h.code AS hcode, h.name AS hname, h.kind AS hkind, o.name AS store_name
                        FROM shift s LEFT JOIN shift_pattern p ON p.id=s.pattern_id LEFT JOIN holiday_type h ON h.id=s.holiday_type_id
                        JOIN org_unit o ON o.id=s.store_id WHERE s.employee_id=? AND s.date BETWEEN ? AND ? ORDER BY s.date""",
                emp_id, d_from, d_to)


def is_confirmed(con, store_id: int, month: str) -> bool:
    r = one(con, "SELECT confirmed_at FROM month_status WHERE store_id=? AND month=?", store_id, month)
    return bool(r and r["confirmed_at"])


def coverage_counts(con, store_id: int, d: dt.date, dept_id: int | None = None) -> list[int]:
    q = "SELECT * FROM shift WHERE store_id=? AND date=? AND start_min IS NOT NULL"
    args: list = [store_id, d.isoformat()]
    if dept_id:
        q += " AND (dept_id=? OR dept_id IS NULL)"
        args.append(dept_id)
    c = [0] * 120
    for s in all_(con, q, *args):
        for sl in T.slots(s["start_min"], s["end_min"]):
            if sl < 120:
                c[sl] += 1
        # breaks recorded in assignment remove coverage
    for b in all_(con, "SELECT * FROM assignment WHERE store_id=? AND date=? AND kind='break'", store_id, d.isoformat()):
        for sl in T.slots(b["start_min"], b["end_min"]):
            if sl < 120:
                c[sl] = max(0, c[sl] - 1)
    return c


def leave_counts(con, emp_id: int, month: str, fiscal_start: int = 4) -> list[dict]:
    """Per holiday type: days this month and fiscal-year-to-date (prtimes 159, D-7)."""
    days = T.month_days(month)
    fy = T.fiscal_year(days[0], fiscal_start)
    fy_start = dt.date(fy, fiscal_start, 1).isoformat()
    rows = all_(con, """SELECT h.code, h.name,
                          SUM(CASE WHEN s.date BETWEEN ? AND ? THEN 1 ELSE 0 END) AS month_days,
                          SUM(CASE WHEN s.date BETWEEN ? AND ? THEN 1 ELSE 0 END) AS fy_days
                        FROM holiday_type h LEFT JOIN shift s ON s.holiday_type_id=h.id AND s.employee_id=?
                        WHERE h.tenant_id=(SELECT tenant_id FROM employee WHERE id=?) GROUP BY h.id ORDER BY h.id""",
                days[0].isoformat(), days[-1].isoformat(), fy_start, days[-1].isoformat(), emp_id, emp_id)
    return [{**r, "month_days": r["month_days"] or 0, "fy_days": r["fy_days"] or 0} for r in rows]


def queue_push(con, tenant_id: int, emp_id: int, title: str, body: str, url: str, sound: str = "1") -> int:
    """FCM-shaped payload into the outbox (01-staff-app.md §Push). Only for staff with notifications on."""
    emp = one(con, "SELECT notify FROM employee WHERE id=?", emp_id)
    if not emp or not emp["notify"]:
        return 0
    tokens = all_(con, """SELECT d.token FROM device_token d JOIN app_user u ON u.id=d.user_id WHERE u.employee_id=?""", emp_id) or [{"token": None}]
    payload = json.dumps({"notification": {"title": title, "body": body, "sound": sound}, "data": {"url": url}}, ensure_ascii=False)
    for t in tokens:
        con.execute("INSERT INTO push_outbox(tenant_id, employee_id, token, payload, created_at) VALUES (?,?,?,?,?)",
                    (tenant_id, emp_id, t["token"], payload, T.now().isoformat()))
    return len(tokens)


def skill_counts_by_slot(con, store_id: int, d: dt.date, skill_id: int, min_level: int = 1) -> list[int]:
    c = [0] * 120
    q = """SELECT s.* FROM shift s JOIN emp_skill k ON k.employee_id=s.employee_id
           WHERE s.store_id=? AND s.date=? AND s.start_min IS NOT NULL AND k.skill_id=? AND k.level>=?"""
    for s in all_(con, q, store_id, d.isoformat(), skill_id, min_level):
        for sl in T.slots(s["start_min"], s["end_min"]):
            if sl < 120:
                c[sl] += 1
    return c


def skill_check(con, store_id: int, month: str) -> dict:
    """人員配置チェック (E-19): fill rate per skill requirement × day, with hourly drill-down."""
    reqs = all_(con, """SELECT r.*, k.name AS skill_name, k.category FROM skill_requirement r JOIN skill k ON k.id=r.skill_id
                        WHERE r.store_id=? ORDER BY k.category, k.name""", store_id)
    by_skill: dict = collections.OrderedDict()
    for r in reqs:
        by_skill.setdefault(r["skill_id"], {"skill_id": r["skill_id"], "name": r["skill_name"], "category": r["category"], "reqs": []})["reqs"].append(r)
    days = T.month_days(month)
    out = []
    for sk in by_skill.values():
        row = {"skill_id": sk["skill_id"], "name": sk["name"], "category": sk["category"], "days": []}
        for d in days:
            have = skill_counts_by_slot(con, store_id, d, sk["skill_id"], min(r["min_level"] for r in sk["reqs"]))
            need = [0] * 120
            for r in sk["reqs"]:
                for sl in T.slots(r["start_min"], r["end_min"]):
                    need[sl] += r["headcount"]
            need_ph = sum(need) / 4
            have_ph = sum(min(h, n) for h, n in zip(have, need)) / 4
            hours = []
            for h in range(24):
                n = max(need[h * 4:h * 4 + 4] or [0])
                if n:
                    got = min(have[h * 4:h * 4 + 4])
                    hours.append({"hour": h, "need": n, "have": got, "rate": round(100 * min(got, n) / n)})
            row["days"].append({"date": d.isoformat(), "need_ph": need_ph, "have_ph": have_ph,
                                "rate": round(100 * have_ph / need_ph, 1) if need_ph else None, "hours": hours})
        rates = [x["rate"] for x in row["days"] if x["rate"] is not None]
        row["avg"] = round(sum(rates) / len(rates), 1) if rates else None
        out.append(row)
    return {"rows": out, "days": [d.isoformat() for d in days]}


def band(rate: float | None) -> str:
    if rate is None:
        return "none"
    if rate < 50:
        return "b0"
    if rate < 80:
        return "b1"
    if rate < 90:
        return "b2"
    if rate < 100:
        return "b3"
    return "b4"
