"""Credentials, transaction IDs and sessions (SPEC §3, E-14/E-15)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import time
from unicodedata import normalize

from .db import one

TXN_TTL = 300
TICKET_TTL = 60
SESSION_IDLE = int(os.environ.get("RSHIFT_SESSION_IDLE", "1800"))
COOKIE = "KUMISESSID"


def normalize_staff_id(login_id: str) -> str:
    return normalize("NFKC", login_id).strip().lower()


def hash_pw(pw: str) -> str:
    salt = os.urandom(16)
    h = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1)
    return "scrypt$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(h).decode()


def check_pw(pw: str, stored: str) -> bool:
    try:
        _, s, h = stored.split("$")
        got = hashlib.scrypt(pw.encode(), salt=base64.b64decode(s), n=2 ** 14, r=8, p=1)
        return hmac.compare_digest(got, base64.b64decode(h))
    except Exception:
        return False


def _clock() -> float:
    return float(os.environ.get("RSHIFT_EPOCH", time.time()))


def new_txn(con, tenant_id: int) -> str:
    tid = secrets.token_hex(16)
    con.execute("INSERT INTO txn(tid, tenant_id, state, expires_at) VALUES (?,?, 'issued', ?)", (tid, tenant_id, _clock() + TXN_TTL))
    con.commit()
    return tid


def consume_txn_for_login(con, tenant_id: int, tid: str) -> bool:
    r = one(con, "SELECT * FROM txn WHERE tid=? AND tenant_id=?", tid or "", tenant_id)
    if not r or r["state"] != "issued" or r["expires_at"] < _clock():
        return False
    con.execute("UPDATE txn SET state='used' WHERE tid=?", (tid,))
    con.commit()
    return True


def arm_ticket(con, tid: str, user_id: int) -> None:
    con.execute("UPDATE txn SET state='ticket', user_id=?, expires_at=? WHERE tid=?", (user_id, _clock() + TICKET_TTL, tid))
    con.commit()


def redeem_ticket(con, tenant_id: int, tid: str) -> int | None:
    r = one(con, "SELECT * FROM txn WHERE tid=? AND tenant_id=?", tid or "", tenant_id)
    if not r or r["state"] != "ticket" or r["expires_at"] < _clock():
        return None
    con.execute("UPDATE txn SET state='redeemed' WHERE tid=?", (tid,))
    con.commit()
    return r["user_id"]


def new_session(con, tenant_id: int, user_id: int, is_app: bool) -> str:
    tok = secrets.token_urlsafe(32)
    con.execute("INSERT INTO session(token, tenant_id, user_id, is_app, last_seen) VALUES (?,?,?,?,?)",
                (tok, tenant_id, user_id, int(is_app), _clock()))
    con.commit()
    return tok


def get_session(con, tenant_id: int, token: str | None) -> tuple[dict | None, bool]:
    """Return (session, expired)."""
    if not token:
        return None, False
    s = one(con, "SELECT * FROM session WHERE token=? AND tenant_id=?", token, tenant_id)
    if not s:
        return None, False
    if s["last_seen"] + SESSION_IDLE < _clock():
        con.execute("DELETE FROM session WHERE token=?", (token,))
        con.commit()
        return None, True
    con.execute("UPDATE session SET last_seen=? WHERE token=?", (_clock(), token))
    con.commit()
    return s, False


def drop_session(con, token: str | None) -> None:
    if token:
        con.execute("DELETE FROM session WHERE token=?", (token,))
        con.commit()
