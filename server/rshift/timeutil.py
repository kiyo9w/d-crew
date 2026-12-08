"""Time helpers. Business-day minutes run past 24:00 (up to 30:00) as in the vendor app (SPEC §4, D-3)."""
from __future__ import annotations

import calendar
import datetime as dt
import os
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Asia/Tokyo")
SLOT = 15  # minutes per slot
WEEKDAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
WEEKDAY_JA = ["月", "火", "水", "木", "金", "土", "日"]


def now() -> dt.datetime:
    """Tenant clock; RSHIFT_NOW (ISO, Asia/Tokyo) overrides for tests."""
    override = os.environ.get("RSHIFT_NOW")
    if override:
        d = dt.datetime.fromisoformat(override)
        return d if d.tzinfo else d.replace(tzinfo=TZ)
    return dt.datetime.now(TZ)


def today() -> dt.date:
    return now().date()


def weekday(iso) -> int:
    return dt.date.fromisoformat(str(iso)[:10]).weekday()


def parse_hm(s: str | None) -> int | None:
    """'9:00' -> 540, '27:30' -> 1650; '' -> None."""
    if s is None:
        return None
    s = str(s).strip()
    if not s:
        return None
    if ":" not in s:
        return int(float(s)) * 60
    h, m = s.split(":", 1)
    v = int(h) * 60 + int(m)
    if not 0 <= v <= 30 * 60:
        raise ValueError(f"time out of range: {s}")
    return v


def fmt_hm(v: int | None) -> str:
    if v is None:
        return ""
    return f"{v // 60}:{v % 60:02d}"


def month_days(month: str) -> list[dt.date]:
    y, m = map(int, month.split("-"))
    return [dt.date(y, m, d) for d in range(1, calendar.monthrange(y, m)[1] + 1)]


def month_add(month: str, k: int) -> str:
    y, m = map(int, month.split("-"))
    m0 = y * 12 + (m - 1) + k
    return f"{m0 // 12:04d}-{m0 % 12 + 1:02d}"


def day_type(con, store_id: int, d: dt.date) -> str:
    """Weekday key, or the 特殊日 kind registered for the date: event, busy (繁忙日) or quiet (閑散日)."""
    r = con.execute("SELECT kind FROM event_day WHERE store_id=? AND date=?", (store_id, d.isoformat())).fetchone()
    return (r[0] or "event") if r else WEEKDAY_KEYS[d.weekday()]


def fiscal_year(d: dt.date, start_month: int = 4) -> int:
    return d.year if d.month >= start_month else d.year - 1


def slots(start: int, end: int) -> range:
    return range(start // SLOT, (end + SLOT - 1) // SLOT)


def required_break(work_min: int) -> int:
    """Labor Standards Act art. 34: >6h -> 45 min, >8h -> 60 min."""
    if work_min > 8 * 60:
        return 60
    if work_min > 6 * 60:
        return 45
    return 0
