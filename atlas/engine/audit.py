"""Layout and copy audit for Tira canvases built with CanvasBuilder.

Catches what earlier maps got wrong: overlapping boards and boxes, trunks that
cross or graze boards, arrows that slice labels or boxes, badges that collide,
text that will not fit, and copy patterns that read as machine-made.
See LEARNINGS.md for why each check exists.
"""

import re

import tira_canvas as tc

# Arrows, em dashes and bullets read as machine-written labels (LEARNINGS.md, "Words").
FORBIDDEN_COPY = (r"->", r"—", r"[•●○◦·]", r"\bSource:")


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


def audit(cb, hub_key="sys", hub_no_and=False, forbidden=()):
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
    for pat in FORBIDDEN_COPY + tuple(forbidden):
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


