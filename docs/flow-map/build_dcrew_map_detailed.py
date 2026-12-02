#!/usr/bin/env python3
"""
D-Crew (Retail Workforce Optimization) architecture map for Tira Studio.

Built on the same engine and layout grammar as the Vowkey Architecture Map
(build_vowkey_tree.py v9): a centre System Map, a spine board above and below,
colour-coded wing boards joined by trunk corridors, corner icon badges, link
("port") cards, and a two-row legend.

Content comes only from the proposal memo (docs/proposal/労務管理を考える.md).
Anything the proposal leaves unspecified is drawn as a red "open question" card,
never filled in.

Output: dcrew-flow-old.tira.json  (the detailed version; paste into a Tira Studio canvas)
Run:    python3 build_dcrew_map.py
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import tira_canvas as tc  # noqa: E402
from tira_canvas import CanvasBuilder, STYLES, HEADER_BAR_STYLE  # noqa: E402

OUT_PATH = HERE / "dcrew-flow-old.tira.json"

# ---------------------------------------------------------------------------
# D-Crew colour grammar (one colour per domain, same as the Vowkey map's grammar)
# ---------------------------------------------------------------------------
STYLES.update({
    "stp":       {"stroke": "green",  "fill": "green",  "width": 2},     # Staffing Plan
    "shf":       {"stroke": "yellow", "fill": "yellow", "width": 2},     # Shift Management
    "adj":       {"stroke": "orange", "fill": "orange", "width": 2},     # Staffing Adjustment
    "lab":       {"stroke": "blue",   "fill": "blue",   "width": 2},     # Labor Management
    "ana":       {"stroke": "purple", "fill": "purple", "width": 2},     # Productivity Analytics
    "emp":       {"stroke": "blue",   "fill": "green",  "width": 2},     # Employee App
    "q":         {"stroke": "red",    "width": 2},                       # Open question
    "d1_stp":    {"stroke": "green",  "width": 2},
    "d1_shf":    {"stroke": "yellow", "width": 2},
    "d1_adj":    {"stroke": "orange", "width": 2},
    "d1_lab":    {"stroke": "blue",   "width": 2},
    "d1_ana":    {"stroke": "purple", "width": 2},
    "d1_emp":    {"stroke": "blue",   "width": 2},
    "d2_stp":    {"stroke": "green",  "dashed": True, "width": 1.5},
    "frame_stp": {"stroke": "green",  "width": 1},
    "frame_ana": {"stroke": "purple", "width": 1},
    "frame_adj": {"stroke": "orange", "width": 1},
    "frame_dc":  {"stroke": "green",  "width": 1.2},
})
HEADER_BAR_STYLE.update({
    "d1_stp": {"stroke": "green",  "fill": "green",  "width": 1.5},
    "d1_shf": {"stroke": "yellow", "fill": "yellow", "width": 1.5},
    "d1_adj": {"stroke": "orange", "fill": "orange", "width": 1.5},
    "d1_lab": {"stroke": "blue",   "fill": "blue",   "width": 1.5},
    "d1_ana": {"stroke": "purple", "fill": "purple", "width": 1.5},
    "d1_emp": {"stroke": "blue",   "fill": "green",  "width": 1.5},
})
tc.BADGE_FILL_OVERRIDES.update({
    "calendar": "yellow", "chart": "purple", "clock": "blue", "store": "yellow",
    "hq": "purple", "staff": "green", "swap": "orange", "plan": "green",
    "yen": "yellow", "deli": "yellow", "question": "red", "phone": "blue",
})

PHASE = {
    1: ("PHASE 1", "yellow", None),
    2: ("PHASE 2", "blue", None),
    3: ("PHASE 3", "purple", None),
    4: ("PHASE 4", None, None),
}


def build_all():
    cb = CanvasBuilder()
    cb.root_mark = "store"

    # =========================================================================
    # GRID (same corridor rhythm as the Vowkey map)
    # =========================================================================
    L2_RIGHT = 1174
    L1_X, L1_W = 1554, 1040
    L1_R = L1_X + L1_W            # 2594
    SYS_X, SYS_W, SYS_H = 3074, 1820, 1090
    CX = SYS_X + SYS_W // 2       # 3984
    R1_X, R1_W = 5374, 1040

    # Left wing (top to bottom)
    ANA_H, LAB_H, EXT_H, STP_H = 820, 720, 880, 1100
    ANA_Y = 260
    LAB_Y = ANA_Y + ANA_H + 220
    EXT_Y = LAB_Y + LAB_H + 220
    STP_Y = EXT_Y + EXT_H + 220
    CY = ANA_Y + (STP_Y + STP_H - ANA_Y) // 2
    SYS_Y = CY - SYS_H // 2

    # Spine boards
    CYC_H, CYC_W = 960, 1100
    CYC_Y = SYS_Y - 280 - CYC_H
    ROL_W, ROL_H = 1700, 900
    ROL_Y = SYS_Y + SYS_H + 280

    # Right wing (top to bottom)
    SHF_H, EMP_H, ADJ_H = 840, 660, 940
    RIGHT_TOTAL_H = SHF_H + 236 + EMP_H + 236 + ADJ_H
    SHF_Y = CY - RIGHT_TOTAL_H // 2
    EMP_Y = SHF_Y + SHF_H + 236
    ADJ_Y = EMP_Y + EMP_H + 236

    # =========================================================================
    # TITLE + LEGEND
    # =========================================================================
    header_y = CYC_Y - 396
    title_w = 820
    title_x = CX - title_w // 2 + 28
    cb.add_icon("atlas_mark", "store", title_x - 60, header_y + 8, h=44)
    cb.text("atlas_title", title_x, header_y, title_w, 60,
            "D-Crew Architecture Map", font_size=44, is_chrome=True)

    LEG_ROW1 = [
        ("Staffing Plan",          "stp", 150, None),
        ("Shift Management",       "shf", 178, None),
        ("Staffing Adjustment",    "adj", 196, None),
        ("Labor Management",       "lab", 182, None),
        ("Productivity Analytics", "ana", 214, None),
    ]
    LEG_ROW2 = [
        ("Employee App",           "emp",        150, None),
        ("Existing systems",       "ext",        166, None),
        ("Link to another board",  "port",       196, None),
        ("Open question",          "q",          150, "red"),
        ("Data from existing systems", "leg_egress", 244, "red"),
        ("Detail view",            "leg_detail", 132, None),
    ]
    for row_idx, row_items in enumerate((LEG_ROW1, LEG_ROW2)):
        row_y = header_y + 88 + row_idx * 50
        row_w = sum(w for _, _, w, _ in row_items) + 16 * (len(row_items) - 1)
        cur_x = CX - row_w // 2
        for j, (lbl, st, lw, t_stroke) in enumerate(row_items):
            idx = row_idx * 10 + j
            cb.rect(f"leg_{idx}", cur_x, row_y, lw, 38, style=st, is_frame=True, is_outer_board=True)
            tx_el = {"id": f"leg_{idx}_txt", "type": "rect", "x": cur_x, "y": row_y, "w": lw, "h": 38,
                     "z": cb._next_z(), "width": 0, "text": lbl, "fontSize": 13.5}
            if t_stroke:
                tx_el["stroke"] = t_stroke
            cb.elements.append(tx_el)
            cur_x += lw + 16

    # =========================================================================
    # 1. CENTRE HUB: SYSTEM MAP
    # =========================================================================
    bx, by = cb.start_board("sys", "System Map", SYS_X, SYS_Y, SYS_W, SYS_H, frame_style="root_frame")

    cb.rect("sys_hq", bx + 92, by + 84, 300, 66, "HQ (本部)", style="actor", font_size=18,
            icon="hq", icon_h=40)
    cb.rect("sys_chief", bx + 640, by + 84, 340, 66, "Store managers,\ndepartment chiefs", style="actor",
            font_size=16, icon="staff", icon_h=40)

    cb.rect("sys_dc_frame", bx + 44, by + 216, 1732, 520, style="frame", is_frame=True)
    cb.add_icon("sys_dc_emblem", "plan", bx + 62, by + 226, h=19)
    cb.text("sys_dc_lbl", bx + 90, by + 225, 300, 22, "D-Crew (what we build)", font_size=15, is_chrome=True)

    cb.rect("sys_ana", bx + 92, by + 300, 340, 84, "Productivity Analytics", style="ana", font_size=16,
            icon="chart", icon_h=40)
    cb.rect("sys_shf", bx + 640, by + 300, 340, 84, "Shift Management", style="shf", font_size=16,
            icon="calendar", icon_h=40)
    cb.rect("sys_emp", bx + 1376, by + 300, 340, 84, "Employee App", style="emp", font_size=16,
            icon="phone", icon_h=40)

    cb.rect("sys_lab", bx + 92, by + 540, 220, 84, "Labor\nManagement", style="lab", font_size=16,
            icon="clock", icon_h=40)
    cb.rect("sys_stp", bx + 400, by + 540, 420, 84, "Staffing Plan (必要人時)", style="stp", font_size=16,
            icon="plan", icon_h=40)
    cb.rect("sys_adj", bx + 900, by + 540, 560, 84, "Staffing Adjustment", style="adj", font_size=16,
            icon="swap", icon_h=40)

    cb.rect("sys_out_frame", bx + 44, by + 816, 1732, 222, style="frame_ext_z", is_frame=True)
    cb.add_icon("sys_out_emblem", "server", bx + 62, by + 826, h=19)
    cb.text("sys_out_lbl", bx + 90, by + 825, 420, 22, "Existing systems D-Crew connects to",
            font_size=15, stroke="red", is_chrome=True)

    cb.rect("sys_att", bx + 92, by + 900, 220, 96, "Attendance,\npayroll\n(the chain's own)", style="ext",
            font_size=14)
    cb.rect("sys_d3", bx + 336, by + 900, 280, 96, "d3 sales analytics", style="ext", font_size=15,
            icon="chart", icon_h=36)
    cb.rect("sys_dpl", bx + 700, by + 900, 280, 96, "D-PLAN\ndeli production planning", style="ext",
            font_size=14, icon="deli", icon_h=36)
    cb.rect("sys_lps", bx + 1040, by + 900, 420, 96, "LPS (labor scheduling program)", style="ext",
            font_size=14, icon="question", icon_h=36)

    # Edges inside the D-Crew zone
    cb.free_arrow("sys_e1", bx + 242, by + 300, bx + 242, by + 150, "top", "bottom",
                  label="Shared KPIs for\nHQ and stores", lx=bx + 256, ly=by + 178, lw=130, label_fs=13.5)
    cb.free_arrow("sys_e2", bx + 810, by + 150, bx + 810, by + 300, "bottom", "top",
                  label="Plan staff,\nchange shifts", lx=bx + 664, ly=by + 178, lw=120, label_fs=13.5)
    cb.free_arrow("sys_e3", bx + 720, by + 540, bx + 720, by + 384, "top", "bottom",
                  label="Required staff hours\nper department, per day", lx=bx + 520, ly=by + 418, lw=190,
                  label_fs=13.5)
    cb.free_arrow("sys_e4", bx + 420, by + 384, bx + 420, by + 540, "bottom", "top", dashed=True,
                  label="Results shape\nthe next plan", lx=bx + 432, ly=by + 470, lw=124, label_fs=13.5)
    cb.free_arrow("sys_e5", bx + 200, by + 540, bx + 200, by + 384, "top", "bottom",
                  label="Actual\nhours", lx=bx + 128, ly=by + 418, lw=64, label_fs=13.5)
    cb.free_arrow("sys_e6", bx + 940, by + 540, bx + 940, by + 384, "top", "bottom",
                  label="Accepted cover\nupdates the shift", lx=bx + 956, ly=by + 418, lw=150, label_fs=13.5)
    cb.free_arrow("sys_e7", bx + 980, by + 342, bx + 1376, by + 342, "right", "left", head="both",
                  label="Published shifts, day-off\nrequests, available hours", lx=bx + 1010, ly=by + 290,
                  lw=230, label_fs=13.5)
    cb.free_arrow("sys_e8", bx + 1420, by + 540, bx + 1420, by + 384, "top", "bottom", head="both",
                  label="Urgent shift requests\nand replies", lx=bx + 1436, ly=by + 434, lw=180, label_fs=13.5)

    # Edges from existing systems (red dashed = data coming in from systems D-Crew does not own)
    cb.free_arrow("sys_x1", bx + 200, by + 900, bx + 200, by + 624, "top", "bottom", dashed=True, stroke="red",
                  label="Actual hours", lx=bx + 96, ly=by + 752, lw=96, label_fs=13.5)
    cb.free_arrow("sys_x2", bx + 356, by + 900, bx + 356, by + 384, "top", "bottom", dashed=True, stroke="red",
                  label="Actual sales,\ngross profit", lx=bx + 366, ly=by + 748, lw=112, label_fs=13.5)
    cb.free_arrow("sys_x3", bx + 560, by + 900, bx + 560, by + 624, "top", "bottom", dashed=True, stroke="red",
                  label="Forecast\ninput", lx=bx + 488, ly=by + 680, lw=66, label_fs=13.5)
    cb.free_arrow("sys_x4", bx + 760, by + 900, bx + 760, by + 624, "top", "bottom", dashed=True, stroke="red",
                  label="What to make,\nwhen, how many", lx=bx + 812, ly=by + 680, lw=136, label_fs=13.5)
    cb.poly_arrow("sys_x5", [(bx + 1100, by + 900), (bx + 1100, by + 800), (bx + 800, by + 800),
                             (bx + 800, by + 624)],
                  dashed=True, stroke="red", label="Open question:\nwork-based staffing?",
                  lx=bx + 1114, ly=by + 838, lw=170, label_fs=13.5)

    # =========================================================================
    # 2. SPINE ABOVE: ONE WEEKLY CYCLE
    # =========================================================================
    bx, by = cb.start_board("cyc", "One Weekly Cycle", CX - CYC_W // 2, CYC_Y, CYC_W, CYC_H, frame_style="ov_frame")
    cb.rect("cy_note", bx + 32, by + 160, 196, 720,
            "This loop is the product.\n\nNot a shift tool, but a\nweekly PDCA cycle for\nrunning each store.\n\n"
            "Each step is owned by\none domain; its colour\nmatches the legend.",
            style="note", font_size=13)
    cb.rect("cy_start", bx + 400, by + 68, 400, 54, "Every week, for each store and department",
            style="actor", font_size=14, icon="store", icon_h=30)
    steps = [
        ("1. Forecast next week's sales and customer\nnumbers from sales analysis", "stp"),
        ("2. Work out the staff hours needed from\nthe sales forecast and the workload", "stp"),
        ("3. Create shifts automatically, respecting\nwishes, skills, and working conditions", "shf"),
        ("4. When someone calls in sick, find cover\nfrom available staff or other stores", "adj"),
        ("5. Compare hours actually worked with\nactual sales to judge productivity", "ana"),
        ("6. Feed the results into the\nnext staffing plan", "ana"),
    ]
    for i, (txt, st) in enumerate(steps):
        cb.rect(f"cy_s{i}", bx + 300, by + 166 + i * 128, 600, 74, txt, style=st, font_size=14)
    cb.arrow("cy_a0", "cy_start", "cy_s0", "bottom", "top")
    for i in range(5):
        cb.arrow(f"cy_a{i + 1}", f"cy_s{i}", f"cy_s{i + 1}", "bottom", "top")
    cb.poly_arrow("cy_loop", [(bx + 900, by + 843), (bx + 990, by + 843), (bx + 990, by + 203), (bx + 900, by + 203)],
                  label="Next week\nstarts from\nbetter\nnumbers", lx=bx + 1000, ly=by + 470, lw=90)

    # =========================================================================
    # 3. SPINE BELOW: ROLLOUT IN FOUR PHASES
    # =========================================================================
    bx, by = cb.start_board("rol", "Rollout in Four Phases", CX - ROL_W // 2, ROL_Y, ROL_W, ROL_H, frame_style="ov_frame")
    phases = [
        ("Phase 1\nShift basics", "shf",
         "Employee records, working conditions\nDay-off requests, available hours\nAutomatic shift creation\n"
         "Shift changes, calls for cover\nSmartphone support",
         "Cut the work of making shifts;\nwin users and data first"),
        ("Phase 2\nLabor, staffing", "lab",
         "Attendance records link\nWorking hours, leave tracking\nLabor alerts\n"
         "Support across departments, stores\nForecast of staff needed",
         "Grow from a shift tool into\nthe store's staffing base"),
        ("Phase 3\nProductivity, LPS link", "ana",
         "Sales analytics link\nSales, gross profit forecast tied\nto required staff hours\n"
         "Plan vs actual productivity\nDepartment, store comparison\nSuggested staffing",
         "Connect HQ management with\nday-to-day store improvement"),
        ("Phase 4\nAI store optimization", "actor",
         "Forecast sales trends, workload\nSuggest staffing improvements\nFind causes of low productivity\n"
         "Optimize staff sharing between stores",
         "Use the stored data to build\na competitive service"),
    ]
    col_w, gap = 380, 26
    for i, (head, st, items, goal) in enumerate(phases):
        x = bx + 32 + i * (col_w + gap)
        cb.rect(f"rl_h{i}", x, by + 72, col_w, 74, head, style=st, font_size=16)
        cb.rect(f"rl_i{i}", x, by + 190, col_w, 196, items, style="note", font_size=13)
        cb.rect(f"rl_g{i}", x, by + 420, col_w, 70, goal, style="actor_dash", font_size=13)
        cb.arrow(f"rl_d{i}", f"rl_h{i}", f"rl_i{i}", "bottom", "top")
        cb.arrow(f"rl_e{i}", f"rl_i{i}", f"rl_g{i}", "bottom", "top")
        if i:
            cb.arrow(f"rl_n{i}", f"rl_h{i - 1}", f"rl_h{i}", "right", "left")
    cb.rect("rl_who", bx + 32, by + 560, 798, 92,
            "Who it is for\nSupermarket chains with 30 or more stores,\nthe same kind of customer as D-PLAN",
            style="actor", font_size=14, icon="store", icon_h=34)
    cb.rect("rl_fee", bx + 870, by + 560, 798, 92,
            "How it charges\nMonthly company fee, monthly per-store fee, and a setup fee;\n"
            "a per-employee fee only where needed", style="actor", font_size=14, icon="yen", icon_h=34)
    cb.rect("rl_scope", bx + 32, by + 700, 1636, 150,
            "Scope chosen in the proposal\n"
            "Range: shifts, labor management, sales analytics, and productivity, end to end\n"
            "Staff in focus: part-time and arubaito staff\n"
            "How to build: use and connect existing products rather than build everything in-house",
            style="actor_dash", font_size=14)

    # =========================================================================
    # 4. LEFT WING: PRODUCTIVITY ANALYTICS
    # =========================================================================
    bx, by = cb.start_board("ana", "Productivity Analytics", L1_X, ANA_Y, L1_W, ANA_H, frame_style="d1_ana")
    cb.rect("an_p1", bx + 32, by + 68, 300, 62, "Actual sales, gross profit\n(d3 sales analytics)", style="port", font_size=13)
    cb.rect("an_p2", bx + 370, by + 68, 300, 62, "Actual hours worked\n(Labor Management)", style="port", font_size=13)
    cb.rect("an_p3", bx + 708, by + 68, 300, 62, "Planned hours\n(Shift Management)", style="port", font_size=13)
    cb.rect("an_hub", bx + 180, by + 200, 680, 72, "Plan and actual, joined by store, department, and day",
            style="ana", font_size=15, badge=PHASE[3])
    for i, px in enumerate((182, 520, 858)):
        cb.free_arrow(f"an_in{i}", bx + px, by + 130, bx + px, by + 200, "bottom", "top")

    cb.rect("an_kf", bx + 24, by + 316, 992, 196, style="frame_ana", is_frame=True)
    cb.text("an_kfh", bx + 40, by + 324, 400, 20, "KPIs shared by HQ and stores", font_size=13,
            stroke="purple", is_chrome=True)
    kpis = [
        ("Sales per staff hour\n(人時売上高)\nsales per hour worked", None),
        ("Gross profit per staff\nhour (人時粗利高)\nthe main measure", ("FOCUS", "purple", "purple")),
        ("Planned vs actual\nhours (計画人時差異)\ngap in hours worked", None),
        ("Labor cost ratio\n(人件費率)\nlabor cost over sales", None),
        ("Productivity by\ndepartment (部門別生産性)\ncompare departments", None),
    ]
    for i, (txt, bdg) in enumerate(kpis):
        cb.rect(f"an_k{i}", bx + 40 + i * 194, by + 372, 180, 120, txt, style="ana", font_size=12, badge=bdg)
    cb.free_arrow("an_hk", bx + 520, by + 272, bx + 520, by + 316, "bottom", "top")

    cb.rect("an_why", bx + 24, by + 548, 992, 56,
            "Why gross profit per hour: adding staff can raise sales but cost more than the profit it brings in.",
            style="note", font_size=13)
    cb.rect("an_hq", bx + 60, by + 680, 400, 70, "HQ and stores see the same numbers", style="actor",
            font_size=14, icon="hq", icon_h=32)
    cb.rect("an_po", bx + 580, by + 680, 400, 70, "Staffing Plan\n(next week's plan)", style="port", font_size=14)
    cb.poly_arrow("an_o1", [(bx + 260, by + 512), (bx + 260, by + 530), (bx + 14, by + 530), (bx + 14, by + 715),
                            (bx + 60, by + 715)], label="Shared view", lx=bx + 30, ly=by + 640, lw=96)
    cb.poly_arrow("an_o2", [(bx + 780, by + 512), (bx + 780, by + 530), (bx + 1028, by + 530), (bx + 1028, by + 715),
                            (bx + 980, by + 715)], dashed=True, label="Results shape\nthe next plan",
                  lx=bx + 880, ly=by + 626, lw=130)

    # =========================================================================
    # 5. LEFT WING: LABOR MANAGEMENT
    # =========================================================================
    bx, by = cb.start_board("lab", "Labor Management", L1_X, LAB_Y, L1_W, LAB_H, frame_style="d1_lab")
    cb.rect("lb_in", bx + 32, by + 68, 420, 62, "Attendance records\n(Existing Systems)", style="port", font_size=13)
    cb.rect("lb_act", bx + 32, by + 190, 420, 80, "Actual hours worked,\nimported from attendance records",
            style="lab", font_size=14, icon="clock", icon_h=32)
    cb.rect("lb_trk", bx + 560, by + 190, 448, 80, "Working hours and\nleave tracking", style="lab",
            font_size=14, badge=PHASE[2])
    cb.rect("lb_alr", bx + 560, by + 330, 448, 72, "Labor alerts (労務アラート)", style="lab", font_size=14,
            icon="warning", icon_h=30)
    cb.arrow("lb_a1", "lb_in", "lb_act", "bottom", "top", label="Link, not rebuild", lx=bx + 252, ly=by + 146, lw=130)
    cb.arrow("lb_a2", "lb_act", "lb_trk", "right", "left")
    cb.arrow("lb_a3", "lb_trk", "lb_alr", "bottom", "top")

    cb.rect("lb_o1", bx + 32, by + 480, 300, 62, "Productivity Analytics\n(actual hours)", style="port", font_size=13)
    cb.rect("lb_o2", bx + 370, by + 480, 300, 62, "Shift Management\n(hours, leave limits)", style="port", font_size=13)
    cb.rect("lb_o3", bx + 708, by + 480, 300, 62, "Staffing Adjustment\n(hours, leave limits)", style="port", font_size=13)
    cb.free_arrow("lb_b1", bx + 182, by + 270, bx + 182, by + 480, "bottom", "top")
    cb.poly_arrow("lb_b2", [(bx + 640, by + 270), (bx + 640, by + 300), (bx + 520, by + 300), (bx + 520, by + 480)])
    cb.free_arrow("lb_b3", bx + 858, by + 402, bx + 858, by + 480, "bottom", "top")
    cb.rect("lb_note", bx + 32, by + 600, 976, 56,
            "Attendance and payroll themselves stay in the chain's existing systems; D-Crew links to them.",
            style="note", font_size=13)

    # =========================================================================
    # 6. LEFT WING: EXISTING SYSTEMS
    # =========================================================================
    bx, by = cb.start_board("ext", "Existing Systems", L1_R - 1240, EXT_Y, 1240, EXT_H, frame_style="d1_ext")
    cb.rect("ex_f1", bx + 28, by + 64, 820, 292, style="frame_dc", is_frame=True)
    cb.text("ex_f1h", bx + 44, by + 72, 300, 20, "Datacom products", font_size=13, stroke="green", is_chrome=True)
    cb.rect("ex_d3", bx + 52, by + 108, 600, 84, "d3 sales analytics\nsales, gross profit, customer numbers",
            style="ext", font_size=14, icon="chart", icon_h=32)
    cb.rect("ex_dpl", bx + 52, by + 240, 600, 84, "D-PLAN deli production planning\nwhat to make, when, and how many (惣菜)",
            style="ext", font_size=14, icon="deli", icon_h=32)

    cb.rect("ex_f2", bx + 28, by + 392, 820, 196, style="frame_ext", is_frame=True)
    cb.text("ex_f2h", bx + 44, by + 400, 300, 20, "The chain's current systems", font_size=13, stroke="red", is_chrome=True)
    cb.rect("ex_att", bx + 52, by + 436, 600, 72, "Attendance system\nclock-in and clock-out records", style="ext",
            font_size=14, icon="clock", icon_h=30)
    cb.rect("ex_pay", bx + 52, by + 524, 600, 48, "Payroll stays in the chain's own payroll system.",
            style="note", font_size=13)

    cb.rect("ex_f3", bx + 28, by + 624, 820, 160, style="frame_ext", is_frame=True)
    cb.text("ex_f3h", bx + 44, by + 632, 300, 20, "Under discussion", font_size=13, stroke="red", is_chrome=True)
    cb.rect("ex_lps", bx + 52, by + 668, 600, 88,
            "LPS (labor scheduling program)\nstaffing and task assignment by workload,\nlike the L.S.P. used at Summit",
            style="ext", font_size=13, icon="question", icon_h=30)

    cb.rect("ex_pa", bx + 900, by + 108, 300, 62, "Productivity Analytics", style="port", font_size=13)
    cb.rect("ex_ps", bx + 900, by + 230, 300, 104, "Staffing Plan", style="port", font_size=14)
    cb.rect("ex_pl", bx + 900, by + 441, 300, 62, "Labor Management", style="port", font_size=13)
    cb.rect("ex_pq", bx + 900, by + 680, 300, 64, "Staffing Plan\n(if LPS is adopted)", style="port", font_size=13)

    cb.free_arrow("ex_a1", bx + 652, by + 139, bx + 900, by + 139, "right", "left", dashed=True, stroke="red",
                  label="Actual results", lx=bx + 716, ly=by + 114, lw=100)
    cb.poly_arrow("ex_a2", [(bx + 652, by + 176), (bx + 760, by + 176), (bx + 760, by + 258), (bx + 900, by + 258)],
                  dashed=True, stroke="red", label="Sales history", lx=bx + 772, ly=by + 206, lw=94)
    cb.free_arrow("ex_a3", bx + 652, by + 306, bx + 900, by + 306, "right", "left", dashed=True, stroke="red",
                  label="Production plan", lx=bx + 700, ly=by + 314, lw=110)
    cb.free_arrow("ex_a4", bx + 652, by + 472, bx + 900, by + 472, "right", "left", dashed=True, stroke="red",
                  label="Actual hours", lx=bx + 724, ly=by + 446, lw=96)
    cb.free_arrow("ex_a5", bx + 652, by + 712, bx + 900, by + 712, "right", "left", dashed=True, stroke="red")

    cb.rect("ex_q1", bx + 900, by + 540, 300, 108,
            "Open question:\nuse d3 data directly, or\nbuild a new data platform?", style="q", font_size=13)
    cb.rect("ex_note", bx + 28, by + 806, 1172, 52,
            "Approach chosen in the proposal: use and connect existing products rather than build everything.",
            style="note", font_size=13)

    # =========================================================================
    # 7. LEFT WING: STAFFING PLAN (the core differentiator)
    # =========================================================================
    bx, by = cb.start_board("stp", "Staffing Plan", L1_X, STP_Y, L1_W, STP_H, frame_style="d1_stp")
    cb.rect("sp_p1", bx + 32, by + 68, 300, 56, "d3 sales data", style="port", font_size=13)
    cb.rect("sp_p2", bx + 380, by + 68, 300, 56, "D-PLAN production plan", style="port", font_size=13)
    cb.rect("sp_fc", bx + 32, by + 184, 300, 86, "Sales and customer\nforecast per store,\ndepartment, and day",
            style="stp", font_size=13, badge=PHASE[3])
    cb.rect("sp_wl", bx + 380, by + 184, 300, 86, "Workload\nwhat to make, when,\nand how many",
            style="stp", font_size=13, icon="deli", icon_h=30)
    cb.arrow("sp_a1", "sp_p1", "sp_fc", "bottom", "top")
    cb.arrow("sp_a2", "sp_p2", "sp_wl", "bottom", "top")

    cb.rect("sp_req", bx + 120, by + 340, 480, 86, "Required staff hours (必要人時)\nper department, per day",
            style="stp", font_size=15, icon="plan", icon_h=34)
    cb.free_arrow("sp_a3", bx + 182, by + 270, bx + 182, by + 340, "bottom", "top")
    cb.free_arrow("sp_a4", bx + 530, by + 270, bx + 530, by + 340, "bottom", "top")

    cb.rect("sp_q", bx + 740, by + 168, 268, 150,
            "Open question:\nhow forecasts and workload\nturn into required hours.\nDirection in the proposal:\n"
            "standard figures per department\nand per task, learning each\nstore's own patterns.",
            style="q", font_size=12)
    cb.rect("sp_res", bx + 740, by + 352, 268, 66, "Productivity Analytics\n(last week's results)",
            style="port", font_size=13)
    cb.arrow("sp_a5", "sp_res", "sp_req", "left", "right", dashed=True,
             label="Reflected in\nthe next plan", lx=bx + 614, ly=by + 434, lw=110)

    cb.diamond("sp_cmp", bx + 230, by + 486, 260, 110, "Planned hours vs\nrequired hours?", style="stp", font_size=13)
    cb.arrow("sp_a6", "sp_req", "sp_cmp", "bottom", "top")
    cb.rect("sp_pl", bx + 740, by + 508, 268, 66, "Shift Management\n(planned hours)", style="port", font_size=13)
    cb.arrow("sp_a7", "sp_pl", "sp_cmp", "left", "right", label="Planned hours", lx=bx + 520, ly=by + 512, lw=104)

    cb.rect("sp_gap", bx + 120, by + 652, 480, 70, "Over or under, shown per department and day",
            style="stp", font_size=14, badge=PHASE[2])
    cb.rect("sp_sug", bx + 120, by + 778, 480, 70, "Suggested adjustments to working hours",
            style="stp", font_size=14)
    cb.arrow("sp_a8", "sp_cmp", "sp_gap", "bottom", "top")
    cb.arrow("sp_a9", "sp_gap", "sp_sug", "bottom", "top")
    cb.rect("sp_out", bx + 740, by + 780, 268, 66, "Shift Management\n(apply suggestions)", style="port", font_size=13)
    cb.arrow("sp_a10", "sp_sug", "sp_out", "right", "left")

    # Worked example from the proposal (illustrative numbers)
    cb.rect("sp_exf", bx + 24, by + 892, 992, 180, style="frame_stp", is_frame=True)
    cb.text("sp_exh", bx + 40, by + 900, 900, 20,
            "Example: deli department, next Tuesday (illustrative numbers from the proposal)",
            font_size=13, stroke="green", is_chrome=True)
    cols = [("Sales forecast", "¥450,000"), ("Required hours", "32 MH"), ("Planned hours", "36 MH"),
            ("Sales per staff hour", "¥12,500"), ("Assessment", "4 MH over")]
    for i, (h, v) in enumerate(cols):
        cx_ = bx + 40 + i * 194
        cb.rect(f"sp_th{i}", cx_, by + 940, 180, 44, h, style="note", font_size=13)
        cb.rect(f"sp_tv{i}", cx_, by + 996, 180, 56, v, style="stp" if i < 4 else "q", font_size=18)

    # =========================================================================
    # 8. LEFT WING DEPTH 2: DELI DEPARTMENT EXAMPLE
    # =========================================================================
    DLI_H = 460
    DLI_Y = STP_Y + STP_H // 2 - DLI_H // 2
    bx, by = cb.start_board("dli", "Deli Department Example", L2_RIGHT - 1174, DLI_Y, 1174, DLI_H, frame_style="d2_stp")
    cb.rect("dl_dpl", bx + 48, by + 120, 320, 110, "D-PLAN\nwhat to make, when,\nand how many", style="ext",
            font_size=14, icon="deli", icon_h=32)
    cb.rect("dl_dc", bx + 426, by + 120, 320, 110, "D-Crew\nhow many people and\nhow many hours that takes",
            style="stp", font_size=14, icon="plan", icon_h=32)
    cb.rect("dl_d3", bx + 804, by + 120, 320, 110, "d3\nhow much actually sold,\nhow much profit it made",
            style="ext", font_size=14, icon="chart", icon_h=32)
    cb.arrow("dl_a1", "dl_dpl", "dl_dc", "right", "left")
    cb.arrow("dl_a2", "dl_dc", "dl_d3", "right", "left")
    cb.poly_arrow("dl_a3", [(bx + 964, by + 230), (bx + 964, by + 300), (bx + 208, by + 300), (bx + 208, by + 230)],
                  dashed=True, label="Later: the production plan and the staffing plan move together",
                  lx=bx + 330, ly=by + 308, lw=520)
    cb.rect("dl_note", bx + 48, by + 380, 1076, 52,
            "D-PLAN runs deli efficiency; D-Crew extends that to staffing and productivity across the store.",
            style="note", font_size=13)

    # =========================================================================
    # 9. RIGHT WING: SHIFT MANAGEMENT
    # =========================================================================
    bx, by = cb.start_board("shf", "Shift Management", R1_X, SHF_Y, R1_W, SHF_H, frame_style="d1_shf")
    ins = [("sh_p1", "Staffing Plan\n(required hours)", "port"),
           ("sh_p2", "Employee App\n(requests, availability)", "port"),
           ("sh_p3", "Labor Management\n(hours, leave limits)", "port"),
           ("sh_emp", "Employee records,\nworking conditions\n(従業員マスタ)", "shf")]
    for i, (eid, txt, st) in enumerate(ins):
        cb.rect(eid, bx + 32 + i * 248, by + 68, 232, 76 if st == "port" else 76, txt, style=st, font_size=13)
    cb.free_arrow("sh_bus", bx + 148, by + 184, bx + 892, by + 184, line="straight", head="none")
    for i in range(4):
        x = bx + 148 + i * 248
        cb.free_arrow(f"sh_in{i}", x, by + 144, x, by + 184, line="straight", head="none")
    cb.free_arrow("sh_down", bx + 520, by + 184, bx + 520, by + 236, "bottom", "top")

    cb.rect("sh_gen", bx + 220, by + 236, 600, 104,
            "Automatic shift creation\ncore: mathematical optimization, constraint solving\n"
            "AI helps set conditions and suggest adjustments",
            style="shf", font_size=13.5, icon="calendar", icon_h=36)
    cb.rect("sh_sch", bx + 320, by + 412, 400, 70, "Shift schedule\nper store, department, and day",
            style="shf", font_size=14, badge=PHASE[1])
    cb.arrow("sh_a1", "sh_gen", "sh_sch", "bottom", "top")
    cb.rect("sh_chief", bx + 32, by + 412, 220, 70, "Department chiefs,\nstore managers", style="actor",
            font_size=13, icon="staff", icon_h=30)
    cb.arrow("sh_a2", "sh_chief", "sh_sch", "right", "left", head="both", label="Change shifts",
             lx=bx + 254, ly=by + 486, lw=100)

    outs = [("sh_o1", "Employee App\n(publish shifts)"), ("sh_o2", "Staffing Adjustment\n(when someone is absent)"),
            ("sh_o3", "Productivity Analytics\n(planned hours)")]
    for i, (eid, txt) in enumerate(outs):
        cb.rect(eid, bx + 32 + i * 338, by + 572, 300, 62, txt, style="port", font_size=13)
    cb.free_arrow("sh_obus", bx + 182, by + 532, bx + 858, by + 532, line="straight", head="none")
    cb.free_arrow("sh_odown", bx + 520, by + 482, bx + 520, by + 532, line="straight", head="none")
    for i in range(3):
        x = bx + 182 + i * 338
        cb.free_arrow(f"sh_o{i}a", x, by + 532, x, by + 572, "bottom", "top")
    cb.rect("sh_rules", bx + 32, by + 676, 976, 132,
            "A real supermarket shift has to respect: the balance of early and late shifts, skills in each\n"
            "department, students' available hours, income limits for dependents (扶養), social insurance,\n"
            "working hours and breaks, consecutive working days and rest between shifts, and the\n"
            "priority of requested days off.",
            style="note", font_size=13)

    # =========================================================================
    # 10. RIGHT WING: EMPLOYEE APP
    # =========================================================================
    bx, by = cb.start_board("emp", "Employee App", R1_X, EMP_Y, R1_W, EMP_H, frame_style="d1_emp")
    cb.rect("ea_who", bx + 300, by + 68, 440, 64, "Employees, mainly part-time\nand arubaito staff",
            style="actor", font_size=14, icon="staff", icon_h=32)
    acts = ["Request\ndays off", "Register\navailable hours", "Check\npublished shifts", "Answer urgent\nshift requests"]
    cb.free_arrow("ea_bus", bx + 148, by + 176, bx + 892, by + 176, line="straight", head="none")
    cb.free_arrow("ea_bd", bx + 520, by + 132, bx + 520, by + 176, line="straight", head="none")
    for i, t in enumerate(acts):
        x = bx + 32 + i * 248
        cb.rect(f"ea_a{i}", x, by + 216, 232, 80, t, style="emp", font_size=14,
                icon="phone" if i == 3 else None, icon_h=30)
        cb.free_arrow(f"ea_d{i}", x + 116, by + 176, x + 116, by + 216, "bottom", "top")
    cb.rect("ea_o1", bx + 32, by + 400, 728, 62, "Shift Management", style="port", font_size=14)
    cb.rect("ea_o2", bx + 776, by + 400, 232, 62, "Staffing Adjustment", style="port", font_size=13)
    for i in range(3):
        x = bx + 148 + i * 248
        cb.free_arrow(f"ea_s{i}", x, by + 296, x, by + 400, "bottom", "top", head="both")
    cb.free_arrow("ea_s3", bx + 892, by + 296, bx + 892, by + 400, "bottom", "top", head="both")
    cb.rect("ea_note", bx + 32, by + 520, 976, 84,
            "Everything here has to be finished in a few taps on a smartphone.\n"
            "If department chiefs find the tools hard to use, nothing else matters.",
            style="note", font_size=13, badge=PHASE[1])

    # =========================================================================
    # 11. RIGHT WING: STAFFING ADJUSTMENT
    # =========================================================================
    bx, by = cb.start_board("adj", "Staffing Adjustment", R1_X, ADJ_Y, R1_W, ADJ_H, frame_style="d1_adj")
    cb.rect("aj_sick", bx + 300, by + 68, 440, 66, "A part-time employee calls in sick\non the morning of a shift",
            style="actor", font_size=14, icon="user_stickman", icon_h=32)
    cb.rect("aj_lab", bx + 32, by + 184, 220, 66, "Labor Management\n(hours, leave limits)", style="port", font_size=12.5)
    cb.rect("aj_find", bx + 300, by + 184, 440, 66, "Find staff who could cover", style="adj", font_size=15,
            icon="swap", icon_h=32)
    cb.arrow("aj_a1", "aj_sick", "aj_find", "bottom", "top")
    cb.arrow("aj_a2", "aj_lab", "aj_find", "right", "left")

    cb.rect("aj_cf", bx + 24, by + 296, 992, 168, style="frame_adj", is_frame=True)
    cb.text("aj_cfh", bx + 40, by + 304, 500, 20, "Who can be asked to cover", font_size=13,
            stroke="orange", is_chrome=True)
    crit = ["Can work at\nthe same store", "Free during that\ntime slot", "No problem with\nleave or hours limits",
            "Has experience in\nthat department", "Staff at other\nstores (応援)"]
    for i, t in enumerate(crit):
        cb.rect(f"aj_c{i}", bx + 40 + i * 194, by + 344, 180, 96, t, style="adj", font_size=12.5,
                badge=PHASE[2] if i == 4 else None)
    cb.free_arrow("aj_a3", bx + 520, by + 250, bx + 520, by + 296, "bottom", "top")

    cb.rect("aj_req", bx + 300, by + 512, 440, 66, "Send a shift request to candidates\nthrough the app",
            style="adj", font_size=14, badge=PHASE[1])
    cb.free_arrow("aj_a4", bx + 520, by + 464, bx + 520, by + 512, "bottom", "top")
    cb.rect("aj_app", bx + 808, by + 512, 200, 66, "Employee App", style="port", font_size=13)
    cb.arrow("aj_a5", "aj_req", "aj_app", "right", "left", head="both")

    cb.diamond("aj_ok", bx + 410, by + 624, 220, 100, "Candidate\naccepts?", style="adj", font_size=14)
    cb.arrow("aj_a6", "aj_req", "aj_ok", "bottom", "top")
    cb.rect("aj_upd", bx + 340, by + 780, 360, 62, "Shift is updated", style="adj", font_size=15)
    cb.arrow("aj_a7", "aj_ok", "aj_upd", "bottom", "top", label="Yes", lx=bx + 530, ly=by + 742, lw=40)
    cb.rect("aj_shf", bx + 780, by + 780, 228, 62, "Shift Management", style="port", font_size=13)
    cb.arrow("aj_a8", "aj_upd", "aj_shf", "right", "left")
    cb.rect("aj_no", bx + 32, by + 630, 300, 88, "Open question:\nwhat happens when\nnobody accepts", style="q",
            font_size=13)
    cb.arrow("aj_a9", "aj_ok", "aj_no", "left", "right", label="No", lx=bx + 352, ly=by + 646, lw=30)
    cb.rect("aj_note", bx + 32, by + 862, 976, 52,
            "Help from other stores makes this especially valuable for chains with many stores.",
            style="note", font_size=13)

    # =========================================================================
    # TRUNKS (centre outward)
    # =========================================================================
    SB = SYS_Y + SYS_H
    cb.trunk_poly("spine_up", "tr_cyc", [(CX, SYS_Y), (CX, CYC_Y + CYC_H)], ["sys", "cyc"], width=3.5)
    cb.trunk_label("tr_cyc_lbl", CX + 26, (SYS_Y + CYC_Y + CYC_H) // 2 - 14, "How it runs every week", font_size=18)
    cb.trunk_poly("spine_dn", "tr_rol", [(CX, SB), (CX, ROL_Y)], ["sys", "rol"], width=3.5)
    cb.trunk_label("tr_rol_lbl", CX + 26, (SB + ROL_Y) // 2 - 14, "How it rolls out", font_size=18)

    ana_mid = ANA_Y + ANA_H // 2
    lab_mid = LAB_Y + LAB_H // 2
    ext_mid = EXT_Y + EXT_H // 2
    stp_mid = STP_Y + STP_H // 2

    cb.trunk_poly("left_ana", "tr_ana",
                  [(SYS_X + 92, SYS_Y + 352), (2884, SYS_Y + 352), (2884, ana_mid), (L1_R, ana_mid)],
                  ["sys", "ana"], origin_box_id="sys_ana", stroke="purple", width=3.5)
    cb.trunk_poly("left_lab", "tr_lab",
                  [(SYS_X + 92, SYS_Y + 592), (2784, SYS_Y + 592), (2784, lab_mid), (L1_R, lab_mid)],
                  ["sys", "lab"], origin_box_id="sys_lab", stroke="blue", width=3.5)
    cb.trunk_poly("left_ext", "tr_ext",
                  [(SYS_X + 92, SYS_Y + 948), (2784, SYS_Y + 948), (2784, ext_mid), (L1_R, ext_mid)],
                  ["sys", "ext"], origin_box_id="sys_att", dashed=True, stroke="red", width=3.5)
    cb.trunk_poly("left_stp", "tr_stp",
                  [(SYS_X + 668, SYS_Y + 624), (SYS_X + 668, SB + 60), (2884, SB + 60), (2884, stp_mid),
                   (L1_R, stp_mid)],
                  ["sys", "stp"], origin_box_id="sys_stp", stroke="green", width=3.5)
    cb.trunk_poly("d2_dli", "tr_dli", [(L1_X, stp_mid), (L2_RIGHT, stp_mid)], ["stp", "dli"], stroke="green", width=3.5)
    cb.trunk_label("tr_dli_lbl", 1236, stp_mid - 40, "Deli example", stroke="green", font_size=18)

    shf_mid = SHF_Y + SHF_H // 2
    emp_mid = EMP_Y + EMP_H // 2
    adj_mid = ADJ_Y + ADJ_H // 2
    cb.trunk_poly("right_shf", "tr_shf",
                  [(SYS_X + 900, SYS_Y + 300), (SYS_X + 900, SYS_Y + 262), (5084, SYS_Y + 262), (5084, shf_mid),
                   (R1_X, shf_mid)],
                  ["sys", "shf"], origin_box_id="sys_shf", stroke="yellow", width=3.5)
    cb.trunk_poly("right_emp", "tr_emp",
                  [(SYS_X + 1716, SYS_Y + 360), (5084, SYS_Y + 360), (5084, emp_mid), (R1_X, emp_mid)],
                  ["sys", "emp"], origin_box_id="sys_emp", stroke="blue", width=3.5)
    cb.trunk_poly("right_adj", "tr_adj",
                  [(SYS_X + 1460, SYS_Y + 596), (5184, SYS_Y + 596), (5184, adj_mid), (R1_X, adj_mid)],
                  ["sys", "adj"], origin_box_id="sys_adj", stroke="orange", width=3.5)

    cb.flush_badges()
    return cb


# ---------------------------------------------------------------------------
# AUDIT (same checks as the Vowkey generator, adapted for D-Crew)
# ---------------------------------------------------------------------------
def seg_intersects(a1, a2, b1, b2):
    ax1, ay1 = a1; ax2, ay2 = a2; bx1, by1 = b1; bx2, by2 = b2
    if ax1 > ax2: ax1, ax2 = ax2, ax1
    if ay1 > ay2: ay1, ay2 = ay2, ay1
    if bx1 > bx2: bx1, bx2 = bx2, bx1
    if by1 > by2: by1, by2 = by2, by1
    return not (ax2 < bx1 or bx2 < ax1 or ay2 < by1 or by2 < ay1)


def seg_hits_rect(p1, p2, rx, ry, rw, rh, margin=2):
    x1, y1 = min(p1[0], p2[0]), min(p1[1], p2[1])
    x2, y2 = max(p1[0], p2[0]), max(p1[1], p2[1])
    return not (x2 <= rx - margin or x1 >= rx + rw + margin or y2 <= ry - margin or y1 >= ry + rh + margin)


def rects_overlap(ax, ay, aw, ah, bx, by, bw, bh, pad=0):
    return not (ax + aw + pad <= bx or bx + bw + pad <= ax or ay + ah + pad <= by or by + bh + pad <= ay)


def label_rect(lbl):
    lines = lbl["text"].split("\n")
    fs = lbl.get("fontSize", 12)
    w = min(lbl["w"], max(len(ln) for ln in lines) * fs * 0.58 + 4)
    return lbl["x"], lbl["y"], w, len(lines) * fs * 1.35


def audit(cb, hub_key="sys", hub_no_and=True):
    errors, warnings = [], []
    seen = set()
    for el in cb.elements:
        if el["id"] in seen:
            errors.append(f"Duplicate id {el['id']}")
        seen.add(el["id"])
        if el.get("type") not in tc.LEGAL_TYPES | {"ellipse"}:
            errors.append(f"Illegal type {el.get('type')} on {el['id']}")
        for k in ("stroke", "fill"):
            if el.get(k) not in tc.LEGAL_COLORS:
                errors.append(f"Illegal {k} {el.get(k)!r} on {el['id']}")

    joined = "\n".join(el.get("text", "") for el in cb.elements if el.get("text"))
    for pat in (r"->", r"—", r"[•●○◦·]", r"\bVowkey\b", r"git\.verycute\.me", r"\bSource:"):
        if re.search(pat, joined):
            errors.append(f"Forbidden copy pattern {pat!r}")
    for b in cb.board_meta:
        if re.search(r"(\band\b|&)", b["title"], re.I):
            errors.append(f"Board title has 'and'/'&': {b['title']}")
    sys_b = next(b for b in cb.board_meta if b["key"] == hub_key)
    for box in sys_b["boxes"] if hub_no_and else []:
        if re.search(r"(\band\b|&)", box.get("text", ""), re.I):
            errors.append(f"System Map box {box['id']} has 'and'/'&'")

    for i, a in enumerate(cb.board_meta):
        for b in cb.board_meta[i + 1:]:
            if rects_overlap(a["x"], a["y"], a["w"], a["h"], b["x"], b["y"], b["w"], b["h"], pad=80):
                errors.append(f"Boards closer than 80px: {a['key']} / {b['key']}")

    for i, (g1, a1, a2, _, _) in enumerate(cb.trunk_segs):
        for g2, b1, b2, _, _ in cb.trunk_segs[i + 1:]:
            if g1 != g2 and seg_intersects(a1, a2, b1, b2):
                errors.append(f"Trunks cross: {g1} {a1}{a2} / {g2} {b1}{b2}")
    for g, p1, p2, allowed, origin in cb.trunk_segs:
        for b in cb.board_meta:
            if b["key"] == hub_key and origin is not None and hub_key in allowed:
                continue
            m = -2 if b["key"] in allowed else 12
            if seg_hits_rect(p1, p2, b["x"], b["y"], b["w"], b["h"], margin=m):
                errors.append(f"Trunk {g} {p1}{p2} grazes board {b['key']}")
    for g, p1, p2, allowed, origin in cb.trunk_segs:
        if origin is None:
            continue
        for box in sys_b["boxes"]:
            m = -2 if box["id"] == origin else 6
            if seg_hits_rect(p1, p2, box["x"], box["y"], box["w"], box["h"], margin=m):
                errors.append(f"Trunk {g} {p1}{p2} hits System Map box {box['id']}")
        for lbl in sys_b["labels"]:
            if seg_hits_rect(p1, p2, *label_rect(lbl), margin=4):
                errors.append(f"Trunk {g} hits System Map label {lbl['id']}")
    for lid, lx, ly, lw, lh, _ in cb.trunk_labels:
        for b in cb.board_meta:
            if rects_overlap(lx, ly, lw, lh, b["x"], b["y"], b["w"], b["h"], pad=6):
                errors.append(f"Trunk label {lid} touches board {b['key']}")
        for g, p1, p2, _, _ in cb.trunk_segs:
            if seg_hits_rect(p1, p2, lx, ly, lw, lh, margin=4):
                errors.append(f"Trunk label {lid} touches trunk {g}")

    board_by_key = {b["key"]: b for b in cb.board_meta}
    for bkey, bid, iname, bb, (tx, ty, tw, th), txt, fs in cb.badge_records:
        b = board_by_key[bkey]
        ix, iy, iw, ih = bb["x"], bb["y"], bb["w"], bb["h"]
        if ix < b["x"] + 8 or iy < b["y"] + 46 or ix + iw > b["x"] + b["w"] - 8 or iy + ih > b["y"] + b["h"] - 8:
            errors.append(f"[{bkey}] badge {iname} on {bid} overflows board")
        for other in b["boxes"]:
            if other["id"] != bid and rects_overlap(ix, iy, iw, ih, other["x"], other["y"], other["w"], other["h"], pad=6):
                errors.append(f"[{bkey}] badge {iname} on {bid} overlaps box {other['id']}")
        for lbl in b["labels"]:
            if rects_overlap(ix, iy, iw, ih, *label_rect(lbl), pad=4):
                errors.append(f"[{bkey}] badge {iname} on {bid} overlaps label {lbl['id']}")
        for abkey, aeid, p1, p2 in cb.arrow_segs:
            if abkey == bkey and seg_hits_rect(p1, p2, ix, iy, iw, ih, margin=3):
                errors.append(f"[{bkey}] arrow {aeid} cuts badge {iname} on {bid}")
        for g, p1, p2, _, _ in cb.trunk_segs:
            if seg_hits_rect(p1, p2, ix, iy, iw, ih, margin=4):
                errors.append(f"[{bkey}] trunk {g} cuts badge {iname} on {bid}")

    for abkey, aeid, p1, p2 in cb.arrow_segs:
        for lbl in board_by_key[abkey]["labels"]:
            if lbl["id"].startswith(aeid.split("_s")[0]) and lbl["id"].endswith("_lbl") and False:
                continue
            if seg_hits_rect(p1, p2, *label_rect(lbl), margin=1):
                errors.append(f"[{abkey}] arrow {aeid} {p1}{p2} slices label {lbl['id']} ({lbl['text'][:24]!r})")
        b = board_by_key[abkey]
        for box in b["boxes"]:
            if box.get("_frame"):
                continue
            # arrows may touch their own endpoints; flag only interior passes
            bx_, by_, bw_, bh_ = box["x"], box["y"], box["w"], box["h"]
            if seg_hits_rect(p1, p2, bx_ + 3, by_ + 3, bw_ - 6, bh_ - 6, margin=0):
                errors.append(f"[{abkey}] arrow {aeid} {p1}{p2} passes through box {box['id']}")

    for b in cb.board_meta:
        boxes = b["boxes"]
        for i, a in enumerate(boxes):
            if a["x"] < b["x"] + 8 or a["y"] < b["y"] + 54 or a["x"] + a["w"] > b["x"] + b["w"] - 8 \
                    or a["y"] + a["h"] > b["y"] + b["h"] - 10:
                errors.append(f"[{b['key']}] box {a['id']} outside board")
            for c in boxes[i + 1:]:
                if rects_overlap(a["x"], a["y"], a["w"], a["h"], c["x"], c["y"], c["w"], c["h"]):
                    errors.append(f"[{b['key']}] boxes overlap: {a['id']} / {c['id']}")
            txt = a.get("text", "")
            if txt and a["type"] == "rect":
                fs = a.get("fontSize", 14)
                lines = txt.split("\n")
                est_w = max(sum(1.0 if ord(ch) > 0x2E80 else 0.56 for ch in ln) for ln in lines) * fs
                est_h = len(lines) * fs * 1.38
                tx, ty, tw, th = a.get("_text_rect", (a["x"], a["y"], a["w"], a["h"]))
                if est_w > tw - 8:
                    warnings.append(f"[{b['key']}] tight width {a['id']}: {est_w:.0f} vs {tw:.0f}")
                if est_h > th - 4:
                    warnings.append(f"[{b['key']}] tight height {a['id']}: {est_h:.0f} vs {th:.0f}")
        for lbl in b["labels"]:
            lx, ly, lw, lh = label_rect(lbl)
            for box in boxes:
                if rects_overlap(lx, ly, lw, lh, box["x"], box["y"], box["w"], box["h"], pad=2):
                    errors.append(f"[{b['key']}] label {lbl['id']} overlaps box {box['id']}")
    return errors, warnings


def main():
    cb = build_all()
    errors, warnings = audit(cb)
    # Tira renders text smaller than the audit's width estimate, so enlarge card and label text
    # after the geometry checks (board titles, legend and trunk labels keep their size).
    for el in cb.elements:
        fs = el.get("fontSize")
        if not fs or el["id"].startswith(("leg_", "atlas_", "tr_")) or el["id"].endswith(("_title", "_bdg", "_tag")) \
                or "_ic" in el["id"]:
            continue
        el["fontSize"] = round(fs * (1.15 if el["id"].endswith("_lbl") or el["type"] == "text" else 1.3), 1)
    OUT_PATH.write_text(json.dumps({"kind": "tiramisu-canvas-v3", "elements": cb.elements}, ensure_ascii=False))
    print(f"Wrote {len(cb.elements)} elements across {len(cb.board_meta)} boards to {OUT_PATH.name}")
    for w in warnings:
        print("WARN ", w)
    for e in errors:
        print("ERROR", e)
    print(f"{len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
