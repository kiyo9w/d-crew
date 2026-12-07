#!/usr/bin/env python3
"""
D-Crew architecture map for Tira Studio (main version).

The detailed map (references/dcrew/build_dcrew_map_v1_detailed.py) cut down to six boards. One idea
organises the whole canvas: D-Crew is a weekly loop, Plan, Build shifts, Cover
absences, Check results. Colour means only "which step of the loop", and the
four step boards sit around the centre in the same clockwise order as the loop
drawn on the centre board.

Content comes only from the proposal memo (docs/proposal/労務管理を考える.md).
Anything the memo leaves open is a red "Open" card, never filled in.

Output: canvas.tira.json  (paste into a Tira Studio canvas)
Run:    python3 maps/dcrew/build.py
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "engine"))

from tira_canvas import CanvasBuilder, STYLES, HEADER_BAR_STYLE  # noqa: E402
import tira_canvas as tc  # noqa: E402
from audit import audit  # noqa: E402

OUT_PATH = HERE / "canvas.tira.json"

# ---------------------------------------------------------------------------
# Visual grammar. Every mark has exactly one meaning, all of it in the legend.
#   Fill colour      = the loop step the thing belongs to
#   Outline colour   = a link to that step's board
#   Dashed, no colour= an existing system D-Crew links to instead of rebuilding
#   Red              = still open in the proposal
#   P1..P4 pill      = the rollout phase that ships it
# ---------------------------------------------------------------------------
STEP = {  # key: (colour, short name)
    "stp": ("green", "1. Plan"),
    "shf": ("yellow", "2. Build shifts"),
    "adj": ("blue", "3. Cover absences"),
    "ana": ("purple", "4. Check results"),
}
for k, (col, _) in STEP.items():
    STYLES[k] = {"stroke": col, "fill": col, "width": 2}
    STYLES[f"to_{k}"] = {"stroke": col, "width": 1.6}
    STYLES[f"d1_{k}"] = {"stroke": col, "width": 2.5}
    HEADER_BAR_STYLE[f"d1_{k}"] = {"stroke": col, "fill": col, "width": 1.5}
    STYLES[f"frame_{k}"] = {"stroke": col, "width": 1}
STYLES.update({
    "staff_app": {"width": 2},
    "to_app":    {"width": 1.2},
    "sys_ext":   {"dashed": True, "width": 2},
    "q":         {"stroke": "red", "fill": "red", "width": 2},
})
tc.BADGE_FILL_OVERRIDES.update({
    "calendar": "yellow", "chart": "purple", "clock": "blue", "store": "yellow",
    "hq": "purple", "staff": "green", "swap": "blue", "plan": "green",
    "yen": "yellow", "deli": "yellow", "question": "red", "phone": "yellow",
})
P = {n: (f"P{n}", None, None) for n in (1, 2, 3, 4)}


def build_all():
    cb = CanvasBuilder()
    cb.root_mark = "store"

    # =========================================================================
    # GRID: the four step boards sit around the centre in loop order
    #   1 Plan (top left)      2 Build shifts (top right)
    #   4 Check (bottom left)  3 Cover (bottom right)
    # =========================================================================
    SYS_X, SYS_Y, SYS_W, SYS_H = 3200, 1500, 1820, 880
    SB = SYS_Y + SYS_H
    CX = SYS_X + SYS_W // 2
    WING_W, GAP = 1100, 320
    L_X = SYS_X - GAP - WING_W
    L_R = L_X + WING_W
    R_X = SYS_X + SYS_W + GAP
    TOP_MID, BOT_MID = SYS_Y - 140, SB + 140          # trunk corridors above and below the centre
    STP_H, ANA_H, SHF_H, ADJ_H = 920, 680, 860, 870
    ROL_Y, ROL_H = SB + 320, 570

    # =========================================================================
    # TITLE + LEGEND (the legend is the loop itself)
    # =========================================================================
    row1 = SYS_Y - 500
    cb.add_icon("atlas_mark", "store", CX - 380, row1 - 178, h=58)
    cb.text("atlas_title", CX - 305, row1 - 190, 800, 80, "D-Crew Architecture Map", font_size=58, is_chrome=True)

    def leg(eid, x, y, w, h, label, style, fs=15, stroke=None):
        cb.rect(f"leg_{eid}", x, y, w, h, style=style, is_frame=True, is_outer_board=True)
        el = {"id": f"leg_{eid}_txt", "type": "rect", "x": round(x), "y": round(y), "w": round(w), "h": round(h),
              "z": cb._next_z(), "width": 0, "text": label, "fontSize": fs}
        if stroke:
            el["stroke"] = stroke
        cb.elements.append(el)

    cb.text("leg_cap1", CX - 400, row1 - 52, 800, 34, "Colour = the step of the weekly loop it belongs to",
            font_size=22, is_chrome=True)
    pw, pg = 300, 64
    x0 = CX - (4 * pw + 3 * pg) // 2
    for i, k in enumerate(STEP):
        x = x0 + i * (pw + pg)
        leg(f"s{i}", x, row1, pw, 60, STEP[k][1], k, fs=22)
        if i:
            cb.free_arrow(f"leg_a{i}", x - pg, row1 + 30, x, row1 + 30, "right", "left", width=3)
    c1, c4 = x0 + pw // 2, x0 + 3 * (pw + pg) + pw // 2
    cb.poly_arrow("leg_loop", [(c4, row1 + 60), (c4, row1 + 96), (c1, row1 + 96), (c1, row1 + 60)], width=3)
    cb.text("leg_loop_txt", CX - 80, row1 + 102, 160, 30, "next week", font_size=19, is_chrome=True)

    row2 = row1 + 200
    items = [("Coloured outline: link to that step's board", "to_stp", 470),
             ("Dashed: existing system, linked not rebuilt", "sys_ext", 470),
             ("Red: still open", "q", 200)]
    total = sum(w for _, _, w in items) + 30 * len(items) + 360
    x = CX - total // 2
    for i, (lbl, st, w) in enumerate(items):
        leg(f"o{i}", x, row2, w, 52, lbl, st, fs=18, stroke="red" if st == "q" else None)
        x += w + 30
    cb.badge_pill("leg_p", x, row2 + 12, 76, 28, "P1", font_size=15)
    cb.text("leg_p_txt", x + 88, row2 + 10, 280, 32, "rollout phase that ships it", font_size=18, is_chrome=True)

    # =========================================================================
    # CENTRE: THE WEEKLY LOOP
    # =========================================================================
    bx, by = cb.start_board("sys", "The Weekly Loop", SYS_X, SYS_Y, SYS_W, SYS_H, frame_style="root_frame")

    cb.text("c_ext_cap", bx + 40, by + 70, 300, 40, "Existing systems\n(linked, not rebuilt)", font_size=13,
            is_chrome=True)
    cb.rect("c_dpl", bx + 40, by + 120, 230, 90, "D-PLAN\ndeli production plan", style="sys_ext", font_size=14,
            icon="deli", icon_h=30)
    cb.rect("c_d3", bx + 40, by + 310, 230, 100, "d3\nsales analytics", style="sys_ext", font_size=14,
            icon="chart", icon_h=30)
    cb.rect("c_att", bx + 40, by + 570, 230, 100, "Attendance system\nthe chain's own", style="sys_ext",
            font_size=14, icon="clock", icon_h=30)
    cb.rect("c_q", bx + 40, by + 740, 330, 90, "Open: use d3 data directly,\nor build a new data platform?",
            style="q", font_size=13)

    stage = {
        "stp": ("c_plan", 380, 120, "1. Plan\nforecast sales, work out the\nstaff hours each department needs", "plan"),
        "shf": ("c_shf", 1020, 120, "2. Build shifts\nautomatically, from requests,\nskills, and labor rules", "calendar"),
        "adj": ("c_adj", 1020, 560, "3. Cover absences\nask staff who are free\nand allowed to work", "swap"),
        "ana": ("c_ana", 380, 560, "4. Check results\nhours worked against\nsales and gross profit", "chart"),
    }
    for k, (eid, x, y, txt, ic) in stage.items():
        cb.rect(eid, bx + x, by + y, 420, 130, txt, style=k, font_size=16, icon=ic, icon_h=36)

    # The loop (clockwise)
    cb.free_arrow("c_l1", bx + 800, by + 185, bx + 1020, by + 185, "right", "left", width=3,
                  label="required\nstaff hours", lx=bx + 840, ly=by + 194, lw=150)
    cb.free_arrow("c_l2", bx + 1130, by + 250, bx + 1130, by + 560, "bottom", "top", width=3,
                  label="someone\ncalls in sick", lx=bx + 1010, ly=by + 380, lw=110)
    cb.free_arrow("c_l3", bx + 1020, by + 625, bx + 800, by + 625, "left", "right", width=3,
                  label="updated\nshifts", lx=bx + 840, ly=by + 634, lw=150)
    cb.free_arrow("c_l4", bx + 640, by + 560, bx + 640, by + 250, "top", "bottom", width=3,
                  label="results shape\nnext week's plan", lx=bx + 652, ly=by + 380, lw=140)
    cb.text("c_ring", bx + 815, by + 360, 180, 80, "every week,\nfor each store\nand department", font_size=15)

    # Existing systems feeding the loop
    cb.free_arrow("c_x1", bx + 270, by + 165, bx + 380, by + 165, "right", "left", dashed=True,
                  label="production\nplan", lx=bx + 282, ly=by + 172, lw=90)
    cb.poly_arrow("c_x2", [(bx + 270, by + 345), (bx + 470, by + 345), (bx + 470, by + 250)], dashed=True,
                  label="sales\nhistory", lx=bx + 482, ly=by + 280, lw=80)
    cb.poly_arrow("c_x3", [(bx + 270, by + 385), (bx + 470, by + 385), (bx + 470, by + 560)], dashed=True,
                  label="actual sales,\ngross profit", lx=bx + 482, ly=by + 450, lw=120)
    cb.free_arrow("c_x4", bx + 270, by + 620, bx + 380, by + 620, "right", "left", dashed=True,
                  label="actual\nhours", lx=bx + 284, ly=by + 628, lw=80)

    # Staff phone app
    cb.rect("c_app", bx + 1572, by + 120, 222, 570,
            "Staff phone app\nfor part-time staff\n\nrequest days off\nregister free hours\nsee published shifts\n"
            "answer cover requests", style="staff_app", font_size=14, icon="phone", icon_h=34, badge=P[1])
    cb.free_arrow("c_p1", bx + 1440, by + 185, bx + 1572, by + 185, "right", "left", head="both",
                  label="requests,\nshifts", lx=bx + 1452, ly=by + 194, lw=110)
    cb.free_arrow("c_p2", bx + 1440, by + 625, bx + 1572, by + 625, "right", "left", head="both",
                  label="cover asks,\nreplies", lx=bx + 1452, ly=by + 634, lw=110)

    # =========================================================================
    # 1. PLAN (top left)
    # =========================================================================
    bx, by = cb.start_board("stp", "1. Plan Staff Hours", L_X, TOP_MID - STP_H // 2, WING_W, STP_H,
                            frame_style="d1_stp")
    cb.rect("sp_dpl", bx + 32, by + 70, 330, 74, "D-PLAN\nwhat to make, when, how many", style="sys_ext", font_size=13)
    cb.rect("sp_d3", bx + 400, by + 70, 300, 74, "d3\nsales history", style="sys_ext", font_size=13)
    cb.rect("sp_lps", bx + 740, by + 70, 330, 74, "Open: assign tasks by workload,\nlike Summit's L.S.P.?",
            style="q", font_size=13)
    cb.rect("sp_wl", bx + 32, by + 200, 330, 80, "Workload\nfrom the production plan", style="stp", font_size=14,
            icon="deli", icon_h=30)
    cb.rect("sp_fc", bx + 400, by + 200, 300, 80, "Sales, customer forecast\nper store, dept, day", style="stp",
            font_size=14, badge=P[3])
    cb.rect("sp_q", bx + 740, by + 200, 330, 80, "Open: how do forecast and\nworkload become hours?",
            style="q", font_size=13)
    cb.arrow("sp_a1", "sp_dpl", "sp_wl", "bottom", "top", dashed=True)
    cb.arrow("sp_a2", "sp_d3", "sp_fc", "bottom", "top", dashed=True)

    cb.rect("sp_req", bx + 140, by + 350, 520, 90, "Required staff hours (必要人時)\nper department, per day",
            style="stp", font_size=15, icon="plan", icon_h=34)
    cb.free_arrow("sp_a3", bx + 197, by + 280, bx + 197, by + 350, "bottom", "top")
    cb.free_arrow("sp_a4", bx + 550, by + 280, bx + 550, by + 350, "bottom", "top")
    cb.rect("sp_fk", bx + 760, by + 360, 310, 70, "From 4. Check\nlast week's results", style="to_ana", font_size=13)
    cb.arrow("sp_a5", "sp_fk", "sp_req", "left", "right")

    cb.rect("sp_cmp", bx + 140, by + 510, 520, 86, "Compare with planned hours\nover or under, per dept, day",
            style="stp", font_size=14, badge=P[2])
    cb.arrow("sp_a6", "sp_req", "sp_cmp", "bottom", "top")
    cb.rect("sp_fs", bx + 760, by + 518, 310, 70, "From 2. Build shifts\nplanned hours", style="to_shf", font_size=13)
    cb.arrow("sp_a7", "sp_fs", "sp_cmp", "left", "right")

    cb.rect("sp_sug", bx + 140, by + 660, 520, 70, "Suggested hour changes", style="stp", font_size=15)
    cb.arrow("sp_a8", "sp_cmp", "sp_sug", "bottom", "top")
    cb.rect("sp_ts", bx + 760, by + 660, 310, 70, "To 2. Build shifts", style="to_shf", font_size=14)
    cb.arrow("sp_a9", "sp_sug", "sp_ts", "right", "left")

    cb.rect("sp_exf", bx + 24, by + 770, 1052, 130, style="frame_stp", is_frame=True)
    cb.text("sp_exh", bx + 40, by + 776, 700, 22, "Example: deli, next Tuesday (the proposal's figures)",
            font_size=13, stroke="green", is_chrome=True)
    for i, t in enumerate(["Sales forecast\n¥450,000", "Hours needed\n32 MH", "Hours planned\n36 MH",
                           "Per staff hour\n¥12,500", "Result\n4 MH over"]):
        cb.rect(f"sp_x{i}", bx + 40 + i * 206, by + 808, 196, 76, t, style="note", font_size=14)

    # =========================================================================
    # 2. BUILD SHIFTS (top right)
    # =========================================================================
    bx, by = cb.start_board("shf", "2. Build Shifts", R_X, TOP_MID - SHF_H // 2, WING_W, SHF_H, frame_style="d1_shf")
    ins = [("From 1. Plan\nrequired hours", "to_stp"),
           ("Staff app\ndays off, free hours", "to_app"),
           ("From 4. Check\nhours, leave limits", "to_ana"),
           ("Employee records\nskills, conditions", "shf")]
    for i, (t, st) in enumerate(ins):
        cb.rect(f"sh_i{i}", bx + 32 + i * 264, by + 70, 248, 74, t, style=st, font_size=13)
        cb.free_arrow(f"sh_is{i}", bx + 156 + i * 264, by + 144, bx + 156 + i * 264, by + 180, line="straight",
                      head="none")
    cb.free_arrow("sh_ibus", bx + 156, by + 180, bx + 948, by + 180, line="straight", head="none")
    cb.free_arrow("sh_idn", bx + 550, by + 180, bx + 550, by + 220, "bottom", "top")
    cb.rect("sh_gen", bx + 250, by + 220, 600, 100,
            "Automatic shift creation\noptimization, constraint solving\nAI suggests conditions, adjustments",
            style="shf", font_size=14, icon="calendar", icon_h=36)
    cb.rect("sh_sch", bx + 350, by + 390, 400, 76, "Shift schedule\nper store, dept, day", style="shf",
            font_size=15, badge=P[1])
    cb.arrow("sh_a1", "sh_gen", "sh_sch", "bottom", "top")
    cb.rect("sh_chief", bx + 32, by + 390, 250, 76, "Store managers,\ndept chiefs", style="actor", font_size=14,
            icon="staff", icon_h=30)
    cb.arrow("sh_a2", "sh_chief", "sh_sch", "right", "left", head="both", label="adjust",
             lx=bx + 290, ly=by + 434, lw=56)
    outs = [("Staff app\npublish shifts", "to_app"),
            ("To 3. Cover\nwhen someone is absent", "to_adj"),
            ("To 4. Check\nplanned hours", "to_ana"),
            ("To 1. Plan\nplanned hours", "to_stp")]
    cb.free_arrow("sh_odn", bx + 550, by + 466, bx + 550, by + 500, line="straight", head="none")
    cb.free_arrow("sh_obus", bx + 156, by + 500, bx + 948, by + 500, line="straight", head="none")
    for i, (t, st) in enumerate(outs):
        cb.rect(f"sh_o{i}", bx + 32 + i * 264, by + 540, 248, 70, t, style=st, font_size=13)
        cb.free_arrow(f"sh_os{i}", bx + 156 + i * 264, by + 500, bx + 156 + i * 264, by + 540, "bottom", "top")
    cb.rect("sh_rf", bx + 24, by + 650, 1052, 190, style="frame_shf", is_frame=True)
    cb.text("sh_rfh", bx + 40, by + 656, 600, 22, "Rules every shift has to respect", font_size=13,
            stroke="yellow", is_chrome=True)
    rules = ["Early, late shift balance", "Skills in each department", "Students' available hours",
             "扶養 income limits", "Social insurance", "Working hours, breaks",
             "Rest, days in a row", "Requested days off first"]
    for i, t in enumerate(rules):
        cb.rect(f"sh_r{i}", bx + 32 + (i % 4) * 264, by + 692 + (i // 4) * 70, 248, 56, t, style="note",
                font_size=12)

    # =========================================================================
    # 3. COVER ABSENCES (bottom right)
    # =========================================================================
    bx, by = cb.start_board("adj", "3. Cover Absences", R_X, BOT_MID - ADJ_H // 2, WING_W, ADJ_H,
                            frame_style="d1_adj")
    cb.rect("aj_sick", bx + 330, by + 70, 440, 70, "A staff member calls in sick\nthe morning of a shift",
            style="actor", font_size=14, icon="user_stickman", icon_h=30)
    cb.rect("aj_lim", bx + 32, by + 190, 250, 66, "From 4. Check\nhours, leave limits", style="to_ana", font_size=13)
    cb.rect("aj_find", bx + 330, by + 190, 440, 66, "Find who can cover", style="adj", font_size=16,
            icon="swap", icon_h=30)
    cb.arrow("aj_a1", "aj_sick", "aj_find", "bottom", "top")
    cb.arrow("aj_a2", "aj_lim", "aj_find", "right", "left")
    cb.rect("aj_cf", bx + 24, by + 300, 1052, 150, style="frame_adj", is_frame=True)
    cb.text("aj_cfh", bx + 40, by + 306, 400, 22, "Who can be asked", font_size=13, stroke="blue", is_chrome=True)
    crit = ["Works at\nthe same store", "Free in\nthat time slot", "Within hours,\nleave limits",
            "Knows the\ndepartment", "Staff at other\nstores (応援)"]
    for i, t in enumerate(crit):
        cb.rect(f"aj_c{i}", bx + 36 + i * 208, by + 340, 196, 90, t, style="adj", font_size=13,
                badge=P[2] if i == 4 else None)
    cb.free_arrow("aj_a3", bx + 550, by + 256, bx + 550, by + 300, "bottom", "top")
    cb.rect("aj_req", bx + 330, by + 500, 440, 70, "Send a cover request\nthrough the app", style="adj",
            font_size=14, badge=P[1])
    cb.free_arrow("aj_a4", bx + 550, by + 450, bx + 550, by + 500, "bottom", "top")
    cb.rect("aj_app", bx + 840, by + 500, 230, 70, "Staff app", style="to_app", font_size=14)
    cb.arrow("aj_a5", "aj_req", "aj_app", "right", "left", head="both")
    cb.diamond("aj_ok", bx + 440, by + 620, 220, 100, "Accepted?", style="adj", font_size=14)
    cb.arrow("aj_a6", "aj_req", "aj_ok", "bottom", "top")
    cb.rect("aj_no", bx + 32, by + 630, 300, 80, "Open: what if\nnobody accepts?", style="q", font_size=14)
    cb.arrow("aj_a7", "aj_ok", "aj_no", "left", "right", label="No", lx=bx + 360, ly=by + 640, lw=30)
    cb.rect("aj_upd", bx + 370, by + 770, 360, 60, "Shift is updated", style="adj", font_size=15)
    cb.arrow("aj_a8", "aj_ok", "aj_upd", "bottom", "top", label="Yes", lx=bx + 566, ly=by + 734, lw=40)
    cb.rect("aj_ts", bx + 820, by + 770, 250, 60, "To 2. Build shifts", style="to_shf", font_size=14)
    cb.arrow("aj_a9", "aj_upd", "aj_ts", "right", "left")

    # =========================================================================
    # 4. CHECK RESULTS (bottom left)
    # =========================================================================
    bx, by = cb.start_board("ana", "4. Check Results", L_X, BOT_MID - ANA_H // 2, WING_W, ANA_H, frame_style="d1_ana")
    cb.rect("an_att", bx + 32, by + 70, 300, 70, "Attendance system\nthe chain's own", style="sys_ext", font_size=13)
    cb.rect("an_d3", bx + 400, by + 70, 300, 70, "d3\nactual sales, gross profit", style="sys_ext", font_size=13)
    cb.rect("an_fs", bx + 768, by + 70, 300, 70, "From 2. Build shifts\nplanned hours", style="to_shf", font_size=13)
    cb.rect("an_act", bx + 32, by + 190, 300, 70, "Actual hours worked", style="ana", font_size=15,
            icon="clock", icon_h=30)
    cb.rect("an_pva", bx + 400, by + 190, 668, 70, "Plan vs actual, by store, department, day", style="ana",
            font_size=15, badge=P[3])
    cb.arrow("an_a1", "an_att", "an_act", "bottom", "top", dashed=True)
    cb.free_arrow("an_a2", bx + 550, by + 140, bx + 550, by + 190, "bottom", "top", dashed=True)
    cb.free_arrow("an_a3", bx + 918, by + 140, bx + 918, by + 190, "bottom", "top")
    cb.arrow("an_a4", "an_act", "an_pva", "right", "left")

    cb.rect("an_trk", bx + 32, by + 310, 300, 90, "Hours, leave tracking\nlabor alerts (労務アラート)", style="ana",
            font_size=14, badge=P[2])
    cb.arrow("an_a5", "an_act", "an_trk", "bottom", "top")
    cb.rect("an_t2", bx + 32, by + 460, 140, 64, "To 2. Build\nshifts", style="to_shf", font_size=13)
    cb.rect("an_t3", bx + 192, by + 460, 140, 64, "To 3. Cover\nabsences", style="to_adj", font_size=13)
    cb.free_arrow("an_a6", bx + 102, by + 400, bx + 102, by + 460, "bottom", "top")
    cb.free_arrow("an_a7", bx + 262, by + 400, bx + 262, by + 460, "bottom", "top")

    cb.rect("an_kf", bx + 380, by + 300, 700, 210, style="frame_ana", is_frame=True)
    cb.text("an_kfh", bx + 396, by + 306, 500, 22, "KPIs shared by HQ and stores", font_size=13,
            stroke="purple", is_chrome=True)
    kpis = [("人時売上高\nsales per\nstaff hour", None),
            ("人時粗利高\ngross profit\nper staff hour", ("FOCUS", "purple", "purple")),
            ("計画人時差異\nplanned vs\nactual hours", None),
            ("人件費率\nlabor cost\nratio", None),
            ("部門別生産性\nproductivity\nby department", None)]
    for i, (t, bdg) in enumerate(kpis):
        cb.rect(f"an_k{i}", bx + 392 + i * 136, by + 344, 128, 150, t, style="ana", font_size=10.5, badge=bdg)
    cb.free_arrow("an_a8", bx + 736, by + 260, bx + 736, by + 300, "bottom", "top")
    cb.rect("an_hq", bx + 400, by + 570, 320, 76, "HQ and stores\nsee the same numbers", style="actor",
            font_size=14, icon="hq", icon_h=30)
    cb.rect("an_t1", bx + 768, by + 570, 300, 76, "To 1. Plan\nnext week's plan", style="to_stp", font_size=14)
    cb.free_arrow("an_a9", bx + 560, by + 510, bx + 560, by + 570, "bottom", "top")
    cb.free_arrow("an_a10", bx + 918, by + 510, bx + 918, by + 570, "bottom", "top")

    # =========================================================================
    # ROLLOUT (below the centre)
    # =========================================================================
    bx, by = cb.start_board("rol", "Rollout in Four Phases", SYS_X, ROL_Y, SYS_W, ROL_H, frame_style="ov_frame")
    phases = [
        ("P1. Shift basics", [("Employee records, conditions", "shf"), ("Day-off requests, free hours", "shf"),
                              ("Automatic shift creation", "shf"), ("Shift changes, cover requests", "adj"),
                              ("Phone app for staff", "note")]),
        ("P2. Labor, staffing", [("Attendance link", "ana"), ("Hours, leave tracking", "ana"),
                                 ("Labor alerts", "ana"), ("Help across departments, stores", "adj"),
                                 ("Forecast of staff needed", "stp")]),
        ("P3. Productivity, LPS link", [("d3 sales analytics link", "ana"), ("Forecast tied to required hours", "stp"),
                                        ("Plan vs actual productivity", "ana"), ("Department, store comparison", "ana"),
                                        ("Suggested staffing", "stp")]),
        ("P4. AI store optimization", [("Forecast sales trends, workload", "stp"),
                                       ("Suggest staffing improvements", "stp"),
                                       ("Find causes of low productivity", "ana"),
                                       ("Optimize staff sharing across stores", "adj")]),
    ]
    for i, (head, chips) in enumerate(phases):
        x = bx + 32 + i * 448
        cb.rect(f"rl_h{i}", x, by + 70, 430, 60, head, style="actor", font_size=17)
        if i:
            cb.arrow(f"rl_n{i}", f"rl_h{i - 1}", f"rl_h{i}", "right", "left")
        for j, (t, st) in enumerate(chips):
            cb.rect(f"rl_c{i}_{j}", x, by + 160 + j * 54, 430, 44, t, style=st, font_size=13)
    cb.rect("rl_who", bx + 32, by + 460, 840, 76, "For supermarket chains with 30+ stores,\nthe same customers as D-PLAN",
            style="actor", font_size=14, icon="store", icon_h=30)
    cb.rect("rl_fee", bx + 928, by + 460, 840, 76,
            "Pricing: monthly company fee, per-store fee, setup fee;\nper-employee fee only where needed",
            style="actor", font_size=14, icon="yen", icon_h=30)

    # =========================================================================
    # TRUNKS: each step box on the centre board leads to its own board
    # =========================================================================
    def trunk(key, origin, ox, oy, mid_y, to_x):
        col = STEP[key][0]
        cb.trunk_poly(f"t_{key}", f"tr_{key}", [(ox, oy), (ox, mid_y), (to_x, mid_y)], ["sys", key],
                      origin_box_id=origin, stroke=col, width=3.5)

    trunk("stp", "c_plan", SYS_X + 700, SYS_Y + 120, TOP_MID, L_R)
    trunk("ana", "c_ana", SYS_X + 700, SYS_Y + 690, BOT_MID, L_R)
    trunk("shf", "c_shf", SYS_X + 1340, SYS_Y + 120, TOP_MID, R_X)
    trunk("adj", "c_adj", SYS_X + 1340, SYS_Y + 690, BOT_MID, R_X)
    cb.trunk_poly("spine_dn", "tr_rol", [(CX, SB), (CX, ROL_Y)], ["sys", "rol"], width=3.5)
    cb.trunk_label("tr_rol_lbl", CX + 26, SB + 160, "How it rolls out", font_size=18)

    cb.flush_badges()
    return cb


def main():
    cb = build_all()
    errors, warnings = audit(cb, forbidden=(r"\bVowkey\b",))
    # Tira renders text smaller than the audit's width estimate, so enlarge card and label text
    # after the geometry checks (board titles, legend and trunk labels keep their size).
    for el in cb.elements:
        fs = el.get("fontSize")
        if not fs or el["id"].startswith(("leg_", "atlas_", "tr_")) or el["id"].endswith(("_title", "_bdg", "_tag")) \
                or "_ic" in el["id"]:
            continue
        el["fontSize"] = round(fs * (1.4 if el["id"].endswith("_lbl") or el["type"] == "text" else 1.5), 1)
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
