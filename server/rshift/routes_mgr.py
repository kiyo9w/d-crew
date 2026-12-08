"""Manager / HQ screens (SPEC §11)."""
from __future__ import annotations

import datetime as dt
import io
import json
import secrets

import qrcode
import qrcode.image.svg
from fastapi import APIRouter, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response

from . import auth, io_files
from . import timeutil as T
from .app import BASE_DOMAIN, portal_path, templates
from .db import all_, one
from .i18n import tr
from .domain import (SYMBOLS, ancestors, available_staff, band, is_confirmed, leave_counts, month_shifts, person_hours,
                     queue_push, recompute_kenmu, required_counts_for_date, required_rows, rows_to_counts, setup_progress,
                     skill_check, store_employees)
from .engine import daily, easy_setup, forecast, monthly, reports, rules, variance

router = APIRouter(prefix="/mgr")

NAV = [("home", "ホーム", "/mgr/home"), ("fav", "お気に入り", "/mgr/favorites"), ("monthly", "月間シフト表", "/mgr/monthly"),
       ("daily", "日別シフト表", "/mgr/daily"), ("settings", "シフト作成設定", "/mgr/required"), ("masters", "マスタ設定", "/mgr/masters"),
       ("files", "ファイル入出力", "/mgr/files"), ("help", "店舗間ヘルプ・兼任", "/mgr/help"), ("analysis", "分析", "/mgr/analysis"),
       ("search", "検索", "/mgr/search")]
# Rail labels short enough to sit under the icon; the full name stays in the tooltip and aria-label.
NAV_SHORT = {"home": "ホーム", "fav": "お気に入り", "monthly": "月間シフト", "daily": "日別シフト", "settings": "作成設定",
             "masters": "マスタ", "files": "ファイル", "help": "店舗間ヘルプ", "analysis": "分析", "search": "検索"}
# Every screen in an area, so nothing is reachable only from the HOME menu. Order follows how often a store uses them.
AREA_TABS = {
    "home": [("ホーム", "/mgr/home"), ("連絡事項", "/mgr/messages")],
    "monthly": [("月間シフト表", "/mgr/monthly"), ("欠員募集", "/mgr/vacancy")],
    "daily": [("日別シフト表", "/mgr/daily"), ("レジ稼働計画", "/mgr/registers"), ("客数予測", "/mgr/forecast")],
    "settings": [("必要人時", "/mgr/required"), ("AIかんたん設定", "/mgr/easy-setup"), ("売上予算から人員", "/mgr/drivers"),
                 ("標準作業モデル", "/mgr/models"), ("業種別設定", "/mgr/engine"), ("アプリ接続QR", "/mgr/qr")],
    "masters": [("従業員", "/mgr/employees"), ("マスタ設定", "/mgr/masters")],
    "analysis": [("分析", "/mgr/analysis"), ("不足分析", "/mgr/shortage"), ("人件費", "/mgr/labor-cost"), ("予実管理", "/mgr/actual"),
                 ("レジ予実", "/mgr/register-variance"), ("作業別人時", "/mgr/task-hours"), ("シフト診断", "/mgr/diagnosis"),
                 ("労基ルール", "/mgr/rules")],
}


class Redirect(Exception):
    def __init__(self, resp):
        self.resp = resp


def gate(request: Request) -> dict:
    u = request.state.user
    if not u:
        raise Redirect(RedirectResponse("/?relogin=1" if request.state.session_expired else "/", status_code=302))
    if u["role"] not in ("creator", "hq"):
        raise Redirect(HTMLResponse(tr("権限がありません"), status_code=403))
    con, t = request.state.con, request.state.tenant
    scope = u["scope_unit_id"]
    stores = [s for s in all_(con, "SELECT * FROM org_unit WHERE tenant_id=? AND level=4 ORDER BY code", t["id"])
              if scope is None or scope in ancestors(con, s["id"])]
    sess = request.state.session
    sid = sess["ctx_store_id"] if sess["ctx_store_id"] in [s["id"] for s in stores] else stores[0]["id"]
    store = next(s for s in stores if s["id"] == sid)
    depts = all_(con, "SELECT * FROM department WHERE store_id=? ORDER BY id", sid)
    dept = next((d for d in depts if d["id"] == sess["ctx_dept_id"]), depts[0])
    return {"t": t, "u": u, "con": con, "stores": stores, "store": store, "depts": depts, "dept": dept, "nav": NAV,
            "nav_short": NAV_SHORT, "area_tabs": AREA_TABS, "is_hq": u["role"] == "hq"}


def page(request: Request, tpl: str, active: str, **kw):
    try:
        c = gate(request)
    except Redirect as r:
        return r.resp
    con = c["con"]
    favs = all_(con, "SELECT * FROM favorite WHERE user_id=?", c["u"]["id"])
    ctx = {k: v for k, v in c.items() if k != "con"}
    ctx.update(active=active, favs=favs, path=request.url.path + (("?" + request.url.query) if request.url.query else ""),
               url_path=request.url.path, **kw)
    return templates.TemplateResponse(request, tpl, ctx)


def ctx_or_redirect(request: Request):
    try:
        return gate(request), None
    except Redirect as r:
        return None, r.resp


# ---------------- HOME ----------------
@router.get("/home", response_class=HTMLResponse)
def home(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st = c["con"], c["store"]
    today = T.today()
    sid = st["id"]
    cards, week = home_store_cards(con, sid, c["dept"]["id"], today)
    cards["unread"] = one(con, """SELECT COUNT(*) AS n FROM message m WHERE m.tenant_id=? AND m.audience='managers'
                                    AND NOT EXISTS (SELECT 1 FROM message_read r WHERE r.message_id=m.id AND r.user_id=?)""",
                          c["t"]["id"], c["u"]["id"])["n"]
    store_queue = []
    if c["is_hq"]:
        for s in c["stores"]:
            if s["id"] == sid:
                summary, days = cards, week
            else:
                dept = one(con, "SELECT id FROM department WHERE store_id=? ORDER BY id LIMIT 1", s["id"])
                summary, days = home_store_cards(con, s["id"], dept["id"], today)
            store_queue.append({"store": s, "cards": summary, "short_days": sum(d["diff"] < 0 and bool(d["have"]) for d in days)})
    return page(request, "mgr/home.html", "home", cards=cards, week=week, store_queue=store_queue,
                today=today, setup=setup_progress(con, sid))


def missing_requests(con, sid: int, month: str) -> list[dict]:
    return all_(con, """SELECT e.id, e.name FROM employee e WHERE e.home_store_id=? AND e.active=1 AND NOT EXISTS
                       (SELECT 1 FROM staff_request r WHERE r.employee_id=e.id AND substr(r.date,1,7)=?) ORDER BY e.code""", sid, month)


def home_store_cards(con, sid: int, dept_id: int, today: dt.date) -> tuple[dict, list]:
    this_m = today.strftime("%Y-%m")
    next_m = T.month_add(this_m, 1)
    per = one(con, "SELECT * FROM request_period WHERE store_id=? AND month=?", sid, next_m)
    n_emp = one(con, "SELECT COUNT(*) AS n FROM employee WHERE home_store_id=? AND active=1", sid)["n"]
    missing = missing_requests(con, sid, next_m)
    viol = rules.check_store_month(con, sid, this_m)
    vac = one(con, "SELECT COUNT(*) AS n FROM vacancy WHERE store_id=? AND status='open'", sid)["n"]
    next_confirmed = is_confirmed(con, sid, next_m)
    n_next = one(con, "SELECT COUNT(*) AS n FROM shift WHERE store_id=? AND substr(date,1,7)=? AND start_min IS NOT NULL",
                 sid, next_m)["n"]
    ts = today.isoformat()
    # 1 collecting requests, 2 ready to build, 3 built (draft), 4 confirmed and visible to staff
    stage = 4 if next_confirmed else 3 if n_next else 1 if per and ts <= per["open_to"] else 2
    cards = {"period": per, "submitted": n_emp - len(missing), "n_emp": n_emp, "this_confirmed": is_confirmed(con, sid, this_m),
             "next_confirmed": next_confirmed, "violations": len(viol), "vacancies": vac,
             "this_m": this_m, "next_m": next_m, "stage": stage, "missing": missing, "n_next": n_next,
             "days_left": (dt.date.fromisoformat(per["open_to"]) - today).days if per else None,
             "not_open_yet": bool(per and ts < per["open_from"])}
    return cards, week_balance(con, sid, dept_id, today)


def week_balance(con, store_id: int, dept_id: int, start: dt.date, days: int = 7) -> list[dict]:
    """Required vs scheduled person-hours per day, the same comparison as the monthly 過不足 row."""
    out = []
    for i in range(days):
        d = start + dt.timedelta(days=i)
        need = person_hours(required_counts_for_date(con, store_id, dept_id, d))
        out.append({**day_balance(con, store_id, d.isoformat(), need), "date": d,
                    "confirmed": is_confirmed(con, store_id, d.strftime("%Y-%m"))})
    return out


def day_balance(con, store_id: int, date: str, need: float) -> dict:
    r = one(con, """SELECT COALESCE(SUM(end_min-start_min-COALESCE(break_min,0)),0)/60.0 AS h, COUNT(*) AS n FROM shift
                    WHERE store_id=? AND date=? AND start_min IS NOT NULL""", store_id, date)
    return {"need": need, "have": round(r["h"], 1), "diff": round(r["h"] - need, 1), "heads": r["n"]}


@router.post("/context")
async def set_context(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    form = await request.form()
    sid = int(form.get("store_id") or c["store"]["id"])
    if sid not in [s["id"] for s in c["stores"]]:
        return HTMLResponse(tr("権限がありません"), status_code=403)
    did = form.get("dept_id")
    dept = one(c["con"], "SELECT id FROM department WHERE id=? AND store_id=?", did, sid) if did else None
    if not dept:
        dept = one(c["con"], "SELECT id FROM department WHERE store_id=? ORDER BY id LIMIT 1", sid)
    c["con"].execute("UPDATE session SET ctx_store_id=?, ctx_dept_id=? WHERE token=?", (sid, dept["id"], request.cookies.get(auth.COOKIE)))
    c["con"].commit()
    return RedirectResponse(form.get("next") or "/mgr/home", status_code=303)


# ---------------- 月間シフト表 ----------------
def monthly_grid(con, store: dict, dept: dict, month: str) -> dict:
    days = T.month_days(month)
    emps = store_employees(con, store["id"])
    shifts = {(s["employee_id"], s["date"]): s for s in month_shifts(con, store["id"], month)}
    other = {(s["employee_id"], s["date"]): s for s in all_(
        con, """SELECT s.*, o.name AS store_name FROM shift s JOIN org_unit o ON o.id=s.store_id WHERE s.store_id<>? AND s.date BETWEEN ? AND ?
                AND s.start_min IS NOT NULL""", store["id"], days[0].isoformat(), days[-1].isoformat())}
    reqs = {(r["employee_id"], r["date"]): r for r in all_(con, "SELECT * FROM staff_request WHERE date BETWEEN ? AND ?",
                                                             days[0].isoformat(), days[-1].isoformat())}
    viol = rules.check_store_month(con, store["id"], month)
    vmap: dict = {}
    plist: dict = {}
    for v in viol:
        vmap.setdefault((v["employee_id"], v["date"]), []).append(v["message"])
        plist.setdefault(v["employee_id"], []).append((v["date"] or "").replace("-", "/")[5:] + " " + v["message"])
    rows = []
    for e in emps:
        cells, mins, offs = [], 0, 0
        for d in days:
            k = (e["id"], d.isoformat())
            s = shifts.get(k)
            o = other.get(k)
            if s and s["start_min"] is not None:
                mins += s["end_min"] - s["start_min"] - (s["break_min"] or 0)
            elif not o:
                offs += 1
            cells.append({"date": d.isoformat(), "s": s, "other": o, "req": reqs.get(k), "warn": vmap.get(k, [])})
        home = one(con, "SELECT name FROM org_unit WHERE id=?", e["home_store_id"])["name"] if e["is_concurrent"] else None
        rows.append({"e": e, "cells": cells, "hours": round(mins / 60, 1), "offs": offs, "home": home,
                     "warn_month": plist.get(e["id"], []), "nwarn": sum(len(v) for (eid, _), v in vmap.items() if eid == e["id"])})
    # 過不足 compares required person-hours with scheduled *working* hours (span minus break), the same unit as the requirement
    net = {r["date"]: r["h"] for r in all_(con, """SELECT date, SUM(end_min-start_min-COALESCE(break_min,0))/60.0 AS h FROM shift
                                                   WHERE store_id=? AND date BETWEEN ? AND ? AND start_min IS NOT NULL GROUP BY date""",
                                           store["id"], days[0].isoformat(), days[-1].isoformat())}
    excess = []
    for d in days:
        need = person_hours(required_counts_for_date(con, store["id"], dept["id"], d))
        have = round(net.get(d.isoformat(), 0.0), 2)
        kind = T.day_type(con, store["id"], d)
        excess.append({"need": need, "have": have, "diff": round(have - need, 1),
                       "event": {"event": "イベント", "busy": "繁忙", "quiet": "閑散"}.get(kind, False)})
    return {"days": days, "rows": rows, "excess": excess, "nviol": len(viol)}


def save_session_state(request: Request, kind: str, scope: str, value: str):
    con = request.state.con
    con.execute("INSERT OR REPLACE INTO session_state VALUES (?,?,?,?)", (request.state.session["token"], kind, scope, value))
    if kind in ("monthly_auto", "daily_auto"):
        con.execute("DELETE FROM session_state WHERE token=? AND kind=? AND scope<>?", (request.state.session["token"], kind, scope))
    con.commit()


def pop_session_state(request: Request, kind: str, scope: str) -> str | None:
    con = request.state.con
    row = one(con, "DELETE FROM session_state WHERE token=? AND kind=? AND scope=? RETURNING value",
              request.state.session["token"], kind, scope)
    con.commit()
    return row["value"] if row else None


def month_deadline(con, sid: int, month: str) -> str | None:
    period = one(con, "SELECT open_to FROM request_period WHERE store_id=? AND month=?", sid, month)
    return period["open_to"] if period and T.today().isoformat() <= period["open_to"] else None


def monthly_recipients(con, sid: int) -> list[dict]:
    return all_(con, "SELECT id FROM employee WHERE home_store_id=? AND active=1 AND notify=1", sid)


@router.get("/monthly", response_class=HTMLResponse)
def monthly_page(request: Request, month: str = "", overlay: int = 0, review: int = 0):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con = c["con"]
    month = month or T.today().strftime("%Y-%m")
    g = monthly_grid(con, c["store"], c["dept"], month)
    pats = all_(con, "SELECT * FROM shift_pattern WHERE store_id=? ORDER BY start_min", c["store"]["id"])
    hols = all_(con, "SELECT * FROM holiday_type WHERE tenant_id=? ORDER BY id", c["t"]["id"])
    sid = c["store"]["id"]
    st = one(con, "SELECT confirmed_at FROM month_status WHERE store_id=? AND month=?", sid, month)
    per = one(con, "SELECT * FROM request_period WHERE store_id=? AND month=?", sid, month)
    deadline = per["open_to"] if per and T.today().isoformat() <= per["open_to"] else None
    missing = len(missing_requests(con, sid, month))
    n_emp = one(con, "SELECT COUNT(*) AS n FROM employee WHERE home_store_id=? AND active=1", sid)["n"]
    n_shifts = sum(1 for row in g["rows"] for x in row["cells"] if x["s"] and x["s"]["start_min"] is not None)
    confirmed = bool(st and st["confirmed_at"])
    pending = one(con, "SELECT value FROM session_state WHERE token=? AND kind='monthly_confirm' AND scope=?",
                  request.state.session["token"], f"{sid}:{month}") if review and per and not confirmed else None
    auto_result = pop_session_state(request, "monthly_auto", f"{sid}:{month}")
    return page(request, "mgr/monthly.html", "monthly", month=month, g=g, pats=pats, hols=hols, overlay=overlay,
                confirmed=confirmed, confirmed_at=st["confirmed_at"] if st else None,
                prev=T.month_add(month, -1), next=T.month_add(month, 1), auto_result=json.loads(auto_result) if auto_result else None,
                period=per, period_open=bool(deadline), submitted=n_emp - missing, n_emp=n_emp, n_shifts=n_shifts,
                short_dates=[d.isoformat() for d, x in zip(g["days"], g["excess"]) if x["diff"] < 0],
                review_token=pending["value"] if pending else None, missing=missing,
                recipients=len(monthly_recipients(con, sid)) if pending else 0,
                max_abs=max([abs(x["diff"]) for x in g["excess"]] + [1]), today=T.today().isoformat())


@router.post("/monthly/auto")
async def monthly_auto(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    form = await request.form()
    month = form.get("month")
    if is_confirmed(c["con"], c["store"]["id"], month):
        return RedirectResponse(f"/mgr/monthly?month={month}", status_code=303)
    k = monthly.build_and_solve(c["con"], c["store"]["id"], month, c["dept"]["id"] if c["dept"]["name"] == "共通" else None,
                                time_limit=float(form.get("limit") or 10))
    save_session_state(request, "monthly_auto", f"{c['store']['id']}:{month}", json.dumps({"fill_rate": k.get("fill_rate")}))
    return RedirectResponse(f"/mgr/monthly?month={month}", status_code=303)


@router.post("/monthly/confirm")
async def monthly_confirm(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    form = await request.form()
    month, action = form.get("month"), form.get("action", "confirm")
    con, sid = c["con"], c["store"]["id"]
    dst = f"/mgr/monthly?month={month}"
    if action not in ("confirm", "confirm_silent", "cancel", "unconfirm"):
        return HTMLResponse(tr("確定前に内容をもう一度確認してください。"), status_code=400)
    if action in ("confirm", "confirm_silent") and not one(con, """SELECT 1 FROM shift WHERE store_id=?
                                                                     AND substr(date,1,7)=? AND start_min IS NOT NULL LIMIT 1""", sid, month):
        return HTMLResponse(tr("シフトを作ってから確定できます。"), status_code=409)
    if action in ("confirm", "confirm_silent", "cancel"):
        scope = f"{sid}:{month}"
        token = form.get("review_token")
        if token:
            accepted = con.execute("DELETE FROM session_state WHERE token=? AND kind='monthly_confirm' AND scope=? AND value=?",
                                   (request.state.session["token"], scope, token)).rowcount
            if action == "cancel":
                con.commit()
                return RedirectResponse(dst, status_code=303)
            if not accepted:
                con.rollback()
                return HTMLResponse(tr("確定前に内容をもう一度確認してください。"), status_code=409)
        elif action != "confirm":
            return HTMLResponse(tr("確定前に内容をもう一度確認してください。"), status_code=409)
        elif not is_confirmed(con, sid, month) and month_deadline(con, sid, month):
            save_session_state(request, "monthly_confirm", scope, secrets.token_urlsafe(24))
            return RedirectResponse(dst + "&review=1#confirm-month", status_code=303)
        updated = con.execute("""INSERT INTO month_status VALUES (?,?,?) ON CONFLICT(store_id, month) DO UPDATE SET
                                 confirmed_at=excluded.confirmed_at WHERE month_status.confirmed_at IS NULL""",
                              (sid, month, T.now().isoformat())).rowcount
        if updated:
            con.execute("DELETE FROM session_state WHERE kind='monthly_confirm' AND scope=?", (scope,))
        if updated and action == "confirm":
            for e in monthly_recipients(con, sid):
                queue_push(con, c["t"]["id"], e["id"], "シフトが確定しました", f"{month.replace('-', '年')}月のシフトを確認してください。",
                           f"{portal_path(c['t'])}shift?month={month}")
    elif action == "unconfirm":
        con.execute("DELETE FROM session_state WHERE kind='monthly_confirm' AND scope=?", (f"{sid}:{month}",))
        con.execute("UPDATE month_status SET confirmed_at=NULL WHERE store_id=? AND month=?", (sid, month))
    con.commit()
    return RedirectResponse(dst, status_code=303)


@router.post("/api/cell")
async def api_cell(request: Request):
    """Edit one cell. Manual edits are locked so re-running the engine keeps them."""
    c, r = ctx_or_redirect(request)
    if r:
        return JSONResponse({"ok": False}, status_code=401)
    con = c["con"]
    j = await request.json()
    try:
        eid, date = int(j["employee_id"]), dt.date.fromisoformat(j["date"]).isoformat()
    except (KeyError, TypeError, ValueError):
        return JSONResponse({"ok": False, "error": tr("日付を確認してください。")}, status_code=400)
    sid = c["store"]["id"]
    emp = one(con, """SELECT e.* FROM employee e WHERE e.id=? AND e.tenant_id=? AND (e.home_store_id=? OR EXISTS
                      (SELECT 1 FROM concurrent_store c WHERE c.employee_id=e.id AND c.store_id=?))""", eid, c["t"]["id"], sid, sid)
    if not emp:
        return JSONResponse({"ok": False, "error": tr("権限がありません")}, status_code=403)
    other = one(con, "SELECT o.name FROM shift s JOIN org_unit o ON o.id=s.store_id WHERE s.employee_id=? AND s.date=? AND s.store_id<>? AND s.start_min IS NOT NULL",
                eid, date, sid)
    clear = j.get("op") == "clear"
    if other and not clear:
        return JSONResponse({"ok": False, "error": tr("{name}で勤務予定があります", name=other["name"])}, status_code=409)
    mode = j.get("mode")
    confirmed = is_confirmed(con, sid, date[:7])
    if confirmed and mode not in ("ask", "notify"):
        return JSONResponse({"ok": False, "error": tr("変更を依頼するか、確定して通知するかを選んでください。")}, status_code=409)
    if not confirmed and mode in ("ask", "notify"):
        return JSONResponse({"ok": False, "error": tr("確定状態が変わりました。ページを開き直してください。")}, status_code=409)
    p = h = None
    a = b = rest = None
    if clear:
        label = tr("シフトを取り消す")
    elif j.get("pattern_id"):
        p = one(con, "SELECT * FROM shift_pattern WHERE id=? AND store_id=?", int(j["pattern_id"]), sid)
        if not p:
            return JSONResponse({"ok": False, "error": tr("権限がありません")}, status_code=403)
        a, b, rest = p["start_min"], p["end_min"], p["break_min"]
    elif j.get("holiday_type_id"):
        h = one(con, "SELECT * FROM holiday_type WHERE id=? AND tenant_id=?", int(j["holiday_type_id"]), c["t"]["id"])
        if not h:
            return JSONResponse({"ok": False, "error": tr("権限がありません")}, status_code=403)
        label = tr(h["name"])
    else:
        try:
            a, b = T.parse_hm(j.get("start")), T.parse_hm(j.get("end"))
        except ValueError:
            a = b = None
        if a is None or b is None or b <= a:
            return JSONResponse({"ok": False, "error": tr("時間が正しくありません")}, status_code=400)
        rest = T.required_break(b - a)
    portal = portal_path(c["t"])
    if mode == "ask":
        if a is not None:
            label = T.fmt_hm(a) + tr("〜") + T.fmt_hm(b)
        title = tr("シフト変更のお願い")
        body = tr("{store}の{date}のシフトを「{change}」に変更できますか？まだシフトは変更していません。この連絡に返信してください。",
                  store=c["store"]["name"], date=date, change=label)
        con.execute("""INSERT INTO message(tenant_id, from_user, to_store_id, to_employee_id, audience, title, body, created_at)
                       VALUES (?,?,?,?,'staff',?,?,?)""", (c["t"]["id"], c["u"]["id"], sid, eid, title, body, T.now().isoformat()))
        pushed = queue_push(con, c["t"]["id"], eid, title, tr("変更の内容は連絡事項で確認できます。"), f"{portal}messages")
        con.commit()
        return {"ok": True, "asked": True, "pushed": pushed}
    if clear:
        con.execute("DELETE FROM shift WHERE employee_id=? AND date=? AND store_id=?", (eid, date, sid))
    else:
        con.execute("""INSERT OR REPLACE INTO shift(store_id, dept_id, employee_id, date, pattern_id, holiday_type_id, start_min,
                                                   end_min, break_min, source, locked) VALUES (?,?,?,?,?,?,?,?,?,'manual',1)""",
                    (sid, emp["dept_id"], eid, date, p["id"] if p else None, h["id"] if h else None, a, b, rest or 0))
    pushed = 0
    if mode == "notify":
        pushed = queue_push(con, c["t"]["id"], eid, "シフトが変更されました", "シフトが変更されました。アプリで確認してください。",
                            f"{portal}shift?month={date[:7]}")
    con.commit()
    return {"ok": True, "pushed": pushed}


@router.get("/api/leave")
def api_leave(request: Request, employee_id: int, month: str):
    c, r = ctx_or_redirect(request)
    if r:
        return JSONResponse({}, status_code=401)
    rows = leave_counts(c["con"], employee_id, month, c["t"]["fiscal_start_month"])
    return {"rows": [{**row, "name_label": tr(row["name"])} for row in rows]}


@router.get("/api/skillcheck")
def api_skillcheck(request: Request, month: str):
    c, r = ctx_or_redirect(request)
    if r:
        return JSONResponse({}, status_code=401)
    sc = skill_check(c["con"], c["store"]["id"], month)
    for row in sc["rows"]:
        row["band"] = band(row["avg"])
        row["category_label"], row["name_label"] = tr(row["category"]), tr(row["name"])
        for d in row["days"]:
            d["band"] = band(d["rate"])
    return sc


# ---------------- 日別シフト表 ----------------
@router.get("/daily", response_class=HTMLResponse)
def daily_page(request: Request, date: str = "", view: str = "emp"):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st = c["con"], c["store"]
    date = date or T.today().isoformat()
    d = dt.date.fromisoformat(date)
    shifts = all_(con, """SELECT s.*, e.name, e.code FROM shift s JOIN employee e ON e.id=s.employee_id
                          WHERE s.store_id=? AND s.date=? AND s.start_min IS NOT NULL ORDER BY s.start_min, e.code""", st["id"], date)
    asg = all_(con, "SELECT a.*, t.name AS task, t.color FROM assignment a LEFT JOIN task t ON t.id=a.task_id WHERE a.store_id=? AND a.date=?", st["id"], date)
    tasks = all_(con, "SELECT * FROM task WHERE store_id=? ORDER BY rank, id", st["id"])
    s0, s1 = st["open_min"] // T.SLOT, st["close_min"] // T.SLOT
    need = {t["id"]: required_counts_for_date(con, st["id"], c["dept"]["id"], d, t["id"])[s0:s1] for t in tasks}
    have = {t["id"]: [0] * (s1 - s0) for t in tasks}
    for a in asg:
        if a["kind"] == "task" and a["task_id"] in have:
            for sl in T.slots(a["start_min"], a["end_min"]):
                if s0 <= sl < s1:
                    have[a["task_id"]][sl - s0] += 1
    # per-slot cell data for the two views: 従業員別 (employee rows) and レジ別 (register lanes)
    by_slot = {}
    lane_cells: dict = {k: [None] * (s1 - s0) for k in range(1, (st["register_count"] or 0) + 1)}
    for a in asg:
        for sl in T.slots(a["start_min"], a["end_min"]):
            if s0 <= sl < s1:
                by_slot[a["employee_id"], sl] = a
                if a["kind"] == "task" and a["lane"] and a["lane"] in lane_cells:
                    lane_cells[a["lane"]][sl - s0] = a
    names = {x["employee_id"]: x["name"] for x in shifts}
    emp_cells = {x["employee_id"]: [{"on": x["start_min"] <= sl * T.SLOT < x["end_min"], "a": by_slot.get((x["employee_id"], sl))}
                                    for sl in range(s0, s1)] for x in shifts}
    auto_result = pop_session_state(request, "daily_auto", f"{st['id']}:{date}")
    return page(request, "mgr/daily.html", "daily", date=date, d=d, view=view, shifts=shifts, asg=asg, tasks=tasks,
                s0=s0, s1=s1, need=need, have=have, lanes=st["register_count"] or 0, emp_cells=emp_cells, lane_cells=lane_cells, names=names,
                prev=(d - dt.timedelta(days=1)).isoformat(), next=(d + dt.timedelta(days=1)).isoformat(),
                auto_result=json.loads(auto_result) if auto_result else None, confirmed=is_confirmed(con, st["id"], date[:7]))


@router.post("/daily/auto")
async def daily_auto(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    form = await request.form()
    date = form.get("date")
    k = daily.solve_day(c["con"], c["store"]["id"], date, c["dept"]["id"] if c["dept"]["name"] == "共通" else None)
    save_session_state(request, "daily_auto", f"{c['store']['id']}:{date}", json.dumps({"fill_rate": k.get("fill_rate")}))
    return RedirectResponse(f"/mgr/daily?date={date}&view={form.get('view', 'emp')}", status_code=303)


@router.post("/api/paint")
async def api_paint(request: Request):
    """Drag-paint a time range of one employee to a task (or move a break)."""
    c, r = ctx_or_redirect(request)
    if r:
        return JSONResponse({"ok": False}, status_code=401)
    con = c["con"]
    j = await request.json()
    eid, date, a, b = int(j["employee_id"]), j["date"], int(j["start_min"]), int(j["end_min"])
    sh = one(con, "SELECT * FROM shift WHERE employee_id=? AND date=? AND store_id=?", eid, date, c["store"]["id"])
    if not sh or sh["start_min"] is None:
        return JSONResponse({"ok": False, "error": tr("勤務がありません")}, status_code=400)
    a, b = max(a, sh["start_min"]), min(b, sh["end_min"])
    if b <= a:
        return JSONResponse({"ok": False, "error": tr("範囲外です")}, status_code=400)
    kind = "break" if j.get("task_id") == "break" else "task"
    task_id = None if kind == "break" else (int(j["task_id"]) if j.get("task_id") else None)
    if kind == "break":
        con.execute("DELETE FROM assignment WHERE employee_id=? AND date=? AND kind='break'", (eid, date))
    rows = all_(con, "SELECT * FROM assignment WHERE employee_id=? AND date=? ORDER BY start_min", eid, date)
    con.execute("DELETE FROM assignment WHERE employee_id=? AND date=?", (eid, date))
    keep = []
    for x in rows:
        if x["end_min"] <= a or x["start_min"] >= b:
            keep.append(x)
            continue
        if x["start_min"] < a:
            keep.append({**x, "end_min": a})
        if x["end_min"] > b:
            keep.append({**x, "start_min": b})
    keep.append({"store_id": c["store"]["id"], "employee_id": eid, "date": date, "start_min": a, "end_min": b,
                 "task_id": task_id, "kind": kind, "lane": None})
    for x in keep:
        if task_id is None and kind == "task" and x["start_min"] == a and x["end_min"] == b:
            continue  # painting with "none" clears
        con.execute("INSERT INTO assignment(store_id, employee_id, date, start_min, end_min, task_id, kind, lane) VALUES (?,?,?,?,?,?,?,?)",
                    (x["store_id"], x["employee_id"], x["date"], x["start_min"], x["end_min"], x["task_id"], x["kind"], x["lane"]))
    bm = one(con, "SELECT COALESCE(SUM(end_min-start_min),0) AS m FROM assignment WHERE employee_id=? AND date=? AND kind='break'", eid, date)["m"]
    con.execute("UPDATE shift SET break_min=? WHERE id=?", (bm, sh["id"]))
    con.commit()
    return {"ok": True}


# ---------------- 必要人時の定義 ----------------
@router.get("/required", response_class=HTMLResponse)
def required_page(request: Request, day_type: str = "mon", task_id: int = 0, mode: str = "weekday"):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st = c["con"], c["store"]
    if mode in ("event", "busy", "quiet"):  # イベント日 and 特殊日 (繁忙日 / 閑散日)
        day_type = mode
    tasks = all_(con, "SELECT * FROM task WHERE store_id=? ORDER BY rank, id", st["id"])
    rows = required_rows(con, st["id"], c["dept"]["id"], day_type, task_id or None)
    counts = rows_to_counts(rows)
    s0, s1 = st["open_min"] // T.SLOT, st["close_min"] // T.SLOT
    return page(request, "mgr/required.html", "settings", day_type=day_type, mode=mode, tasks=tasks, task_id=task_id,
                rows=rows, counts=counts[s0:s1], s0=s0, s1=s1, total=person_hours(counts), weekdays=T.WEEKDAY_KEYS)


@router.post("/api/required")
async def api_required(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return JSONResponse({"ok": False}, status_code=401)
    con, st = c["con"], c["store"]
    j = await request.json()
    task_id = int(j["task_id"]) if j.get("task_id") else None
    targets = [j["day_type"]] + list(j.get("copy_to") or [])
    for dtp in targets:
        con.execute("DELETE FROM required_row WHERE store_id=? AND dept_id=? AND day_type=? AND task_id IS ?", (st["id"], c["dept"]["id"], dtp, task_id))
        for i, row in enumerate(j["rows"]):
            a, b = T.parse_hm(row["start"]), T.parse_hm(row["end"])
            if a is None or b is None or b <= a:
                continue
            con.execute("INSERT INTO required_row(store_id, dept_id, day_type, task_id, start_min, end_min, ord) VALUES (?,?,?,?,?,?,?)",
                        (st["id"], c["dept"]["id"], dtp, task_id, a, b, i))
    con.commit()
    counts = rows_to_counts(required_rows(con, st["id"], c["dept"]["id"], j["day_type"], task_id))
    return {"ok": True, "total": person_hours(counts), "copied": len(targets) - 1}


# ---------------- 作業別人時管理表 ----------------
@router.get("/task-hours", response_class=HTMLResponse)
def task_hours(request: Request, fy: int = 0, unit: int = 0, dept: str = "", items: str = "need,assigned,unassigned"):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, t = c["con"], c["t"]
    fy = fy or T.fiscal_year(T.today(), t["fiscal_start_month"])
    tbl = reports.task_hours_table(con, t["id"], fy, unit or None, dept or None, tuple(items.split(",")))
    units = all_(con, "SELECT * FROM org_unit WHERE tenant_id=? ORDER BY level, code", t["id"])
    return page(request, "mgr/task_hours.html", "analysis", tbl=tbl, fy=fy, unit=unit, dept=dept, units=units, items=items.split(","))


# ---------------- AIかんたん設定 ----------------
@router.get("/easy-setup", response_class=HTMLResponse)
def easy_setup_page(request: Request, run_id: int = 0, history: int = 0):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con = c["con"]
    runs = all_(con, "SELECT * FROM setup_run WHERE store_id=? ORDER BY id DESC", c["store"]["id"])
    cur = next((x for x in runs if x["id"] == run_id), runs[0] if runs and not history else None)
    today = T.today()
    ref_to = (today.replace(day=1) - dt.timedelta(days=1)).isoformat()
    ref_from = T.month_add(today.strftime("%Y-%m"), -3) + "-01"
    return page(request, "mgr/easy_setup.html", "settings", runs=runs, cur=cur, cur_result=json.loads(cur["result"]) if cur else None,
                ref_from=ref_from, ref_to=ref_to, history=history)


@router.post("/easy-setup")
async def easy_setup_run(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    form = await request.form()
    easy_setup.run(c["con"], c["store"]["id"], c["dept"]["id"], form["ref_from"], form["ref_to"])
    return RedirectResponse("/mgr/easy-setup", status_code=303)


# ---------------- employees ----------------
@router.get("/employees", response_class=HTMLResponse)
def employees(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    emps = store_employees(c["con"], c["store"]["id"])
    return page(request, "mgr/employees.html", "masters", emps=emps)


@router.get("/employees/{eid}", response_class=HTMLResponse)
def employee_detail(request: Request, eid: int, tab: str = "basic", msg: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con = c["con"]
    e = one(con, "SELECT * FROM employee WHERE id=? AND tenant_id=?", eid, c["t"]["id"])
    if not e:
        return HTMLResponse("Not found", status_code=404)
    tasks = all_(con, "SELECT * FROM task WHERE store_id=? ORDER BY rank, id", e["home_store_id"])
    pats = all_(con, "SELECT * FROM shift_pattern WHERE store_id=? ORDER BY start_min", e["home_store_id"])
    tp = {x["task_id"]: x["symbol"] for x in all_(con, "SELECT * FROM emp_task_priority WHERE employee_id=?", eid)}
    pp = {x["pattern_id"]: x["symbol"] for x in all_(con, "SELECT * FROM emp_pattern_priority WHERE employee_id=?", eid)}
    skills = all_(con, """SELECT k.*, COALESCE(s.level,0) AS level FROM skill k LEFT JOIN emp_skill s ON s.skill_id=k.id AND s.employee_id=?
                          WHERE k.tenant_id=? ORDER BY k.category, k.id""", eid, c["t"]["id"])
    conc = all_(con, "SELECT c.*, o.name FROM concurrent_store c JOIN org_unit o ON o.id=c.store_id WHERE c.employee_id=?", eid)
    wdd = {x["weekday"]: x for x in all_(con, "SELECT * FROM weekday_default WHERE employee_id=?", eid)}
    allstores = all_(con, "SELECT * FROM org_unit WHERE tenant_id=? AND level=4 AND id<>? ORDER BY code", c["t"]["id"], e["home_store_id"])
    user = one(con, "SELECT login_id FROM app_user WHERE employee_id=? AND role='staff'", eid)
    return page(request, "mgr/employee.html", "masters", e=e, tab=tab, tasks=tasks, pats=pats, tp=tp, pp=pp, skills=skills,
                conc=conc, wdd=wdd, allstores=allstores, symbols=SYMBOLS, msg=msg, login=user["login_id"] if user else None,
                home=one(con, "SELECT name FROM org_unit WHERE id=?", e["home_store_id"])["name"])


@router.post("/employees/{eid}")
async def employee_save(request: Request, eid: int):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con = c["con"]
    form = await request.form()
    tab = form.get("tab", "basic")
    e = one(con, "SELECT * FROM employee WHERE id=? AND tenant_id=?", eid, c["t"]["id"])
    if tab == "basic":
        con.execute("UPDATE employee SET name=?, emp_type=?, position=?, wage=?, birthdate=? WHERE id=?",
                    (form["name"], form["emp_type"], form["position"], int(form["wage"]), form.get("birthdate") or None, eid))
    elif tab == "rules":
        con.execute("""UPDATE employee SET min_hours=?, max_hours=?, days_off=?, max_consecutive=?, win_start=?, win_end=? WHERE id=?""",
                    (int(form["min_hours"]), int(form["max_hours"]), int(form["days_off"]), int(form["max_consecutive"]),
                     T.parse_hm(form["win_start"]), T.parse_hm(form["win_end"]), eid))
    elif tab == "tasks":
        for t in all_(con, "SELECT id FROM task WHERE store_id=?", e["home_store_id"]):
            con.execute("INSERT OR REPLACE INTO emp_task_priority VALUES (?,?,?)", (eid, t["id"], form.get(f"t{t['id']}", "")))
    elif tab == "patterns":
        for p in all_(con, "SELECT id FROM shift_pattern WHERE store_id=?", e["home_store_id"]):
            con.execute("INSERT OR REPLACE INTO emp_pattern_priority VALUES (?,?,?)", (eid, p["id"], form.get(f"p{p['id']}", "")))
    elif tab == "skills":
        for k in all_(con, "SELECT id FROM skill WHERE tenant_id=?", c["t"]["id"]):
            lv = int(form.get(f"k{k['id']}") or 0)
            if lv:
                con.execute("INSERT OR REPLACE INTO emp_skill VALUES (?,?,?)", (eid, k["id"], lv))
            else:
                con.execute("DELETE FROM emp_skill WHERE employee_id=? AND skill_id=?", (eid, k["id"]))
    elif tab == "concurrent":
        if form.get("add"):
            con.execute("INSERT OR IGNORE INTO concurrent_store(employee_id, store_id) VALUES (?,?)", (eid, int(form["add"])))
        if form.get("remove"):
            con.execute("DELETE FROM concurrent_store WHERE employee_id=? AND store_id=?", (eid, int(form["remove"])))
        recompute_kenmu(con, c["t"]["id"])
    elif tab == "defaults":
        for wd in range(7):
            kind = form.get(f"kind{wd}", "off")
            con.execute("INSERT OR REPLACE INTO weekday_default VALUES (?,?,?,?,?)",
                        (eid, wd, kind, T.parse_hm(form.get(f"s{wd}")) if kind == "work" else None, T.parse_hm(form.get(f"e{wd}")) if kind == "work" else None))
    elif tab == "account":
        con.execute("UPDATE app_user SET pass_hash=? WHERE employee_id=? AND role='staff'", (auth.hash_pw(form["new_password"]), eid))
    con.commit()
    return RedirectResponse(f"/mgr/employees/{eid}?tab={tab}&msg=保存しました", status_code=303)


# ---------------- masters ----------------
@router.get("/masters", response_class=HTMLResponse)
def masters(request: Request, tab: str = "patterns"):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st, t = c["con"], c["store"], c["t"]
    data = {
        "patterns": all_(con, "SELECT * FROM shift_pattern WHERE store_id=? ORDER BY start_min", st["id"]),
        "tasks": all_(con, "SELECT t.*, k.name AS skill FROM task t LEFT JOIN skill k ON k.id=t.skill_id WHERE t.store_id=? ORDER BY rank, t.id", st["id"]),
        "holidays": all_(con, "SELECT * FROM holiday_type WHERE tenant_id=? ORDER BY id", t["id"]),
        "skills": all_(con, "SELECT * FROM skill WHERE tenant_id=? ORDER BY category, id", t["id"]),
        "rules": all_(con, "SELECT * FROM labor_rule WHERE tenant_id=? ORDER BY code", t["id"]),
        "org": all_(con, "SELECT o.*, p.name AS parent FROM org_unit o LEFT JOIN org_unit p ON p.id=o.parent_id WHERE o.tenant_id=? ORDER BY o.level, o.code", t["id"]),
        "events": all_(con, "SELECT * FROM event_day WHERE store_id=? ORDER BY date", st["id"]),
        "pairs": all_(con, """SELECT p.*, a.name AS a_name, b.name AS b_name FROM pair_rule p JOIN employee a ON a.id=p.emp_a JOIN employee b ON b.id=p.emp_b
                              WHERE p.store_id=?""", st["id"]),
        "emps": store_employees(con, st["id"], include_concurrent=False),
        "periods": all_(con, "SELECT * FROM request_period WHERE store_id=? ORDER BY month DESC", st["id"]),
    }
    return page(request, "mgr/masters.html", "masters", tab=tab, **data)


@router.post("/masters")
async def masters_save(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st, t = c["con"], c["store"], c["t"]
    f = await request.form()
    act = f.get("action")
    if act == "pattern_add":
        a, b = T.parse_hm(f["start"]), T.parse_hm(f["end"])
        con.execute("INSERT INTO shift_pattern(store_id, code, name, start_min, end_min, break_min) VALUES (?,?,?,?,?,?)",
                    (st["id"], f["code"], f["name"], a, b, int(f.get("break") or T.required_break(b - a))))
    elif act == "pattern_del":
        con.execute("DELETE FROM emp_pattern_priority WHERE pattern_id=?", (int(f["id"]),))
        con.execute("UPDATE shift SET pattern_id=NULL WHERE pattern_id=?", (int(f["id"]),))
        con.execute("DELETE FROM shift_pattern WHERE id=? AND store_id=?", (int(f["id"]), st["id"]))
    elif act == "event_add":
        con.execute("INSERT OR REPLACE INTO event_day VALUES (?,?,?,?)", (st["id"], f["date"], f.get("name"), f.get("kind") or "event"))
    elif act == "event_del":
        con.execute("DELETE FROM event_day WHERE store_id=? AND date=?", (st["id"], f["date"]))
    elif act == "pair_add":
        con.execute("INSERT INTO pair_rule(store_id, emp_a, emp_b, kind) VALUES (?,?,?,?)", (st["id"], int(f["a"]), int(f["b"]), f["kind"]))
    elif act == "pair_del":
        con.execute("DELETE FROM pair_rule WHERE id=? AND store_id=?", (int(f["id"]), st["id"]))
    elif act == "rule":
        con.execute("UPDATE labor_rule SET enabled=?, param=? WHERE tenant_id=? AND code=?",
                    (1 if f.get("enabled") else 0, int(f["param"]) if f.get("param") else None, t["id"], f["code"]))
    elif act == "org_move":
        con.execute("UPDATE org_unit SET parent_id=? WHERE id=? AND tenant_id=?", (int(f["parent_id"]), int(f["id"]), t["id"]))
        recompute_kenmu(con, t["id"])
    elif act == "period":
        con.execute("INSERT OR REPLACE INTO request_period VALUES (?,?,?,?)", (st["id"], f["month"], f["open_from"], f["open_to"]))
    elif act == "store":
        con.execute("UPDATE org_unit SET open_min=?, close_min=?, register_count=?, register_throughput=?, break_mode=? WHERE id=?",
                    (T.parse_hm(f["open"]), T.parse_hm(f["close"]), int(f["registers"]), int(f["throughput"]), f["break_mode"], st["id"]))
    elif act == "tenant":
        con.execute("UPDATE tenant SET hide_others_requests=?, interval_rule=?, maint_enabled=?, ip_allowlist=? WHERE id=?",
                    (1 if f.get("hide_others") else 0, 1 if f.get("interval") else 0, 1 if f.get("maint") else 0, f.get("ip_allowlist") or None, t["id"]))
    con.commit()
    return RedirectResponse(f"/mgr/masters?tab={f.get('tab', 'patterns')}", status_code=303)


# ---------------- files ----------------
@router.get("/files", response_class=HTMLResponse)
def files(request: Request, result: str = ""):
    return page(request, "mgr/files.html", "files", layouts=io_files.LAYOUTS, result=json.loads(result) if result else None,
                month=T.today().strftime("%Y-%m"))


@router.post("/files/upload")
async def files_upload(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    form = await request.form()
    up: UploadFile = form["file"]
    rows = io_files.read_rows(up.filename or "upload.csv", await up.read())
    res = io_files.import_kind(c["con"], c["t"]["id"], form["kind"], rows)
    res["kind"] = form["kind"]
    return RedirectResponse("/mgr/files?result=" + json.dumps(res, ensure_ascii=False), status_code=303)


@router.get("/files/template/{kind}")
def files_template(kind: str):
    return Response(io_files.template_csv(kind), media_type="text/csv", headers={"content-disposition": f'attachment; filename="{kind}.csv"'})


@router.get("/export/{what}")
def export(request: Request, what: str, month: str = "", fmt: str = "xlsx"):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st = c["con"], c["store"]
    month = month or T.today().strftime("%Y-%m")
    if what == "monthly":
        data = io_files.monthly_export(con, st["id"], month, fmt)
        mt = "text/csv" if fmt == "csv" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        return Response(data, media_type=mt, headers={"content-disposition": f'attachment; filename="monthly-{st["code"]}-{month}.{fmt}"'})
    if what == "settings":
        return Response(io_files.settings_export(con, st["id"]), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"content-disposition": f'attachment; filename="settings-{st["code"]}.xlsx"'})
    if what == "payroll":
        return Response(io_files.payroll_csv(con, c["t"]["id"], st["id"], month), media_type="text/csv",
                        headers={"content-disposition": f'attachment; filename="payroll-{st["code"]}-{month}.csv"'})
    return HTMLResponse("unknown", status_code=404)


@router.post("/payroll-settings")
async def payroll_settings(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    f = await request.form()
    c["con"].execute("UPDATE tenant SET payroll_columns=?, payroll_rounding=? WHERE id=?", (f["columns"], int(f["rounding"]), c["t"]["id"]))
    c["con"].commit()
    return RedirectResponse("/mgr/files", status_code=303)


# ---------------- 欠員募集 ----------------
@router.get("/vacancy", response_class=HTMLResponse)
def vacancy_page(request: Request, date: dt.date | None = None, start: str = "", end: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con = c["con"]
    vac = all_(con, """SELECT v.*, t.name AS task, e.name AS filled_name FROM vacancy v LEFT JOIN task t ON t.id=v.task_id
                       LEFT JOIN employee e ON e.id=v.filled_by WHERE v.store_id=? ORDER BY v.date DESC""", c["store"]["id"])
    for v in vac:
        v["responses"] = all_(con, "SELECT r.*, e.name FROM vacancy_response r JOIN employee e ON e.id=r.employee_id WHERE r.vacancy_id=?", v["id"])
    tasks = all_(con, "SELECT * FROM task WHERE store_id=?", c["store"]["id"])
    day = (date or T.today()).isoformat()
    end_min = vacancy_preview_end(end)
    return page(request, "mgr/vacancy.html", "monthly", vac=vac, tasks=tasks, day=day, start=start, end=end,
                recipients=len(available_staff(con, c["store"]["id"], day, end_min=end_min, notify_only=True)) if end_min is not None else None)


def vacancy_preview_end(end: str) -> int | None:
    try:
        minutes = T.parse_hm(end)
    except (ValueError, OverflowError):
        return None
    if minutes is None:
        return 1440
    return minutes if 0 <= minutes <= 1800 else None


@router.get("/api/vacancy-recipients")
def vacancy_recipients(request: Request, date: dt.date, end: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    end_min = vacancy_preview_end(end)
    if end_min is None:
        return JSONResponse({"error": tr("時間が正しくありません")}, status_code=400)
    return {"count": len(available_staff(c["con"], c["store"]["id"], date.isoformat(), end_min=end_min, notify_only=True))}


@router.post("/vacancy")
async def vacancy_create(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st, t = c["con"], c["store"], c["t"]
    f = await request.form()
    try:
        date = dt.date.fromisoformat(f["date"]).isoformat()
        a, b = T.parse_hm(f["start"]), T.parse_hm(f["end"])
    except (KeyError, TypeError, ValueError, OverflowError):
        return HTMLResponse(tr("日付と時間を確認してください。"), status_code=400)
    if a is None or b is None or not 0 <= a < b <= 1800:
        return HTMLResponse(tr("時間が正しくありません"), status_code=400)
    cur = con.execute("INSERT INTO vacancy(store_id, date, start_min, end_min, task_id, message, created_at) VALUES (?,?,?,?,?,?,?)",
                      (st["id"], date, a, b, int(f["task_id"]) if f.get("task_id") else None, f.get("message"), T.now().isoformat()))
    vid = cur.lastrowid
    n = 0
    for e in available_staff(con, st["id"], date, end_min=b, notify_only=True):
        n += queue_push(con, t["id"], e["id"], "欠員募集", f"{date} {T.fmt_hm(a)}〜{T.fmt_hm(b)} 勤務できる方を募集しています",
                        f"{portal_path(t)}vacancy")
    con.commit()
    return RedirectResponse(f"/mgr/vacancy?pushed={n}&vid={vid}", status_code=303)


@router.post("/vacancy/{vid}/hire/{eid}")
def vacancy_hire(request: Request, vid: int, eid: int):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con = c["con"]
    sid = c["store"]["id"]
    v = one(con, """SELECT v.* FROM vacancy v JOIN vacancy_response r ON r.vacancy_id=v.id
                    WHERE v.id=? AND v.store_id=? AND v.status='open' AND r.employee_id=?""", vid, sid, eid)
    if not v or not available_staff(con, sid, v["date"], end_min=v["end_min"], employee_id=eid):
        return HTMLResponse(tr("このスタッフは現在、この欠員に入れません。"), status_code=409)
    e = one(con, "SELECT * FROM employee WHERE id=? AND tenant_id=?", eid, c["t"]["id"])
    con.execute("""INSERT OR REPLACE INTO shift(store_id, dept_id, employee_id, date, start_min, end_min, break_min, source, locked, is_help)
                   VALUES (?,?,?,?,?,?,?, 'vacancy', 1, ?)""",
                (v["store_id"], e["dept_id"], eid, v["date"], v["start_min"], v["end_min"], T.required_break(v["end_min"] - v["start_min"]),
                 1 if e["home_store_id"] != v["store_id"] else 0))
    con.execute("UPDATE vacancy SET status='filled', filled_by=? WHERE id=?", (eid, vid))
    portal = portal_path(c["t"])
    month = v["date"][:7]
    if is_confirmed(con, sid, month):
        queue_push(con, c["t"]["id"], eid, "欠員募集", f"{v['date']} の勤務が決まりました", f"{portal}shift?month={month}")
    else:
        queue_push(con, c["t"]["id"], eid, "欠員募集", tr("{date}の応募が承認されました。シフトは確定後に見られます。", date=v["date"]),
                   f"{portal}vacancy")
    con.commit()
    return RedirectResponse("/mgr/vacancy", status_code=303)


# ---------------- messages ----------------
@router.get("/messages", response_class=HTMLResponse)
def messages(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st = c["con"], c["store"]
    units = set(ancestors(con, st["id"]))
    msgs = [m for m in all_(con, """SELECT m.*, u.login_id AS sender FROM message m JOIN app_user u ON u.id=m.from_user
                                   WHERE m.tenant_id=? ORDER BY m.created_at DESC""", c["t"]["id"])
            if c["is_hq"] or m["to_store_id"] == st["id"] or m["scope_unit_id"] in units]
    for m in msgs:
        con.execute("INSERT OR IGNORE INTO message_read VALUES (?,?)", (m["id"], c["u"]["id"]))
    con.commit()
    units_all = all_(con, "SELECT * FROM org_unit WHERE tenant_id=? ORDER BY level, code", c["t"]["id"])
    return page(request, "mgr/messages.html", "home", msgs=msgs, units=units_all)


@router.post("/messages")
async def message_send(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    f = await request.form()
    con = c["con"]
    if f.get("audience") == "managers":  # HQ -> stores under an org unit
        con.execute("INSERT INTO message(tenant_id, from_user, scope_unit_id, audience, title, body, created_at) VALUES (?,?,?,'managers',?,?,?)",
                    (c["t"]["id"], c["u"]["id"], int(f["unit_id"]), f["title"], f["body"], T.now().isoformat()))
    else:  # store -> staff
        con.execute("INSERT INTO message(tenant_id, from_user, to_store_id, audience, title, body, created_at) VALUES (?,?,?,'staff',?,?,?)",
                    (c["t"]["id"], c["u"]["id"], c["store"]["id"], f["title"], f["body"], T.now().isoformat()))
    con.commit()
    return RedirectResponse("/mgr/messages", status_code=303)


# ---------------- 店舗間ヘルプ ----------------
@router.get("/help", response_class=HTMLResponse)
def help_page(request: Request, date: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st = c["con"], c["store"]
    date = date or (T.today() + dt.timedelta(days=1)).isoformat()
    mine = set(ancestors(con, st["id"]))
    cands = []
    for e in all_(con, "SELECT e.*, o.name AS store_name FROM employee e JOIN org_unit o ON o.id=e.home_store_id WHERE e.tenant_id=? AND e.home_store_id<>? AND e.active=1",
                  c["t"]["id"], st["id"]):
        busy = one(con, "SELECT 1 AS x FROM shift WHERE employee_id=? AND date=? AND start_min IS NOT NULL", e["id"], date)
        req_off = one(con, "SELECT 1 AS x FROM staff_request WHERE employee_id=? AND date=? AND kind='off'", e["id"], date)
        if busy or req_off:
            continue
        near = len(mine & set(ancestors(con, e["home_store_id"])))
        cands.append({**e, "near": near})
    cands.sort(key=lambda x: (-x["near"], x["code"]))
    pats = all_(con, "SELECT * FROM shift_pattern WHERE store_id=? ORDER BY start_min", st["id"])
    helps = all_(con, """SELECT s.*, e.name, o.name AS home FROM shift s JOIN employee e ON e.id=s.employee_id JOIN org_unit o ON o.id=e.home_store_id
                         WHERE s.store_id=? AND s.is_help=1 ORDER BY s.date DESC LIMIT 30""", st["id"])
    return page(request, "mgr/help.html", "help", date=date, cands=cands, pats=pats, helps=helps)


@router.post("/help")
async def help_add(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    f = await request.form()
    con, st = c["con"], c["store"]
    p = one(con, "SELECT * FROM shift_pattern WHERE id=? AND store_id=?", int(f["pattern_id"]), st["id"])
    e = one(con, "SELECT * FROM employee WHERE id=? AND tenant_id=?", int(f["employee_id"]), c["t"]["id"])
    con.execute("""INSERT OR REPLACE INTO shift(store_id, dept_id, employee_id, date, pattern_id, start_min, end_min, break_min, source, locked, is_help)
                   VALUES (?,?,?,?,?,?,?,?, 'help', 1, 1)""",
                (st["id"], None, e["id"], f["date"], p["id"], p["start_min"], p["end_min"], p["break_min"]))
    portal = "/staffpage_app/" if c["t"]["staff_portal"] == "staffpage_app" else "/staffpage/"
    queue_push(con, c["t"]["id"], e["id"], "ヘルプ勤務", f"{f['date']} {st['name']}店でのヘルプ勤務が登録されました", f"{portal}shift?month={f['date'][:7]}")
    con.commit()
    return RedirectResponse(f"/mgr/help?date={f['date']}", status_code=303)


# ---------------- diagnosis / analysis / rules / actual ----------------
@router.get("/diagnosis", response_class=HTMLResponse)
def diagnosis_page(request: Request, month: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    month = month or T.today().strftime("%Y-%m")
    rows = [reports.diagnosis(c["con"], s["id"], month) for s in c["stores"]]
    rows.sort(key=lambda x: -x["score"])
    return page(request, "mgr/diagnosis.html", "analysis", month=month, rows=rows, prev=T.month_add(month, -1), next=T.month_add(month, 1))


@router.get("/analysis", response_class=HTMLResponse)
def analysis_page(request: Request, month: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    month = month or T.today().strftime("%Y-%m")
    rows = [x for x in reports.analysis(c["con"], c["t"]["id"], month) if x["store_id"] in [s["id"] for s in c["stores"]]]
    return page(request, "mgr/analysis.html", "analysis", month=month, rows=rows)


@router.get("/rules", response_class=HTMLResponse)
def rules_page(request: Request, month: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    month = month or T.today().strftime("%Y-%m")
    roll = [x for x in rules.rollup(c["con"], c["t"]["id"], month) if x["store_id"] in [s["id"] for s in c["stores"]]]
    detail = rules.check_store_month(c["con"], c["store"]["id"], month)
    names = {e["id"]: e["name"] for e in all_(c["con"], "SELECT id, name FROM employee WHERE tenant_id=?", c["t"]["id"])}
    codes = all_(c["con"], "SELECT * FROM labor_rule WHERE tenant_id=? ORDER BY code", c["t"]["id"])
    return page(request, "mgr/rules.html", "analysis", month=month, roll=roll, detail=detail, names=names, codes=codes)


@router.get("/actual", response_class=HTMLResponse)
def actual_page(request: Request, month: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    month = month or T.month_add(T.today().strftime("%Y-%m"), -1)
    t_to = T.today() - dt.timedelta(days=1)
    tasks = variance.task_plan_vs_actual(c["con"], c["store"]["id"], t_to - dt.timedelta(days=6), t_to)
    tasks.update(d_from=(t_to - dt.timedelta(days=6)).isoformat(), d_to=t_to.isoformat())
    return page(request, "mgr/actual.html", "analysis", month=month, rows=io_files.plan_vs_actual(c["con"], c["store"]["id"], month),
                tasks=tasks, prev=T.month_add(month, -1), next=T.month_add(month, 1))


# ---------------- registers (POS) ----------------
@router.get("/registers", response_class=HTMLResponse)
def registers(request: Request, date: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    con, st = c["con"], c["store"]
    date = date or (T.today() + dt.timedelta(days=1)).isoformat()
    plan = forecast.plan_registers(con, st["id"], [dt.date.fromisoformat(date)], write=False)
    last_monday = T.today() - dt.timedelta(days=T.today().weekday() + 7)
    mape = forecast.holdout_mape(con, st["id"], last_monday)
    return page(request, "mgr/registers.html", "daily", date=date, plan=plan["days"][0], thr=plan["throughput"], cap=plan["cap"], mape=mape)


@router.post("/registers")
async def registers_apply(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    f = await request.form()
    d0 = dt.date.fromisoformat(f["date"])
    forecast.plan_registers(c["con"], c["store"]["id"], [d0 + dt.timedelta(days=k) for k in range(int(f.get("days") or 1))])
    return RedirectResponse(f"/mgr/registers?date={f['date']}&applied=1", status_code=303)


# ---------------- QR / app ----------------
@router.get("/qr", response_class=HTMLResponse)
def qr_page(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    payload = qr_payload(request, c["t"])
    outbox = all_(c["con"], "SELECT * FROM push_outbox WHERE tenant_id=? ORDER BY id DESC LIMIT 20", c["t"]["id"])
    return page(request, "mgr/qr.html", "settings", payload=payload, outbox=outbox)


def qr_payload(request: Request, t: dict) -> str:
    # the Host header already passed the tenant gate, so it is the address staff phones should use (port included)
    scheme = request.headers.get("x-forwarded-proto", request.url.scheme)
    host = request.headers.get("host") or f"{t['slug']}.{BASE_DOMAIN}"
    return json.dumps({"name": t["name"], "url": f"{scheme}://{host}/"}, ensure_ascii=False)


@router.get("/qr.svg")
def qr_svg(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    img = qrcode.make(qr_payload(request, c["t"]), image_factory=qrcode.image.svg.SvgPathImage, box_size=8)
    bio = io.BytesIO()
    img.save(bio)
    return Response(bio.getvalue(), media_type="image/svg+xml")


# ---------------- favorites / search ----------------
@router.get("/favorites", response_class=HTMLResponse)
def favorites(request: Request):
    return page(request, "mgr/favorites.html", "fav")


@router.post("/favorite")
async def favorite(request: Request):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    f = await request.form()
    con = c["con"]
    if one(con, "SELECT 1 AS x FROM favorite WHERE user_id=? AND path=?", c["u"]["id"], f["path"]):
        con.execute("DELETE FROM favorite WHERE user_id=? AND path=?", (c["u"]["id"], f["path"]))
    else:
        con.execute("INSERT INTO favorite VALUES (?,?,?)", (c["u"]["id"], f["path"], f["label"]))
    con.commit()
    return RedirectResponse(f["path"], status_code=303)


PAGES = [("月間シフト表", "/mgr/monthly"), ("日別シフト表", "/mgr/daily"), ("必要人時の定義（タイムライン）", "/mgr/required"),
         ("作業別人時管理表（月間データ）", "/mgr/task-hours"), ("AIかんたん設定", "/mgr/easy-setup"), ("従業員一覧", "/mgr/employees"),
         ("マスタ設定", "/mgr/masters"), ("ファイル入出力", "/mgr/files"), ("欠員募集", "/mgr/vacancy"), ("連絡事項", "/mgr/messages"),
         ("店舗間ヘルプ", "/mgr/help"), ("シフト診断", "/mgr/diagnosis"), ("分析", "/mgr/analysis"), ("労基ルール遵守状況", "/mgr/rules"),
         ("予実管理", "/mgr/actual"), ("レジ稼働計画", "/mgr/registers"), ("アプリ接続QR", "/mgr/qr")]


@router.get("/search", response_class=HTMLResponse)
def search(request: Request, q: str = ""):
    c, r = ctx_or_redirect(request)
    if r:
        return r
    emps = all_(c["con"], "SELECT e.*, o.name AS store_name FROM employee e JOIN org_unit o ON o.id=e.home_store_id WHERE e.tenant_id=? AND (e.name LIKE ? OR e.code LIKE ?) LIMIT 50",
                c["t"]["id"], f"%{q}%", f"%{q}%") if q else []
    pages_ = [p for p in PAGES if q and q in p[0]] if q else PAGES
    return page(request, "mgr/search.html", "search", q=q, emps=emps, pages=pages_)
