"""Tick docs/PARITY-CHECKLIST.md Run 1 / Run 2 columns from recorded evidence/verify/run-<n>/ reports.

An item is ticked only when every source mapped to it passed in that run's recorded files.
"""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHECKLIST = ROOT / "docs" / "PARITY-CHECKLIST.md"

# item -> pytest name prefixes (file::name) and/or UI walk item ids
PYTEST = {
    "E-1": ["test_contract::test_invalid_tenant"], "E-2": ["test_contract::test_transaction_id"],
    "E-3": ["test_contract::test_app_login_"], "E-4": ["test_contract::test_ticket_"],
    "E-5": ["test_contract::test_relogin_marker"], "E-6": ["test_contract::test_maintenance"],
    "E-7": ["test_contract::test_ip_allowlist"], "E-8": ["test_contract::test_portal_switch"],
    "E-9": ["test_contract::test_shell_simulator"], "E-10": ["test_contract::test_pairing_qr"],
    "E-11": ["test_contract::test_push_outbox"],
    "D-1": ["test_domain::test_kenmu_level"], "D-2": ["test_domain::test_required_rows"],
    "D-3": ["test_domain::test_overnight_times"], "D-4": ["test_io::test_priority_upload"],
    "D-5": ["test_io::test_master_uploads"], "D-6": ["test_io::test_exports"], "D-7": ["test_domain::test_leave_counts"],
    "O-1": ["test_engine::test_monthly_"], "O-2": ["test_engine::test_daily_"], "O-3": ["test_engine::test_breaks"],
    "O-4": ["test_engine::test_easy_setup"], "O-5": ["test_engine::test_register_forecast"], "O-6": ["test_rules::"],
    "O-7": ["test_engine::test_diagnosis"], "O-8": ["test_engine::test_task_hours_table"],
    "O-9": ["test_engine::test_skill_check"], "O-10": ["test_io::test_attendance_actuals"],
    "S-1": ["test_staff::test_landing"], "S-2": ["test_staff::test_request_overwrite"],
    "S-3": ["test_staff::test_confirm_gate"], "S-4": ["test_staff::test_others_visibility"],
    "S-5": ["test_staff::test_vacancy_flow"],
    "O-11": ["test_industry::test_licensed_person"], "O-12": ["test_industry::test_lesson_"],
    "O-13": ["test_industry::test_power_floor"], "O-14": ["test_industry::test_late_shift_and_weekend"],
    "O-15": ["test_industry::test_set_peak_times"], "O-16": ["test_industry::test_group_breaks"],
    "O-17": ["test_industry::test_far_apart_tasks"], "O-18": ["test_industry::test_shortage_by"],
    "O-19": ["test_industry::test_day_after_night_duty", "test_industry::test_24h_store"],
    "O-20": ["test_industry::test_sales_budget", "test_industry::test_call_volume"],
    "O-21": ["test_industry::test_busy_and_quiet"], "O-22": ["test_industry::test_weather_linked"],
    "O-23": ["test_industry::test_register_variance"], "O-24": ["test_industry::test_task_plan_vs_actual"],
    "O-25": ["test_industry::test_labor_cost"],
    "M-11": ["test_industry::test_work_model_", "test_industry::test_models_screen_", "test_industry::test_context_switch_",
             "test_industry::test_industry_screens_"],
}
UI = {f"M-{i}": [f"M-{i}"] for i in range(1, 10)} | {"M-11": ["M-11"]} | {"S-1": ["S-1"], "S-2": ["S-2"], "S-6": ["S-6"]}


def results(run: Path):
    cases = {}
    for tc in ET.parse(run / "pytest.xml").iter("testcase"):
        mod = tc.get("classname", "").split(".")[-1]
        ok = not any(c.tag in ("failure", "error", "skipped") for c in tc)
        cases[f"{mod}::{tc.get('name')}"] = ok
    ui = {}
    for r in json.loads((run / "ui-report.json").read_text())["results"]:
        ui[r["item"]] = ui.get(r["item"], True) and r["ok"]
    sim = json.loads((run / "shell-sim.json").read_text())
    hygiene = (run / "hygiene.txt").read_text().startswith("clean")
    return cases, ui, sim, hygiene


def passed(item, cases, ui, sim, hygiene) -> bool:
    checks = []
    for pre in PYTEST.get(item, []):
        hit = [ok for name, ok in cases.items() if name.startswith(pre)]
        checks.append(bool(hit) and all(hit))
    for u in UI.get(item, []):
        checks.append(ui.get(u, False))
    if item == "E-9":
        checks.append(str(sim.get("login", {}).get("result_code", sim.get("result_code"))) == "0" or '"result_code": "0"' in json.dumps(sim))
    if item == "M-10":
        checks.append(hygiene)
    return bool(checks) and all(checks)


def main() -> int:
    runs = {n: results(ROOT / "evidence" / "verify" / f"run-{n}") for n in (1, 2)}
    out, missing = [], []
    for line in CHECKLIST.read_text().splitlines():
        m = re.match(r"^\| ([EDOSM]-\d+) \| ([a-z-]+) \|", line)
        if m:
            item, tier = m.groups()
            cells = line.rstrip().rstrip("|").split("|")
            marks = ["[x]" if passed(item, *runs[n]) else "[ ]" for n in (1, 2)]
            cells[-2], cells[-1] = f" {marks[0]} ", f" {marks[1]} "
            line = "|".join(cells) + "|"
            if tier == "must-have" and marks != ["[x]", "[x]"]:
                missing.append(item)
        out.append(line)
    CHECKLIST.write_text("\n".join(out) + "\n")
    print("must-have not passing both runs:", missing or "none")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
