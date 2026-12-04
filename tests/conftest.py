"""Shared fixtures: one seeded template DB per session, a private copy per test, a fixed tenant clock."""
from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "server"))
sys.path.insert(0, str(ROOT / "scripts"))
NOON = "2026-12-04T12:00:00"  # a Friday, outside the 02:00–04:00 maintenance window
os.environ["RSHIFT_NOW"] = NOON
os.environ.pop("RSHIFT_EPOCH", None)


@pytest.fixture(scope="session")
def template_db(tmp_path_factory):
    from rshift import seed
    p = tmp_path_factory.mktemp("tpl") / "rshift.sqlite"
    seed.seed(str(p))
    con = sqlite3.connect(p)
    con.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    con.close()
    return p


@pytest.fixture
def db_path(template_db, tmp_path, monkeypatch):
    p = tmp_path / "rshift.sqlite"
    src, dst = sqlite3.connect(template_db), sqlite3.connect(p)
    src.backup(dst)
    src.close()
    dst.close()
    monkeypatch.setenv("RSHIFT_DB", str(p))
    monkeypatch.setenv("RSHIFT_NOW", NOON)
    monkeypatch.delenv("RSHIFT_EPOCH", raising=False)
    return str(p)


@pytest.fixture
def con(db_path):
    from rshift import db
    c = db.connect(db_path)
    yield c
    c.close()


def make_client(host="demo.localhost"):
    from fastapi.testclient import TestClient
    from rshift.app import app
    return TestClient(app, base_url=f"http://{host}")


@pytest.fixture
def client(db_path):
    return make_client()


@pytest.fixture
def password():
    from rshift import seed
    return seed.PASSWORD


def browser_login(client, login_id, password):
    r = client.post("/frontparts/login_check.php", data={"mode": "login", "login_id": login_id, "login_pass": password},
                    follow_redirects=False)
    assert r.status_code == 302, r.text[:200]
    return r.headers["location"]


def store_id(con, code="S001"):
    return con.execute("SELECT id FROM org_unit WHERE code=?", (code,)).fetchone()[0]
