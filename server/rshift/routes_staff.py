"""Staff portal (/staffpage/ and /staffpage_app/) — SPEC §3 tickets/relogin and §10 behavior."""
from __future__ import annotations

import datetime as dt
import re
from unicodedata import normalize
from urllib.parse import parse_qsl

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from . import auth
from . import timeutil as T
from .app import invalid_page, portal_path, templates
from .i18n import tr
from .db import all_, one
from .domain import available_staff, employee_shifts, is_confirmed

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
    if request.state.session["is_app"]:
        today = T.today()
        nxt = T.month_add(today.strftime("%Y-%m"), 1)
        per = _request_period(con, emp, nxt)
        if _request_open(per):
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
    vac = [v for v in _vacancies(con, emp) if v["status"] == "open"]
    msgs = _messages(con, emp)[:3]
    nxt = next((s for s in upcoming if s["start_min"] is not None), None)
    # next month's request: open, how long is left, and whether this person has sent it
    month = T.month_add(today.strftime("%Y-%m"), 1)
    per = _request_period(con, emp, month)
    sent = one(con, "SELECT MAX(submitted_at) AS at FROM staff_request WHERE employee_id=? AND substr(date,1,7)=?", emp["id"], month)["at"]
    req = {"month": month, "period": per, "sent_at": sent,
           "open": _request_open(per),
           "days_left": (dt.date.fromisoformat(per["open_to"]) - today).days if per else None}
    return templates.TemplateResponse(request, "staff/home.html", _base(request, emp, upcoming=upcoming, vacancies=vac, msgs=msgs,
                                                                        today=today, nxt=nxt, req=req))


def _valid_request_month(month: str) -> bool:
    return bool(re.fullmatch(r"[0-9]{4}-(?:0[1-9]|1[0-2])", month) and not month.startswith("0000"))


def _request_time(value: str) -> int | None:
    match = re.fullmatch(r"([0-9]{1,2})(?::?([0-9]{2}))?", normalize("NFKC", value).strip())
    if not match:
        return None
    h, m = int(match[1]), int(match[2] or 0)
    minutes = h * 60 + m
    return minutes if m < 60 and minutes <= 30 * 60 else None


def _request_period(con, emp, month):
    return one(con, "SELECT * FROM request_period WHERE store_id=? AND month=?", emp["home_store_id"], month)


def _request_open(per) -> bool:
    return bool(per and per["open_from"] <= T.today().isoformat() <= per["open_to"])


def _request_page(request, emp, month, period, *, form=None, errors=None):
    con = request.state.con
    reqs = {r["date"]: r for r in all_(con, "SELECT * FROM staff_request WHERE employee_id=? AND substr(date,1,7)=?", emp["id"], month)}
    defaults = {r["weekday"]: r for r in all_(con, "SELECT * FROM weekday_default WHERE employee_id=?", emp["id"])}
    paid_ids = {h["id"] for h in all_(con, "SELECT id FROM holiday_type WHERE tenant_id=? AND kind='paid'", emp["tenant_id"])}
    days = []
    for d in T.month_days(month):
        k = d.isoformat()
        r = reqs.get(k)
        df = r or defaults.get(d.weekday())
        kind = df["kind"] if df else "off"
        if r and kind == "off" and r["holiday_type_id"] in paid_ids:
            kind = "paid"
        start = T.fmt_hm(df["start_min"]) if df else ""
        end = T.fmt_hm(df["end_min"]) if df else ""
        day = {"date": d, "kind": kind, "start": start, "end": end}
        if form is not None:
            day.update(initial=(kind, start, end), kind=form[f"kind_{k}"], start=form.get(f"start_{k}", ""),
                       end=form.get(f"end_{k}", ""), error=errors.get(k))
        days.append(day)
    sent_at = max((r["submitted_at"] for r in reqs.values()), default=None)
    context = _base(request, emp, month=month, days=days, period=period, is_open=_request_open(period), sent_at=sent_at,
                    saved=bool(len(reqs) == len(days) and not errors and request.query_params.get("saved") == "1"), errors=errors)
    if errors:
        context["bfcache_url"] = f"{context['portal']}request?month={month}"
    return templates.TemplateResponse(request, "staff/request.html", context, status_code=400 if errors else 200)


@router.get("/{portal}/request", response_class=HTMLResponse)
def request_form(request: Request, portal: str, month: str = ""):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    month = month or T.month_add(T.today().strftime("%Y-%m"), 1)
    if not _valid_request_month(month):
        return HTMLResponse(tr("月を正しく指定してください。"), status_code=400)
    return _request_page(request, emp, month, _request_period(request.state.con, emp, month))


@router.post("/{portal}/request", response_class=HTMLResponse)
async def request_submit(request: Request, portal: str):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    con = request.state.con
    bad_form = "申請内容を読み取れませんでした。画面を開き直してください。"
    if request.headers.get("content-type", "").split(";", 1)[0].strip().lower() != "application/x-www-form-urlencoded":
        return HTMLResponse(tr(bad_form), status_code=415)
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 16 * 1024:
            return HTMLResponse(tr(bad_form), status_code=413)
        body.extend(chunk)
    try:
        fields = parse_qsl(body.decode(), keep_blank_values=True, strict_parsing=True, errors="strict", max_num_fields=94)
    except ValueError:
        return HTMLResponse(tr(bad_form), status_code=400)
    form = dict(fields)
    if len(form) != len(fields):
        return HTMLResponse(tr(bad_form), status_code=400)
    month = form.get("month", "")
    if not _valid_request_month(month):
        return HTMLResponse(tr("月を正しく指定してください。"), status_code=400)
    per = _request_period(con, emp, month)
    if not _request_open(per):
        return HTMLResponse(tr("申請期間外です。"), status_code=409)
    dates = [d.isoformat() for d in T.month_days(month)]
    allowed = {"month"} | {f"{field}_{k}" for k in dates for field in ("kind", "start", "end")}
    if form.keys() - allowed or any(form.get(f"kind_{k}") not in ("work", "off", "paid") for k in dates):
        return HTMLResponse(tr(bad_form), status_code=400)
    holidays = {h["code"]: h["id"] for h in all_(con, "SELECT id, code FROM holiday_type WHERE tenant_id=? AND code IN ('希','有')", emp["tenant_id"])}
    rows, errors = [], {}
    now = T.now().isoformat()
    for k in dates:
        kind = form[f"kind_{k}"]
        if kind == "work":
            a, b = _request_time(form.get(f"start_{k}", "")), _request_time(form.get(f"end_{k}", ""))
            if a is None or b is None:
                errors[k] = ("start" if a is None else "end", "format")
            elif b <= a:
                errors[k] = ("end", "order")
            else:
                rows.append((emp["id"], k, "work", a, b, None, now))
        else:
            rows.append((emp["id"], k, "off", None, None, holidays.get("有" if kind == "paid" else "希"), now))
    if errors:
        return _request_page(request, emp, month, per, form=form, errors=errors)
    # 申請する overwrites the whole period (vendor behavior, no draft)
    with con:
        con.execute("DELETE FROM staff_request WHERE employee_id=? AND substr(date,1,7)=?", (emp["id"], month))
        con.executemany("INSERT INTO staff_request(employee_id, date, kind, start_min, end_min, holiday_type_id, submitted_at) VALUES (?,?,?,?,?,?,?)", rows)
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
        request, emp, month=month, confirmed=confirmed, days=[(d, by.get(d.isoformat())) for d in days], today=T.today(),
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
    store_id, title = emp["home_store_id"], form.get("title") or "スタッフからの連絡"
    if form.get("reply_to"):
        original = one(con, """SELECT m.to_store_id, m.title FROM message m JOIN app_user u ON u.id=m.from_user
                               WHERE m.id=? AND m.tenant_id=? AND m.to_employee_id=? AND m.audience='staff'
                               AND m.to_store_id IS NOT NULL AND u.role IN ('creator','hq')""",
                       form["reply_to"], emp["tenant_id"], emp["id"])
        if not original:
            return HTMLResponse(tr("返信する連絡が見つかりません。"), status_code=404)
        store_id = original["to_store_id"]
        title = tr("返信：{title}", title=original["title"])
    con.execute("INSERT INTO message(tenant_id, from_user, to_store_id, audience, title, body, created_at) VALUES (?,?,?,'managers',?,?,?)",
                (emp["tenant_id"], request.state.user["id"], store_id, title,
                 form.get("body", ""), T.now().isoformat()))
    con.commit()
    return RedirectResponse(f"{portal_path(request.state.tenant)}messages?sent=1", status_code=303)


def _vacancies(con, emp):
    stores = [emp["home_store_id"]] + [r["store_id"] for r in all_(con, "SELECT store_id FROM concurrent_store WHERE employee_id=?", emp["id"])]
    rows = all_(con, f"""SELECT v.*, o.name AS store_name, t.name AS task,
                           (SELECT 1 FROM vacancy_response r WHERE r.vacancy_id=v.id AND r.employee_id=?) AS applied
                         FROM vacancy v JOIN org_unit o ON o.id=v.store_id LEFT JOIN task t ON t.id=v.task_id
                         WHERE v.store_id IN ({','.join('?' * len(stores))}) AND v.date>=? ORDER BY v.date""",
                emp["id"], *stores, T.today().isoformat())
    availability = {}
    visible = []
    for v in rows:
        if v["applied"] or v["status"] != "open":
            visible.append(v)
        else:
            key = v["store_id"], v["date"], max(1440, v["end_min"])
            if key not in availability:
                availability[key] = bool(available_staff(con, key[0], key[1], end_min=key[2], employee_id=emp["id"]))
            if availability[key]:
                visible.append(v)
    return visible


@router.get("/{portal}/vacancy", response_class=HTMLResponse)
def vacancy(request: Request, portal: str):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    return templates.TemplateResponse(request, "staff/vacancy.html", _base(request, emp, vacancies=_vacancies(request.state.con, emp),
                                                                          employee_id=emp["id"]))


@router.post("/{portal}/vacancy/{vid}")
def vacancy_apply(request: Request, portal: str, vid: int):
    emp, redir = _gate(request, portal)
    if redir:
        return redir
    con = request.state.con
    v = one(con, """SELECT v.* FROM vacancy v JOIN org_unit o ON o.id=v.store_id
                    WHERE v.id=? AND o.tenant_id=? AND v.status='open' AND v.date>=?""", vid, emp["tenant_id"], T.today().isoformat())
    if not v or not available_staff(con, v["store_id"], v["date"], end_min=v["end_min"], employee_id=emp["id"]):
        return HTMLResponse(tr("この欠員には応募できません。"), status_code=409)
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
    action = form.get("action")
    if action == "notify":
        value = form.get("notify")
        if value not in ("0", "1"):
            return Response(status_code=400)
        con.execute("UPDATE employee SET notify=? WHERE id=?", (int(value), emp["id"]))
        con.commit()
        if request.headers.get("accept") == "application/json":
            return Response(status_code=204)
        msg = "通知設定を保存しました。"
    elif action == "password":
        u = request.state.user
        if not auth.check_pw(form.get("current", ""), u["pass_hash"]):
            msg = "現在のパスワードが違います"
        elif len(form.get("new", "")) < 8:
            msg = "パスワードは8文字以上にしてください"
        else:
            con.execute("UPDATE app_user SET pass_hash=? WHERE id=?", (auth.hash_pw(form["new"]), u["id"]))
            msg = "パスワードを変更しました"
        con.commit()
    else:
        return Response(status_code=400)
    return RedirectResponse(f"{portal_path(request.state.tenant)}settings?msg={msg}", status_code=303)
