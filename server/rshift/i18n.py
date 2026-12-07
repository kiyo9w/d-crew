from __future__ import annotations

import contextlib
import json
import re
from contextvars import ContextVar
from pathlib import Path
from urllib.parse import parse_qs, quote

from markupsafe import Markup, escape

from .timeutil import fmt_hm

LANGS = {"ja": "日本語", "en": "English", "vi": "Tiếng Việt"}
DEFAULT_LANG = "ja"
COOKIE = "rshift_lang"
SWITCH_PATH = "/lang"
HERE = Path(__file__).parent
LOCALE_DIR = HERE / "locales"

_current: ContextVar[str] = ContextVar("rshift_lang", default=DEFAULT_LANG)
_PH = re.compile(r"\{([A-Za-z_]\w*)\}")
_JP = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")


def _load() -> dict[str, dict[str, str]]:
    out = {}
    for lang in LANGS:
        if lang == DEFAULT_LANG:
            continue
        f = LOCALE_DIR / f"{lang}.json"
        out[lang] = {k: v for k, v in json.loads(f.read_text(encoding="utf-8")).items() if v} if f.exists() else {}
    return out


CATALOGS = _load()


MESSAGE_PATTERNS = [
    "{rule}（{detail}）",
    "{n}連勤",
    "{n}日",
    "{n}行目: {msg}",
    "優先度は ◎○△× または空白です: {sym}",
    "天気は 晴・曇・雨・雪 のいずれかです: {v}",
    "区分は 売上予算・呼量・宿泊予約数 のいずれかです: {v}",
]


def _compile_patterns(cat: dict[str, str]) -> list[tuple[re.Pattern, str]]:
    pats = []
    for k in MESSAGE_PATTERNS:
        v = cat.get(k)
        if v:
            rx, pos = "", 0
            for m in _PH.finditer(k):
                body = r"[0-9][0-9.,]*" if re.fullmatch(r"n\d*", m.group(1)) else ".+?"
                rx += re.escape(k[pos:m.start()]) + f"(?P<{m.group(1)}>{body})"
                pos = m.end()
            rx += re.escape(k[pos:])
            try:
                pats.append((re.compile("^" + rx + "$", re.S), v, bool(_JP.search(_PH.sub("", k)))))
            except re.error:
                continue
    pats.sort(key=lambda p: -len(p[0].pattern))
    return pats


PATTERNS = {lang: _compile_patterns(cat) for lang, cat in CATALOGS.items()}


def norm(lang: str | None) -> str | None:
    lang = (lang or "").strip().lower()[:2]
    return lang if lang in LANGS else None


def get_lang() -> str:
    return _current.get()


def set_lang(lang: str | None):
    return _current.set(norm(lang) or DEFAULT_LANG)


@contextlib.contextmanager
def use_lang(lang: str):
    tok = set_lang(lang)
    try:
        yield
    finally:
        _current.reset(tok)


def lookup(msg: str, lang: str | None = None) -> str | None:
    lang = lang or get_lang()
    if lang == DEFAULT_LANG:
        return None
    return CATALOGS.get(lang, {}).get(msg)


def _pattern(msg: str, lang: str, depth: int = 0) -> str | None:
    if lang == DEFAULT_LANG or depth > 2:
        return None
    for rx, tpl, literal in PATTERNS.get(lang, ()):
        m = rx.match(msg)
        if not m:
            continue
        vals, hit = {}, False
        for k, v in m.groupdict().items():
            t = lookup(v, lang) or _pattern(v, lang, depth + 1)
            hit = hit or t is not None
            vals[k] = v if t is None else t
        if not (literal or hit):
            continue
        try:
            return tpl.format(**vals)
        except (KeyError, IndexError, ValueError):
            continue
    return None


def _fmt(tpl, kw):
    try:
        return tpl.format(**kw)
    except (KeyError, IndexError, ValueError):
        return tpl


def tr(msg, **kw) -> str:
    if msg is None:
        return ""
    msg = str(msg)
    lang = get_lang()
    t = lookup(msg, lang) or (None if kw else _pattern(msg, lang)) or msg
    return _fmt(t, kw) if kw else t


def jinja_(msg, _ctx=None, **kw) -> Markup:
    if msg is None:
        return Markup("")
    t = Markup((_ctx and lookup(f"{_ctx}|{msg}")) or lookup(str(msg)) or str(msg))
    if kw:
        try:
            return t.format(**kw)
        except (KeyError, IndexError, ValueError):
            return t
    return t


def label(value, **kw) -> Markup:
    if value is None:
        return Markup("")
    if isinstance(value, Markup):
        return value
    return escape(tr(value, **kw))


def js_text(msg, **kw) -> Markup:
    s = tr(msg, **kw)
    out = []
    for ch in s:
        if ch in "\\'\"<>&\n\r" or ord(ch) < 0x20:
            out.append("\\x%02x" % ord(ch) if ord(ch) < 0x100 else "\\u%04x" % ord(ch))
        else:
            out.append(ch)
    return Markup("".join(out))


WEEKDAYS = {"ja": ["月", "火", "水", "木", "金", "土", "日"],
            "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
            "vi": ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]}


class _Weekdays:

    def __getitem__(self, i):
        return WEEKDAYS.get(get_lang(), WEEKDAYS["ja"])[i]

    def __iter__(self):
        return iter(WEEKDAYS.get(get_lang(), WEEKDAYS["ja"]))

    def __len__(self):
        return 7


weekdays = _Weekdays()


def short_date(iso: str) -> str:
    return tr("{month}/{day}", month=int(iso[5:7]), day=int(iso[8:10]))


def display_month(month: int) -> int | str:
    if get_lang() != "en":
        return month
    names = ("January", "February", "March", "April", "May", "June",
             "July", "August", "September", "October", "November", "December")
    return names[month - 1]


def display_time(minutes: int | None) -> str:
    if minutes is None or minutes < 24 * 60 or get_lang() == "ja":
        return fmt_hm(minutes)
    return tr("{time}（翌日）", time=fmt_hm(minutes - 24 * 60))


def in_ja(fn):
    with use_lang(DEFAULT_LANG):
        return fn()


_JS_KEY = re.compile(r"""\bt\(\s*"((?:\\.|[^"\\])*)\"""")


def _js_keys() -> list[str]:
    f = HERE / "static" / "rshift.js"
    return sorted({json.loads('"' + m + '"') for m in _JS_KEY.findall(f.read_text(encoding="utf-8"))}) if f.exists() else []


JS_KEYS = _js_keys()


def js_catalog() -> dict:
    lang = get_lang()
    return {"lang": lang, "wd": WEEKDAYS.get(lang, WEEKDAYS["ja"]),
            "msgs": {k: lookup(k, lang) for k in JS_KEYS if lookup(k, lang)}}


def switch_url(lang: str, next_path: str) -> str:
    return f"{SWITCH_PATH}?l={lang}&next={quote(next_path, safe='')}"


def here(request) -> str:
    q = "&".join(p for p in request.url.query.split("&") if p and not p.startswith("lang="))
    return request.url.path + ("?" + q if q else "")


def _safe_next(nxt: str) -> str:
    nxt = nxt or "/"
    if not nxt.startswith("/") or nxt.startswith("//") or "\\" in nxt or "\n" in nxt or "\r" in nxt:
        return "/"
    return nxt


def _cookie_header(lang: str) -> tuple[bytes, bytes]:
    return (b"set-cookie", f"{COOKIE}={lang}; Path=/; Max-Age=31536000; SameSite=Lax".encode())


class LangMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        qs = parse_qs(scope.get("query_string", b"").decode("latin-1"))
        cookie_lang = None
        for k, v in scope.get("headers", []):
            if k == b"cookie":
                for part in v.decode("latin-1").split(";"):
                    name, _, val = part.strip().partition("=")
                    if name == COOKIE:
                        cookie_lang = norm(val)
        if scope["path"] == SWITCH_PATH:
            lang = norm((qs.get("l") or [""])[0]) or DEFAULT_LANG
            nxt = _safe_next((qs.get("next") or ["/"])[0])
            await send({"type": "http.response.start", "status": 303,
                        "headers": [(b"location", nxt.encode("utf-8")), _cookie_header(lang), (b"content-length", b"0"),
                                    (b"cache-control", b"no-store")]})
            await send({"type": "http.response.body", "body": b""})
            return
        q_lang = norm((qs.get("lang") or [""])[0])
        lang = q_lang or cookie_lang or DEFAULT_LANG
        tok = _current.set(lang)
        try:
            if q_lang and q_lang != cookie_lang:
                async def send_with_cookie(msg):
                    if msg["type"] == "http.response.start":
                        msg = dict(msg, headers=list(msg.get("headers", [])) + [_cookie_header(q_lang)])
                    await send(msg)
                await self.app(scope, receive, send_with_cookie)
            else:
                await self.app(scope, receive, send)
        finally:
            _current.reset(tok)


def install(env) -> None:
    env.filters["L"] = label
    env.globals.update(_=jinja_, L=label, js=js_text, wd_ja=weekdays, in_ja=in_ja, LANGS=LANGS, get_lang=get_lang,
                       switch_url=switch_url, js_catalog=js_catalog, here=here, short_date=short_date,
                       display_month=display_month, display_time=display_time)
