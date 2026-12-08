"""D-Crew server: edge middleware, app/browser login contract, route registration (SPEC §2–3)."""
from __future__ import annotations

import ipaddress
import os
import re
from datetime import date
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import escape
from starlette.middleware.base import BaseHTTPMiddleware

from . import auth, db, i18n
from . import timeutil as T
from .db import one

@lru_cache(maxsize=64)
def _contrast_ink(background: str | None) -> str:
    if not background or not re.fullmatch(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})", background):
        return "var(--ink)"
    hex_rgb = background[1:]
    if len(hex_rgb) == 3:
        hex_rgb = "".join(digit * 2 for digit in hex_rgb)
    rgb = [int(hex_rgb[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    luminance = sum(weight * (value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4)
                    for weight, value in zip((0.2126, 0.7152, 0.0722), rgb))
    return "#000" if (luminance + 0.05) / 0.05 >= 1.05 / (luminance + 0.05) else "#fff"


HERE = Path(__file__).parent
_public_holidays = {date.fromisoformat(day): label for day, label in (
    row.split(",", 1) for row in (HERE / "jp_public_holidays.csv").read_text(encoding="utf-8").splitlines()
)}
templates = Jinja2Templates(directory=str(HERE / "templates"))
templates.env.globals.update(fmt=T.fmt_hm, wd_ja=T.WEEKDAY_JA, day_wd=T.weekday, public_holiday=_public_holidays.get)
templates.env.filters["contrast_ink"] = _contrast_ink
i18n.install(templates.env)
BASE_DOMAIN = os.environ.get("RSHIFT_BASE_DOMAIN", "localhost")

INVALID_PAGE = "<!doctype html><meta charset=utf-8><title>エラー</title><p>不正なページです。もう一度ログインしてください。</p>"


def invalid_page() -> str:
    return (f"<!doctype html><meta charset=utf-8><title>{escape(i18n.tr('エラー'))}</title>"
            f"<p>{escape(i18n.tr('不正なページです。もう一度ログインしてください。'))}</p>")


# Vendor wording, confirmed by the 2019 login screenshot on the vendor FAQ (Wayback, related/20191225_001).
LOGIN_FAILED = "IDまたは、パスワードが間違っています。"

def tenant_slug(host: str) -> str | None:
    host = (host or "").split(":")[0].lower()
    if not host.endswith("." + BASE_DOMAIN):
        return None
    label = host[: -len(BASE_DOMAIN) - 1]
    return label if label and "." not in label else None


def in_maintenance(t: dict) -> bool:
    if not t["maint_enabled"]:
        return False
    now = T.now()
    cur = now.hour * 60 + now.minute
    a, b = T.parse_hm(t["maint_start"]), T.parse_hm(t["maint_end"])
    return a <= cur < b if a <= b else (cur >= a or cur < b)


def client_ip(request: Request) -> str:
    xff = request.headers.get("x-forwarded-for")
    if xff and os.environ.get("RSHIFT_TRUST_XFF", "1") == "1":
        return xff.split(",")[0].strip()
    return request.client.host if request.client else "0.0.0.0"


def ip_allowed(t: dict, ip: str) -> bool:
    if not t["ip_allowlist"]:
        return True
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(addr in ipaddress.ip_network(c.strip(), strict=False) for c in t["ip_allowlist"].split(",") if c.strip())


class EdgeMiddleware(BaseHTTPMiddleware):
    """CloudFront/Lambda@Edge analogue: tenant gate, maintenance window, IP allow-list."""

    async def dispatch(self, request: Request, call_next):
        con = db.get()
        slug = tenant_slug(request.headers.get("host", ""))
        t = one(con, "SELECT * FROM tenant WHERE slug=?", slug) if slug else None
        if not t:
            return PlainTextResponse("Access Denied: Invalid Tenant", status_code=403,
                                     headers={"x-cache": "LambdaGeneratedResponse"})
        request.state.tenant = t
        request.state.con = con
        if request.url.path.startswith("/static/"):
            return await call_next(request)
        if in_maintenance(t):
            if request.url.path == "/frontparts/login_check.php":
                return JSONResponse({"result_code": "9", "result_message": f"ただいまメンテナンス中です（{t['maint_start']}〜{t['maint_end']}）。"})
            return templates.TemplateResponse(request, "maintenance.html", {"t": t}, status_code=503)
        sess, expired = auth.get_session(con, t["id"], request.cookies.get(auth.COOKIE))
        request.state.session = sess
        request.state.session_expired = expired
        request.state.user = one(con, "SELECT * FROM app_user WHERE id=?", sess["user_id"]) if sess else None
        app_entry = request.url.path.startswith("/frontparts/") or (
            request.query_params.get("is_app") == "1" and "transactionid" in request.query_params)  # app login API + ticket landing
        if not ip_allowed(t, client_ip(request)) and not (sess and sess["is_app"]) and not app_entry:
            return HTMLResponse(f"<!doctype html><meta charset=utf-8><p>{escape(i18n.tr('この端末からはアクセス出来ません。'))}</p>", status_code=403)
        response = await call_next(request)
        if request.url.path.startswith(("/staffpage/", "/staffpage_app/")):
            response.headers["Cache-Control"] = "private, no-store"
        return response


app = FastAPI(title="D-Crew", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(EdgeMiddleware)
app.add_middleware(i18n.LangMiddleware)
app.mount("/static", StaticFiles(directory=str(HERE / "static")), name="static")


def portal_path(t: dict) -> str:
    return "/staffpage_app/" if t["staff_portal"] == "staffpage_app" else "/staffpage/"


# ---------------- app/browser login contract ----------------
@app.get("/frontparts/login_check.php")
def login_get(request: Request, mode: str = ""):
    t = request.state.tenant
    if mode == "get_transactionid":
        return JSONResponse({"transactionid": auth.new_txn(request.state.con, t["id"])})
    return RedirectResponse("/", status_code=302)


@app.post("/frontparts/login_check.php")
def login_post(request: Request, mode: str = Form(""), transactionid: str = Form(""), login_id: str = Form(""),
               login_pass: str = Form(""), os_: str = Form("", alias="os"), device_token: str = Form(""),
               varsion: str = Form(""), version: str = Form(""), build: str = Form("")):
    con, t = request.state.con, request.state.tenant
    user = one(con, "SELECT * FROM app_user WHERE tenant_id=? AND login_id=?", t["id"], login_id)
    if not user and mode != "login_app":
        normalized = auth.normalize_staff_id(login_id)
        if normalized != login_id:
            user = one(con, "SELECT * FROM app_user WHERE tenant_id=? AND login_id=? AND role='staff'", t["id"], normalized)
    ok = bool(user and auth.check_pw(login_pass, user["pass_hash"]) and not user["locked"])
    if mode == "login_app":
        if not auth.consume_txn_for_login(con, t["id"], transactionid):
            return JSONResponse({"result_code": "1", "result_message": "通信エラーが発生しました。もう一度お試しください。"})
        if not ok:
            return JSONResponse({"result_code": "2", "result_message": LOGIN_FAILED})
        if user["role"] != "staff" and not user["employee_id"]:
            return JSONResponse({"result_code": "3", "result_message": "このアカウントはアプリをご利用いただけません。"})
        if device_token:
            con.execute("INSERT OR REPLACE INTO device_token(user_id, token, os, version, build, updated_at) VALUES (?,?,?,?,?,?)",
                        (user["id"], device_token, os_, version or varsion, build, T.now().isoformat()))
        auth.arm_ticket(con, transactionid, user["id"])
        return JSONResponse({"result_code": "0", "result_message": "ログインしました。"})
    # browser form login
    if not ok:
        return templates.TemplateResponse(request, "login.html", {"t": t, "error": LOGIN_FAILED, "login_id": login_id},
                                          headers={"Cache-Control": "private, no-store"})
    tok = auth.new_session(con, t["id"], user["id"], is_app=False)
    dest = portal_path(t) if user["role"] == "staff" else "/mgr/home"
    r = RedirectResponse(dest, status_code=302)
    r.set_cookie(auth.COOKIE, tok, httponly=True, samesite="lax")
    return r


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    u = request.state.user
    if u:
        return RedirectResponse(portal_path(request.state.tenant) if u["role"] == "staff" else "/mgr/home", status_code=302)
    err = "通信が途絶えたため再度ログインしてください。" if request.query_params.get("relogin") else None
    return templates.TemplateResponse(request, "login.html", {"t": request.state.tenant, "error": err})


@app.get("/forgot.php", response_class=HTMLResponse)
def forgot(request: Request):
    return templates.TemplateResponse(request, "forgot.html", {"t": request.state.tenant})


@app.get("/logout")
def logout(request: Request):
    auth.drop_session(request.state.con, request.cookies.get(auth.COOKIE))
    r = RedirectResponse("/", status_code=302, headers={"Cache-Control": "private, no-store"})
    r.delete_cookie(auth.COOKIE)
    return r


@app.get("/healthz")
def healthz():
    return {"ok": True}


from . import routes_engine, routes_mgr, routes_staff  # noqa: E402

app.include_router(routes_mgr.router)  # before the staff router: /{portal}/home would otherwise match /mgr/home
app.include_router(routes_engine.router)
app.include_router(routes_staff.router)
