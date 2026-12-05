"""Deterministic demo data. Test credentials live here (seed file), never in docs or chat.

Tenants:
  demo  — デモリテール株式会社: 2 blocks / 3 areas / 3 subareas / 3 stores, ~40 staff
  kita  — 北国ストア: 1 store, staff portal flag `staffpage_app` (SPEC §3 portal switch)
Logins (all password `demo1234`): hq01 (HQ), tokyo01 (Tokyo creator), yoko01, osaka01, s0001..s0040 (staff)
"""
from __future__ import annotations

import datetime as dt
import math
import random

from . import auth
from . import timeutil as T
from .db import all_, connect, init, one
from .domain import counts_to_rows, recompute_kenmu
from .engine import rules

PASSWORD = "demo1234"
SURNAMES = ["佐藤", "鈴木", "高橋", "田中", "伊藤", "渡辺", "山本", "中村", "小林", "加藤", "吉田", "山田", "佐々木", "山口", "松本",
            "井上", "木村", "林", "斎藤", "清水", "山崎", "森", "池田", "橋本", "阿部", "石川", "山下", "中島", "石井", "小川",
            "前田", "岡田", "長谷川", "藤田", "後藤", "近藤", "村上", "遠藤", "青木", "坂本"]
GIVEN = ["陽菜", "蓮", "結衣", "湊", "美咲", "大翔", "葵", "悠真", "凛", "颯太", "莉子", "陸", "芽依", "樹", "さくら", "翔", "楓", "海斗", "結菜", "優斗"]


def _curve(peaks: list[tuple[int, int, int]], base: int, open_m: int, close_m: int) -> list[int]:
    c = [0] * 120
    for s in range(open_m // 15, close_m // 15):
        v = base
        for a, b, add in peaks:
            if a <= s * 15 < b:
                v += add
        c[s] = v
    return c


def seed(path: str | None = None, today: dt.date | None = None) -> dict:
    rnd = random.Random(42)
    con = connect(path)
    init(con)
    if one(con, "SELECT id FROM tenant WHERE slug='demo'"):
        return {"seeded": False}
    today = today or T.today()
    this_month = today.strftime("%Y-%m")
    next_month = T.month_add(this_month, 1)

    con.execute("INSERT INTO tenant(slug, name, maint_enabled) VALUES ('demo','デモリテール株式会社',1)")
    tid = one(con, "SELECT id FROM tenant WHERE slug='demo'")["id"]
    rules.seed_rules(con, tid)
    for code, name, kind in [("公", "公休", "public"), ("有", "有給休暇", "paid"), ("希", "希望休", "request"), ("特", "特別休暇", "special")]:
        con.execute("INSERT INTO holiday_type(tenant_id, code, name, kind) VALUES (?,?,?,?)", (tid, code, name, kind))

    def unit(level, parent, code, name, **kw):
        cols = ["tenant_id", "level", "parent_id", "code", "name"] + list(kw)
        con.execute(f"INSERT INTO org_unit({','.join(cols)}) VALUES ({','.join('?' * len(cols))})", (tid, level, parent, code, name, *kw.values()))
        return one(con, "SELECT id FROM org_unit WHERE tenant_id=? AND code=?", tid, code)["id"]

    b_e = unit(1, None, "B01", "東日本ブロック")
    b_w = unit(1, None, "B02", "西日本ブロック")
    a_kanto = unit(2, b_e, "A01", "関東エリア")
    a_kansai = unit(2, b_w, "A02", "関西エリア")
    sa_tokyo = unit(3, a_kanto, "SA01", "東京サブエリア")
    sa_kana = unit(3, a_kanto, "SA02", "神奈川サブエリア")
    sa_osaka = unit(3, a_kansai, "SA03", "大阪サブエリア")
    st_tokyo = unit(4, sa_tokyo, "S001", "東京", open_min=420, close_min=1380, phone="03-0000-0001", register_count=6, register_throughput=450, break_mode="middle")
    st_yoko = unit(4, sa_kana, "S002", "横浜", open_min=540, close_min=1320, phone="045-000-0002", register_count=4, register_throughput=450, break_mode="avoid_peak")
    st_osaka = unit(4, sa_osaka, "S003", "大阪", open_min=540, close_min=1740, phone="06-0000-0003", register_count=4, register_throughput=400, break_mode="middle")
    stores_ = [st_tokyo, st_yoko, st_osaka]
    depts = {}
    for s in stores_:
        for dn in ["共通", "レジ", "食品"]:
            con.execute("INSERT INTO department(store_id, name) VALUES (?,?)", (s, dn))
        depts[s] = {r["name"]: r["id"] for r in all_(con, "SELECT * FROM department WHERE store_id=?", s)}

    # skills
    skill_defs = [("業務スキル", "在庫管理"), ("業務スキル", "レジ対応"), ("業務スキル", "発注"), ("業務スキル", "マルチタスク"),
                  ("パーソナルスキル", "接客力"), ("パーソナルスキル", "クレーム一次対応"), ("パーソナルスキル", "新人指導"), ("パーソナルスキル", "閉店業務")]
    for cat, nm in skill_defs:
        con.execute("INSERT INTO skill(tenant_id, category, name) VALUES (?,?,?)", (tid, cat, nm))
    skill = {r["name"]: r["id"] for r in all_(con, "SELECT * FROM skill WHERE tenant_id=?", tid)}

    patterns = {
        st_tokyo: [("早", "早番", 420, 960, 60), ("中", "中番", 600, 1140, 60), ("遅", "遅番", 840, 1380, 60),
                   ("A", "朝短", 540, 780, 0), ("B", "昼短", 660, 960, 0), ("C", "夕短", 1020, 1320, 0), ("D", "通し", 420, 1200, 60)],
        st_yoko: [("早", "早番", 540, 1080, 60), ("遅", "遅番", 780, 1320, 60), ("A", "朝短", 540, 780, 0), ("C", "夕短", 1020, 1320, 0)],
        st_osaka: [("早", "早番", 540, 1080, 60), ("遅", "遅番", 840, 1380, 60), ("夜", "夜勤", 1260, 1740, 60), ("C", "夕短", 1020, 1320, 0)],
    }
    for s, pats in patterns.items():
        con.executemany("INSERT INTO shift_pattern(store_id, code, name, start_min, end_min, break_min) VALUES (?,?,?,?,?,?)",
                        [(s, *p) for p in pats])
    tasks_def = [("レジ", "レジ", "#2f7fd8", 1, 1, None, 60, None, None), ("接客", "売場", "#e2a03f", 2, 0, None, None, None, None),
                 ("品出し", "売場", "#5bb56a", 3, 0, None, None, None, None), ("事務所作業", "事務所", "#8c8fa6", 2, 0, 1, None, "発注", 2),
                 ("清掃", "売場", "#d9735b", 4, 0, None, None, None, None)]
    for s in stores_:
        for nm, cat, color, rank, isreg, cap, mr, sk, lv in tasks_def:
            con.execute("INSERT INTO task(store_id, category, name, color, rank, is_register, cap, max_run_min, skill_id, skill_level) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (s, cat, nm, color, rank, isreg, cap, mr, skill.get(sk) if sk else None, lv))

    # employees
    n_by_store = {st_tokyo: 22, st_yoko: 10, st_osaka: 10}
    emp_rows = []
    k = 0
    for s, n in n_by_store.items():
        for i in range(n):
            k += 1
            sur, giv = SURNAMES[(k - 1) % len(SURNAMES)], GIVEN[(k * 7) % len(GIVEN)]
            if i < 2:
                etype, pos, mn, mx, off, mc, wage = "正社員", ("店長" if i == 0 else "副店長"), 150, 176, 9, 5, 1600
            elif i < 6:
                etype, pos, mn, mx, off, mc, wage = "パート", "リーダー", 100, 140, 10, 5, 1250
            else:
                etype, pos, mn, mx, off, mc, wage = rnd.choice(["パート", "アルバイト"]), "スタッフ", rnd.choice([40, 60, 80]), rnd.choice([90, 110, 120]), rnd.choice([12, 14, 16]), 4, rnd.choice([1100, 1150, 1200])
            birth = dt.date(rnd.randint(1965, 2005), rnd.randint(1, 12), rnd.randint(1, 28)).isoformat()
            if s == st_tokyo and i == 21:
                birth = dt.date(today.year - 17, 4, 2).isoformat()  # one minor for rule R06
            ws, we = (420, 1380) if s == st_tokyo else ((540, 1740) if s == st_osaka else (540, 1320))
            if etype != "正社員" and rnd.random() < 0.5:
                ws, we = rnd.choice([(ws, 1020), (600, we), (ws, we)])
            con.execute("""INSERT INTO employee(tenant_id, code, name, kana, home_store_id, dept_id, emp_type, position, wage, birthdate,
                           min_hours, max_hours, days_off, max_consecutive, win_start, win_end) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (tid, f"{k:04d}", f"{sur} {giv}", None, s, depts[s]["共通"], etype, pos, wage, birth, mn, mx, off, mc, ws, we))
            eid = one(con, "SELECT id FROM employee WHERE tenant_id=? AND code=?", tid, f"{k:04d}")["id"]
            emp_rows.append((eid, s, i, etype, ws, we))
            con.execute("INSERT INTO app_user(tenant_id, login_id, pass_hash, role, employee_id) VALUES (?,?,?,?,?)",
                        (tid, f"s{k:04d}", auth.hash_pw(PASSWORD), "staff", eid))
            # skills
            for nm, sid in skill.items():
                base = 4 if i < 2 else (3 if i < 6 else 1)
                lvl = max(0, min(5, base + rnd.choice([-1, 0, 0, 1])))
                if nm == "発注" and i >= 6:
                    lvl = 0
                if lvl:
                    con.execute("INSERT INTO emp_skill(employee_id, skill_id, level) VALUES (?,?,?)", (eid, sid, lvl))
            # pattern priorities
            for p in all_(con, "SELECT * FROM shift_pattern WHERE store_id=?", s):
                if p["start_min"] < ws or p["end_min"] > we:
                    sym = "×"
                elif etype == "正社員":
                    sym = "◎" if p["end_min"] - p["start_min"] >= 480 else "△"
                else:
                    sym = rnd.choice(["◎", "○", "○", "△"]) if p["end_min"] - p["start_min"] <= 540 else rnd.choice(["△", ""])
                con.execute("INSERT INTO emp_pattern_priority VALUES (?,?,?)", (eid, p["id"], sym))
            # task priorities
            for t in all_(con, "SELECT * FROM task WHERE store_id=?", s):
                if t["name"] == "事務所作業":
                    sym = "◎" if i < 2 else ""
                elif t["name"] == "レジ":
                    sym = "△" if i < 2 else rnd.choice(["◎", "◎", "○"])
                elif t["name"] == "清掃":
                    sym = rnd.choice(["○", "△"])
                else:
                    sym = rnd.choice(["◎", "○", "○"])
                con.execute("INSERT INTO emp_task_priority VALUES (?,?,?)", (eid, t["id"], sym))
            # weekday defaults (creator-set request defaults)
            for wd in range(7):
                if rnd.random() < (0.75 if etype == "正社員" else 0.55):
                    a = max(ws, 540) if we - ws > 600 else ws
                    con.execute("INSERT INTO weekday_default VALUES (?,?,?,?,?)", (eid, wd, "work", a, min(we, a + 480)))
                else:
                    con.execute("INSERT INTO weekday_default VALUES (?,?,?,?,?)", (eid, wd, "off", None, None))

    # managers
    for login, role, emp_code, scope in [("hq01", "hq", None, None), ("tokyo01", "creator", "0001", st_tokyo),
                                         ("yoko01", "creator", "0023", st_yoko), ("osaka01", "creator", "0033", st_osaka)]:
        eid = one(con, "SELECT id FROM employee WHERE tenant_id=? AND code=?", tid, emp_code)["id"] if emp_code else None
        con.execute("INSERT INTO app_user(tenant_id, login_id, pass_hash, role, employee_id, scope_unit_id) VALUES (?,?,?,?,?,?)",
                    (tid, login, auth.hash_pw(PASSWORD), role, eid, scope))

    # 兼任: two Yokohama staff also work in Tokyo, one Tokyo leader in Osaka
    tokyo_ids = [e[0] for e in emp_rows if e[1] == st_tokyo]
    yoko_ids = [e[0] for e in emp_rows if e[1] == st_yoko]
    for eid in yoko_ids[6:8]:
        con.execute("INSERT INTO concurrent_store(employee_id, store_id) VALUES (?,?)", (eid, st_tokyo))
    con.execute("INSERT INTO concurrent_store(employee_id, store_id) VALUES (?,?)", (tokyo_ids[3], st_osaka))
    recompute_kenmu(con, tid)
    con.execute("INSERT INTO pair_rule(store_id, emp_a, emp_b, kind) VALUES (?,?,?, 'ng')", (st_tokyo, tokyo_ids[0], tokyo_ids[1]))
    con.execute("INSERT INTO pair_rule(store_id, emp_a, emp_b, kind) VALUES (?,?,?, 'must')", (st_tokyo, tokyo_ids[21], tokyo_ids[4]))

    # required person-hours (共通) per weekday + per-task requirements
    for s in stores_:
        st = one(con, "SELECT * FROM org_unit WHERE id=?", s)
        # calibrated so monthly demand is ~80-85 % of the roster's combined max hours (a staffable store)
        big = s == st_tokyo
        for wd, key in enumerate(T.WEEKDAY_KEYS + ["event", "busy", "quiet"]):
            weekend = key in ("sat", "sun", "event")
            add = 2 if key == "busy" else (1 if weekend else (-1 if key == "quiet" else 0))
            peak = (3 if big else 1) + add
            peaks = [(660, 840, peak), (1020, 1200, peak), (540, 660, 1 if big else 0)]
            curve = _curve(peaks, (3 if big else 2), st["open_min"], st["close_min"])
            curve = [min(v, 1) if i * 15 >= 23 * 60 else v for i, v in enumerate(curve)]  # overnight floor of one
            for i, (a, b) in enumerate(counts_to_rows(curve)):
                con.execute("INSERT INTO required_row(store_id, dept_id, day_type, task_id, start_min, end_min, ord) VALUES (?,?,?,?,?,?,?)",
                            (s, depts[s]["共通"], key, None, a, b, i))
            tasks = {t["name"]: t["id"] for t in all_(con, "SELECT * FROM task WHERE store_id=?", s)}
            reg_curve = _curve([(660, 840, 2 + add), (1020, 1200, 2 + add)], max(1, 1 + add), st["open_min"] + 60, st["close_min"] - 30)
            reg_curve = [min(v, st["register_count"]) for v in reg_curve]
            per_task = {"レジ": reg_curve,
                        "品出し": _curve([(420, 660, 2)], 1, st["open_min"], st["close_min"] - 120),
                        "接客": _curve([(660, 1200, 1)], 0, st["open_min"] + 120, st["close_min"]),
                        "事務所作業": _curve([], 1, 540, 1020),
                        "清掃": _curve([(st["close_min"] - 90, st["close_min"], 1)], 0, st["close_min"] - 90, st["close_min"])}
            for nm, c in per_task.items():
                if s != st_tokyo:
                    c = [max(0, round(v * 0.6)) if v > 1 else v for v in c]
                for i, (a, b) in enumerate(counts_to_rows(c)):
                    con.execute("INSERT INTO required_row(store_id, dept_id, day_type, task_id, start_min, end_min, ord) VALUES (?,?,?,?,?,?,?)",
                                (s, depts[s]["共通"], key, tasks[nm], a, b, i))
        for sk, lvl, a, b, hc in [("接客力", 2, 600, 1200, 2), ("新人指導", 3, 540, 1080, 1), ("クレーム一次対応", 3, 720, 1260, 1),
                                  ("閉店業務", 2, st["close_min"] - 120, st["close_min"], 1), ("レジ対応", 2, 660, 1200, 3)]:
            con.execute("INSERT INTO skill_requirement(store_id, skill_id, min_level, start_min, end_min, headcount) VALUES (?,?,?,?,?,?)",
                        (s, skill[sk], lvl, a, b, hc if s == st_tokyo else max(1, hc - 1)))

    # event days: 2nd Sunday each month in Tokyo (sale day)
    for mo in [T.month_add(this_month, k) for k in range(-3, 3)]:
        sundays = [d for d in T.month_days(mo) if d.weekday() == 6]
        con.execute("INSERT OR IGNORE INTO event_day(store_id, date, name) VALUES (?,?,?)", (st_tokyo, sundays[1].isoformat(), "日曜市"))

    # history: 3 past months of plausible shifts (input for AIかんたん設定)
    hist_from = dt.date.fromisoformat(T.month_add(this_month, -3) + "-01")
    hist_to = dt.date.fromisoformat(this_month + "-01") - dt.timedelta(days=1)
    pats_by_store = {s: all_(con, "SELECT * FROM shift_pattern WHERE store_id=?", s) for s in stores_}
    kokyu = one(con, "SELECT id FROM holiday_type WHERE tenant_id=? AND code='公'", tid)["id"]
    d = hist_from
    while d <= hist_to:
        for eid, s, i, etype, ws, we in emp_rows:
            prob = 0.72 if etype == "正社員" else 0.5
            ok = [p for p in pats_by_store[s] if p["start_min"] >= ws and p["end_min"] <= we]
            if ok and rnd.random() < prob:
                p = rnd.choice(ok)
                con.execute("INSERT INTO shift(store_id, dept_id, employee_id, date, pattern_id, start_min, end_min, break_min, source) VALUES (?,?,?,?,?,?,?,?, 'manual')",
                            (s, depts[s]["共通"], eid, d.isoformat(), p["id"], p["start_min"], p["end_min"], p["break_min"]))
                if rnd.random() < 0.9:
                    con.execute("INSERT INTO attendance VALUES (?,?,?,?)", (eid, d.isoformat(), p["start_min"] + rnd.choice([-5, 0, 0, 3]), p["end_min"] + rnd.choice([0, 5, 12, -3])))
            else:
                con.execute("INSERT INTO shift(store_id, dept_id, employee_id, date, holiday_type_id, source) VALUES (?,?,?,?,?, 'manual')",
                            (s, depts[s]["共通"], eid, d.isoformat(), kokyu))
        d += dt.timedelta(days=1)
    for s in stores_:
        for mo in [T.month_add(this_month, k) for k in range(-3, 0)]:
            con.execute("INSERT INTO month_status VALUES (?,?,?)", (s, mo, f"{mo}-25T12:00:00+09:00"))

    # weather: 12 weeks of observations + 14 days of forecast, one region for Tokyo/Yokohama and one for Osaka.
    # Its own generator keeps the rest of the seed unchanged.
    wr = random.Random(7)
    region_wx = {}
    for region in ("kanto", "kansai"):
        dd = today - dt.timedelta(weeks=12)
        while dd < today + dt.timedelta(days=14):
            doy = dd.timetuple().tm_yday
            temp = round(17 + 12 * math.cos((doy - 215) / 365 * 2 * math.pi) + wr.uniform(-3, 3) + (1 if region == "kansai" else 0), 1)
            r = wr.random()
            code = "晴" if r < 0.45 else ("曇" if r < 0.72 else ("雪" if temp <= 6 and r > 0.93 else "雨"))
            precip = 0.0 if code in ("晴", "曇") else round(wr.uniform(2, 25), 1)
            region_wx[region, dd.isoformat()] = (code, temp, precip, 1 if dd >= today else 0)
            dd += dt.timedelta(days=1)
    store_region = {st_tokyo: "kanto", st_yoko: "kanto", st_osaka: "kansai"}
    for s in stores_:
        for (rg, iso), (code, temp, precip, fc) in region_wx.items():
            if rg == store_region[s]:
                con.execute("INSERT INTO weather VALUES (?,?,?,?,?,?)", (s, iso, code, temp, precip, fc))
    WX_EFFECT = {"晴": 1.08, "曇": 1.0, "雨": 0.82, "雪": 0.65}

    # POS hourly history: 12 weeks + forecast horizon handled by engine
    for s in stores_:
        st = one(con, "SELECT * FROM org_unit WHERE id=?", s)
        dd = today - dt.timedelta(weeks=12)
        events = {r["date"] for r in all_(con, "SELECT date FROM event_day WHERE store_id=?", s)}
        base_scale = 1.0 if s == st_tokyo else 0.6
        while dd < today:
            code, temp, _, _ = region_wx[store_region[s], dd.isoformat()]
            wk = (1.25 if dd.weekday() >= 5 else 1.0) * WX_EFFECT[code] * (0.93 if temp >= 30 else (0.92 if temp <= 5 else 1.0))
            ev = 1.4 if dd.isoformat() in events else 1.0
            for h in range(st["open_min"] // 60, min(24, st["close_min"] // 60)):
                shape = 0.5 + (1.0 if 11 <= h <= 13 else 0) + (1.2 if 17 <= h <= 19 else 0) + (0.3 if 14 <= h <= 16 else 0)
                items = int(600 * shape * wk * ev * base_scale * rnd.uniform(0.9, 1.1))
                cust = max(1, items // 9)
                con.execute("INSERT INTO pos_hourly VALUES (?,?,?,?,?,?)", (s, dd.isoformat(), h, items * 230, items, cust))
            dd += dt.timedelta(days=1)

    # industry settings from the vendor's archived homepage (WB index), with their own generator
    ir = random.Random(11)
    con.execute("INSERT INTO skill(tenant_id, category, name) VALUES (?,?,?)", (tid, "資格", "登録販売者"))
    licensed = one(con, "SELECT id FROM skill WHERE tenant_id=? AND name='登録販売者'", tid)["id"]
    for eid, s, i, etype, ws, we in emp_rows:
        power = 5 if i < 2 else (4 if i < 6 else ir.choice([1, 2, 2, 3, 3]))
        grp = (["食品売場", "日用品売場"][i % 2] if s == st_tokyo and i >= 6 else None)
        con.execute("UPDATE employee SET power=?, grp=?, transport=? WHERE id=?", (power, grp, ir.choice([0, 300, 420, 600]), eid))
        # 登録販売者: store leads plus staff whose window reaches opening or closing
        if s == st_tokyo and (i < 2 or (i < 12 and (ws <= 420 or we >= 1380))):
            con.execute("INSERT INTO emp_skill(employee_id, skill_id, level) VALUES (?,?,?)", (eid, licensed, 1))
    tokyo_st = one(con, "SELECT * FROM org_unit WHERE id=?", st_tokyo)
    con.execute("INSERT INTO skill_requirement(store_id, skill_id, min_level, start_min, end_min, headcount, always) VALUES (?,?,?,?,?,?,1)",
                (st_tokyo, licensed, 1, tokyo_st["open_min"], tokyo_st["close_min"], 1))
    con.execute("UPDATE org_unit SET power_min=8 WHERE id=?", (st_tokyo,))
    con.execute("UPDATE shift_pattern SET balance=1 WHERE store_id=? AND code='遅'", (st_tokyo,))
    con.execute("UPDATE shift_pattern SET ake=1 WHERE store_id=? AND code='夜'", (st_osaka,))
    for a, b in [(660, 840), (1020, 1200)]:
        con.execute("INSERT INTO peak_band VALUES (?,?,?)", (st_tokyo, a, b))
    tk_tasks = {r["name"]: r["id"] for r in all_(con, "SELECT * FROM task WHERE store_id=?", st_tokyo)}
    con.execute("INSERT INTO task_interval VALUES (?,?,?)", (st_tokyo, tk_tasks["事務所作業"], tk_tasks["清掃"]))
    # 特殊日: year-end busy days this month, quiet days early next month
    for dday in T.month_days(this_month)[-6:-1]:
        con.execute("INSERT OR REPLACE INTO event_day VALUES (?,?,?, 'busy')", (st_tokyo, dday.isoformat(), "年末繁忙"))
    for dday in T.month_days(next_month)[4:7]:
        con.execute("INSERT OR REPLACE INTO event_day VALUES (?,?,?, 'quiet')", (st_tokyo, dday.isoformat(), "年始閑散"))
    # 売上予算モード in Yokohama: staffing per budget band, budgets entered for next month
    yk = one(con, "SELECT * FROM org_unit WHERE id=?", st_yoko)
    yk_tasks = {r["name"]: r["id"] for r in all_(con, "SELECT * FROM task WHERE store_id=?", st_yoko)}
    con.execute("UPDATE org_unit SET need_mode='budget' WHERE id=?", (st_yoko,))
    for band, extra in [(0, -1), (900_000, 0), (1_300_000, 1)]:
        for a, b, hc in [(yk["open_min"], yk["close_min"], 2), (660, 840, 1 + extra), (1020, 1200, 1 + extra)]:
            if not hc:
                continue
            con.execute("INSERT INTO driver_rule(store_id, kind, min_value, task_id, start_min, end_min, headcount) VALUES (?,?,?,?,?,?,?)",
                        (st_yoko, "budget", band, None, a, b, hc))
        for a, b, hc in [(yk["open_min"] + 60, yk["close_min"] - 30, 1), (660, 840, 1 + extra), (1020, 1200, max(0, extra))]:
            if hc:
                con.execute("INSERT INTO driver_rule(store_id, kind, min_value, task_id, start_min, end_min, headcount) VALUES (?,?,?,?,?,?,?)",
                            (st_yoko, "budget", band, yk_tasks["レジ"], a, b, hc))
    for dday in T.month_days(next_month):
        v = 1_400_000 if dday.weekday() >= 5 else ir.choice([700_000, 800_000, 950_000, 1_000_000])
        con.execute("INSERT INTO driver_value VALUES (?,?,?,?)", (st_yoko, dday.isoformat(), "budget", v))
    # レジ開設実績 for the last 4 weeks: Yokohama on plan, Osaka over-opens, Tokyo moved to full self-checkout 14 days ago
    self_checkout = today - dt.timedelta(days=14)
    for s in stores_:
        st = one(con, "SELECT * FROM org_unit WHERE id=?", s)
        for r in all_(con, "SELECT * FROM pos_hourly WHERE store_id=? AND date >= ?", s, (today - dt.timedelta(days=28)).isoformat()):
            thr = st["register_throughput"] * (1.6 if s == st_tokyo and r["date"] >= self_checkout.isoformat() else 1.0)
            lanes = max(1, min(st["register_count"], -(-r["items"] // int(thr)))) + (1 if s == st_osaka and ir.random() < 0.7 else 0)
            lanes += ir.choice([0, 0, 0, 1, -1]) if s != st_osaka else 0
            con.execute("INSERT INTO register_actual VALUES (?,?,?,?)", (s, r["date"], r["hour"], max(1, min(st["register_count"] + 1, lanes))))
    # 人件費予算
    for mo in (this_month, next_month):
        for s, amount in [(st_tokyo, 3_300_000), (st_yoko, 1_600_000), (st_osaka, 1_950_000)]:
            con.execute("INSERT INTO labor_budget VALUES (?,?,?)", (s, mo, amount))
    # 標準作業モデル: HQ keeps two models, built from the Tokyo and Yokohama settings
    from .domain import model_from_store
    model_from_store(con, tid, st_tokyo, depts[st_tokyo]["共通"], "大型店モデル", "売上規模 大・駅前立地")
    model_from_store(con, tid, st_yoko, depts[st_yoko]["共通"], "標準店モデル", "売上規模 中・郊外立地")

    # request period for next month (open now) + some staff requests
    for s in stores_:
        con.execute("INSERT INTO request_period VALUES (?,?,?,?)", (s, next_month, (today - dt.timedelta(days=10)).isoformat(),
                                                                    (today + dt.timedelta(days=12)).isoformat()))
        con.execute("INSERT INTO request_period VALUES (?,?,?,?)", (s, this_month, (today - dt.timedelta(days=40)).isoformat(),
                                                                    (today - dt.timedelta(days=15)).isoformat()))
    kibo = one(con, "SELECT id FROM holiday_type WHERE tenant_id=? AND code='希'", tid)["id"]
    yukyu = one(con, "SELECT id FROM holiday_type WHERE tenant_id=? AND code='有'", tid)["id"]
    for mo in (this_month, next_month):
        for eid, s, i, etype, ws, we in emp_rows:
            if s != st_tokyo or rnd.random() < 0.3:
                continue
            for dday in rnd.sample(T.month_days(mo), 3):
                kind_off = rnd.random() < 0.7
                con.execute("INSERT OR REPLACE INTO staff_request(employee_id, date, kind, start_min, end_min, holiday_type_id, submitted_at) VALUES (?,?,?,?,?,?,?)",
                            (eid, dday.isoformat(), "off" if kind_off else "work", None if kind_off else max(ws, 540),
                             None if kind_off else min(we, 1080), (yukyu if rnd.random() < 0.2 else kibo) if kind_off else None,
                             T.now().isoformat()))

    # messages
    hq = one(con, "SELECT id FROM app_user WHERE login_id='hq01'")["id"]
    con.execute("INSERT INTO message(tenant_id, from_user, scope_unit_id, audience, title, body, created_at) VALUES (?,?,?,'managers',?,?,?)",
                (tid, hq, b_e, "年末年始の営業時間について", "12/31は18時閉店、1/1は休業です。シフト作成時にご注意ください。", T.now().isoformat()))
    tk = one(con, "SELECT id FROM app_user WHERE login_id='tokyo01'")["id"]
    con.execute("INSERT INTO message(tenant_id, from_user, to_store_id, audience, title, body, created_at) VALUES (?,?,?,'staff',?,?,?)",
                (tid, tk, st_tokyo, "来月のシフト希望提出のお願い", "希望の提出期限までに「申請する」を押してください。", T.now().isoformat()))
    con.commit()

    # second tenant with the alternate staff portal
    con.execute("INSERT INTO tenant(slug, name, staff_portal, hide_others_requests) VALUES ('kita','北国ストア','staffpage_app',1)")
    t2 = one(con, "SELECT id FROM tenant WHERE slug='kita'")["id"]
    rules.seed_rules(con, t2)
    con.execute("INSERT INTO holiday_type(tenant_id, code, name, kind) VALUES (?,?,?,?)", (t2, "公", "公休", "public"))
    con.execute("INSERT INTO org_unit(tenant_id, level, parent_id, code, name) VALUES (?,?,?,?,?)", (t2, 1, None, "K1", "本部"))
    k1 = one(con, "SELECT id FROM org_unit WHERE tenant_id=? AND code='K1'", t2)["id"]
    con.execute("INSERT INTO org_unit(tenant_id, level, parent_id, code, name, open_min, close_min) VALUES (?,?,?,?,?,?,?)", (t2, 4, k1, "K001", "札幌", 540, 1260))
    ks = one(con, "SELECT id FROM org_unit WHERE tenant_id=? AND code='K001'", t2)["id"]
    con.execute("INSERT INTO department(store_id, name) VALUES (?, '共通')", (ks,))
    con.execute("INSERT INTO employee(tenant_id, code, name, home_store_id, dept_id) VALUES (?,?,?,?,(SELECT id FROM department WHERE store_id=?))",
                (t2, "9001", "北 太郎", ks, ks))
    e2 = one(con, "SELECT id FROM employee WHERE tenant_id=? AND code='9001'", t2)["id"]
    con.execute("INSERT INTO app_user(tenant_id, login_id, pass_hash, role, employee_id) VALUES (?,?,?,?,?)", (t2, "k9001", auth.hash_pw(PASSWORD), "staff", e2))
    con.commit()
    return {"seeded": True, "tenant_id": tid, "tokyo": st_tokyo, "this_month": this_month, "next_month": next_month}


def plan_current_month(con, store_id: int, month: str, confirm: bool = True, time_limit: float = 10.0) -> dict:
    """Run the monthly engine + daily assignment for a few days so the demo has live data."""
    from .engine import daily, monthly
    k = monthly.build_and_solve(con, store_id, month, time_limit=time_limit)
    if confirm:
        con.execute("INSERT OR REPLACE INTO month_status VALUES (?,?,?)", (store_id, month, T.now().isoformat()))
        con.commit()
    return k


def demo(path: str | None = None, time_limit: float = 10.0) -> dict:
    """Seed, then plan + confirm the current month in every demo store and assign tasks for the next 3 days in Tokyo."""
    from .engine import daily
    r = seed(path)
    if not r.get("seeded", True):
        return r
    con = connect(path)
    out = {}
    for s in all_(con, "SELECT id, name FROM org_unit WHERE tenant_id=? AND level=4 ORDER BY code", r["tenant_id"]):
        out[s["name"]] = plan_current_month(con, s["id"], r["this_month"], time_limit=time_limit)
    today = T.today()
    for k in range(3):
        daily.solve_day(con, r["tokyo"], (today + dt.timedelta(days=k)).isoformat(), time_limit=time_limit / 2)
    # 予実管理: assign tasks for the last three days, then log the task actuals with drift
    ar = random.Random(13)
    for k in range(1, 4):
        d = (today - dt.timedelta(days=k)).isoformat()
        daily.solve_day(con, r["tokyo"], d, time_limit=time_limit / 2)
        for a in all_(con, "SELECT * FROM assignment WHERE store_id=? AND date=? AND kind='task'", r["tokyo"], d):
            s0 = a["start_min"] + ar.choice([0, 0, 5, -5, 10])
            e0 = a["end_min"] + ar.choice([0, 0, 10, -10, 15, 20])
            con.execute("INSERT INTO task_actual(store_id, employee_id, date, start_min, end_min, task_id) VALUES (?,?,?,?,?,?)",
                        (r["tokyo"], a["employee_id"], d, s0, max(s0 + 5, e0), a["task_id"]))
    con.commit()
    return {**r, "monthly": out}


if __name__ == "__main__":
    import sys
    r = demo(sys.argv[1] if len(sys.argv) > 1 else None)
    print(r)
