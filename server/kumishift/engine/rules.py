"""労基ルール — labor-rule checks and HQ rollup (SPEC §9)."""
from __future__ import annotations

import collections
import datetime as dt

from .. import timeutil as T
from ..db import all_, one

DEFAULT_RULES = [
    ("R01", "1日の労働時間が8時間を超えています", 480),
    ("R02", "週の労働時間が40時間を超えています", 2400),
    ("R03", "連続勤務日数の上限を超えています", None),
    ("R04", "4週間で4日以上の休日が確保されていません", 4),
    ("R05", "勤務間インターバルが11時間未満です", 660),
    ("R06", "18歳未満の深夜勤務（22時〜5時）があります", None),
    ("R07", "月間労働時間が契約上限を超えています", None),
    ("R08", "6時間を超える勤務に必要な休憩がありません", None),
]


def seed_rules(con, tenant_id: int) -> None:
    con.executemany("INSERT OR IGNORE INTO labor_rule(tenant_id, code, name, enabled, param) VALUES (?,?,?,?,?)",
                    [(tenant_id, c, n, 1, p) for c, n, p in DEFAULT_RULES])


def _age(birth: str | None, on: dt.date) -> int | None:
    if not birth:
        return None
    b = dt.date.fromisoformat(birth)
    return on.year - b.year - ((on.month, on.day) < (b.month, b.day))


def check_store_month(con, store_id: int, month: str) -> list[dict]:
    """Return violations: {employee_id, date|None, code, message}."""
    store = one(con, "SELECT tenant_id FROM org_unit WHERE id=?", store_id)
    rules = {r["code"]: r for r in all_(con, "SELECT * FROM labor_rule WHERE tenant_id=? AND enabled=1", store["tenant_id"])}
    days = T.month_days(month)
    lo = (days[0] - dt.timedelta(days=27)).isoformat()
    emps = {r["employee_id"] for r in all_(con, "SELECT DISTINCT employee_id FROM shift WHERE store_id=? AND date BETWEEN ? AND ?",
                                           store_id, days[0].isoformat(), days[-1].isoformat())}
    out = []
    for eid in sorted(emps):
        e = one(con, "SELECT * FROM employee WHERE id=?", eid)
        rows = all_(con, "SELECT * FROM shift WHERE employee_id=? AND date BETWEEN ? AND ? ORDER BY date", eid, lo, days[-1].isoformat())
        work = {r["date"]: r for r in rows if r["start_min"] is not None}
        in_month = lambda d: days[0].isoformat() <= d <= days[-1].isoformat()  # noqa: E731

        def add(code, date, extra=""):
            if code in rules:
                out.append({"employee_id": eid, "date": date, "code": code, "message": rules[code]["name"] + extra})

        for d, s in work.items():
            if not in_month(d):
                continue
            span = s["end_min"] - s["start_min"]
            wmin = span - (s["break_min"] or 0)
            if wmin > (rules.get("R01", {}).get("param") or 480):
                add("R01", d, f"（{wmin / 60:.1f}h）")
            if span > 360 and (s["break_min"] or 0) < T.required_break(span):
                add("R08", d)
            age = _age(e["birthdate"], dt.date.fromisoformat(d))
            if age is not None and age < 18 and (s["end_min"] > 22 * 60 or s["start_min"] < 5 * 60):
                add("R06", d)
            prev = (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat()
            if prev in work and s["start_min"] + 1440 - work[prev]["end_min"] < (rules.get("R05", {}).get("param") or 660):
                add("R05", d)
        # consecutive days
        mc = e["max_consecutive"] or 6
        streak = 0
        d = dt.date.fromisoformat(lo)
        while d <= days[-1]:
            streak = streak + 1 if d.isoformat() in work else 0
            if streak == mc + 1 and in_month(d.isoformat()):
                add("R03", d.isoformat(), f"（{streak}連勤）")
            d += dt.timedelta(days=1)
        # 4 days off per 28 days, sliding windows that end in this month
        for end in days[::7] + [days[-1]]:
            st = end - dt.timedelta(days=27)
            offs = sum(1 for k in range(28) if (st + dt.timedelta(days=k)).isoformat() not in work)
            if offs < (rules.get("R04", {}).get("param") or 4):
                add("R04", end.isoformat(), f"（{offs}日）")
                break
        # weekly 40h (Mon-Sun weeks touching the month)
        wk = collections.defaultdict(int)
        for dd, s in work.items():
            dd_ = dt.date.fromisoformat(dd)
            wk[dd_ - dt.timedelta(days=dd_.weekday())] += s["end_min"] - s["start_min"] - (s["break_min"] or 0)
        for mon, mins in sorted(wk.items()):
            if mins > (rules.get("R02", {}).get("param") or 2400) and any(in_month((mon + dt.timedelta(days=k)).isoformat()) for k in range(7)):
                add("R02", mon.isoformat(), f"（{mins / 60:.1f}h）")
        tot = sum(s["end_min"] - s["start_min"] - (s["break_min"] or 0) for dd, s in work.items() if in_month(dd))
        if e["max_hours"] and tot > e["max_hours"] * 60:
            add("R07", None, f"（{tot / 60:.1f}h / {e['max_hours']}h）")
    return out


def rollup(con, tenant_id: int, month: str) -> list[dict]:
    res = []
    for s in all_(con, "SELECT * FROM org_unit WHERE tenant_id=? AND level=4 ORDER BY code", tenant_id):
        v = check_store_month(con, s["id"], month)
        c = collections.Counter(x["code"] for x in v)
        res.append({"store_id": s["id"], "store": s["name"], "total": len(v), "by_code": dict(c)})
    return res
