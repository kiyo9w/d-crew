"""AIかんたん設定 — statistical inference of settings from past shifts (SPEC §7, E-20)."""
from __future__ import annotations

import collections
import datetime as dt
import json
import statistics

from .. import timeutil as T
from ..db import all_, one
from ..domain import counts_to_rows

PATTERN_SHARE = 0.05


def _snap(m: float) -> int:
    """Round to the 15-minute grid."""
    return int(round(m / T.SLOT)) * T.SLOT


def _pct(vals, q):
    vals = sorted(vals)
    if not vals:
        return None
    k = min(len(vals) - 1, max(0, int(round(q * (len(vals) - 1)))))
    return vals[k]


def run(con, store_id: int, dept_id: int, ref_from: str, ref_to: str, write: bool = True) -> dict:
    shifts = all_(con, """SELECT s.* FROM shift s WHERE s.store_id=? AND s.date BETWEEN ? AND ? AND s.start_min IS NOT NULL""",
                  store_id, ref_from, ref_to)
    if not shifts:
        return {"ok": False, "message": "参照期間にシフト実績がありません。"}
    d0, d1 = dt.date.fromisoformat(ref_from), dt.date.fromisoformat(ref_to)
    dates = [d0 + dt.timedelta(days=i) for i in range((d1 - d0).days + 1)]
    by_date = collections.defaultdict(list)
    for s in shifts:
        by_date[s["date"]].append(s)

    # 1) required headcount per day type x 15-min slot = median on-duty count
    per_type: dict = collections.defaultdict(list)
    for d in dates:
        c = [0] * 120
        for s in by_date.get(d.isoformat(), []):
            for sl in T.slots(s["start_min"], s["end_min"]):
                if sl < 120:
                    c[sl] += 1
        per_type[T.day_type(con, store_id, d)].append(c)
    required = {}
    for dtp, curves in per_type.items():
        med = [int(round(statistics.median(col))) for col in zip(*curves)]
        required[dtp] = counts_to_rows(med)

    # 2) shift patterns with >= 5 % share
    pairs = collections.Counter((s["start_min"], s["end_min"]) for s in shifts)
    total = sum(pairs.values())
    patterns = [(a, b, n) for (a, b), n in pairs.most_common() if n / total >= PATTERN_SHARE]

    # 3) per-employee working style
    by_emp = collections.defaultdict(list)
    for s in shifts:
        by_emp[s["employee_id"]].append(s)
    weeks = max(1, len(dates) / 7)
    months = sorted({d.strftime("%Y-%m") for d in dates})
    emp_out = {}
    for eid, rows in by_emp.items():
        starts = [r["start_min"] for r in rows]
        ends = [r["end_min"] for r in rows]
        wd = collections.Counter(dt.date.fromisoformat(r["date"]).weekday() for r in rows)
        usual = [k for k in range(7) if wd[k] / weeks >= 0.5]
        worked = {r["date"] for r in rows}
        offs = []
        for mo in months:
            mdays = [d for d in T.month_days(mo) if d0 <= d <= d1]
            if len(mdays) >= 28:
                offs.append(sum(1 for d in mdays if d.isoformat() not in worked))
        streak = best = 0
        for d in dates:
            streak = streak + 1 if d.isoformat() in worked else 0
            best = max(best, streak)
        hours = []
        for mo in months:
            mdays = [d for d in T.month_days(mo) if d0 <= d <= d1]
            if len(mdays) >= 28:
                hours.append(sum(r["end_min"] - r["start_min"] - (r["break_min"] or 0) for r in rows if r["date"][:7] == mo) / 60)
        # typical shift per weekday (median start/end) prefills the staff request form; the window above bounds the engine
        typical = {}
        for k in usual:
            ws = [r for r in rows if dt.date.fromisoformat(r["date"]).weekday() == k]
            typical[k] = (_snap(statistics.median(r["start_min"] for r in ws)), _snap(statistics.median(r["end_min"] for r in ws)))
        emp_out[eid] = {"win_start": _pct(starts, 0.1), "win_end": _pct(ends, 0.9), "weekdays": usual, "typical": typical,
                        "days_off": int(statistics.median(offs)) if offs else None, "max_consecutive": best,
                        "min_hours": int(min(hours)) if hours else None, "max_hours": int(max(hours) + 0.999) if hours else None}

    result = {"ok": True, "required_day_types": sorted(required), "patterns": [
        {"start": T.fmt_hm(a), "end": T.fmt_hm(b), "share": round(100 * n / total, 1)} for a, b, n in patterns],
        "employees": len(emp_out),
        "checklist": [
            {"title": "従業員の働き方に関する設定を登録しました。",
             "detail": "従業員ごとの働ける時間の範囲や入れるシフトのパターン、月間の公休日数や最大と思われる連続勤務日数などが該当します。"},
            {"title": "店舗のシフト作成に関連する設定を登録しました。",
             "detail": "曜日ごとにお店で必要と思われる人時や、使用頻度が高いと思われるシフトパターンなどが該当します。"}]}

    if write:
        for dtp, rows in required.items():
            con.execute("DELETE FROM required_row WHERE store_id=? AND dept_id=? AND day_type=? AND task_id IS NULL", (store_id, dept_id, dtp))
            con.executemany("INSERT INTO required_row(store_id, dept_id, day_type, task_id, start_min, end_min, ord) VALUES (?,?,?,?,?,?,?)",
                            [(store_id, dept_id, dtp, None, a, b, i) for i, (a, b) in enumerate(rows)])
        existing = {(p["start_min"], p["end_min"]) for p in all_(con, "SELECT * FROM shift_pattern WHERE store_id=?", store_id)}
        for a, b, _ in patterns:
            if (a, b) not in existing:
                code = f"A{T.fmt_hm(a).replace(':', '')}"
                h = b - a
                con.execute("INSERT OR IGNORE INTO shift_pattern(store_id, code, name, start_min, end_min, break_min) VALUES (?,?,?,?,?,?)",
                            (store_id, code, f"{T.fmt_hm(a)}〜{T.fmt_hm(b)}", a, b, T.required_break(h)))
        pats = all_(con, "SELECT * FROM shift_pattern WHERE store_id=?", store_id)
        for eid, v in emp_out.items():
            sets, args = [], []
            for k in ("win_start", "win_end", "days_off", "max_consecutive", "min_hours", "max_hours"):
                if v[k] is not None:
                    sets.append(f"{k}=?")
                    args.append(v[k])
            if sets:
                con.execute(f"UPDATE employee SET {', '.join(sets)} WHERE id=?", (*args, eid))
            for p in pats:
                if p["start_min"] >= v["win_start"] and p["end_min"] <= v["win_end"]:
                    con.execute("INSERT OR IGNORE INTO emp_pattern_priority(employee_id, pattern_id, symbol) VALUES (?,?,'○')", (eid, p["id"]))
            for k in range(7):
                if k in v["weekdays"]:
                    con.execute("INSERT OR REPLACE INTO weekday_default(employee_id, weekday, kind, start_min, end_min) VALUES (?,?,?,?,?)",
                                (eid, k, "work", *v["typical"][k]))
                else:
                    con.execute("INSERT OR REPLACE INTO weekday_default(employee_id, weekday, kind, start_min, end_min) VALUES (?,?,?,?,?)",
                                (eid, k, "off", None, None))
        con.execute("INSERT INTO setup_run(store_id, dept_id, ref_from, ref_to, ran_at, result) VALUES (?,?,?,?,?,?)",
                    (store_id, dept_id, ref_from, ref_to, T.now().strftime("%Y/%m/%d %H:%M"), json.dumps(result, ensure_ascii=False)))
        con.commit()
    return result
