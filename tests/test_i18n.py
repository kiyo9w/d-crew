from __future__ import annotations

import html
import json
import re
from pathlib import Path

import pytest

from conftest import browser_login, make_client

RSHIFT = Path(__file__).resolve().parents[1] / "server" / "rshift"
JP = re.compile(r"[぀-ヿ一-鿿]")
PH = re.compile(r"\{[A-Za-z_]\w*\}")


def catalog(lang):
    return json.loads((RSHIFT / "locales" / f"{lang}.json").read_text(encoding="utf-8"))


def html_lang(r):
    return re.search(r'<html lang="(\w+)"', r.text).group(1)


def visible(page):
    page = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", " ", page, flags=re.S)
    attrs = re.findall(r'(?:title|aria-label|placeholder|alt)="([^"]*)"', page)
    return [s for s in (html.unescape(x).strip() for x in re.sub(r"<[^>]+>", "\n", page).split("\n") + attrs) if s]


def test_default_is_japanese(client):
    r = client.get("/")
    assert html_lang(r) == "ja" and "パスワードを忘れた場合はこちら" in r.text
    assert "rshift_lang" not in r.headers.get("set-cookie", "")
    assert "RS_I18N" not in r.text


def test_switcher_on_login_page(client):
    r = client.get("/")
    assert 'action="/lang"' in r.text
    for name in ("日本語", "English", "Tiếng Việt"):
        assert name in r.text


@pytest.mark.parametrize("lang,text", [("en", "Forgot your password?"), ("vi", "Quên mật khẩu?")])
def test_switch_sets_cookie_and_redirects(client, lang, text):
    r = client.get(f"/lang?l={lang}&next=/forgot.php", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/forgot.php"
    assert f"rshift_lang={lang}" in r.headers["set-cookie"] and "Path=/" in r.headers["set-cookie"]
    r = client.get("/")
    assert html_lang(r) == lang and text in r.text


def test_query_parameter_sets_cookie(client):
    r = client.get("/?lang=vi")
    assert html_lang(r) == "vi" and "rshift_lang=vi" in r.headers["set-cookie"]
    assert html_lang(client.get("/forgot.php")) == "vi"


def test_unknown_language_falls_back_to_japanese(client):
    assert html_lang(client.get("/?lang=fr")) == "ja"
    client.get("/lang?l=xx&next=/", follow_redirects=False)
    assert html_lang(client.get("/")) == "ja"


@pytest.mark.parametrize("nxt", ["//evil.example/", "https://evil.example/", "/\\evil.example", "evil", ""])
def test_switch_never_redirects_off_site(client, nxt):
    r = client.get("/lang", params={"l": "en", "next": nxt}, follow_redirects=False)
    assert r.headers["location"] == "/"


def test_language_survives_login_redirects_and_logout(client, password):
    client.get("/lang?l=en&next=/", follow_redirects=False)
    dest = browser_login(client, "tokyo01", password)
    r = client.get(dest)
    assert html_lang(r) == "en" and "Main menu" in r.text
    r = client.get("/mgr/monthly")
    assert html_lang(r) == "en" and "Automatic Shift Scheduling" in r.text
    client.get("/logout")
    r = client.get("/")
    assert html_lang(r) == "en" and "Log in" in r.text


def test_language_is_per_browser_not_per_account(db_path, password):
    a, b = make_client(), make_client()
    a.get("/?lang=vi")
    browser_login(a, "tokyo01", password)
    browser_login(b, "tokyo01", password)
    assert html_lang(a.get("/mgr/home")) == "vi"
    assert html_lang(b.get("/mgr/home")) == "ja"


def test_login_error_is_localized_but_still_rejected(client):
    client.get("/?lang=en")
    r = client.post("/frontparts/login_check.php", data={"mode": "login", "login_id": "nobody", "login_pass": "x"})
    assert "The ID or password is incorrect." in r.text
    assert client.get("/mgr/home", follow_redirects=False).status_code in (302, 303, 401, 403)


def test_staff_cannot_open_manager_pages_in_any_language(client, password):
    browser_login(client, "s0001", password)
    for lang in ("ja", "en", "vi"):
        r = client.get(f"/mgr/home?lang={lang}", follow_redirects=False)
        assert r.status_code != 200


def test_app_login_contract_stays_japanese(client, password):
    from test_contract import app_login, tid
    client.get("/?lang=en")
    r = app_login(client, tid(client), "s0001", password)
    assert r["result_code"] == "0" and r["result_message"] == "ログインしました。"


def test_form_values_stay_japanese(client, con, password):
    browser_login(client, "tokyo01", password)
    eid = con.execute("SELECT id FROM employee WHERE code='0003'").fetchone()[0]
    r = client.get(f"/mgr/employees/{eid}?lang=en")
    assert 'value="パート"' in r.text and ">Part-time<" in r.text
    assert re.search(r'name="label" value="[^"]*従業員情報', r.text)


def test_saving_in_english_stores_the_same_data(client, con, password):
    browser_login(client, "tokyo01", password)
    eid = con.execute("SELECT id FROM employee WHERE code='0003'").fetchone()[0]
    before = tuple(con.execute("SELECT name, emp_type, position, wage, birthdate FROM employee WHERE id=?", (eid,)).fetchone())
    page = client.get(f"/mgr/employees/{eid}?tab=basic&lang=en").text
    def val(n):
        return html.unescape(re.search(rf'<input[^>]*name="{n}"[^>]*value="([^"]*)"', page).group(1))
    emp_type = html.unescape(re.search(r'<select name="emp_type">.*?<option value="([^"]*)" selected', page, re.S).group(1))
    client.post(f"/mgr/employees/{eid}", data={"tab": "basic", "name": val("name"), "emp_type": emp_type, "position": val("position"),
                                               "wage": val("wage"), "birthdate": val("birthdate")}, follow_redirects=False)
    after = tuple(con.execute("SELECT name, emp_type, position, wage, birthdate FROM employee WHERE id=?", (eid,)).fetchone())
    assert after == before


def test_redirect_message_is_localized_on_display(client, password):
    browser_login(client, "tokyo01", password)
    r = client.get("/mgr/engine?tab=store&msg=保存しました&lang=vi")
    assert "Đã lưu" in r.text


@pytest.mark.parametrize("lang", ["en", "vi"])
def test_catalog_placeholders_and_markup_match(lang):
    for k, v in catalog(lang).items():
        assert v.strip(), k
        assert sorted(PH.findall(k)) == sorted(PH.findall(v)), (k, v)
        assert k.count("<") == v.count("<"), (k, v)


@pytest.mark.parametrize("lang", ["en", "vi"])
def test_every_template_and_script_key_is_translated(lang):
    cat = catalog(lang)
    call = re.compile(r'''(?<![\w.])(?:_|js)\(\s*(["'])((?:\\.|(?!\1).)*)\1''', re.S)
    missing = set()
    for f in RSHIFT.glob("templates/**/*.html"):
        for m in call.finditer(f.read_text(encoding="utf-8")):
            key = m.group(2).replace('\\"', '"').replace("\\'", "'")
            if JP.search(key) and key not in cat:
                missing.add((f.name, key))
    from rshift import i18n
    missing |= {("rshift.js", k) for k in i18n.JS_KEYS if k not in cat}
    assert not missing, sorted(missing)[:20]


def test_glossary_terms():
    en, vi = catalog("en"), catalog("vi")
    for ja, e, v in [("必要人時", "Required person-hours", "Số giờ công cần thiết"), ("シフト自動作成", "Automatic Shift Scheduling", "Tự động xếp ca"),
                     ("希望休", "Requested Day Off", "Ngày nghỉ mong muốn"), ("欠員募集", "Open Shifts", "Ca cần người"),
                     ("予実管理", "Plan vs Actual", "Đối chiếu kế hoạch và thực tế"), ("標準作業モデル", "Standard Work Model", "Mô hình công việc tiêu chuẩn"),
                     ("必要人数", "Required Headcount", "Số nhân sự cần thiết")]:
        assert en[ja].lower() == e.lower() and vi[ja].lower() == v.lower(), ja


def test_task_chip_ink_uses_the_higher_contrast():
    from rshift.app import templates

    chip = templates.env.from_string("{{ background|contrast_ink }}")
    for color, ink in (("#757575", "#fff"), ("#767676", "#000"), ("#abc", "#000")):
        assert chip.render(background=color) == ink


def test_helpers():
    from rshift import i18n
    with i18n.use_lang("ja"):
        assert i18n.tr("保存しました") == "保存しました"
    with i18n.use_lang("en"):
        assert i18n.tr("保存しました") == "Saved"
        assert i18n.tr("まだ誰も訳していない文") == "まだ誰も訳していない文"
        assert i18n.tr("連続勤務日数の上限を超えています（7連勤）") == "Consecutive workdays exceed the limit (7\u00a0days in a row)"
        assert i18n.tr("3行目: 従業員コードが見つかりません") == "Row 3: Employee code not found"
        assert i18n.tr("母の日") == "母の日" and i18n.tr("佐藤（東京）") == "佐藤（東京）"
        assert str(i18n.label("<b>x</b>")) == "&lt;b&gt;x&lt;/b&gt;"
        assert str(i18n.jinja_("{name}に適用", name="<i>")) == "Apply to &lt;i&gt;"
        assert "\\x27" in str(i18n.js_text("「{name}」を作成しました", name="O'Brien"))
        assert list(i18n.weekdays)[0] == "Mon"
    with i18n.use_lang("vi"):
        assert list(i18n.weekdays)[-1] == "CN"


MGR_PAGES = ["home", "monthly", "daily", "required", "easy-setup", "drivers", "models", "engine", "employees", "masters",
             "masters?tab=rules", "files", "help", "analysis", "shortage", "labor-cost", "actual", "register-variance",
             "task-hours", "diagnosis", "rules", "vacancy", "messages", "forecast", "registers", "qr", "search"]
STAFF_PAGES = ["home", "request", "shift", "work", "others", "vacancy", "messages", "settings"]


@pytest.mark.parametrize("lang", ["en", "vi"])
def test_no_untranslated_labels(client, password, lang):
    keys = {k for k in catalog(lang) if JP.search(k) and "{" not in k and len(k) > 1}
    exempt_pages = {"files"}
    browser_login(client, "tokyo01", password)
    left = []
    for p in MGR_PAGES:
        if p in exempt_pages:
            continue
        sep = "&" if "?" in p else "?"
        r = client.get(f"/mgr/{p}{sep}lang={lang}")
        assert r.status_code == 200 and html_lang(r) == lang, p
        left += [(p, s) for s in visible(r.text) if s in keys]
    staff = make_client()
    staff.get(f"/?lang={lang}")
    browser_login(staff, "s0001", password)
    for p in STAFF_PAGES:
        r = staff.get(f"/staffpage/{p}")
        assert r.status_code == 200 and html_lang(r) == lang, p
        left += [(p, s) for s in visible(r.text) if s in keys]
    assert not left, left[:20]


def test_japanese_pages_have_no_translation_keys_or_catalog(client, password):
    browser_login(client, "tokyo01", password)
    r = client.get("/mgr/monthly")
    assert html_lang(r) == "ja" and "シフト自動作成" in r.text and "RS_I18N" not in r.text


def test_js_catalog_in_english(client, password):
    browser_login(client, "tokyo01", password)
    r = client.get("/mgr/monthly?lang=en")
    data = json.loads(re.search(r"window\.RS_I18N = (\{.*?\});</script>", r.text).group(1))
    assert data["lang"] == "en" and data["wd"][0] == "Mon" and data["msgs"]["保存できませんでした"] == "Could not save"


def test_staff_dynamic_error_is_localized(client, con, password):
    browser_login(client, "s0001", password)
    con.execute("UPDATE request_period SET open_to='2026-12-01' WHERE month='2027-01'")
    con.commit()
    r = client.post("/staffpage/request?lang=en", data={"month": "2027-01"})
    assert r.status_code == 409 and r.text == "Outside the request period."


def test_skillcheck_api_adds_display_labels_only(client, password):
    browser_login(client, "tokyo01", password)
    ja = client.get("/mgr/api/skillcheck?month=2026-12").json()
    en = client.get("/mgr/api/skillcheck?month=2026-12&lang=en").json()
    assert [(r["category"], r["name"], r["avg"]) for r in ja["rows"]] == [(r["category"], r["name"], r["avg"]) for r in en["rows"]]
    row = next(r for r in en["rows"] if r["name"] == "接客力")
    assert row["name_label"] == "Customer service skills" and row["category_label"] == "Personal skills"
    assert all(r["name_label"] == r["name"] for r in ja["rows"])
