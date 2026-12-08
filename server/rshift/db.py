"""SQLite persistence. One file per deployment; every row is keyed by tenant (SPEC §1)."""
from __future__ import annotations

import os
import sqlite3
import threading

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS tenant (
  id INTEGER PRIMARY KEY, slug TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
  maint_enabled INTEGER NOT NULL DEFAULT 1, maint_start TEXT NOT NULL DEFAULT '02:00', maint_end TEXT NOT NULL DEFAULT '04:00',
  ip_allowlist TEXT, staff_portal TEXT NOT NULL DEFAULT 'staffpage', hide_others_requests INTEGER NOT NULL DEFAULT 0,
  fiscal_start_month INTEGER NOT NULL DEFAULT 4, interval_rule INTEGER NOT NULL DEFAULT 1,
  payroll_rounding INTEGER NOT NULL DEFAULT 1, payroll_columns TEXT NOT NULL DEFAULT 'employee_code,name,date,start,end,break_min,work_min'
);
CREATE TABLE IF NOT EXISTS org_unit (
  id INTEGER PRIMARY KEY, tenant_id INTEGER NOT NULL REFERENCES tenant(id), level INTEGER NOT NULL,
  parent_id INTEGER REFERENCES org_unit(id), code TEXT NOT NULL, name TEXT NOT NULL,
  open_min INTEGER, close_min INTEGER, phone TEXT, register_count INTEGER DEFAULT 0,
  register_throughput INTEGER DEFAULT 450, break_mode TEXT DEFAULT 'middle',
  power_min INTEGER DEFAULT 0, need_mode TEXT DEFAULT 'pattern',
  UNIQUE(tenant_id, code)
);
CREATE TABLE IF NOT EXISTS department (
  id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL REFERENCES org_unit(id), name TEXT NOT NULL, UNIQUE(store_id, name)
);
CREATE TABLE IF NOT EXISTS employee (
  id INTEGER PRIMARY KEY, tenant_id INTEGER NOT NULL, code TEXT NOT NULL, name TEXT NOT NULL, kana TEXT,
  home_store_id INTEGER NOT NULL REFERENCES org_unit(id), dept_id INTEGER REFERENCES department(id),
  emp_type TEXT NOT NULL DEFAULT 'パート', position TEXT DEFAULT 'スタッフ', wage INTEGER DEFAULT 1100, birthdate TEXT,
  min_hours INTEGER DEFAULT 0, max_hours INTEGER DEFAULT 160, days_off INTEGER DEFAULT 9, max_consecutive INTEGER DEFAULT 5,
  win_start INTEGER DEFAULT 360, win_end INTEGER DEFAULT 1380, active INTEGER DEFAULT 1, notify INTEGER DEFAULT 1,
  power INTEGER DEFAULT 3, grp TEXT, transport INTEGER DEFAULT 0,
  UNIQUE(tenant_id, code)
);
CREATE TABLE IF NOT EXISTS concurrent_store (
  employee_id INTEGER NOT NULL REFERENCES employee(id) ON DELETE CASCADE, store_id INTEGER NOT NULL REFERENCES org_unit(id),
  kenmu_level INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(employee_id, store_id)
);
CREATE TABLE IF NOT EXISTS app_user (
  id INTEGER PRIMARY KEY, tenant_id INTEGER NOT NULL, login_id TEXT NOT NULL, pass_hash TEXT NOT NULL,
  role TEXT NOT NULL, employee_id INTEGER REFERENCES employee(id), scope_unit_id INTEGER REFERENCES org_unit(id),
  locked INTEGER DEFAULT 0, UNIQUE(tenant_id, login_id)
);
CREATE TABLE IF NOT EXISTS device_token (
  user_id INTEGER NOT NULL REFERENCES app_user(id), token TEXT NOT NULL, os TEXT, version TEXT, build TEXT, updated_at TEXT,
  PRIMARY KEY(user_id, token)
);
CREATE TABLE IF NOT EXISTS txn (
  tid TEXT PRIMARY KEY, tenant_id INTEGER NOT NULL, state TEXT NOT NULL, user_id INTEGER, expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS session (
  token TEXT PRIMARY KEY, tenant_id INTEGER NOT NULL, user_id INTEGER NOT NULL, is_app INTEGER NOT NULL DEFAULT 0,
  last_seen REAL NOT NULL, ctx_store_id INTEGER, ctx_dept_id INTEGER
);
CREATE TABLE IF NOT EXISTS shift_pattern (
  id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL REFERENCES org_unit(id), code TEXT NOT NULL, name TEXT NOT NULL,
  start_min INTEGER NOT NULL, end_min INTEGER NOT NULL, break_min INTEGER NOT NULL DEFAULT 0,
  balance INTEGER NOT NULL DEFAULT 0, ake INTEGER NOT NULL DEFAULT 0, UNIQUE(store_id, code)
);
CREATE TABLE IF NOT EXISTS task (
  id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL REFERENCES org_unit(id), category TEXT NOT NULL, name TEXT NOT NULL,
  color TEXT NOT NULL, rank INTEGER NOT NULL DEFAULT 3, is_register INTEGER DEFAULT 0, cap INTEGER, max_run_min INTEGER,
  skill_id INTEGER, skill_level INTEGER, lesson INTEGER NOT NULL DEFAULT 0, UNIQUE(store_id, name)
);
CREATE TABLE IF NOT EXISTS emp_task_priority (
  employee_id INTEGER NOT NULL REFERENCES employee(id) ON DELETE CASCADE, task_id INTEGER NOT NULL REFERENCES task(id),
  symbol TEXT NOT NULL, PRIMARY KEY(employee_id, task_id)
);
CREATE TABLE IF NOT EXISTS emp_pattern_priority (
  employee_id INTEGER NOT NULL REFERENCES employee(id) ON DELETE CASCADE, pattern_id INTEGER NOT NULL REFERENCES shift_pattern(id),
  symbol TEXT NOT NULL, PRIMARY KEY(employee_id, pattern_id)
);
CREATE TABLE IF NOT EXISTS skill (
  id INTEGER PRIMARY KEY, tenant_id INTEGER NOT NULL, category TEXT NOT NULL, name TEXT NOT NULL, UNIQUE(tenant_id, name)
);
CREATE TABLE IF NOT EXISTS emp_skill (
  employee_id INTEGER NOT NULL REFERENCES employee(id) ON DELETE CASCADE, skill_id INTEGER NOT NULL REFERENCES skill(id),
  level INTEGER NOT NULL, PRIMARY KEY(employee_id, skill_id)
);
CREATE TABLE IF NOT EXISTS skill_requirement (
  store_id INTEGER NOT NULL, skill_id INTEGER NOT NULL, min_level INTEGER NOT NULL DEFAULT 1,
  start_min INTEGER NOT NULL, end_min INTEGER NOT NULL, headcount INTEGER NOT NULL DEFAULT 1,
  always INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS holiday_type (
  id INTEGER PRIMARY KEY, tenant_id INTEGER NOT NULL, code TEXT NOT NULL, name TEXT NOT NULL, kind TEXT NOT NULL,
  UNIQUE(tenant_id, code)
);
CREATE TABLE IF NOT EXISTS required_row (
  id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL, dept_id INTEGER NOT NULL, day_type TEXT NOT NULL,
  task_id INTEGER, start_min INTEGER NOT NULL, end_min INTEGER NOT NULL, ord INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_req ON required_row(store_id, dept_id, day_type, task_id);
CREATE TABLE IF NOT EXISTS required_date_row (
  id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL, dept_id INTEGER NOT NULL, date TEXT NOT NULL, task_id INTEGER,
  start_min INTEGER NOT NULL, end_min INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS event_day (store_id INTEGER NOT NULL, date TEXT NOT NULL, name TEXT, kind TEXT NOT NULL DEFAULT 'event',
  PRIMARY KEY(store_id, date));
CREATE TABLE IF NOT EXISTS pair_rule (
  id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL, emp_a INTEGER NOT NULL, emp_b INTEGER NOT NULL, kind TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS weekday_default (
  employee_id INTEGER NOT NULL REFERENCES employee(id) ON DELETE CASCADE, weekday INTEGER NOT NULL,
  kind TEXT NOT NULL, start_min INTEGER, end_min INTEGER, PRIMARY KEY(employee_id, weekday)
);
CREATE TABLE IF NOT EXISTS request_period (
  store_id INTEGER NOT NULL, month TEXT NOT NULL, open_from TEXT NOT NULL, open_to TEXT NOT NULL, PRIMARY KEY(store_id, month)
);
CREATE TABLE IF NOT EXISTS staff_request (
  employee_id INTEGER NOT NULL REFERENCES employee(id) ON DELETE CASCADE, date TEXT NOT NULL, kind TEXT NOT NULL,
  start_min INTEGER, end_min INTEGER, holiday_type_id INTEGER, note TEXT, submitted_at TEXT NOT NULL,
  PRIMARY KEY(employee_id, date)
);
CREATE TABLE IF NOT EXISTS shift (
  id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL, dept_id INTEGER, employee_id INTEGER NOT NULL REFERENCES employee(id) ON DELETE CASCADE,
  date TEXT NOT NULL, pattern_id INTEGER, start_min INTEGER, end_min INTEGER, holiday_type_id INTEGER,
  break_min INTEGER DEFAULT 0, source TEXT NOT NULL DEFAULT 'manual', locked INTEGER DEFAULT 0, is_help INTEGER DEFAULT 0,
  UNIQUE(employee_id, date)
);
CREATE INDEX IF NOT EXISTS ix_shift_store_date ON shift(store_id, date);
CREATE TABLE IF NOT EXISTS month_status (store_id INTEGER NOT NULL, month TEXT NOT NULL, confirmed_at TEXT, PRIMARY KEY(store_id, month));
CREATE TABLE IF NOT EXISTS assignment (
  id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL, employee_id INTEGER NOT NULL, date TEXT NOT NULL,
  start_min INTEGER NOT NULL, end_min INTEGER NOT NULL, task_id INTEGER, kind TEXT NOT NULL DEFAULT 'task', lane INTEGER
);
CREATE INDEX IF NOT EXISTS ix_asg ON assignment(store_id, date);
CREATE TABLE IF NOT EXISTS labor_rule (
  tenant_id INTEGER NOT NULL, code TEXT NOT NULL, name TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1, param INTEGER,
  PRIMARY KEY(tenant_id, code)
);
CREATE TABLE IF NOT EXISTS vacancy (
  id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL, date TEXT NOT NULL, start_min INTEGER NOT NULL, end_min INTEGER NOT NULL,
  task_id INTEGER, message TEXT, status TEXT NOT NULL DEFAULT 'open', created_at TEXT NOT NULL, filled_by INTEGER
);
CREATE TABLE IF NOT EXISTS vacancy_response (
  vacancy_id INTEGER NOT NULL REFERENCES vacancy(id), employee_id INTEGER NOT NULL, responded_at TEXT NOT NULL,
  PRIMARY KEY(vacancy_id, employee_id)
);
CREATE TABLE IF NOT EXISTS message (
  id INTEGER PRIMARY KEY, tenant_id INTEGER NOT NULL, from_user INTEGER NOT NULL, scope_unit_id INTEGER, to_employee_id INTEGER,
  to_store_id INTEGER, audience TEXT NOT NULL DEFAULT 'staff', title TEXT NOT NULL, body TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS message_read (message_id INTEGER NOT NULL, user_id INTEGER NOT NULL, PRIMARY KEY(message_id, user_id));
CREATE TABLE IF NOT EXISTS push_outbox (
  id INTEGER PRIMARY KEY, tenant_id INTEGER NOT NULL, employee_id INTEGER NOT NULL, token TEXT, payload TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pos_hourly (
  store_id INTEGER NOT NULL, date TEXT NOT NULL, hour INTEGER NOT NULL, sales INTEGER NOT NULL, items INTEGER NOT NULL,
  customers INTEGER NOT NULL, PRIMARY KEY(store_id, date, hour)
);
CREATE TABLE IF NOT EXISTS attendance (
  employee_id INTEGER NOT NULL, date TEXT NOT NULL, clock_in INTEGER, clock_out INTEGER, PRIMARY KEY(employee_id, date)
);
CREATE TABLE IF NOT EXISTS setup_run (
  id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL, dept_id INTEGER NOT NULL, ref_from TEXT NOT NULL, ref_to TEXT NOT NULL,
  ran_at TEXT NOT NULL, result TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS task_interval (
  store_id INTEGER NOT NULL, task_a INTEGER NOT NULL REFERENCES task(id), task_b INTEGER NOT NULL REFERENCES task(id),
  PRIMARY KEY(store_id, task_a, task_b)
);
CREATE TABLE IF NOT EXISTS peak_band (store_id INTEGER NOT NULL, start_min INTEGER NOT NULL, end_min INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS driver_value (
  store_id INTEGER NOT NULL, date TEXT NOT NULL, kind TEXT NOT NULL, value REAL NOT NULL, PRIMARY KEY(store_id, date, kind)
);
CREATE TABLE IF NOT EXISTS driver_rule (
  id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL, kind TEXT NOT NULL, min_value REAL NOT NULL, task_id INTEGER REFERENCES task(id),
  start_min INTEGER NOT NULL, end_min INTEGER NOT NULL, headcount INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS weather (
  store_id INTEGER NOT NULL, date TEXT NOT NULL, code TEXT NOT NULL, temp_max REAL, precip REAL, is_forecast INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY(store_id, date)
);
CREATE TABLE IF NOT EXISTS register_actual (
  store_id INTEGER NOT NULL, date TEXT NOT NULL, hour INTEGER NOT NULL, lanes INTEGER NOT NULL, PRIMARY KEY(store_id, date, hour)
);
CREATE TABLE IF NOT EXISTS task_actual (
  id INTEGER PRIMARY KEY, store_id INTEGER NOT NULL, employee_id INTEGER NOT NULL, date TEXT NOT NULL,
  start_min INTEGER NOT NULL, end_min INTEGER NOT NULL, task_id INTEGER
);
CREATE TABLE IF NOT EXISTS labor_budget (store_id INTEGER NOT NULL, month TEXT NOT NULL, amount INTEGER NOT NULL, PRIMARY KEY(store_id, month));
CREATE TABLE IF NOT EXISTS work_model (
  id INTEGER PRIMARY KEY, tenant_id INTEGER NOT NULL, name TEXT NOT NULL, note TEXT, UNIQUE(tenant_id, name)
);
CREATE TABLE IF NOT EXISTS work_model_row (
  model_id INTEGER NOT NULL REFERENCES work_model(id) ON DELETE CASCADE, day_type TEXT NOT NULL, task_name TEXT,
  start_min INTEGER NOT NULL, end_min INTEGER NOT NULL, ord INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS store_model (store_id INTEGER PRIMARY KEY, model_id INTEGER NOT NULL, applied_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS tutorial_step (user_id INTEGER NOT NULL, step TEXT NOT NULL, done_at TEXT NOT NULL, PRIMARY KEY(user_id, step));
CREATE TABLE IF NOT EXISTS favorite (user_id INTEGER NOT NULL, path TEXT NOT NULL, label TEXT NOT NULL, PRIMARY KEY(user_id, path));
"""

_local = threading.local()


def db_path() -> str:
    return os.environ.get("RSHIFT_DB", os.path.join(os.path.dirname(__file__), "..", "..", "data", "rshift.sqlite"))


def connect(path: str | None = None) -> sqlite3.Connection:
    path = path or db_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    con = sqlite3.connect(path, check_same_thread=False, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.execute("PRAGMA journal_mode = WAL")
    con.execute("""CREATE TABLE IF NOT EXISTS session_state (
      token TEXT NOT NULL REFERENCES session(token) ON DELETE CASCADE, kind TEXT NOT NULL, scope TEXT NOT NULL,
      value TEXT NOT NULL, PRIMARY KEY(token, kind, scope)
    )""")
    return con


def get() -> sqlite3.Connection:
    con = getattr(_local, "con", None)
    if con is None or getattr(_local, "path", None) != db_path():
        con = connect()
        _local.con, _local.path = con, db_path()
    return con


def init(con: sqlite3.Connection) -> None:
    con.executescript(SCHEMA)
    con.commit()


def one(con, sql, *args):
    r = con.execute(sql, args).fetchone()
    return dict(r) if r else None


def all_(con, sql, *args):
    return [dict(r) for r in con.execute(sql, args).fetchall()]
