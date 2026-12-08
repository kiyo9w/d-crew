#!/usr/bin/env python3
"""Browser walk of the manager and staff UIs (PARITY M-1…M-9, S-1/S-2/S-6 shots) against a running server.

  scripts/verify_ui.py --base http://demo.localhost:8078 --out evidence/verify/run-1/ui --password …

Every check records pass/fail; screenshots land in --out; the JSON report goes next to it (ui-report.json).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import traceback
from pathlib import Path

from playwright.sync_api import Page, expect, sync_playwright

RESULTS: list[dict] = []


def check(item: str, name: str):
    def deco(fn):
        def run(*a, **kw):
            t0 = time.time()
            try:
                fn(*a, **kw)
                RESULTS.append({"item": item, "check": name, "ok": True, "s": round(time.time() - t0, 1)})
                print(f"PASS {item:5} {name}")
            except Exception as e:  # noqa: BLE001 - every failure is reported, the walk continues
                RESULTS.append({"item": item, "check": name, "ok": False, "error": f"{type(e).__name__}: {e}"[:600]})
                print(f"FAIL {item:5} {name}: {e}")
                traceback.print_exc(limit=2)
        return run
    return deco


def shot(page: Page, out: Path, name: str, full=False):
    page.screenshot(path=str(out / f"{name}.png"), full_page=full)


def login(page: Page, base: str, user: str, pw: str):
    page.context.clear_cookies()
    page.goto(base + "/")
    page.fill("#login_id", user)
    page.fill("#login_pass", pw)
    page.click("button[type=submit]")
    page.wait_for_load_state("networkidle")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--password", required=True)
    ap.add_argument("--today", required=True, help="tenant 'today' (YYYY-MM-DD), matches the server's RSHIFT_NOW")
    a = ap.parse_args(argv)
    base, out, pw = a.base.rstrip("/"), Path(a.out), a.password
    out.mkdir(parents=True, exist_ok=True)
    this_m, today = a.today[:7], a.today
    y, m = map(int, this_m.split("-"))
    next_m = f"{y + (m == 12)}-{(m % 12) + 1:02d}"
    prev_m = f"{y - (m == 1)}-{((m - 2) % 12) + 1:02d}"

    with sync_playwright() as p:
        br = p.chromium.launch(ignore_default_args=["--disable-back-forward-cache"])
        ctx = br.new_context(viewport={"width": 1440, "height": 900}, locale="ja-JP")
        page = ctx.new_page()
        console_errors: list[str] = []
        page.on("console", lambda msg: console_errors.append(msg.text) if msg.type == "error" else None)
        page.on("pageerror", lambda e: console_errors.append(str(e)))
        login(page, base, "tokyo01", pw)

        @check("M-1", "shell: 10-item rail, help link, store/department context")
        def m1():
            page.goto(base + "/mgr/home")
            expect(page.locator(".rail a")).to_have_count(10)
            expect(page.locator(".topbar .help")).to_contain_text("お困りの時はこちら")
            expect(page.locator("select[name=store_id]")).to_be_visible()
            expect(page.locator("select[name=dept_id]")).to_be_visible()
            shot(page, out, "home")
            page.select_option("select[name=dept_id]", label="レジ")
            page.wait_for_load_state("networkidle")
            expect(page.locator(".topbar .ctx")).to_contain_text("東京 ／ レジ")
            page.select_option("select[name=dept_id]", label="共通")
            page.wait_for_load_state("networkidle")
        m1()

        @check("M-2", "monthly grid: 過不足 row, ⚠ marks, ⓘ leave popover")
        def m2a():
            page.goto(base + f"/mgr/monthly?month={prev_m}")
            expect(page.locator("tr.excess td.nm")).to_have_text("過不足（人時）")
            n_days = page.locator("#grid thead th").count() - 3
            assert n_days in (28, 29, 30, 31), n_days
            assert page.locator("#grid .cell .w").count() > 0, "history month should show ⚠"
            shot(page, out, "monthly-warn")
            page.locator("[data-leave]").first.click()
            expect(page.locator("#leavePop")).to_contain_text("休暇取得日数")
            expect(page.locator("#leavePop")).to_contain_text("累計")
            shot(page, out, "monthly-leave")
        m2a()

        @check("M-2", "monthly: シフト自動作成 runs the engine and refreshes; cell edit locks; 確定")
        def m2b():
            page.goto(base + f"/mgr/monthly?month={next_m}")
            page.click("#auto")
            page.wait_for_selector("#auto-result", timeout=90_000)
            txt = page.locator("#auto-result").inner_text()
            assert page.url == base + f"/mgr/monthly?month={next_m}", page.url
            rate = float(re.search(r"([\d.]+)%", txt).group(1))
            assert rate >= 90, txt
            assert page.locator("#grid .cell.work").count() > 200
            shot(page, out, "monthly-auto")
            cell = page.locator("#grid tbody tr:nth-child(3) .cell[data-e]").nth(4)
            e, d = cell.get_attribute("data-e"), cell.get_attribute("data-d")
            cell.click()
            expect(page.locator("#editor")).to_be_visible()
            shot(page, out, "monthly-edit")
            page.locator("#editor [data-pattern]").first.click()
            page.wait_for_load_state("networkidle")
            edited = page.locator(f'.cell[data-e="{e}"][data-d="{d}"]')
            expect(edited).to_have_class(re.compile(r"\blocked\b"))
            expect(edited).to_have_class(re.compile(r"\bwork\b"))
            page.click("#confirm")
            review = page.locator("#confirm-month")
            expect(review).to_be_visible()
            expect(page.locator(".page-h .pill.ok")).to_have_count(0)
            shot(page, out, "monthly-confirm-review")
            review.locator('button[value="cancel"]').click()
            expect(review).to_have_count(0)
            expect(page.locator(".page-h .pill.ok")).to_have_count(0)
            page.click("#confirm")
            review.locator('button[value="confirm"]').click()
            expect(page.locator(".page-h .pill.ok")).to_have_text("確定済み")
        m2b()

        @check("M-3", "人員配置チェック modal: bands, matrix, drill-down cards")
        def m3():
            page.goto(base + f"/mgr/monthly?month={this_m}")
            page.click("#skillBtn")
            page.wait_for_selector("#skillBody table.sk")
            assert page.locator("#skillBody td.r").count() >= 28
            for b in ("b0", "b1", "b2", "b3", "b4"):
                expect(page.locator(f"#skillBody .filters .band.{b}")).to_be_visible()
            shot(page, out, "skill-check")
            page.locator("#skillBody td.r").nth(3).click()
            expect(page.locator("#skillBody .kpi")).to_have_count(3)
            assert page.locator("#skillBody .hr-card").count() >= 1
            shot(page, out, "skill-check-drill")
            page.click("#skBack")
            page.wait_for_selector("#skillBody table.sk")
            page.locator("#skillModal [data-close]").first.click()
        m3()

        @check("M-4", "daily timeline: 従業員別 / レジ別, 自動割当, drag-paint persists")
        def m4():
            page.goto(base + f"/mgr/daily?date={today}")
            assert page.locator("tr[data-e]").count() >= 5
            assert page.locator("td.s[title]").count() > 50, "assignments should be painted"
            shot(page, out, "daily-emp")
            page.goto(base + f"/mgr/daily?date={today}&view=reg")
            assert page.locator("#timeline tbody tr").first.locator("td.s[title]").count() > 0
            shot(page, out, "daily-reg")
            page.goto(base + f"/mgr/daily?date={today}")
            page.click("#autoAssign")
            page.wait_for_selector("#kpi", timeout=60_000)
            row = page.locator("tr[data-e]").nth(1)
            eid = row.get_attribute("data-e")
            cells = row.locator("td.s.paint")
            first_m = int(cells.nth(8).get_attribute("data-m"))
            page.locator('.palette [data-task]', has_text="清掃").click()
            b1, b2 = cells.nth(8).bounding_box(), cells.nth(11).bounding_box()
            page.mouse.move(b1["x"] + 4, b1["y"] + 8)
            page.mouse.down()
            page.mouse.move(b2["x"] + 4, b2["y"] + 8, steps=6)
            page.mouse.up()
            page.wait_for_load_state("networkidle")
            page.reload()
            painted = page.locator(f'tr[data-e="{eid}"] td.s[data-m="{first_m}"]')
            expect(painted).to_have_attribute("title", re.compile("清掃"))
            expect(page.locator(f'tr[data-e="{eid}"] td.s[data-m="{first_m + 45}"]')).to_have_attribute("title", re.compile("清掃"))
            shot(page, out, "daily-paint")
        m4()

        @check("M-5", "必要人時の定義: tabs, rows, 人時計, copy to other days")
        def m5():
            page.goto(base + "/mgr/required?mode=weekday&day_type=mon")
            expect(page.locator(".tabs a")).to_have_text(["曜日", "イベント日", "繁忙日", "閑散日"])
            n = page.locator("tr[data-row]").count()
            assert n >= 3
            before = float(page.locator("#phTotal").inner_text())
            shot(page, out, "required")
            page.click("#addRow")
            last = page.locator("tr[data-row]").last
            last.locator("[name=s]").fill("10:00")
            last.locator("[name=e]").fill("14:00")
            expect(page.locator("#phTotal")).to_have_text(re.compile(str(int(before + 4))))
            page.check("input[name=copy][value=tue]")
            page.click("#saveRows")
            expect(page.locator("#reqMsg")).to_contain_text("保存しました")
            page.goto(base + "/mgr/required?mode=weekday&day_type=tue")
            assert abs(float(page.locator("#phTotal").inner_text()) - (before + 4)) < 0.01
            page.goto(base + "/mgr/required?mode=event")
            expect(page.locator(".tabs a.on")).to_have_text("イベント日")
        m5()

        @check("M-6", "作業別人時管理表 with filters and Apr–Mar columns")
        def m6():
            page.goto(base + "/mgr/task-hours")
            heads = page.locator("#taskHours thead th").all_inner_texts()
            months = [h for h in heads if h.endswith("月")]
            assert months[0] == "4月" and months[-1] == "3月" and len(months) == 12, heads
            assert page.locator("#taskHours tbody tr").count() > 5
            shot(page, out, "task-hours")
        m6()

        @check("M-7", "AIかんたん設定 panel, result checklist, history")
        def m7():
            page.goto(base + "/mgr/easy-setup")
            page.click("#runSetup")
            page.wait_for_selector("#setupResult", timeout=60_000)
            expect(page.locator("#setupResult .check")).to_have_count(2)
            expect(page.locator("#setupResult")).to_contain_text("AIかんたん設定が実行されました")
            shot(page, out, "easy-setup")
            page.goto(base + "/mgr/easy-setup?history=1")
            assert page.locator("table.t tbody tr").count() >= 1
        m7()

        @check("M-8", "employee detail: priority symbols, skills radar, 兼任, weekday defaults")
        def m8():
            page.goto(base + "/mgr/employees")
            page.locator("#emps tbody a").first.click()
            page.wait_for_load_state("networkidle")
            url = page.url.split("?")[0]
            page.goto(url + "?tab=skills")
            page.wait_for_selector("#radar svg polygon")
            assert page.locator("#radar svg text").count() >= 6
            shot(page, out, "employee")
            page.goto(url + "?tab=tasks")
            assert page.locator("input[type=radio][value='◎']").count() >= 4
            page.goto(url + "?tab=concurrent")
            expect(page.locator("select[name=add]")).to_be_visible()
            page.goto(url + "?tab=defaults")
            expect(page.locator("select[name=kind0]")).to_be_visible()
        m8()

        @check("M-9", "secondary pages render with live data")
        def m9():
            pages = {
                "vacancy": ("/mgr/vacancy", "#vacancies"), "messages": ("/mgr/messages", "#msgs tbody tr"),
                "help": (f"/mgr/help?date={today}", "#helpCands tbody tr"), "diagnosis": (f"/mgr/diagnosis?month={prev_m}", "#diag tbody tr"),
                "analysis": (f"/mgr/analysis?month={prev_m}", "#analysis tbody tr"), "rules": (f"/mgr/rules?month={prev_m}", "#rollup tbody tr"),
                "qr": ("/mgr/qr", "#qrImg"), "files": ("/mgr/files", "input[type=file]"), "registers": (f"/mgr/registers?date={today}", "#regPlan tbody tr"),
                "actual": (f"/mgr/actual?month={prev_m}", "#actual tbody tr"), "search": ("/mgr/search?q=佐藤", ".card"),
            }
            for name, (path, sel) in pages.items():
                page.goto(base + path)
                assert page.locator(sel).count() >= 1, (name, sel)
                shot(page, out, name)
            page.goto(base + "/mgr/vacancy")
            date = f"{this_m}-06"
            page.locator('#vacancy-form input[name="date"]').fill(date)
            page.fill("input[name=start]", "17:00")
            with page.expect_response(re.compile(rf"/api/vacancy-recipients\?date={date}&end=21%3A00$")) as preview:
                page.fill("input[name=end]", "21:00")
            count = preview.value.json()["count"]
            assert count > 0
            expect(page.locator("#vacancy-recipient-count")).to_contain_text(f"{count}人")
            page.click("#vacancy-form button.primary")
            expect(page.locator("#vacFlash")).to_contain_text(f"{count}件のプッシュ通知")
            page.goto(base + "/mgr/qr")
            j = json.loads(page.locator("#qrPayload").inner_text())
            assert set(j) == {"name", "url"}
        m9()

        @check("M-11", "industry settings and 予実 screens render with live data; a setting saves")
        def m11():
            pages = {
                "engine": ("/mgr/engine", "input[name=power_min]"), "engine-skills": ("/mgr/engine?tab=skills", "#skillReqs tbody tr"),
                "engine-patterns": ("/mgr/engine?tab=patterns", "#patternFlags tbody tr"), "engine-days": ("/mgr/engine?tab=days", "#specialDays tbody tr"),
                "forecast": (f"/mgr/forecast?date={today}", "#forecastDays tbody tr"), "drivers": (f"/mgr/drivers?month={next_m}", "#driverValues tbody tr"),
                "register-variance": ("/mgr/register-variance", "#variance tbody tr"), "shortage": (f"/mgr/shortage?month={this_m}", "#shortHeat tbody tr"),
                "labor-cost": (f"/mgr/labor-cost?month={this_m}", "#costEmp tbody tr"), "models": ("/mgr/models", "#models tbody tr"),
                "actual-tasks": ("/mgr/actual", "#taskActual tbody tr"), "required-busy": ("/mgr/required?mode=busy", ".tabs a.on"),
            }
            for name, (path, sel) in pages.items():
                page.goto(base + path)
                assert page.locator(sel).count() >= 1, (name, sel)
                shot(page, out, name)
            expect(page.locator("body")).not_to_contain_text("Internal Server Error")
            # a store manager sees only their store (Tokyo, -5.9 %): on plan at the default 10 %, flagged at 5 %
            page.goto(base + "/mgr/register-variance")
            expect(page.locator("#variance")).to_contain_text("計画どおり")
            page.goto(base + "/mgr/register-variance?threshold=5")
            expect(page.locator("#variance")).to_contain_text("要フォロー")
            page.goto(base + f"/mgr/monthly?month={this_m}")
            expect(page.locator("thead")).to_contain_text("繁忙")
            page.goto(base + "/mgr/engine?tab=store")
            page.fill("input[name=power_min]", "9")
            page.click("form:has(input[name=power_min]) button.primary")
            expect(page.locator(".flash")).to_contain_text("保存しました")
            assert page.locator("input[name=power_min]").input_value() == "9"
            page.fill("input[name=power_min]", "8")
            page.click("form:has(input[name=power_min]) button.primary")
            page.goto(base + "/mgr/home")
            expect(page.locator("#tutorial")).to_contain_text("初期設定チュートリアル")
            assert page.locator("header select[name=store_id], header select[name=dept_id]").count() == 0
            page.goto(base + f"/mgr/monthly?month={this_m}")
            page.select_option("header select[name=dept_id]", label="レジ")
            page.wait_for_load_state("networkidle")
            assert "/mgr/monthly" in page.url
            expect(page.locator("header select[name=dept_id] option:checked")).to_have_text("レジ")
            page.select_option("header select[name=dept_id]", label="共通")
            page.wait_for_load_state("networkidle")
        m11()

        @check("M-1", "no console errors on manager pages")
        def mconsole():
            assert not console_errors, console_errors[:5]
        mconsole()

        # ---------------- staff portal (phone viewport) ----------------
        sctx = br.new_context(viewport={"width": 390, "height": 844}, locale="ja-JP", is_mobile=True, has_touch=True)
        sp = sctx.new_page()

        @check("S-1", "browser login accepts a capitalized ID and opens staff home")
        def s1():
            login(sp, base, "S0003", pw)
            assert sp.url == f"{base}/staffpage/home", sp.url
            cache = sp.request.get(sp.url).headers["cache-control"]
            assert "no-store" in {directive.strip() for directive in cache.split(",")}
        s1()

        @check("S-2", "request form: prefilled, two-column flowing list, 申請する")
        def s2():
            sp.set_viewport_size({"width": 768, "height": 1024})
            sp.goto(f"{base}/staffpage/request?month={next_m}")
            cols = sp.eval_on_selector(".req-list", "el => getComputedStyle(el).columnCount")
            assert cols == "2", cols
            first, second = sp.locator(".req-day").nth(0).bounding_box(), sp.locator(".req-day").nth(20).bounding_box()
            assert second["x"] > first["x"] + 100, "day 21 should flow into the second column"
            assert sp.locator(".req-day select option[value=work][selected]").count() > 0, "weekday defaults prefill"
            shot(sp, out, "staff-request", full=True)
            sp.set_viewport_size({"width": 390, "height": 844})
            day = f"{next_m}-05"
            sp.locator(f'select[name="kind_{day}"]').select_option("work")
            start = sp.locator(f'input[name="start_{day}"]')
            end = sp.locator(f'input[name="end_{day}"]')
            start.fill("900")
            end.fill("abc")
            end.press("Tab")
            expect(sp.locator(f"#error-{day}")).to_be_visible()
            expect(end).to_have_attribute("aria-invalid", "true")
            end.fill("1530")
            end.press("Tab")
            expect(end).to_have_value("15:30")
            sp.locator(".req-submit button").click()
            sp.wait_for_load_state("networkidle")
            expect(sp.locator("#reqSaved")).to_contain_text("のシフト希望を送りました。")
            expect(sp.locator("#reqSaved")).to_contain_text("出勤")
            expect(sp.locator(f'input[name="end_{day}"]')).to_have_value("15:30")
        s2()

        @check("S-6", "staff pages: home, shift, work, messages, settings (browser)")
        def s6():
            # tasks are assigned for today … today+2 (seed.demo); open the first of those days this person works
            sp.goto(f"{base}/staffpage/shift?month={this_m}")
            dates = sorted({h.split("date=")[1] for h in sp.locator("a[href*='work?date=']").evaluate_all("els => els.map(e => e.getAttribute('href'))")})
            work_day = next((d for d in dates if today <= d <= f"{today[:8]}{int(today[8:]) + 2:02d}"), None)
            assert work_day, f"s0003 has no shift in the assigned window: {dates[:5]}"
            for name, path, sel in [("staff-home", "home", ".sp-card"), ("staff-shift", f"shift?month={this_m}", ".sp-row"),
                                    ("staff-work", f"work?date={work_day}", ".blk"), ("staff-messages", "messages", "textarea"),
                                    ("staff-settings", "settings", "input[name=notify]")]:
                sp.goto(f"{base}/staffpage/{path}")
                assert sp.locator(sel).count() >= 1, (name, sel)
                shot(sp, out, name, full=True)
            with sp.expect_response(lambda r: r.request.method == "POST" and r.url == f"{base}/staffpage/settings") as saved:
                sp.locator('#notifyForm input[value="0"]').check()
            assert saved.value.status == 204
            expect(sp.locator("#notifyStatus")).to_contain_text("通知設定を保存しました。")
            sp.reload()
            expect(sp.locator('#notifyForm input[value="0"]')).to_be_checked()
            expect(sp.locator(".sp-nav a")).to_have_count(6)
        s6()

        @check("S-6", "staff pages do not return after web logout and Back")
        def s6_logout():
            sp.locator('a[href="/logout"]').click()
            expect(sp.locator("#login_id")).to_be_visible()
            sp.go_back()
            expect(sp.locator("#login_id")).to_be_visible()
            expect(sp.locator(".sp-nav")).to_have_count(0)
        s6_logout()

        @check("S-6", "app session: ticket landing and native://logout")
        def s6b():
            sctx.clear_cookies()
            r = sp.request.get(base + "/frontparts/login_check.php?mode=get_transactionid")
            tid = r.json()["transactionid"]
            res = sp.request.post(base + "/frontparts/login_check.php", form={
                "transactionid": tid, "mode": "login_app", "login_id": "s0003", "login_pass": pw, "os": "Android15",
                "device_token": "ui-walk", "varsion": "1.0.21a", "version": "1.0.21a", "build": "25"}).json()
            assert res["result_code"] == "0", res
            sp.goto(f"{base}/staffpage/?transactionid={tid}&is_app=1")
            sp.goto(f"{base}/staffpage/settings")
            assert sp.locator('a[href="native://logout"]').count() == 1
            shot(sp, out, "staff-settings-app", full=True)
            sp.goto(f"{base}/staffpage/?transactionid={tid}&is_app=1")
            expect(sp.locator("body")).to_contain_text("不正なページ")
        s6b()

        br.close()

    ok = all(r["ok"] for r in RESULTS)
    report = {"base": base, "ok": ok, "passed": sum(r["ok"] for r in RESULTS), "total": len(RESULTS), "results": RESULTS}
    (out.parent / "ui-report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
    print(f"UI {'OK' if ok else 'FAILED'} {report['passed']}/{report['total']}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
