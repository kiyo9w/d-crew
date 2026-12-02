#!/usr/bin/env python3
"""
D-Crew map for Tira Studio: a deliberately simple, brainstorming-stage view.

Three boards, same engine and visual grammar as the Vowkey Architecture Map:
  - How D-Crew Works: the weekly loop, the data it reads, and who uses it
  - Still Open: questions the proposal has not answered
  - Rollout Plan: the four phases, one line each

Content comes only from the proposal memo (docs/proposal/労務管理を考える.md).

Output: dcrew-flow.tira.json  (paste into a Tira Studio canvas, background: White)
Run:    python3 build_dcrew_map.py
"""

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import tira_canvas as tc  # noqa: E402
from tira_canvas import CanvasBuilder, STYLES  # noqa: E402

OUT_PATH = HERE / "dcrew-flow.tira.json"

# Three stages of the weekly loop, plus existing data and open questions
STYLES.update({
    "plan":  {"stroke": "green",  "fill": "green",  "width": 2},
    "run":   {"stroke": "yellow", "fill": "yellow", "width": 2},
    "check": {"stroke": "purple", "fill": "purple", "width": 2},
    "data":  {"dashed": True, "width": 1.5},
    "q":     {"stroke": "red", "width": 2},
})
tc.BADGE_FILL_OVERRIDES.update({
    "chart": "purple", "deli": "yellow", "clock": "blue", "staff": "green",
    "phone": "blue", "hq": "purple", "calendar": "yellow", "swap": "orange", "plan": "green",
})


def build_all():
    cb = CanvasBuilder()
    cb.root_mark = "store"

    MW, MH = 1920, 1080          # main board
    MX, MY = 0, 300
    QX = MX + MW + 300           # Still Open board
    QW, QH = 640, 780
    RW, RH = 1920, 380           # Rollout board
    RY = MY + MH + 280
    CX = MX + MW // 2

    # Title + small legend
    cb.add_icon("atlas_mark", "store", CX - 150, 22, h=44)
    cb.text("atlas_title", CX - 90, 14, 400, 60, "D-Crew", font_size=48, is_chrome=True)
    legend = [("Plan the week", "plan", 170), ("Run the week", "run", 160), ("Check the results", "check", 196),
              ("Data we already have", "data", 220), ("Still open", "q", 130)]
    lw_total = sum(w for _, _, w in legend) + 16 * (len(legend) - 1)
    x = CX - lw_total // 2
    for i, (lbl, st, w) in enumerate(legend):
        cb.rect(f"leg_{i}", x, 110, w, 40, style=st, is_frame=True, is_outer_board=True)
        cb.elements.append({"id": f"leg_{i}_txt", "type": "rect", "x": x, "y": 110, "w": w, "h": 40,
                            "z": cb._next_z(), "width": 0, "text": lbl, "fontSize": 15,
                            **({"stroke": "red"} if st == "q" else {})})
        x += w + 16

    # =========================================================================
    # HOW D-CREW WORKS
    # =========================================================================
    bx, by = cb.start_board("sys", "How D-Crew Works", MX, MY, MW, MH, frame_style="root_frame")
    FS = 28

    cb.rect("in_d3", bx + 120, by + 100, 380, 90, "d3\nsales and gross profit", style="data", font_size=22,
            icon="chart", icon_h=34)
    cb.rect("in_dpl", bx + 620, by + 100, 380, 90, "D-PLAN\nwhat the deli will make", style="data", font_size=22,
            icon="deli", icon_h=34)
    cb.rect("pp_chief", bx + 1120, by + 100, 380, 90, "Store managers,\ndepartment chiefs", style="actor",
            font_size=22, icon="staff", icon_h=34)

    cb.rect("s1", bx + 120, by + 330, 380, 120, "1. Forecast\nnext week's sales", style="plan", font_size=FS)
    cb.rect("s2", bx + 620, by + 330, 380, 120, "2. Work out the\nstaff hours needed", style="plan", font_size=FS)
    cb.rect("s3", bx + 1120, by + 330, 380, 120, "3. Build the shifts", style="run", font_size=FS,
            icon="calendar", icon_h=36)
    cb.rect("s4", bx + 1120, by + 640, 380, 120, "4. Cover sudden\nabsences", style="run", font_size=FS,
            icon="swap", icon_h=36)
    cb.rect("s5", bx + 620, by + 640, 380, 120, "5. Check productivity\n(profit per staff hour)", style="check",
            font_size=FS)

    cb.text("loop_note", bx + 560, by + 520, 500, 60, "Every week, for each store\nand department",
            font_size=24, is_chrome=True)

    cb.rect("pp_app", bx + 1620, by + 470, 250, 150, "Staff phone app\nask for days off,\nsee shifts,\naccept cover",
            style="actor", font_size=21, icon="phone", icon_h=32)
    cb.rect("in_att", bx + 1120, by + 880, 380, 90, "Attendance system\nhours actually worked", style="data",
            font_size=22, icon="clock", icon_h=34)
    cb.rect("pp_hq", bx + 560, by + 880, 300, 90, "HQ", style="actor", font_size=24, icon="hq", icon_h=34)

    # the loop
    cb.arrow("l1", "s1", "s2", "right", "left")
    cb.arrow("l2", "s2", "s3", "right", "left")
    cb.arrow("l3", "s3", "s4", "bottom", "top")
    cb.arrow("l4", "s4", "s5", "left", "right")
    cb.poly_arrow("l5", [(bx + 620, by + 700), (bx + 310, by + 700), (bx + 310, by + 450)],
                  label="Learn for\nnext week", lx=bx + 150, ly=by + 600, lw=150, label_fs=20)

    # data in
    cb.free_arrow("d1", bx + 310, by + 190, bx + 310, by + 330, "bottom", "top", dashed=True)
    cb.free_arrow("d2", bx + 810, by + 190, bx + 810, by + 330, "bottom", "top", dashed=True)
    cb.poly_arrow("d3", [(bx + 1120, by + 925), (bx + 940, by + 925), (bx + 940, by + 760)], dashed=True)

    # people
    cb.free_arrow("p1", bx + 1310, by + 190, bx + 1310, by + 330, "bottom", "top",
                  label="Review, change", lx=bx + 1324, ly=by + 246, lw=150, label_fs=20)
    cb.poly_arrow("p2", [(bx + 1745, by + 470), (bx + 1745, by + 390), (bx + 1500, by + 390)], head="both")
    cb.poly_arrow("p3", [(bx + 1745, by + 620), (bx + 1745, by + 700), (bx + 1500, by + 700)], head="both")
    cb.free_arrow("p4", bx + 710, by + 760, bx + 710, by + 880, "bottom", "top",
                  label="Same numbers\nfor HQ and stores", lx=bx + 724, ly=by + 786, lw=210, label_fs=20)

    # =========================================================================
    # STILL OPEN
    # =========================================================================
    bx, by = cb.start_board("open", "Still Open", QX, MY + (MH - QH) // 2, QW, QH, frame_style="frame_ext")
    qs = ["How do sales and workload\nturn into the staff hours needed?",
          "What happens when nobody\naccepts a cover request?",
          "Use d3 data directly, or\nbuild a new data platform?",
          "Assign tasks by workload,\nlike Summit's L.S.P. (LPS)?"]
    for i, q in enumerate(qs):
        cb.rect(f"q{i}", bx + 40, by + 90 + i * 168, QW - 80, 128, q, style="q", font_size=24)

    # =========================================================================
    # ROLLOUT PLAN
    # =========================================================================
    bx, by = cb.start_board("rol", "Rollout Plan", MX, RY, RW, RH, frame_style="ov_frame")
    phases = [("Phase 1\nShifts, staff phone app", "run"),
              ("Phase 2\nLabor rules,\nstaffing forecast", "plan"),
              ("Phase 3\nProductivity numbers,\nd3 link", "check"),
              ("Phase 4\nAI suggestions", "actor")]
    for i, (t, st) in enumerate(phases):
        cb.rect(f"ph{i}", bx + 60 + i * 460, by + 90, 380, 140, t, style=st, font_size=25)
        if i:
            cb.arrow(f"pa{i}", f"ph{i - 1}", f"ph{i}", "right", "left")
    cb.text("rol_note", bx + 60, by + 280, 1800, 30,
            "First customers: supermarket chains with 30 or more stores, the same kind of customer as D-PLAN.",
            font_size=22, is_chrome=True)

    # trunks
    cb.trunk_poly("t_open", "tr_open", [(MX + MW, MY + MH // 2), (QX, MY + MH // 2)], ["sys", "open"],
                  stroke="red", dashed=True, width=3)
    cb.trunk_poly("t_rol", "tr_rol", [(CX, MY + MH), (CX, RY)], ["sys", "rol"], width=3)
    cb.trunk_label("tr_rol_lbl", CX + 20, MY + MH + 118, "Built in four phases", font_size=22)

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


def audit(cb):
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
    sys_b = next(b for b in cb.board_meta if b["key"] == "sys")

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
            if b["key"] == "sys" and origin is not None and "sys" in allowed:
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
