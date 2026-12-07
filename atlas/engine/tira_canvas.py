"""Tira Studio canvas engine shared by the D-Crew map.

Lifted from the Vowkey Architecture Map generator (build_vowkey_tree.py v9):
the same board, card, badge, arrow and trunk primitives, emitting native
`tiramisu-canvas-v3` clipboard elements. Styles are extended for D-Crew.
"""

import tira_icons as vti
import extra_icons  # noqa: F401  (registers the extra icons)

LEGAL_COLORS = {None, "red", "orange", "yellow", "green", "blue", "purple"}
LEGAL_TYPES = {"rect", "diamond", "ellipse", "text", "draw", "arrow"}

WIDE_RIGHT_OVERHANG = 14.0

STYLES = {
    "actor":       {"width": 2},
    "actor_dash":  {"dashed": True, "width": 2},
    "app":         {"stroke": "orange", "fill": "orange", "width": 2},
    "ocr":         {"stroke": "green",  "fill": "green",  "width": 2},
    "cap":         {"stroke": "yellow", "fill": "yellow", "width": 2},
    "vlt":         {"stroke": "blue",   "fill": "blue",   "width": 2.5},
    # Encrypted synced vault: blue dashed (NEVER remote-red!)
    "vlt_dash":    {"stroke": "blue",   "fill": "blue",   "dashed": True, "width": 2},
    # Autofill: cross-paired blue border + green fill (distinct cool accent)
    "fil":         {"stroke": "blue",   "fill": "green",  "width": 2},
    "agt":         {"stroke": "purple", "fill": "purple", "width": 2},
    # Outbound / Remote Services: dashed red ONLY for data leaving the device
    "ext":         {"stroke": "red",    "fill": "red",    "dashed": True, "width": 2},
    "port":        {"dashed": True,     "width": 1},
    # Legend swatches
    "leg_egress":  {"stroke": "red",    "dashed": True,   "width": 2},
    "leg_detail":  {"dashed": True,     "width": 1.8},
    # On-device local warnings: solid orange border, white fill (NEVER dashed red!)
    "warn":        {"stroke": "orange", "width": 2},
    "warn_bold":   {"stroke": "orange", "width": 3},
    # Local OCR pass-cost ramp (0 -> 1 -> 6 -> 12 -> 24; only top step uses bold orange fill w=3!)
    "heat_0":      {"stroke": "green",  "fill": "green",  "width": 2},
    "heat_1":      {"stroke": "yellow", "fill": "yellow", "width": 2},
    "heat_5":      {"stroke": "orange", "fill": "orange", "width": 2},
    "heat_10":     {"stroke": "orange", "fill": "yellow", "width": 2.5},
    "heat_24":     {"stroke": "orange", "fill": "orange", "width": 3},
    "note":        {"width": 1},
    # Inner sub-frames inside boards
    "frame":       {"width": 1},
    "frame_ext":   {"stroke": "red",    "dashed": True, "width": 1.2},
    "frame_ext_z": {"stroke": "red",    "fill": "red",  "dashed": True, "width": 1.2},
    "frame_vlt_z": {"stroke": "blue",   "width": 1.2},
    "frame_app":   {"stroke": "orange", "width": 1},
    "frame_ocr":   {"stroke": "green",  "width": 1},
    "frame_cap":   {"stroke": "yellow", "width": 1},
    "frame_vlt":   {"stroke": "blue",   "width": 1},
    "frame_agt":   {"stroke": "purple", "width": 1},
    # Process swimlane bands (Desktop File Drop: light Renderer, cool blue Main, soft green Reader)
    "lane_cap":    {"stroke": "yellow", "width": 1.2},
    "lane_main":   {"stroke": "blue",   "fill": "blue",  "width": 1},
    "lane_ocr":    {"stroke": "green",  "fill": "green", "width": 1},
    # Outer macro-tree board frame hierarchy
    "root_frame":  {"width": 4},
    "ov_frame":    {"width": 2},
    "d1_app":      {"stroke": "orange", "width": 2},
    "d1_ocr":      {"stroke": "green",  "width": 2},
    "d1_cap":      {"stroke": "yellow", "width": 2},
    "d1_vlt":      {"stroke": "blue",   "width": 2.5},
    "d1_fil":      {"stroke": "blue",   "width": 2},
    "d1_agt":      {"stroke": "purple", "width": 2},
    "d1_ext":      {"stroke": "red",    "dashed": True, "width": 2},
    "d2_ocr":      {"stroke": "green",  "dashed": True, "width": 1.5},
    "d2_cap":      {"stroke": "yellow", "dashed": True, "width": 1.5},
}

HEADER_BAR_STYLE = {
    "d1_app": {"stroke": "orange", "fill": "orange", "width": 1.5},
    "d1_ocr": {"stroke": "green",  "fill": "green",  "width": 1.5},
    "d1_cap": {"stroke": "yellow", "fill": "yellow", "width": 1.5},
    "d1_vlt": {"stroke": "blue",   "fill": "blue",   "width": 1.5},
    "d1_fil": {"stroke": "blue",   "fill": "green",  "width": 1.5},
    "d1_agt": {"stroke": "purple", "fill": "purple", "width": 1.5},
    "d1_ext": {"stroke": "red",    "fill": "red",    "dashed": True, "width": 1.5},
}

# Verified high-contrast opaque badge plate defaults per icon
BADGE_FILL_OVERRIDES = {
    "browser":            "yellow",  # 4-color Chrome pops cleanly on warm cream plate
    "ai_trio":            "yellow",  # Claude orange + Codex black + Gemini blue pop on warm cream
    "doc_trio":           "yellow",
    "office_pair":        "yellow",
    "pdf_photo_pair":     "yellow",
    "rust_passport_pair": "yellow",
    "apple":              "yellow",  # Solid black bitten Apple pops crisply on warm cream
    "server":             "yellow",  # Dark 2U server + green/blue bars pop on warm cream
    "cli":                "yellow",
    "warning":            "yellow",
    "user_stickman":      "yellow",
    "user_check":         "green",
    "padlock":            "yellow",  # Gold padlock on warm cream plate with blue border
    "key":                "yellow",  # Gold key on warm cream plate with blue border
    "rust":               "orange",
    "windows":            "blue",
    "wasm":               "purple",
    "cmd_key":            "blue",
}


def badge_anchor_box(box: dict, icon_name: str, icon_h: float) -> dict:
    """Keep single square badges centered on (box.x+box.w, box.y), and clamp wide
    multi-icon plates to a crisp +14px right overhang extending inward along top edge."""
    bw, bh = vti.corner_badge_dims(icon_name, icon_h)
    if bw > bh + 2.0:
        shift = bw / 2.0 - WIDE_RIGHT_OVERHANG
        return {**box, "x": round(box["x"] - shift, 2)}
    return box


class CanvasBuilder:
    def __init__(self):
        self.elements = []
        self.boxes = {}
        self.z = 1
        self.board_meta = []
        self.current_board = None
        self.trunk_segs = []      # (branch_group, (x1,y1), (x2,y2), allowed_board_keys, origin_box_id)
        self.trunk_labels = []    # (eid, x, y, w, h, text)
        self.arrow_segs = []      # (board_key, eid, (x1,y1), (x2,y2))
        self.sub_frames = []      # (board_key, eid, x, y, w, h)
        self.pending_badges = []  # emitted at highest z AFTER all boxes, text, arrows, and trunks!
        self.badge_records = []   # (board_key, box_id, icon_name, bbox_dict, (tx,ty,tw,th), text, fs)
        self.root_mark = "store"

    def _next_z(self):
        val = self.z
        self.z += 1
        return val

    def start_board(self, key, title, x, y, w, h, frame_style="frame"):
        self.current_board = {
            "key": key, "title": title, "x": round(x), "y": round(y), "w": round(w), "h": round(h),
            "boxes": [], "labels": [],
        }
        self.board_meta.append(self.current_board)
        self.rect(f"{key}_frame", x, y, w, h, style=frame_style, is_frame=True, is_outer_board=True)
        t_size = 32 if frame_style == "root_frame" else 22
        title_x = x + 28
        if frame_style == "root_frame":
            self.add_icon(f"{key}_mark", self.root_mark, x + 30, y + 22, h=34)
            title_x = x + 74
            self.badge_pill(f"{key}_start_tag", x + w - 154, y + 22, 122, 30, "START HERE",
                            stroke="blue", fill="blue", font_size=13)
        elif frame_style in HEADER_BAR_STYLE:
            bar_el = {
                "id": f"{key}_hbar", "type": "rect",
                "x": round(x + 22), "y": round(y + 20), "w": 5, "h": 24,
                "z": self._next_z(),
            }
            bar_el.update(HEADER_BAR_STYLE[frame_style])
            self.elements.append(bar_el)
            title_x = x + 36
        elif frame_style.startswith("d2_"):
            accent = STYLES[frame_style]["stroke"]
            self.badge_pill(f"{key}_d2tag", x + w - 120, y + 18, 96, 22, "DETAIL VIEW",
                            stroke=accent, fill=accent, font_size=10)
        title_y = y + 20 if frame_style == "root_frame" else y + 18
        title_h = 40 if frame_style == "root_frame" else 32
        self.text(f"{key}_title", title_x, title_y, w - 220, title_h, title, font_size=t_size, is_chrome=True)
        return (round(x), round(y))

    def badge_pill(self, eid, x, y, w, h, label, stroke=None, fill=None, font_size=10, text_stroke=None):
        bg = {
            "id": f"{eid}_bg", "type": "rect",
            "x": round(x), "y": round(y), "w": round(w), "h": round(h),
            "z": self._next_z(), "width": 1.2,
        }
        if stroke is not None:
            bg["stroke"] = stroke
        if fill is not None:
            bg["fill"] = fill
        self.elements.append(bg)
        tx = {
            "id": eid, "type": "rect",
            "x": round(x), "y": round(y), "w": round(w), "h": round(h),
            "z": self._next_z(), "width": 0, "text": label, "fontSize": font_size,
        }
        if text_stroke is not None:
            tx["stroke"] = text_stroke
        self.elements.append(tx)
        return bg

    def add_icon(self, id_prefix, name, x, y, h=20.0, color=None):
        els = vti.icon_elements(name, x, y, h=h, z_start=self.z, id_prefix=f"{id_prefix}_ic", color=color)
        if els:
            self.z = els[-1]["z"] + 1
            self.elements.extend(els)
        return vti.icon_dims(name, h)

    def _est_text_box(self, text, fs):
        lines = text.split("\n")
        max_chars = max((len(ln) for ln in lines), default=0)
        return (max_chars * fs * 0.56, len(lines) * fs * 1.40)

    def rect(self, eid, x, y, w, h, text=None, style="actor", font_size=14, is_frame=False,
             is_outer_board=False, icon=None, icon_h=30.0, icon_color=None, badge_fill=None,
             badge_stroke="AUTO", dark_text=True, text_top_pad=0, text_bottom_pad=0, badge=None):
        x, y, w, h = round(x), round(y), round(w), round(h)
        st = STYLES[style]
        has_color_stroke = st.get("stroke") is not None
        need_decouple = (
            text is not None and not is_frame and (
                (dark_text and has_color_stroke) or
                icon is not None or
                text_top_pad > 0 or
                text_bottom_pad > 0 or
                badge is not None
            )
        )

        el = {"id": eid, "type": "rect", "x": x, "y": y, "w": w, "h": h, "z": self._next_z()}
        el.update(st)
        if text is not None and not need_decouple:
            el["text"] = text
            el["fontSize"] = font_size
        self.elements.append(el)
        self.boxes[eid] = el
        if self.current_board:
            if is_frame and not is_outer_board:
                self.sub_frames.append((self.current_board["key"], eid, x, y, w, h))
            elif not is_frame:
                meta = dict(el)
                if text is not None:
                    meta["text"] = text
                    meta["fontSize"] = font_size
                self.current_board["boxes"].append(meta)

        tx, ty, tw, th = x, y + text_top_pad, w, h - text_top_pad - text_bottom_pad
        badge_bb = None

        if icon is not None:
            bf = badge_fill or BADGE_FILL_OVERRIDES.get(icon) or st.get("fill") or st.get("stroke") or "yellow"
            bs = st.get("stroke") if badge_stroke == "AUTO" else badge_stroke
            anchor = badge_anchor_box(el, icon, icon_h)
            badge_bb = vti.corner_badge_bbox(anchor, icon, h=icon_h)
            self.pending_badges.append((anchor, icon, icon_h, f"{eid}_ic", bf, bs, icon_color))

            # Ensure centered text inside the host card clears the floating badge cleanly
            est_w, est_h = self._est_text_box(text or "", font_size)
            c_x2 = tx + (tw + est_w) / 2.0
            c_y1 = ty + (th - est_h) / 2.0
            bb_x1 = badge_bb["x"]
            bb_y2 = badge_bb["y"] + badge_bb["h"]
            if c_x2 > bb_x1 - 8 and c_y1 < bb_y2 + 6:
                below_y = bb_y2 + 4
                avail_h = (y + h - text_bottom_pad) - below_y
                if avail_h >= est_h + 4:
                    ty = round(below_y)
                    th = round(avail_h)
                else:
                    tw = round(max(est_w + 10, bb_x1 - tx - 8))

        if badge is not None:
            blbl, bstroke, bfill = badge
            bw_p, bh_p = 60, 18
            bx_p, by_p = x + w - bw_p - 8, y + 6
            self.badge_pill(f"{eid}_bdg", bx_p, by_p, bw_p, bh_p, blbl,
                            stroke=bstroke, fill=bfill, font_size=9.5, text_stroke=bstroke)
            top_line_w = len((text or "").split("\n")[0]) * font_size * 0.56
            if x + (w + top_line_w) / 2.0 > bx_p - 10:
                ty = max(ty, by_p + bh_p + 2)
                th = (y + h - text_bottom_pad) - ty

        if text is not None and need_decouple:
            t_el = {
                "id": f"{eid}_txt", "type": "rect",
                "x": round(tx), "y": round(ty), "w": max(10, round(tw)), "h": max(10, round(th)),
                "z": self._next_z(), "width": 0,
                "text": text, "fontSize": font_size,
            }
            self.elements.append(t_el)
            if self.current_board and not is_frame:
                self.current_board["boxes"][-1]["_text_rect"] = (tx, ty, tw, th)
                if badge_bb is not None:
                    self.badge_records.append((self.current_board["key"], eid, icon, badge_bb, (tx, ty, tw, th), text, font_size))

        return el

    def flush_badges(self):
        self.current_board = None
        for anchor_box, icon_name, icon_h, id_pref, bf, bs, icol in self.pending_badges:
            els = vti.place_corner_badge(
                anchor_box, icon_name, h=icon_h, z_start=self.z,
                id_prefix=id_pref, badge_fill=bf, badge_stroke=bs, color=icol,
            )
            if icon_name == "blocked_shield" and icol == "orange":
                for e in els:
                    if e.get("stroke") == "red":
                        e["stroke"] = "orange"
            if els:
                self.z = els[-1]["z"] + 1
                self.elements.extend(els)

    def diamond(self, eid, x, y, w, h, text, style="cap", font_size=14, dark_text=True):
        x, y, w, h = round(x), round(y), round(w), round(h)
        st = STYLES[style]
        decouple = dark_text and (st.get("stroke") is not None)
        el = {"id": eid, "type": "diamond", "x": x, "y": y, "w": w, "h": h, "z": self._next_z()}
        el.update(st)
        if not decouple:
            el["text"] = text
            el["fontSize"] = font_size
        self.elements.append(el)
        self.boxes[eid] = el
        if self.current_board:
            meta = dict(el)
            meta["text"] = text
            meta["fontSize"] = font_size
            self.current_board["boxes"].append(meta)
        if decouple:
            t_el = {
                "id": f"{eid}_txt", "type": "rect",
                "x": round(x + w * 0.14), "y": round(y + h * 0.14),
                "w": round(w * 0.72), "h": round(h * 0.72),
                "z": self._next_z(), "width": 0,
                "text": text, "fontSize": font_size,
            }
            self.elements.append(t_el)
        return el

    def cost_bar(self, eid, box, ratio, color, dashed=False):
        pad_x = 18
        bar_h = 8
        bx = box["x"] + pad_x
        by = box["y"] + box["h"] - 16
        bw = box["w"] - pad_x * 2
        self.elements.append({
            "id": f"{eid}_trk", "type": "rect",
            "x": round(bx), "y": round(by), "w": round(bw), "h": bar_h,
            "z": self._next_z(), "width": 0.9, "stroke": color,
        })
        fw = max(10, round(bw * ratio))
        fill_el = {
            "id": f"{eid}_bar", "type": "rect",
            "x": round(bx), "y": round(by), "w": fw, "h": bar_h,
            "z": self._next_z(), "width": 2.0, "stroke": color, "fill": color,
        }
        if dashed:
            fill_el["dashed"] = True
        self.elements.append(fill_el)
        if ratio >= 0.25:
            self.elements.append({
                "id": f"{eid}_bar2", "type": "draw",
                "x": round(bx + 2), "y": round(by + bar_h / 2),
                "w": max(4, fw - 4), "h": 1,
                "z": self._next_z(), "points": [0, 0, max(4, fw - 4), 0],
                "stroke": color, "width": 4.2,
            })

    def text(self, eid, x, y, w, h, text, font_size=12, stroke=None, is_chrome=False):
        el = {"id": eid, "type": "text", "x": round(x), "y": round(y), "w": round(w), "h": round(h),
              "z": self._next_z(), "fontSize": font_size, "text": text}
        if stroke:
            el["stroke"] = stroke
        self.elements.append(el)
        if self.current_board and not is_chrome:
            self.current_board["labels"].append(el)
        return el

    def _port_pt(self, box, side, offset=0.0):
        x, y, w, h = box["x"], box["y"], box["w"], box["h"]
        if side == "top":
            return (x + w * (0.5 + offset), y)
        if side == "bottom":
            return (x + w * (0.5 + offset), y + h)
        if side == "left":
            return (x, y + h * (0.5 + offset))
        if side == "right":
            return (x + w, y + h * (0.5 + offset))
        raise ValueError(side)

    def arrow(self, eid, start_id, end_id, start_side, end_side,
              line="straight", head="end", dashed=False, stroke=None, width=2,
              start_off=0.0, end_off=0.0, label=None, lx=None, ly=None, lw=150, label_fs=12):
        b1 = self.boxes[start_id]
        b2 = self.boxes[end_id]
        use_free = (abs(start_off) > 1e-6 or abs(end_off) > 1e-6)
        p1 = self._port_pt(b1, start_side, start_off)
        p2 = self._port_pt(b2, end_side, end_off)
        if use_free:
            s_obj = {"x": round(p1[0]), "y": round(p1[1])}
            e_obj = {"x": round(p2[0]), "y": round(p2[1])}
        else:
            s_obj = {"id": start_id, "x": b1["x"], "y": b1["y"]}
            e_obj = {"id": end_id, "x": b2["x"], "y": b2["y"]}

        el = {
            "id": eid, "type": "arrow", "z": self._next_z(),
            "start": s_obj, "end": e_obj,
            "sides": {"start": start_side, "end": end_side},
            "line": line, "head": head, "width": width,
        }
        if dashed:
            el["dashed"] = True
        if stroke:
            el["stroke"] = stroke
        self.elements.append(el)
        if self.current_board:
            self.arrow_segs.append((self.current_board["key"], eid, (round(p1[0]), round(p1[1])), (round(p2[0]), round(p2[1]))))
        if label:
            lines = label.split("\n")
            lh = round(len(lines) * (label_fs * 1.35) + 4)
            mx, my = (p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2
            self.text(f"{eid}_lbl", mx - lw / 2 if lx is None else lx, my - lh / 2 if ly is None else ly,
                      lw, lh, label, font_size=label_fs, stroke=stroke)
        return el

    def free_arrow(self, eid, x1, y1, x2, y2, start_side="bottom", end_side="top",
                   line="straight", head="end", dashed=False, stroke=None, width=2,
                   label=None, lx=None, ly=None, lw=150, label_fs=12):
        el = {
            "id": eid, "type": "arrow", "z": self._next_z(),
            "start": {"x": round(x1), "y": round(y1)},
            "end": {"x": round(x2), "y": round(y2)},
            "sides": {"start": start_side, "end": end_side},
            "line": line, "head": head, "width": width,
        }
        if dashed:
            el["dashed"] = True
        if stroke:
            el["stroke"] = stroke
        self.elements.append(el)
        if self.current_board:
            self.arrow_segs.append((self.current_board["key"], eid, (round(x1), round(y1)), (round(x2), round(y2))))
        if label:
            lines = label.split("\n")
            lh = round(len(lines) * (label_fs * 1.35) + 4)
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            self.text(f"{eid}_lbl", mx - lw / 2 if lx is None else lx, my - lh / 2 if ly is None else ly,
                      lw, lh, label, font_size=label_fs, stroke=stroke)
        return el

    def poly_arrow(self, eid, pts, head="end", dashed=False, stroke=None, width=2,
                   label=None, lx=None, ly=None, lw=150, label_fs=12):
        n = len(pts) - 1
        for i in range(n):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            seg_head = "none"
            if head == "end" and i == n - 1:
                seg_head = "end"
            elif head == "start" and i == 0:
                seg_head = "start"
            elif head == "both":
                if n == 1:
                    seg_head = "both"
                elif i == 0:
                    seg_head = "start"
                elif i == n - 1:
                    seg_head = "end"
            self.free_arrow(f"{eid}_s{i}", x1, y1, x2, y2, line="straight", head=seg_head,
                            dashed=dashed, stroke=stroke, width=width)
        if label:
            lines = label.split("\n")
            lh = round(len(lines) * (label_fs * 1.35) + 4)
            self.text(f"{eid}_lbl", lx, ly, lw, lh, label, font_size=label_fs, stroke=stroke)

    def trunk_poly(self, group, eid, pts, allowed_boards, origin_box_id=None,
                   head="end", dashed=False, stroke=None, width=3):
        self.current_board = None
        n = len(pts) - 1
        for i in range(n):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            seg_head = "end" if (head == "end" and i == n - 1) else "none"
            self.free_arrow(f"{eid}_s{i}", x1, y1, x2, y2, line="straight", head=seg_head,
                            dashed=dashed, stroke=stroke, width=width)
            self.trunk_segs.append((group, (round(x1), round(y1)), (round(x2), round(y2)),
                                    set(allowed_boards), origin_box_id))

    def trunk_label(self, eid, x, y, text, stroke=None, font_size=18):
        self.current_board = None
        w = round(len(text) * font_size * 0.58 + 14)
        h = round(font_size * 1.35)
        self.text(eid, x, y, w, h, text, font_size=font_size, stroke=stroke, is_chrome=True)
        self.trunk_labels.append((eid, round(x), round(y), w, h, text))

