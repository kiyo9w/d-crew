"""Staff portal (/staffpage/ and /staffpage_app/) — SPEC §3 tickets/relogin and §10 behavior."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from . import auth
from . import timeutil as T
from .app import invalid_page, portal_path, templates
from .i18n import tr
from .db import all_, one
from .domain import employee_shifts, is_confirmed

router = APIRouter()
PORTALS = ("staffpage", "staffpage_app")


def _gate(request: Request, portal: str):
    """Return (employee, redirect-or-None)."""
    t = request.state.tenant
    want = portal_path(t).strip("/")
    if portal not in PORTALS:
        return None, HTMLResponse("Not Found", status_code=404)
    if portal != want:
        q = ("?" + request.url.query) if request.url.query else ""
        sub = request.url.path.split("/", 2)[2] if request.url.path.count("/") >= 2 else ""
        return None, RedirectResponse(f"/{want}/{sub}{q}", status_code=302)
    u = request.state.user
    if not u:
        if request.state.session_expired:
            return None, RedirectResponse(f"/{want}/?relogin=1", status_code=302)
        return None, RedirectResponse("/", status_code=302)
    if not u["employee_id"]:
        return None, HTMLResponse(invalid_page(), status_code=403)
    emp = one(request.state.con, "SELECT * FROM employee WHERE id=?", u["employee_id"])
    return emp, None


def _base(request: Request, emp: dict, **kw) -> dict:
    con = request.state.con
    store = one(con, "SELECT * FROM org_unit WHERE id=?", emp["home_store_id"])
    return {"t": request.state.tenant, "emp": emp, "store": store, "portal": portal_path(request.state.tenant),
            "is_app": bool(request.state.session and request.state.session["is_app"]), **kw}


@router.get("/{portal}/", response_class=HTMLResponse)
def landing(request: Request, portal: str, transactionid: str = "", is_app: int = 0, relogin: int = 0):
    con, t = request.state.con, request.state.tenant
    if transactionid:
        uid = auth.redeem_ticket(con, t["id"], transactionid)
        if not uid:
            return HTMLResponse(invalid_page(), status_code=403)
        tok = auth.new_session(con, t["id"], uid, is_app=bool(is_app))
        r = RedirectResponse(portal_path(t), status_code=302)
        r.set_cookie(auth.COOKIE, tok, httponly=True, samesite="lax")
        return r
    if relogin:
        return templates.TemplateResponse(request, "login.html", {"t": t, "error": "通信が途絶えたため再度ログインしてください。"})
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    today = T.today()
    nxt = T.month_add(today.strftime("%Y-%m"), 1)
    per = one(con, "SELECT * FROM request_period WHERE store_id=? AND month=?", emp["home_store_id"], nxt)
    if per and per["open_from"] <= today.isoformat() <= per["open_to"]:
        return RedirectResponse(f"{portal_path(t)}request?month={nxt}", status_code=302)
    return RedirectResponse(f"{portal_path(t)}home", status_code=302)


@router.get("/{portal}/home", response_class=HTMLResponse)
def home(request: Request, portal: str):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    con = request.state.con
    today = T.today()
    upcoming = [s for s in employee_shifts(con, emp["id"], today.isoformat(), (today + dt.timedelta(days=14)).isoformat())
                if is_confirmed(con, s["store_id"], s["date"][:7])]
    vac = all_(con, "SELECT * FROM vacancy WHERE store_id=? AND status='open' AND date>=? ORDER BY date", emp["home_store_id"], today.isoformat())
    msgs = _messages(con, emp)[:3]
    nxt = next((s for s in upcoming if s["start_min"] is not None), None)
    # next month's request: open, how long is left, and whether this person has sent it
    month = T.month_add(today.strftime("%Y-%m"), 1)
    per = one(con, "SELECT * FROM request_period WHERE store_id=? AND month=?", emp["home_store_id"], month)
    sent = one(con, "SELECT MAX(submitted_at) AS at FROM staff_request WHERE employee_id=? AND substr(date,1,7)=?", emp["id"], month)["at"]
    req = {"month": month, "period": per, "sent_at": sent,
           "open": bool(per and per["open_from"] <= today.isoformat() <= per["open_to"]),
           "days_left": (dt.date.fromisoformat(per["open_to"]) - today).days if per else None}
    return templates.TemplateResponse(request, "staff/home.html", _base(request, emp, upcoming=upcoming, vacancies=vac, msgs=msgs,
                                                                        today=today, nxt=nxt, req=req,
                                                                        nxt_wd=dt.date.fromisoformat(nxt["date"]).weekday() if nxt else None))


@router.get("/{portal}/request", response_class=HTMLResponse)
def request_form(request: Request, portal: str, month: str = ""):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    con = request.state.con
    month = month or T.month_add(T.today().strftime("%Y-%m"), 1)
    per = one(con, "SELECT * FROM request_period WHERE store_id=? AND month=?", emp["home_store_id"], month)
    is_open = bool(per and per["open_from"] <= T.today().isoformat() <= per["open_to"])
    reqs = {r["date"]: r for r in all_(con, "SELECT * FROM staff_request WHERE employee_id=? AND substr(date,1,7)=?", emp["id"], month)}
    defaults = {r["weekday"]: r for r in all_(con, "SELECT * FROM weekday_default WHERE employee_id=?", emp["id"])}
    hols = all_(con, "SELECT * FROM holiday_type WHERE tenant_id=? AND kind IN ('request','paid')", emp["tenant_id"])
    days = []
    for d in T.month_days(month):
        r = reqs.get(d.isoformat())
        if r:
            kind, a, b, h = r["kind"], r["start_min"], r["end_min"], r["holiday_type_id"]
        else:
            df = defaults.get(d.weekday())
            kind, a, b, h = (df["kind"], df["start_min"], df["end_min"], None) if df else ("off", None, None, None)
        days.append({"date": d, "kind": kind, "start": T.fmt_hm(a), "end": T.fmt_hm(b), "hol": h, "submitted": bool(r)})
    return templates.TemplateResponse(request, "staff/request.html", _base(
        request, emp, month=month, days=days, period=per, is_open=is_open, hols=hols, saved=request.query_params.get("saved")))


@router.post("/{portal}/request", response_class=HTMLResponse)
async def request_submit(request: Request, portal: str):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    con = request.state.con
    form = await request.form()
    month = form.get("month", "")
    per = one(con, "SELECT * FROM request_period WHERE store_id=? AND month=?", emp["home_store_id"], month)
    if not (per and per["open_from"] <= T.today().isoformat() <= per["open_to"]):
        return HTMLResponse(tr("申請期間外です。"), status_code=409)
    rows = []
    now = T.now().isoformat()
    for d in T.month_days(month):
        k = d.isoformat()
        kind = form.get(f"kind_{k}", "off")
        if kind == "work":
            a, b = T.parse_hm(form.get(f"start_{k}")), T.parse_hm(form.get(f"end_{k}"))
            if a is None or b is None or b <= a:
                return HTMLResponse(tr("{month}/{day} の時間が正しくありません。", month=d.month, day=d.day), status_code=400)
            rows.append((emp["id"], k, "work", a, b, None, now))
        elif kind in ("off", "paid"):
            code = "有" if kind == "paid" else "希"
            h = one(con, "SELECT id FROM holiday_type WHERE tenant_id=? AND code=?", emp["tenant_id"], code)
            rows.append((emp["id"], k, "off", None, None, h["id"] if h else None, now))
    # 申請する overwrites the whole period (vendor behavior, no draft)
    con.execute("DELETE FROM staff_request WHERE employee_id=? AND substr(date,1,7)=?", (emp["id"], month))
    con.executemany("INSERT INTO staff_request(employee_id, date, kind, start_min, end_min, holiday_type_id, submitted_at) VALUES (?,?,?,?,?,?,?)", rows)
    con.commit()
    return RedirectResponse(f"{portal_path(request.state.tenant)}request?month={month}&saved=1", status_code=303)


@router.get("/{portal}/others", response_class=HTMLResponse)
def others(request: Request, portal: str, month: str = ""):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    con, t = request.state.con, request.state.tenant
    month = month or T.month_add(T.today().strftime("%Y-%m"), 1)
    hidden = bool(t["hide_others_requests"]) and not is_confirmed(con, emp["home_store_id"], month)
    rows = [] if hidden else all_(con, """SELECT r.*, e.name FROM staff_request r JOIN employee e ON e.id=r.employee_id
                                          WHERE e.home_store_id=? AND e.id<>? AND substr(r.date,1,7)=? ORDER BY r.date, e.code""",
                                  emp["home_store_id"], emp["id"], month)
    return templates.TemplateResponse(request, "staff/others.html", _base(request, emp, month=month, hidden=hidden, rows=rows))


@router.get("/{portal}/shift", response_class=HTMLResponse)
def shift_view(request: Request, portal: str, month: str = ""):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    con = request.state.con
    month = month or T.today().strftime("%Y-%m")
    days = T.month_days(month)
    rows = [s for s in employee_shifts(con, emp["id"], days[0].isoformat(), days[-1].isoformat())
            if is_confirmed(con, s["store_id"], month)]
    confirmed = is_confirmed(con, emp["home_store_id"], month)
    by = {s["date"]: s for s in rows}
    return templates.TemplateResponse(request, "staff/shift.html", _base(
        request, emp, month=month, confirmed=confirmed, days=[(d, by.get(d.isoformat())) for d in days],
        prev=T.month_add(month, -1), next=T.month_add(month, 1)))


@router.get("/{portal}/work", response_class=HTMLResponse)
def work(request: Request, portal: str, date: str = ""):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    con = request.state.con
    date = date or T.today().isoformat()
    sh = one(con, "SELECT * FROM shift WHERE employee_id=? AND date=?", emp["id"], date)
    ok = bool(sh and is_confirmed(con, sh["store_id"], date[:7]))
    rows = all_(con, """SELECT a.*, t.name AS task, t.color FROM assignment a LEFT JOIN task t ON t.id=a.task_id
                        WHERE a.employee_id=? AND a.date=? ORDER BY a.start_min""", emp["id"], date) if ok else []
    d = dt.date.fromisoformat(date)
    return templates.TemplateResponse(request, "staff/work.html", _base(
        request, emp, date=d, shift=sh if ok else None, rows=rows,
        prev=(d - dt.timedelta(days=1)).isoformat(), next=(d + dt.timedelta(days=1)).isoformat()))


def _messages(con, emp):
    """Messages for staff: audience='staff' addressed to them, their store, or an org unit above their store."""
    from .domain import ancestors
    units = set(ancestors(con, emp["home_store_id"]))
    return [m for m in all_(con, "SELECT * FROM message WHERE tenant_id=? AND audience='staff' ORDER BY created_at DESC", emp["tenant_id"])
            if m["to_employee_id"] == emp["id"] or (m["to_employee_id"] is None and
                                                    (m["to_store_id"] == emp["home_store_id"] or m["scope_unit_id"] in units))]


@router.get("/{portal}/messages", response_class=HTMLResponse)
def messages(request: Request, portal: str):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    return templates.TemplateResponse(request, "staff/messages.html", _base(request, emp, msgs=_messages(request.state.con, emp)))


@router.post("/{portal}/messages")
async def message_send(request: Request, portal: str):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    form = await request.form()
    con = request.state.con
    con.execute("INSERT INTO message(tenant_id, from_user, to_store_id, audience, title, body, created_at) VALUES (?,?,?,'managers',?,?,?)",
                (emp["tenant_id"], request.state.user["id"], emp["home_store_id"], form.get("title") or "スタッフからの連絡",
                 form.get("body", ""), T.now().isoformat()))
    con.commit()
    return RedirectResponse(f"{portal_path(request.state.tenant)}messages?sent=1", status_code=303)


@router.get("/{portal}/vacancy", response_class=HTMLResponse)
def vacancy(request: Request, portal: str):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    con = request.state.con
    stores = [emp["home_store_id"]] + [r["store_id"] for r in all_(con, "SELECT store_id FROM concurrent_store WHERE employee_id=?", emp["id"])]
    vac = all_(con, f"""SELECT v.*, o.name AS store_name, t.name AS task,
                          (SELECT 1 FROM vacancy_response r WHERE r.vacancy_id=v.id AND r.employee_id=?) AS applied
                        FROM vacancy v JOIN org_unit o ON o.id=v.store_id LEFT JOIN task t ON t.id=v.task_id
                        WHERE v.store_id IN ({','.join('?' * len(stores))}) AND v.date>=? ORDER BY v.date""",
               emp["id"], *stores, T.today().isoformat())
    return templates.TemplateResponse(request, "staff/vacancy.html", _base(request, emp, vacancies=vac))


@router.post("/{portal}/vacancy/{vid}")
def vacancy_apply(request: Request, portal: str, vid: int):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    con = request.state.con
    con.execute("INSERT OR IGNORE INTO vacancy_response VALUES (?,?,?)", (vid, emp["id"], T.now().isoformat()))
    con.commit()
    return RedirectResponse(f"{portal_path(request.state.tenant)}vacancy", status_code=303)


@router.get("/{portal}/settings", response_class=HTMLResponse)
def settings(request: Request, portal: str):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    return templates.TemplateResponse(request, "staff/settings.html", _base(request, emp, msg=request.query_params.get("msg")))


@router.post("/{portal}/settings")
async def settings_save(request: Request, portal: str):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    con = request.state.con
    form = await request.form()
    msg = "保存しました"
    if "notify" in form or form.get("action") == "notify":
        con.execute("UPDATE employee SET notify=? WHERE id=?", (1 if form.get("notify") == "1" else 0, emp["id"]))
    if form.get("action") == "password":
        u = request.state.user
        if not auth.check_pw(form.get("current", ""), u["pass_hash"]):
            msg = "現在のパスワードが違います"
        elif len(form.get("new", "")) < 8:
            msg = "パスワードは8文字以上にしてください"
        else:
            con.execute("UPDATE app_user SET pass_hash=? WHERE id=?", (auth.hash_pw(form["new"]), u["id"]))
            msg = "パスワードを変更しました"
    con.commit()
    return RedirectResponse(f"{portal_path(request.state.tenant)}settings?msg={msg}", status_code=303)
