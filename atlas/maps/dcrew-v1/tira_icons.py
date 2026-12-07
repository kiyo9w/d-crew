#!/usr/bin/env python3
"""
v6 Full-Color High-Fidelity Native `tiramisu-canvas-v3` Vector Icon & Corner Badge Library.

Emits ONLY legal `tiramisu-canvas-v3` primitives (`rect`, `ellipse`, `draw`, `text`)
and ONLY the 7 legal color keys (`None`, "red", "orange", "yellow", "green", "blue", "purple").

Design upgrades for v6:
  - Full, realistic multi-color fills using Tira Studio's unclamped 100%-saturated `draw`
    strokes layered cleanly over opaque 22%-mix fills:
      * 4-color Google Chrome (`browser`)
      * Solid rich black bitten Apple + leaf (`apple`)
      * Solid vivid emerald Android Bugdroid (`android`)
      * 4 solid royal blue Windows panes (`windows`)
      * True 6-petal OpenAI / Codex blossom knot (`codex`) + vivid orange Claude starburst
        (`claude`) + luminous blue/purple Gemini 4-point star (`gemini`)
      * Dark toothed gear + rust-orange ring + bold R (`rust`)
      * Folded vivid PDF / Word (W) / Excel (X) / 3-color Photo / blue+gold Passport tiles
      * Dark bezel + glowing blue screen Desktop / Laptop / Phone
      * Solid gold Padlock & Key, vivid purple+green Shield, solid hazard Warning, 3D blue SQLite
  - Overlapping Top-Right Corner Badge API (`place_corner_badge` + `corner_badge_bbox`):
    centers an opaque backing badge (`fill` always non-None -> 100% opaque `#rrggbb` in Tira)
    directly on `(box.x + box.w, box.y)` (`top: 0; right: 0; transform: translate(50%, -50%)`),
    cleanly masking the card corner underneath.

Public API for `build_vowkey_tree.py`:
  - `ICON_NAMES`: tuple of all 40 icon names
  - `icon_dims(name, h=24.0) -> (w, h)`
  - `icon_elements(name, x, y, h=24.0, z_start=1, id_prefix="ic", color=None) -> list[dict]`
  - `corner_badge_dims(name, h=32.0) -> (bw, bh)`
  - `corner_badge_bbox(box, name, h=32.0) -> dict` (`{x, y, w, h}`)
  - `place_corner_badge(box, name, h=32.0, z_start=100, id_prefix=None, badge_fill="yellow", badge_stroke=None, color=None) -> list[dict]`
  - `place_icon_tr(...)` / `place_icon_left(...)` (retained for header/inline marks)
"""

import math
from pathlib import Path

LEGAL_COLORS = {None, "red", "orange", "yellow", "green", "blue", "purple"}
OPAQUE_FILLS = {"red", "orange", "yellow", "green", "blue", "purple"}
LEGAL_TYPES = {"rect", "ellipse", "draw", "text"}

TIRA_HEX = {
    None: "#1e1e1e",
    "red": "#e5484d",
    "orange": "#f76b15",
    "yellow": "#e2a336",
    "green": "#30a46c",
    "blue": "#0090ff",
    "purple": "#8e4ec6",
}


def mix_hex(fg_hex: str, bg_hex: str = "#ffffff", ratio: float = 0.22) -> str:
    fg = [int(fg_hex[i:i + 2], 16) for i in (1, 3, 5)]
    bg = [int(bg_hex[i:i + 2], 16) for i in (1, 3, 5)]
    out = [round(fg[k] * ratio + bg[k] * (1.0 - ratio)) for k in range(3)]
    return f"#{out[0]:02x}{out[1]:02x}{out[2]:02x}"


class IconCanvas:
    """Normalized drawing helper emitting exact `tiramisu-canvas-v3` elements."""

    def __init__(self, ox: float, oy: float, scale: float, z_start: int, id_prefix: str):
        self.ox = ox
        self.oy = oy
        self.s = scale
        self.z = z_start
        self.prefix = id_prefix
        self.idx = 0
        self.els = []

    def _next_id(self) -> str:
        self.idx += 1
        return f"{self.prefix}_{self.idx}"

    def _next_z(self) -> int:
        val = self.z
        self.z += 1
        return val

    def _r(self, v: float) -> float:
        return round(v, 2)

    def rect(self, x, y, w, h, stroke=None, fill=None, width=1.5, dashed=False, text=None, font_size=None):
        assert stroke in LEGAL_COLORS and fill in LEGAL_COLORS
        el = {
            "id": self._next_id(),
            "type": "rect",
            "x": self._r(self.ox + x * self.s),
            "y": self._r(self.oy + y * self.s),
            "w": max(1.0, self._r(w * self.s)),
            "h": max(1.0, self._r(h * self.s)),
            "z": self._next_z(),
            "width": self._r(max(0.8, width * self.s)),
        }
        if stroke is not None:
            el["stroke"] = stroke
        if fill is not None:
            el["fill"] = fill
        if dashed:
            el["dashed"] = True
        if text is not None:
            el["text"] = text
            el["fontSize"] = self._r((font_size or 8) * self.s)
        self.els.append(el)
        return el

    def box_crisp(self, x, y, w, h, stroke=None, fill=None, width=1.6):
        """Sharp-cornered rectangle (avoids rx=4 pill distortion on small geometry)."""
        if fill is not None and w * self.s >= 9.0 and h * self.s >= 9.0:
            self.rect(x + 0.5, y + 0.5, w - 1.0, h - 1.0, stroke=fill, fill=fill, width=0.5)
        self.poly_sharp([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], closed=True, stroke=stroke, width=width)

    def solid_rect(self, x, y, w, h, color, border=None, border_w=1.4):
        """100%-saturated solid filled rectangle using thick horizontal `draw` bands."""
        assert color in LEGAL_COLORS
        # Keep strokes cleanly inset inside [x, x+w] x [y, y+h] with round caps
        band_w = min(w, h) * 0.55
        inset_x = min(w * 0.45, band_w * 0.5)
        inset_y = min(h * 0.45, band_w * 0.5)
        # Fill interior with 2-3 horizontal passes depending on aspect ratio
        rows = max(2, int(math.ceil((h - band_w) / max(0.8, band_w * 0.65))) + 1)
        for r in range(rows):
            t = r / max(1, rows - 1) if rows > 1 else 0.5
            yy = (y + inset_y) + t * max(0.0, h - 2.0 * inset_y)
            self.line(x + inset_x, yy, x + w - inset_x, yy, stroke=color, width=band_w)
        # Crisp squared perimeter so corners are sharp rather than round-capped
        self.poly_sharp([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], closed=True,
                        stroke=color if border is None else border, width=border_w)

    def solid_bar(self, x1, x2, cy, thickness, color):
        """Single saturated horizontal bar stroke (great for document headers / screen bands)."""
        inset = thickness * 0.5
        if x2 - x1 <= thickness:
            mx = (x1 + x2) * 0.5
            self.line(mx - 0.1, cy, mx + 0.1, cy, stroke=color, width=thickness)
        else:
            self.line(x1 + inset, cy, x2 - inset, cy, stroke=color, width=thickness)

    def ellipse(self, cx, cy, rx, ry=None, stroke=None, fill=None, width=1.5):
        if ry is None:
            ry = rx
        assert stroke in LEGAL_COLORS and fill in LEGAL_COLORS
        el = {
            "id": self._next_id(),
            "type": "ellipse",
            "x": self._r(self.ox + (cx - rx) * self.s),
            "y": self._r(self.oy + (cy - ry) * self.s),
            "w": max(1.0, self._r(2 * rx * self.s)),
            "h": max(1.0, self._r(2 * ry * self.s)),
            "z": self._next_z(),
            "width": self._r(max(0.8, width * self.s)),
        }
        if stroke is not None:
            el["stroke"] = stroke
        if fill is not None:
            el["fill"] = fill
        self.els.append(el)
        return el

    def solid_dot(self, cx, cy, r, color):
        """100%-saturated filled disc using a zero-length round-capped `draw` stroke (radius r -> width 2r)."""
        self.line(cx - 0.05, cy, cx + 0.05, cy, stroke=color, width=r * 2.0)

    def line(self, x1, y1, x2, y2, stroke=None, width=1.6, dashed=False):
        return self.draw([(x1, y1), (x2, y2)], stroke=stroke, width=width, dashed=dashed)

    def poly_sharp(self, pts, closed=False, stroke=None, width=1.6, dashed=False):
        """Emit crisp sharp-cornered polyline using exact 2-point draw segments."""
        n = len(pts)
        for i in range(n - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], stroke=stroke, width=width, dashed=dashed)
        if closed and n >= 3:
            self.line(pts[-1][0], pts[-1][1], pts[0][0], pts[0][1], stroke=stroke, width=width, dashed=dashed)

    def draw(self, pts, stroke=None, width=1.6, dashed=False, closed_smooth=False):
        """Emit a Tira `draw` element. 2 pts -> straight line; 3+ pts -> smooth Q-spline."""
        assert stroke in LEGAL_COLORS
        pts = list(pts)
        if closed_smooth and len(pts) >= 3:
            mid = ((pts[-1][0] + pts[0][0]) / 2.0, (pts[-1][1] + pts[0][1]) / 2.0)
            pts = [mid] + pts + [mid]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        rel = []
        for px, py in pts:
            rel.append(self._r((px - min_x) * self.s))
            rel.append(self._r((py - min_y) * self.s))
        el = {
            "id": self._next_id(),
            "type": "draw",
            "x": self._r(self.ox + min_x * self.s),
            "y": self._r(self.oy + min_y * self.s),
            "w": max(1.0, self._r((max_x - min_x) * self.s)),
            "h": max(1.0, self._r((max_y - min_y) * self.s)),
            "z": self._next_z(),
            "points": rel,
            "width": self._r(max(0.8, width * self.s)),
        }
        if stroke is not None:
            el["stroke"] = stroke
        if dashed:
            el["dashed"] = True
        self.els.append(el)
        return el

    def arc(self, cx, cy, rx, ry, a0_deg, a1_deg, steps=10, stroke=None, width=1.6):
        pts = []
        for i in range(steps + 1):
            ang = math.radians(a0_deg + (a1_deg - a0_deg) * (i / steps))
            pts.append((cx + rx * math.cos(ang), cy + ry * math.sin(ang)))
        return self.draw(pts, stroke=stroke, width=width)


# =============================================================================
# CRISP VECTOR LETTER HELPERS (font-independent, razor-sharp at every zoom)
# =============================================================================
def _draw_letter_P(c: IconCanvas, x, y, w, h, stroke, width=1.6):
    c.line(x, y, x, y + h, stroke=stroke, width=width)
    c.draw([(x, y), (x + w * 0.92, y), (x + w, y + h * 0.27), (x + w * 0.92, y + h * 0.54), (x, y + h * 0.54)],
           stroke=stroke, width=width)


def _draw_letter_D(c: IconCanvas, x, y, w, h, stroke, width=1.6):
    c.line(x, y, x, y + h, stroke=stroke, width=width)
    c.draw([(x, y), (x + w * 0.85, y), (x + w, y + h * 0.5), (x + w * 0.85, y + h), (x, y + h)],
           stroke=stroke, width=width)


def _draw_letter_F(c: IconCanvas, x, y, w, h, stroke, width=1.6):
    c.line(x, y, x, y + h, stroke=stroke, width=width)
    c.line(x, y, x + w, y, stroke=stroke, width=width)
    c.line(x, y + h * 0.5, x + w * 0.82, y + h * 0.5, stroke=stroke, width=width)


def _draw_letter_W(c: IconCanvas, x, y, w, h, stroke, width=1.9):
    c.poly_sharp([
        (x, y),
        (x + w * 0.24, y + h),
        (x + w * 0.50, y + h * 0.34),
        (x + w * 0.76, y + h),
        (x + w, y),
    ], stroke=stroke, width=width)


def _draw_letter_X(c: IconCanvas, x, y, w, h, stroke, width=2.0):
    c.line(x, y, x + w, y + h, stroke=stroke, width=width)
    c.line(x + w, y, x, y + h, stroke=stroke, width=width)


def _draw_letter_A(c: IconCanvas, x, y, w, h, stroke, width=1.6):
    c.line(x, y + h, x + w * 0.5, y, stroke=stroke, width=width)
    c.line(x + w * 0.5, y, x + w, y + h, stroke=stroke, width=width)
    c.line(x + w * 0.22, y + h * 0.68, x + w * 0.78, y + h * 0.68, stroke=stroke, width=width)


def _draw_letter_R(c: IconCanvas, x, y, w, h, stroke, width=1.8):
    c.line(x, y, x, y + h, stroke=stroke, width=width)
    c.draw([(x, y), (x + w * 0.92, y), (x + w, y + h * 0.26), (x + w * 0.92, y + h * 0.52), (x, y + h * 0.52)],
           stroke=stroke, width=width)
    c.line(x + w * 0.52, y + h * 0.52, x + w, y + h, stroke=stroke, width=width)
    # Subtle serif foot marks (classic Rust R character)
    c.line(x - w * 0.14, y + h, x + w * 0.24, y + h, stroke=stroke, width=width * 0.8)
    c.line(x + w * 0.78, y + h, x + w * 1.14, y + h, stroke=stroke, width=width * 0.8)


# =============================================================================
# V6 FULL-COLOR HIGH-FIDELITY ICONS (24x24 canonical grid)
# =============================================================================

def _ic_vowkey_mark(c: IconCanvas, color=None):
    """Official Vowkey mark faithful to `vowkey-mark-ink.svg` (bold #1e1e1e + vivid #0090ff)."""
    # Open-top rounded card silhouette
    c.draw([
        (14.4, 7.2), (20.2, 7.2), (22.0, 7.8), (22.2, 10.0),
        (22.2, 17.2), (22.0, 19.4), (20.0, 20.0),
        (4.0, 20.0), (2.0, 19.4), (1.8, 17.2),
        (1.8, 10.0), (2.0, 7.8), (3.8, 7.2),
    ], stroke=None, width=2.0)
    # Solid vivid Vowkey-blue top-left pill badge
    c.solid_rect(4.6, 3.6, 8.8, 5.4, color="blue", border="blue", border_w=1.5)
    # Subtle pale-blue center bar inside the pill (matches white bar in vowkey-mark-ink.svg)
    c.rect(6.2, 5.7, 5.6, 1.3, stroke="blue", fill="blue", width=0.5)
    # Three solid bold ink dots
    for cx in (6.4, 10.0, 13.6):
        c.solid_dot(cx, 14.0, 1.35, color=None)
    # Signature bold Vowkey-blue vertical caret bar on right
    c.line(17.8, 10.6, 17.8, 17.2, stroke="blue", width=2.5)


def _ic_claude(c: IconCanvas, color=None):
    """Real vivid orange Claude 12-ray starburst sampled from `claude.svg`."""
    col = color or "orange"
    cx, cy = 12.0, 12.0
    rays = [
        (0, 10.2), (28, 9.2), (56, 9.8), (84, 10.3),
        (114, 9.3), (144, 10.0), (174, 9.6), (204, 9.2),
        (234, 10.1), (266, 9.8), (298, 9.4), (330, 9.6),
    ]
    for deg, r_out in rays:
        rad = math.radians(deg)
        c.line(
            cx + 1.8 * math.cos(rad), cy + 1.8 * math.sin(rad),
            cx + r_out * math.cos(rad), cy + r_out * math.sin(rad),
            stroke=col, width=1.95,
        )
    c.solid_dot(cx, cy, 2.7, color=col)


def _ic_codex(c: IconCanvas, color=None):
    """True OpenAI / Codex 6-petal interwoven hexagonal blossom knot (from `chatgpt.svg`)."""
    col = color  # crisp rich #1e1e1e ink
    cx, cy = 12.0, 12.0
    r_hex = 3.5
    # 6 symmetric loop petals rotated every 60 degrees around a crisp hollow center hexagon
    for i in range(6):
        a = math.radians(i * 60.0 - 90.0)
        a_next = math.radians((i + 1) * 60.0 - 90.0)
        vx, vy = cx + r_hex * math.cos(a), cy + r_hex * math.sin(a)
        nx, ny = cx + r_hex * math.cos(a_next), cy + r_hex * math.sin(a_next)
        dx, dy = nx - vx, ny - vy
        dlen = math.hypot(dx, dy)
        ux, uy = dx / dlen, dy / dlen
        px, py = uy, -ux
        # Straight spoke along hex edge out to smooth rounded outer petal arch
        p_mid = (vx + ux * 5.6, vy + uy * 5.6)
        lobe_top = (vx + ux * 7.6 + px * 2.0, vy + uy * 7.6 + py * 2.0)
        lobe_far = (vx + ux * 5.4 + px * 5.2, vy + uy * 5.4 + py * 5.2)
        lobe_back = (vx + ux * 1.4 + px * 5.5, vy + uy * 1.4 + py * 5.5)
        lobe_join = (vx - ux * 1.5 + px * 3.7, vy - uy * 1.5 + py * 3.7)
        c.line(vx, vy, p_mid[0], p_mid[1], stroke=col, width=1.45)
        c.draw([p_mid, lobe_top, lobe_far, lobe_back, lobe_join], stroke=col, width=1.45)


def _ic_gemini(c: IconCanvas, color=None):
    """Vivid filled blue + purple Gemini 4-point concave sparkle star."""
    col = color or "blue"
    # Solid blue body layered smoothly inside the 4-point concave star
    c.solid_dot(12.0, 12.0, 3.0, color=col)
    for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
        c.line(12.0, 12.0, 12.0 + dx * 8.6, 12.0 + dy * 8.6, stroke=col, width=2.4)
        c.line(12.0, 12.0, 12.0 + dx * 5.0, 12.0 + dy * 5.0, stroke=col, width=4.0)
    # Crisp concave 4-point outer silhouette
    c.draw([(12.0, 1.8), (12.8, 11.2), (22.2, 12.0)], stroke=col, width=1.8)
    c.draw([(22.2, 12.0), (12.8, 12.8), (12.0, 22.2)], stroke=col, width=1.8)
    c.draw([(12.0, 22.2), (11.2, 12.8), (1.8, 12.0)], stroke=col, width=1.8)
    c.draw([(1.8, 12.0), (11.2, 11.2), (12.0, 1.8)], stroke=col, width=1.8)
    # Subtle Gemini purple core gleam (matches Gemini blue-to-violet gradient)
    c.line(12.0, 9.0, 12.0, 15.0, stroke="purple", width=1.6)
    c.line(9.0, 12.0, 15.0, 12.0, stroke="purple", width=1.6)


def _ic_browser(c: IconCanvas, color=None):
    """Real 4-color Google Chrome logo (vivid red, yellow, green sectors + royal blue core!)."""
    cx, cy = 12.0, 12.0
    r_ring = 7.4
    ring_w = 4.3
    # 1. Top sector: vivid RED (210 deg -> 330 deg) + top tangent arm
    c.arc(cx, cy, r_ring, r_ring, 212, 332, steps=12, stroke="red", width=ring_w)
    c.line(cx + 0.5, cy - 4.4, cx + 6.4, cy - 4.4, stroke="red", width=2.6)
    # 2. Lower-right sector: vivid YELLOW (330 deg -> 90 deg) + right-down tangent arm
    c.arc(cx, cy, r_ring, r_ring, 332, 452, steps=12, stroke="yellow", width=ring_w)
    c.line(cx + 3.8, cy + 2.0, cx + 0.6, cy + 7.2, stroke="yellow", width=2.6)
    # 3. Lower-left sector: vivid GREEN (90 deg -> 210 deg) + left-up tangent arm
    c.arc(cx, cy, r_ring, r_ring, 92, 212, steps=12, stroke="green", width=ring_w)
    c.line(cx - 4.0, cy + 1.8, cx - 7.0, cy - 3.6, stroke="green", width=2.6)
    # 4. Crisp pale separation halo + solid vivid royal BLUE center dot
    c.ellipse(cx, cy, 4.8, 4.8, stroke="blue", fill="blue", width=0.5)
    c.solid_dot(cx, cy, 3.6, color="blue")


def _ic_apple(c: IconCanvas, color=None):
    """True SOLID rich #1e1e1e bitten Apple silhouette + tilted leaf (zero internal gaps)."""
    col = color  # rich black #1e1e1e
    # Solid curved leaf curving cleanly up-right
    c.draw([(12.2, 6.2), (13.2, 3.3), (16.0, 2.2)], stroke=col, width=2.4)
    c.draw([(15.6, 2.6), (14.4, 4.9), (12.2, 6.0)], stroke=col, width=1.8)
    # Seamless solid filled body lobes (carefully shaped to keep the right-side bite crisp!)
    c.draw([(8.8, 9.0), (7.0, 13.8), (8.8, 19.0)], stroke=col, width=5.4)
    c.line(11.8, 9.4, 11.8, 18.2, stroke=col, width=5.4)
    c.draw([(13.6, 8.8), (16.2, 8.6), (17.0, 9.4)], stroke=col, width=3.6)
    c.draw([(14.0, 16.0), (16.6, 16.4), (15.4, 19.2)], stroke=col, width=4.4)
    # Crisp outer bitten-apple perimeter contour for razor-clean silhouette
    body = [
        (12.0, 7.5),   # top dimple
        (15.8, 6.4),   # top right crown
        (19.0, 8.4),   # upper right shoulder
        (15.6, 11.0),  # crisp bite upper curve
        (15.5, 13.8),  # crisp bite lower curve
        (19.4, 15.8),  # lower right hip
        (17.6, 20.4),  # bottom right lobe
        (14.6, 21.6),  # bottom right base
        (12.0, 20.2),  # bottom dimple
        (9.4, 21.6),   # bottom left base
        (6.0, 19.8),   # bottom left lobe
        (4.4, 14.2),   # mid left cheek
        (5.2, 8.8),    # upper left shoulder
        (8.4, 6.4),    # top left crown
    ]
    c.draw(body, stroke=col, width=1.7, closed_smooth=True)


def _ic_android(c: IconCanvas, color=None):
    """True SOLID vivid #30a46c emerald Android Bugdroid dome + antennae + high-contrast eyes."""
    col = color or "green"
    # Bold outward antennae
    c.line(8.2, 8.4, 5.4, 4.0, stroke=col, width=2.0)
    c.line(15.8, 8.4, 18.6, 4.0, stroke=col, width=2.0)
    # Solid saturated green semicircular head fill (layered arcs + solid lower band)
    c.arc(12.0, 17.6, 7.6, 8.4, 184, 356, steps=12, stroke=col, width=3.0)
    c.arc(12.0, 17.6, 5.0, 5.8, 184, 356, steps=10, stroke=col, width=3.4)
    c.arc(12.0, 17.6, 2.4, 3.0, 180, 360, steps=8, stroke=col, width=3.4)
    c.solid_bar(3.6, 20.4, 16.6, 2.6, col)
    # Crisp outer dome + flat chin
    c.arc(12.0, 18.0, 8.8, 9.4, 180, 360, steps=12, stroke=col, width=1.6)
    c.line(3.2, 18.0, 20.8, 18.0, stroke=col, width=1.8)
    # Two pale-mint (almost white #d1ebdf) eyes contrasting brightly on deep emerald green!
    c.ellipse(8.4, 13.6, 1.35, 1.35, stroke="green", fill="green", width=0.5)
    c.ellipse(15.6, 13.6, 1.35, 1.35, stroke="green", fill="green", width=0.5)


def _ic_windows(c: IconCanvas, color=None):
    """True 4 SOLID vivid #0090ff blue Windows panes with crisp clean cross gap."""
    col = color or "blue"
    c.solid_rect(2.6, 2.6, 8.2, 8.2, color=col, border=col, border_w=1.2)
    c.solid_rect(13.2, 2.6, 8.2, 8.2, color=col, border=col, border_w=1.2)
    c.solid_rect(2.6, 13.2, 8.2, 8.2, color=col, border=col, border_w=1.2)
    c.solid_rect(13.2, 13.2, 8.2, 8.2, color=col, border=col, border_w=1.2)


def _ic_rust(c: IconCanvas, color=None):
    """Toothed dark #1e1e1e Rust gear + vivid #f76b15 rust ring + bold serif `R`."""
    cx, cy = 12.0, 12.0
    # 12 chunky dark gear teeth around outer perimeter
    for i in range(12):
        ang = math.radians(i * 30.0)
        c.line(
            cx + 8.0 * math.cos(ang), cy + 8.0 * math.sin(ang),
            cx + 10.8 * math.cos(ang), cy + 10.8 * math.sin(ang),
            stroke=None, width=2.2,
        )
    # Vivid rust-orange inner ring + dark crisp outer cog rim
    c.ellipse(cx, cy, 8.3, 8.3, stroke="orange", fill="orange", width=2.5)
    c.ellipse(cx, cy, 8.8, 8.8, stroke=None, fill=None, width=1.4)
    # Bold dark serif R centered cleanly inside
    _draw_letter_R(c, 9.4, 8.4, 5.4, 7.2, stroke=None, width=1.85)


def _ic_wasm(c: IconCanvas, color=None):
    """Rich vivid #8e4ec6 purple notched WebAssembly square + bold `WA`."""
    col = color or "purple"
    # Saturated purple body + subtle purple fill, open top-center U-notch
    c.rect(3.0, 4.2, 18.0, 16.4, stroke=col, fill=col, width=0.6)
    c.poly_sharp([
        (8.6, 3.2), (2.8, 3.2), (2.8, 20.8), (21.2, 20.8), (21.2, 3.2), (15.4, 3.2)
    ], stroke=col, width=2.1)
    c.arc(12.0, 3.2, 3.4, 3.4, 0, 180, steps=10, stroke=col, width=2.1)
    # Bold crisp WA
    _draw_letter_W(c, 5.4, 11.4, 6.6, 6.8, stroke=col, width=1.85)
    _draw_letter_A(c, 13.6, 11.4, 5.0, 6.8, stroke=col, width=1.85)


def _draw_folded_doc_base(c: IconCanvas, accent: str):
    """Folded-corner document silhouette with clean diagonal dog-ear and saturated header bar."""
    # Soft tinted body BELOW the top-right dog-ear fold so zero tint spills past the diagonal fold!
    c.rect(3.2, 7.4, 17.4, 14.4, stroke=accent, fill=accent, width=0.4)
    # Saturated 100%-color header ribbon across top-left tab (stops flush at dog-ear crease)
    c.solid_rect(3.2, 2.2, 12.0, 5.2, color=accent, border=accent, border_w=1.0)
    # Folded document perimeter (top-right dog-ear corner from (15.4, 2.0) to (20.8, 7.4))
    c.poly_sharp([
        (3.0, 2.0), (15.4, 2.0), (20.8, 7.4), (20.8, 22.0), (3.0, 22.0)
    ], closed=True, stroke=accent, width=1.7)
    # Dog-ear fold crease
    c.poly_sharp([(15.4, 2.0), (15.4, 7.4), (20.8, 7.4)], stroke=accent, width=1.5)


def _ic_file_pdf(c: IconCanvas, color=None):
    """Vivid folded crimson PDF document icon (modeled after Vowkey demo)."""
    col = color or "red"
    _draw_folded_doc_base(c, col)
    _draw_letter_P(c, 4.8, 11.2, 3.6, 7.4, stroke=col, width=1.65)
    _draw_letter_D(c, 10.2, 11.2, 3.8, 7.4, stroke=col, width=1.65)
    _draw_letter_F(c, 15.6, 11.2, 3.4, 7.4, stroke=col, width=1.65)


def _ic_file_docx(c: IconCanvas, color=None):
    """Vivid folded royal blue Word (`W`) document icon."""
    col = color or "blue"
    _draw_folded_doc_base(c, col)
    _draw_letter_W(c, 6.2, 11.0, 11.6, 8.2, stroke=col, width=2.0)


def _ic_file_xlsx(c: IconCanvas, color=None):
    """Vivid folded emerald Excel (`X`) spreadsheet icon."""
    col = color or "green"
    _draw_folded_doc_base(c, col)
    _draw_letter_X(c, 7.8, 10.8, 8.4, 8.4, stroke=col, width=2.2)


def _ic_file_photo(c: IconCanvas, color=None):
    """Full 3-color realistic landscape photo (blue sky + vivid green twin mountains + golden sun)."""
    # Blue sky wash inside crisp dark frame
    c.rect(2.0, 3.0, 20.0, 18.0, stroke="blue", fill="blue", width=0.5)
    # Vivid golden sun in top-right sky
    c.solid_dot(16.6, 7.8, 2.2, color="yellow")
    # Solid vivid green twin mountain peaks (layered thick green strokes!)
    c.draw([(4.2, 19.2), (8.6, 12.6), (13.4, 19.2)], stroke="green", width=3.4)
    c.draw([(11.6, 19.2), (16.0, 14.0), (20.0, 19.2)], stroke="green", width=3.4)
    c.solid_bar(3.4, 20.6, 19.0, 2.8, "green")
    # Crisp dark photo frame perimeter
    c.box_crisp(2.0, 3.0, 20.0, 18.0, stroke=None, fill=None, width=1.7)


def _ic_passport(c: IconCanvas, color=None):
    """Realistic vivid blue ID/Passport card + golden chip + dark portrait & detail lines."""
    # Soft blue card body + vivid blue header band
    c.rect(1.8, 4.0, 20.4, 16.0, stroke="blue", fill="blue", width=1.7)
    c.solid_bar(2.4, 21.6, 6.0, 2.8, "blue")
    # Gold EMV chip/seal on top-right
    c.solid_rect(16.4, 9.2, 3.8, 3.0, color="yellow", border="yellow", border_w=1.0)
    # Dark portrait silhouette on left
    c.solid_dot(6.8, 11.4, 1.8, color=None)
    c.arc(6.8, 17.4, 3.0, 2.8, 195, 345, steps=8, stroke=None, width=1.8)
    # Crisp dark identity lines
    c.line(11.4, 14.4, 19.8, 14.4, stroke=None, width=1.5)
    c.line(11.4, 17.2, 17.6, 17.2, stroke=None, width=1.5)


def _ic_desktop(c: IconCanvas, color=None):
    """Realistic dark-bezel monitor + razor-sharp rectangular vivid blue screen + stand."""
    c.solid_rect(3.2, 4.2, 17.6, 10.8, color="blue", border="blue", border_w=1.0)
    # Crisp dark hardware bezel & stand
    c.box_crisp(2.2, 3.2, 19.6, 12.8, stroke=None, fill=None, width=1.9)
    c.line(12.0, 16.0, 12.0, 20.2, stroke=None, width=2.2)
    c.line(7.0, 20.6, 17.0, 20.6, stroke=None, width=2.1)


def _ic_laptop(c: IconCanvas, color=None):
    """Realistic dark-bezel MacBook + razor-sharp rectangular vivid blue screen + deck base."""
    c.solid_rect(5.0, 5.2, 14.0, 9.2, color="blue", border="blue", border_w=1.0)
    c.box_crisp(4.0, 4.2, 16.0, 11.2, stroke=None, fill=None, width=1.85)
    c.poly_sharp([(1.6, 19.4), (4.0, 15.4), (20.0, 15.4), (22.4, 19.4)], closed=True, stroke=None, width=1.8)
    c.line(9.6, 17.6, 14.4, 17.6, stroke=None, width=1.5)


def _ic_phone(c: IconCanvas, color=None):
    """Realistic dark-bezel smartphone + razor-sharp rectangular vivid blue screen."""
    c.solid_rect(6.8, 5.4, 10.4, 12.8, color="blue", border="blue", border_w=1.0)
    c.box_crisp(5.6, 2.2, 12.8, 19.6, stroke=None, fill=None, width=1.9)
    c.line(9.6, 4.0, 14.4, 4.0, stroke=None, width=1.4)
    c.line(9.6, 20.0, 14.4, 20.0, stroke=None, width=1.6)


def _ic_padlock(c: IconCanvas, color=None):
    """Realistic SOLID vivid gold padlock body + dark steel shackle + dark keyhole."""
    # Dark steel shackle
    c.line(7.4, 10.6, 7.4, 7.6, stroke=None, width=2.1)
    c.arc(12.0, 7.6, 4.6, 4.6, 180, 360, steps=10, stroke=None, width=2.1)
    c.line(16.6, 7.6, 16.6, 10.6, stroke=None, width=2.1)
    # Solid vivid gold padlock body
    c.solid_rect(4.2, 10.4, 15.6, 11.2, color="yellow", border="orange", border_w=1.5)
    # Dark keyhole
    c.solid_dot(12.0, 14.8, 1.5, color=None)
    c.line(12.0, 15.6, 12.0, 18.6, stroke=None, width=1.9)


def _ic_key(c: IconCanvas, color=None):
    """Bold vivid gold key with solid bow + chunky teeth."""
    # Gold bow ring (vivid yellow outer + soft warm center + crisp orange accent rim)
    c.ellipse(7.2, 12.0, 4.6, 4.6, stroke="yellow", fill="yellow", width=2.6)
    c.ellipse(7.2, 12.0, 4.8, 4.8, stroke="orange", fill=None, width=1.2)
    # Bold gold shaft & teeth
    c.line(11.8, 12.0, 21.8, 12.0, stroke="yellow", width=2.6)
    c.line(16.8, 12.0, 16.8, 16.6, stroke="yellow", width=2.3)
    c.line(20.4, 12.0, 20.4, 15.6, stroke="yellow", width=2.3)
    # Crisp subtle top specular edge
    c.line(12.0, 11.2, 21.6, 11.2, stroke="orange", width=1.0)


def _ic_shield(c: IconCanvas, color=None):
    """Crisp vivid purple security shield + high-contrast emerald green checkmark."""
    col = color or "purple"
    # Bold crisp outer shield contour + inner subtle bevel (high contrast for green checkmark!)
    c.line(4.2, 5.2, 12.0, 2.6, stroke=col, width=2.4)
    c.line(12.0, 2.6, 19.8, 5.2, stroke=col, width=2.4)
    c.draw([(4.2, 5.2), (4.2, 14.2), (12.0, 21.6)], stroke=col, width=2.4)
    c.draw([(19.8, 5.2), (19.8, 14.2), (12.0, 21.6)], stroke=col, width=2.4)
    # High-contrast bold emerald checkmark
    c.poly_sharp([(8.0, 12.2), (11.0, 15.4), (16.4, 9.2)], stroke="green", width=2.6)


def _ic_blocked_shield(c: IconCanvas, color=None):
    """Crisp vivid crimson/orange solid shield + bold dark X (solid, never dashed)."""
    c.line(4.2, 5.2, 12.0, 2.6, stroke="red", width=2.4)
    c.line(12.0, 2.6, 19.8, 5.2, stroke="red", width=2.4)
    c.draw([(4.2, 5.2), (4.2, 14.2), (12.0, 21.6)], stroke="red", width=2.4)
    c.draw([(19.8, 5.2), (19.8, 14.2), (12.0, 21.6)], stroke="red", width=2.4)
    # Bold dark X
    c.line(8.6, 9.2, 15.4, 15.8, stroke=None, width=2.4)
    c.line(15.4, 9.2, 8.6, 15.8, stroke=None, width=2.4)


def _ic_warning(c: IconCanvas, color=None):
    """Seamless solid vivid gold hazard triangle (slope-aligned fill, zero stair-steps) + dark `!`."""
    # Slope-aligned gold interior fills (parallel to triangle edges!)
    c.line(12.0, 6.2, 5.2, 18.6, stroke="yellow", width=3.6)
    c.line(12.0, 6.2, 18.8, 18.6, stroke="yellow", width=3.6)
    c.line(12.0, 8.6, 12.0, 18.4, stroke="yellow", width=5.6)
    c.solid_bar(4.6, 19.4, 18.6, 3.2, "yellow")
    # Crisp orange hazard triangle outline
    c.poly_sharp([(12.0, 2.8), (21.6, 20.2), (2.4, 20.2)], closed=True, stroke="orange", width=2.0)
    # High-contrast dark exclamation mark
    c.line(12.0, 9.2, 12.0, 14.4, stroke=None, width=2.2)
    c.solid_dot(12.0, 17.5, 1.15, color=None)


def _ic_sqlite(c: IconCanvas, color=None):
    """Rich 3D vivid royal-blue SQLite / database cylinder with smooth bottom fill."""
    col = color or "blue"
    c.solid_bar(4.6, 19.4, 9.2, 4.4, col)
    c.solid_bar(4.6, 19.4, 15.0, 4.4, col)
    c.arc(12.0, 17.6, 6.8, 2.2, 0, 180, steps=10, stroke=col, width=3.4)
    c.ellipse(12.0, 5.6, 8.2, 3.0, stroke=col, fill=col, width=1.8)
    c.line(3.8, 5.6, 3.8, 18.4, stroke=None, width=1.5)
    c.line(20.2, 5.6, 20.2, 18.4, stroke=None, width=1.5)
    c.arc(12.0, 12.0, 8.2, 3.0, 0, 180, steps=10, stroke=None, width=1.4)
    c.arc(12.0, 18.4, 8.2, 3.0, 0, 180, steps=10, stroke=None, width=1.6)


def _ic_cloud(c: IconCanvas, color=None):
    """Clean, solid, plump realistic sky-blue (or crimson when color='red') multi-puff cloud."""
    col = color or "blue"
    c.solid_dot(6.4, 14.8, 3.2, color=col)
    c.solid_dot(11.0, 11.4, 4.5, color=col)
    c.solid_dot(17.0, 14.4, 3.8, color=col)
    c.solid_bar(5.8, 17.4, 16.0, 4.6, col)
    c.line(6.0, 18.4, 17.4, 18.4, stroke=col, width=1.7)
    c.arc(6.0, 15.0, 3.4, 3.4, 90, 275, steps=8, stroke=col, width=1.7)
    c.arc(10.8, 11.2, 4.6, 4.6, 185, 345, steps=10, stroke=col, width=1.7)
    c.arc(17.4, 14.4, 4.0, 4.0, 260, 450, steps=10, stroke=col, width=1.7)


def _ic_server(c: IconCanvas, color=None):
    """Realistic dark #1e1e1e 2U server rack + vivid green & blue status bars (zero dots)."""
    # Top 1U dark chassis + bright status bars
    c.solid_rect(2.4, 3.0, 19.2, 7.6, color=None, border=None, border_w=1.4)
    c.line(5.2, 6.8, 11.6, 6.8, stroke="blue", width=1.9)
    c.line(15.4, 6.8, 18.8, 6.8, stroke="green", width=2.2)
    # Bottom 1U dark chassis + bright status bars
    c.solid_rect(2.4, 13.4, 19.2, 7.6, color=None, border=None, border_w=1.4)
    c.line(5.2, 17.2, 11.6, 17.2, stroke="blue", width=1.9)
    c.line(15.4, 17.2, 18.8, 17.2, stroke="green", width=2.2)


def _ic_cli(c: IconCanvas, color=None):
    """Realistic dark terminal screen + vivid emerald green `>_` prompt."""
    c.solid_rect(2.0, 3.4, 20.0, 17.2, color=None, border=None, border_w=1.6)
    c.line(6.2, 8.6, 10.4, 12.0, stroke="green", width=2.1)
    c.line(10.4, 12.0, 6.2, 15.4, stroke="green", width=2.1)
    c.line(12.2, 15.4, 17.6, 15.4, stroke="green", width=2.1)


def _ic_mcp(c: IconCanvas, color=None):
    """Vivid purple MCP plug & socket bridge with dark metal prongs."""
    col = color or "purple"
    # Dark steel prongs
    c.line(2.4, 9.2, 7.2, 9.2, stroke=None, width=2.0)
    c.line(2.4, 14.8, 7.2, 14.8, stroke=None, width=2.0)
    # Solid vivid purple plug housing
    c.solid_rect(7.2, 6.6, 6.6, 10.8, color=col, border=col, border_w=1.4)
    # Cable + solid endpoint node
    c.line(13.8, 12.0, 17.8, 12.0, stroke=col, width=2.1)
    c.solid_dot(19.8, 12.0, 2.4, color=col)


def _ic_ocr_scan(c: IconCanvas, color=None):
    """Vivid emerald 4-corner OCR viewfinder brackets + blue laser scan beam + dark text lines."""
    col = color or "green"
    c.poly_sharp([(3.0, 8.2), (3.0, 3.0), (8.2, 3.0)], stroke=col, width=2.2)
    c.poly_sharp([(15.8, 3.0), (21.0, 3.0), (21.0, 8.2)], stroke=col, width=2.2)
    c.poly_sharp([(21.0, 15.8), (21.0, 21.0), (15.8, 21.0)], stroke=col, width=2.2)
    c.poly_sharp([(8.2, 21.0), (3.0, 21.0), (3.0, 15.8)], stroke=col, width=2.2)
    # Dark text lines being scanned
    c.line(7.2, 8.4, 15.0, 8.4, stroke=None, width=1.6)
    c.line(7.2, 15.6, 16.8, 15.6, stroke=None, width=1.6)
    # Vivid blue laser scan line across middle
    c.line(4.6, 12.0, 19.4, 12.0, stroke="blue", width=2.2)


def _ic_autofill(c: IconCanvas, color=None):
    """Vivid blue form box + dark typed lines + blue Vowkey caret + bold green checkmark."""
    c.box_crisp(1.8, 4.8, 20.4, 14.4, stroke="blue", fill="green", width=1.9)
    c.line(4.8, 10.0, 11.2, 10.0, stroke=None, width=1.8)
    c.line(4.8, 13.8, 9.6, 13.8, stroke=None, width=1.7)
    # Bold Vowkey blue caret
    c.line(13.8, 8.0, 13.8, 15.8, stroke="blue", width=2.3)
    # Bold emerald checkmark
    c.poly_sharp([(16.2, 12.2), (17.8, 14.0), (20.4, 9.8)], stroke="green", width=2.1)


def _ic_cmd_key(c: IconCanvas, color=None):
    """Crisp dark keycap with vivid `⌘` Command clover inside."""
    c.box_crisp(2.0, 2.0, 20.0, 20.0, stroke=None, fill="blue", width=1.7)
    # Centered Command clover (inset nicely inside keycap)
    c.poly_sharp([(9.4, 9.4), (14.6, 9.4), (14.6, 14.6), (9.4, 14.6)], closed=True, stroke=None, width=1.8)
    c.arc(7.1, 7.1, 2.3, 2.3, 90, 360, steps=10, stroke=None, width=1.8)
    c.arc(16.9, 7.1, 2.3, 2.3, 180, 450, steps=10, stroke=None, width=1.8)
    c.arc(16.9, 16.9, 2.3, 2.3, 270, 540, steps=10, stroke=None, width=1.8)
    c.arc(7.1, 16.9, 2.3, 2.3, 0, 270, steps=10, stroke=None, width=1.8)


def _ic_user_stickman(c: IconCanvas, color=None):
    """Bold expressive #1e1e1e human figure (solid head + torso + arms + legs)."""
    col = color
    c.solid_dot(12.0, 5.2, 3.0, color=col)
    c.line(12.0, 8.4, 12.0, 15.4, stroke=col, width=2.2)
    c.line(6.2, 11.8, 12.0, 9.8, stroke=col, width=2.1)
    c.line(12.0, 9.8, 17.8, 11.8, stroke=col, width=2.1)
    c.line(12.0, 15.4, 7.2, 21.8, stroke=col, width=2.1)
    c.line(12.0, 15.4, 16.8, 21.8, stroke=col, width=2.1)


# =============================================================================
# COMPOSITE HORIZONTAL STRIPS (never overlapping — bold & side-by-side!)
# =============================================================================
def _sub(parent: IconCanvas, fn, dx: float, dy: float, sub_scale: float = 1.0, color=None):
    sub = IconCanvas(
        parent.ox + dx * parent.s,
        parent.oy + dy * parent.s,
        parent.s * sub_scale,
        parent.z,
        f"{parent.prefix}_s{parent.idx}",
    )
    fn(sub, color)
    parent.els.extend(sub.els)
    parent.z = sub.z
    parent.idx += len(sub.els) + 1


def _ic_ai_trio(c: IconCanvas, color=None):
    """Side-by-side strip: vivid orange Claude starburst + dark OpenAI/Codex knot + blue/purple Gemini star."""
    _sub(c, _ic_claude, 0.0, 0.0, 1.0, "orange")
    _sub(c, _ic_codex, 25.0, 0.0, 1.0, None)
    _sub(c, _ic_gemini, 50.0, 0.0, 1.0, "blue")


def _ic_doc_trio(c: IconCanvas, color=None):
    """Side-by-side strip: vivid folded PDF + Word (W) + Excel (X) documents."""
    _sub(c, _ic_file_pdf, 0.0, 0.0, 1.0, "red")
    _sub(c, _ic_file_docx, 25.0, 0.0, 1.0, "blue")
    _sub(c, _ic_file_xlsx, 50.0, 0.0, 1.0, "green")


def _ic_office_pair(c: IconCanvas, color=None):
    """Side-by-side strip: vivid Word (W) + Excel (X)."""
    _sub(c, _ic_file_docx, 0.0, 0.0, 1.0, "blue")
    _sub(c, _ic_file_xlsx, 25.5, 0.0, 1.0, "green")


def _ic_pdf_photo_pair(c: IconCanvas, color=None):
    """Side-by-side strip: vivid PDF + 3-color Photo."""
    _sub(c, _ic_file_pdf, 0.0, 0.0, 1.0, "red")
    _sub(c, _ic_file_photo, 25.5, 0.0, 1.0, None)


def _ic_mobile_pair(c: IconCanvas, color=None):
    """Side-by-side strip: solid black Apple + solid green Android Bugdroid."""
    _sub(c, _ic_apple, 0.0, 0.0, 1.0, None)
    _sub(c, _ic_android, 25.5, 0.0, 1.0, "green")


def _ic_apps_pair(c: IconCanvas, color=None):
    """Side-by-side strip: realistic Desktop monitor + Smartphone."""
    _sub(c, _ic_desktop, 0.0, 0.0, 1.0, None)
    _sub(c, _ic_phone, 23.0, 0.0, 1.0, None)


def _ic_rust_passport_pair(c: IconCanvas, color=None):
    """Side-by-side strip: Rust gear + blue/gold Passport."""
    _sub(c, _ic_rust, 0.0, 0.0, 1.0, None)
    _sub(c, _ic_passport, 25.5, 0.0, 1.0, "blue")


def _ic_user_check(c: IconCanvas, color=None):
    """Side-by-side strip: expressive Stickman + bold emerald green checkmark."""
    _sub(c, _ic_user_stickman, 0.0, 0.0, 1.0, None)
    c.poly_sharp([(24.6, 13.0), (29.2, 18.0), (38.6, 7.2)], stroke="green", width=2.6)


# Canonical (grid_w, grid_h, builder_fn)
ICON_REGISTRY = {
    "vowkey_mark":        (24, 24, _ic_vowkey_mark),
    "user_stickman":      (24, 24, _ic_user_stickman),
    "user_check":         (42, 24, _ic_user_check),
    "claude":             (24, 24, _ic_claude),
    "codex":              (24, 24, _ic_codex),
    "gemini":             (24, 24, _ic_gemini),
    "ai_trio":            (74, 24, _ic_ai_trio),
    "file_pdf":           (24, 24, _ic_file_pdf),
    "file_docx":          (24, 24, _ic_file_docx),
    "file_xlsx":          (24, 24, _ic_file_xlsx),
    "file_photo":         (24, 24, _ic_file_photo),
    "passport":           (24, 24, _ic_passport),
    "doc_trio":           (74, 24, _ic_doc_trio),
    "office_pair":        (50, 24, _ic_office_pair),
    "pdf_photo_pair":     (50, 24, _ic_pdf_photo_pair),
    "apple":              (24, 24, _ic_apple),
    "android":            (24, 24, _ic_android),
    "windows":            (24, 24, _ic_windows),
    "mobile_pair":        (50, 24, _ic_mobile_pair),
    "apps_pair":          (47, 24, _ic_apps_pair),
    "rust":               (24, 24, _ic_rust),
    "rust_passport_pair": (50, 24, _ic_rust_passport_pair),
    "wasm":               (24, 24, _ic_wasm),
    "browser":            (24, 24, _ic_browser),
    "desktop":            (24, 24, _ic_desktop),
    "laptop":             (24, 24, _ic_laptop),
    "phone":              (24, 24, _ic_phone),
    "cli":                (24, 24, _ic_cli),
    "mcp":                (24, 24, _ic_mcp),
    "sqlite":             (24, 24, _ic_sqlite),
    "padlock":            (24, 24, _ic_padlock),
    "key":                (24, 24, _ic_key),
    "shield":             (24, 24, _ic_shield),
    "blocked_shield":     (24, 24, _ic_blocked_shield),
    "warning":            (24, 24, _ic_warning),
    "cloud":              (24, 24, _ic_cloud),
    "server":             (24, 24, _ic_server),
    "ocr_scan":           (24, 24, _ic_ocr_scan),
    "autofill":           (24, 24, _ic_autofill),
    "cmd_key":            (24, 24, _ic_cmd_key),
}

ICON_NAMES = tuple(ICON_REGISTRY.keys())


def icon_dims(name: str, h: float = 24.0) -> tuple[float, float]:
    gw, gh, _ = ICON_REGISTRY[name]
    return (round(gw * (h / gh), 2), round(h, 2))


def icon_elements(name: str, x: float, y: float, h: float = 24.0,
                  z_start: int = 1, id_prefix: str = "ic", color=None) -> list[dict]:
    gw, gh, fn = ICON_REGISTRY[name]
    scale = h / gh
    canvas = IconCanvas(x, y, scale, z_start, id_prefix)
    fn(canvas, color)
    for el in canvas.els:
        assert el["type"] in LEGAL_TYPES, f"Illegal type: {el['type']}"
        assert el.get("stroke") in LEGAL_COLORS, f"Illegal stroke: {el.get('stroke')}"
        assert el.get("fill") in LEGAL_COLORS, f"Illegal fill: {el.get('fill')}"
    return canvas.els


# =============================================================================
# V6 OVERLAPPING TOP-RIGHT CORNER BADGE API (top: 0; right: 0; translate(50%, -50%))
# =============================================================================
def corner_badge_dims(name: str, h: float = 32.0) -> tuple[float, float]:
    """Exact outer badge `(bw, bh)` for single (`~32x32`), pair (`~56x32`), or trio (`~78x32`)."""
    gw, gh, _ = ICON_REGISTRY[name]
    pad = max(4.0, round(h * 0.14, 1))
    inner_h = h - 2.0 * pad
    inner_w = inner_h * (gw / gh)
    bw = round(max(h, inner_w + 2.0 * pad), 1)
    bh = round(h, 1)
    return (bw, bh)


def corner_badge_bbox(box: dict, name: str, h: float = 32.0) -> dict:
    """Bounding box `{x, y, w, h}` centered directly on `(box.x + box.w, box.y)`."""
    bw, bh = corner_badge_dims(name, h)
    cx = box["x"] + box["w"]
    cy = box["y"]
    return {
        "x": round(cx - bw / 2.0, 2),
        "y": round(cy - bh / 2.0, 2),
        "w": bw,
        "h": bh,
    }


def place_corner_badge(box: dict, name: str, h: float = 32.0, z_start: int = 100,
                       id_prefix: str | None = None, badge_fill: str = "yellow",
                       badge_stroke=None, color=None) -> list[dict]:
    """Render an opaque corner badge + centered full-color icon on `(box.x + box.w, box.y)`.

    `badge_fill` MUST be one of the 6 opaque Tira color tokens (`"yellow"`, `"blue"`,
    `"green"`, `"orange"`, `"purple"`, `"red"`) so the underlying card corner `┐` is
    100% masked with an opaque 22%-mix backing plate.
    """
    assert badge_fill in OPAQUE_FILLS, f"badge_fill must be opaque (one of {OPAQUE_FILLS}), got {badge_fill!r}"
    assert badge_stroke in LEGAL_COLORS, f"Illegal badge_stroke: {badge_stroke!r}"
    bb = corner_badge_bbox(box, name, h)
    prefix = id_prefix or f"{box['id']}_ic"
    pad = max(4.0, round(h * 0.14, 1))
    inner_h = bb["h"] - 2.0 * pad
    iw, ih = icon_dims(name, inner_h)

    backing = {
        "id": f"{prefix}_bg",
        "type": "rect",
        "x": bb["x"],
        "y": bb["y"],
        "w": bb["w"],
        "h": bb["h"],
        "z": z_start,
        "fill": badge_fill,
        "width": 1.5,
    }
    if badge_stroke is not None:
        backing["stroke"] = badge_stroke

    ix = round(bb["x"] + (bb["w"] - iw) / 2.0, 2)
    iy = round(bb["y"] + (bb["h"] - ih) / 2.0, 2)
    icon_els = icon_elements(name, ix, iy, h=inner_h, z_start=z_start + 1, id_prefix=prefix, color=color)
    return [backing] + icon_els


def place_icon_tr(box: dict, name: str, h: float = 18.0, pad_r: float = 8.0, pad_t: float = 7.0,
                  z_start: int = 1, id_prefix: str | None = None, color=None) -> list[dict]:
    """Legacy inner top-right placement (kept for backwards compatibility)."""
    iw, _ = icon_dims(name, h)
    ix = box["x"] + box["w"] - iw - pad_r
    iy = box["y"] + pad_t
    return icon_elements(name, ix, iy, h=h, z_start=z_start, id_prefix=id_prefix or f"{box['id']}_ic", color=color)


def place_icon_left(box: dict, name: str, h: float = 22.0, pad_l: float = 12.0,
                    z_start: int = 1, id_prefix: str | None = None, color=None) -> list[dict]:
    """Left-aligned inline icon (for atlas header & System Map title Vowkey mark)."""
    _, ih = icon_dims(name, h)
    ix = box["x"] + pad_l
    iy = box["y"] + (box["h"] - ih) / 2.0
    return icon_elements(name, ix, iy, h=h, z_start=z_start, id_prefix=id_prefix or f"{box['id']}_ic", color=color)


# =============================================================================
# EXACT TIRA STUDIO SVG RENDERER FOR V6 CONTACT SHEET VERIFICATION
# =============================================================================
def _tira_draw_d(el: dict) -> str:
    pts = []
    raw = el["points"]
    for i in range(0, len(raw) - 1, 2):
        pts.append((el["x"] + raw[i], el["y"] + raw[i + 1]))
    if not pts:
        return ""
    if len(pts) < 3:
        return f"M {pts[0][0]:.2f} {pts[0][1]:.2f} " + " ".join(f"L {p[0]:.2f} {p[1]:.2f}" for p in pts)
    d = f"M {pts[0][0]:.2f} {pts[0][1]:.2f}"
    for i in range(1, len(pts) - 1):
        mx = (pts[i][0] + pts[i + 1][0]) / 2.0
        my = (pts[i][1] + pts[i + 1][1]) / 2.0
        d += f" Q {pts[i][0]:.2f} {pts[i][1]:.2f} {mx:.2f} {my:.2f}"
    d += f" L {pts[-1][0]:.2f} {pts[-1][1]:.2f}"
    return d


def render_tira_svg_elements(elements: list[dict]) -> str:
    out = []
    for el in sorted(elements, key=lambda e: (e.get("z", 0), e["id"])):
        stroke_hex = TIRA_HEX[el.get("stroke")]
        fill_key = el.get("fill")
        fill_hex = mix_hex(TIRA_HEX[fill_key]) if fill_key is not None else "none"
        w = el.get("width", 2)
        dash = f' stroke-dasharray="{w * 4:.1f} {w * 3:.1f}"' if el.get("dashed") else ""
        t = el["type"]
        if t == "rect":
            out.append(
                f'<rect x="{el["x"]}" y="{el["y"]}" width="{el["w"]}" height="{el["h"]}" '
                f'rx="4" fill="{fill_hex}" stroke="{stroke_hex}" stroke-width="{w}"{dash}/>'
            )
            if el.get("text"):
                fs = el.get("fontSize", 14)
                cx = el["x"] + el["w"] / 2.0
                cy = el["y"] + el["h"] / 2.0
                out.append(
                    f'<text x="{cx:.1f}" y="{cy:.1f}" font-size="{fs}" fill="{stroke_hex}" '
                    f'text-anchor="middle" dominant-baseline="central" font-family="system-ui, -apple-system, sans-serif">{el["text"]}</text>'
                )
        elif t == "ellipse":
            cx = el["x"] + el["w"] / 2.0
            cy = el["y"] + el["h"] / 2.0
            rx = el["w"] / 2.0
            ry = el["h"] / 2.0
            out.append(
                f'<ellipse cx="{cx:.2f}" cy="{cy:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" '
                f'fill="{fill_hex}" stroke="{stroke_hex}" stroke-width="{w}"{dash}/>'
            )
        elif t == "draw":
            d = _tira_draw_d(el)
            out.append(
                f'<path d="{d}" fill="none" stroke="{stroke_hex}" stroke-width="{w}" '
                f'stroke-linecap="round" stroke-linejoin="round"{dash}/>'
            )
        elif t == "text":
            fs = el.get("fontSize", 14)
            out.append(
                f'<text x="{el["x"]}" y="{el["y"] + fs * 0.9:.1f}" font-size="{fs}" fill="{stroke_hex}" '
                f'font-family="system-ui, -apple-system, sans-serif">{el["text"]}</text>'
            )
    return "\n".join(out)


def render_contact_sheet(png_path: Path):
    """Render every v6 full-color icon at 3x zoom + mounted as an overlapping TR corner badge."""
    from playwright.sync_api import sync_playwright

    cols = 5
    cell_w, cell_h = 286, 204
    pad = 24
    rows = math.ceil(len(ICON_NAMES) / cols)
    total_w = pad * 2 + cols * cell_w
    total_h = 96 + rows * cell_h + pad

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" viewBox="0 0 {total_w} {total_h}">',
        f'<rect width="{total_w}" height="{total_h}" fill="#ffffff"/>',
        f'<text x="{pad}" y="40" font-size="24" font-weight="700" fill="#1e1e1e" font-family="system-ui, -apple-system, sans-serif">Vowkey v6 Full-Color Icon Library: 3x Zoom + Overlapping Corner Badges</text>',
        f'<text x="{pad}" y="66" font-size="13" fill="#5d6069" font-family="system-ui, -apple-system, sans-serif">Exact tiramisu-canvas-v3 SVG rules: opaque 22% badge plates centered on (box.x+box.w, box.y) + 100%-saturated layered draw fills</text>',
    ]

    # (card_stroke, card_fill, badge_fill, badge_stroke)
    card_theme = {
        "vowkey_mark": ("blue", "blue", "blue", "blue"),
        "padlock": ("blue", "blue", "yellow", "blue"),
        "key": ("blue", "blue", "yellow", "blue"),
        "sqlite": ("blue", "blue", "blue", "blue"),
        "laptop": ("blue", "blue", "blue", "blue"),
        "ocr_scan": ("green", "green", "green", "green"),
        "android": ("green", "green", "green", "green"),
        "autofill": ("blue", "green", "green", "blue"),
        "browser": ("blue", "green", "yellow", "blue"),
        "cmd_key": ("blue", "green", "blue", "blue"),
        "file_pdf": ("yellow", "yellow", "red", "yellow"),
        "file_docx": ("yellow", "yellow", "blue", "yellow"),
        "file_xlsx": ("yellow", "yellow", "green", "yellow"),
        "file_photo": ("yellow", "yellow", "blue", "yellow"),
        "passport": ("yellow", "yellow", "blue", "yellow"),
        "doc_trio": ("yellow", "yellow", "yellow", "yellow"),
        "office_pair": ("yellow", "yellow", "yellow", "yellow"),
        "pdf_photo_pair": ("yellow", "yellow", "yellow", "yellow"),
        "rust_passport_pair": ("yellow", "yellow", "yellow", "yellow"),
        "apps_pair": ("orange", "orange", "orange", "orange"),
        "desktop": ("orange", "orange", "orange", "orange"),
        "phone": ("orange", "orange", "orange", "orange"),
        "mobile_pair": ("orange", "orange", "orange", "orange"),
        "apple": ("green", "green", "yellow", "green"),
        "windows": ("green", "green", "blue", "green"),
        "shield": ("purple", "purple", "purple", "purple"),
        "mcp": ("purple", "purple", "purple", "purple"),
        "wasm": ("purple", "purple", "purple", "purple"),
        "cloud": ("red", "red", "red", "red"),
        "server": ("red", "red", "yellow", "red"),
        "ai_trio": (None, None, "yellow", None),
        "claude": ("red", "red", "orange", "red"),
        "codex": (None, None, "yellow", None),
        "gemini": ("blue", "blue", "blue", "blue"),
        "blocked_shield": ("orange", None, "orange", "orange"),
        "warning": ("orange", None, "yellow", "orange"),
        "rust": (None, None, "orange", None),
        "cli": (None, None, "yellow", None),
        "user_stickman": (None, None, "yellow", None),
        "user_check": (None, None, "green", None),
    }

    for idx, name in enumerate(ICON_NAMES):
        r, col_i = divmod(idx, cols)
        cx = pad + col_i * cell_w
        cy = 92 + r * cell_h
        parts.append(
            f'<rect x="{cx + 4}" y="{cy + 4}" width="{cell_w - 8}" height="{cell_h - 8}" rx="8" fill="#fbfbfa" stroke="#e4e2dc" stroke-width="1"/>'
        )
        zoom_h = 54.0 if ICON_REGISTRY[name][0] <= 24 else 36.0
        zoom_w, zoom_h = icon_dims(name, zoom_h)
        els_3x = icon_elements(
            name,
            cx + (cell_w - zoom_w) / 2.0,
            cy + 28 + (58 - zoom_h) / 2.0,
            h=zoom_h,
            z_start=1,
            id_prefix=f"z_{name}",
            color="red" if name == "cloud" else None,
        )

        parts.append(
            f'<text x="{cx + 14}" y="{cy + 22}" font-size="12" font-weight="600" fill="#1e1e1e" font-family="ui-monospace, Menlo, monospace">{name} ({len(els_3x)} els)</text>'
        )
        parts.append(render_tira_svg_elements(els_3x))

        # Overlapping corner badge demo mounted on a realistic sample card!
        st, fl, bfill, bstroke = card_theme.get(name, (None, None, "yellow", None))
        badge_h = 32.0 if ICON_REGISTRY[name][0] <= 24 else 30.0
        bw, bh = corner_badge_dims(name, badge_h)
        # Leave right room inside the contact-sheet cell for the protruding half of the corner badge
        card_w = min(cell_w - 40 - bw / 2.0, 200.0)
        box = {"id": f"m_{name}", "x": cx + 18, "y": cy + 124, "w": round(card_w, 1), "h": 58}
        card_bg = {
            "id": f"bg_{name}", "type": "rect", "x": box["x"], "y": box["y"], "w": box["w"], "h": box["h"],
            "z": 1, "width": 2,
            **({"stroke": st} if st else {}),
            **({"fill": fl} if fl else {}),
            **({"dashed": True} if st == "red" else {}),
        }
        lbl = {
            "id": f"tx_{name}", "type": "text",
            "x": box["x"] + 12, "y": box["y"] + 24, "w": box["w"] - 24, "h": 18,
            "z": 10, "fontSize": 13, "text": name.replace("_", " "),
        }
        badge_els = place_corner_badge(
            box, name, h=badge_h, z_start=20, id_prefix=f"b_{name}",
            badge_fill=bfill, badge_stroke=bstroke,
            color="red" if name == "cloud" else None,
        )
        parts.append(render_tira_svg_elements([card_bg, lbl] + badge_els))

    parts.append("</svg>")
    svg_str = "\n".join(parts)

    html = f'<!doctype html><html><body style="margin:0;background:#fff;">{svg_str}</body></html>'
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": total_w, "height": total_h}, device_scale_factor=2)
        page.set_content(html, wait_until="load")
        page.screenshot(path=str(png_path), full_page=True)
        browser.close()
    print(f"Rendered {len(ICON_NAMES)} v6 icons to {png_path} ({total_w}x{total_h} @2x)")


if __name__ == "__main__":
    out_png = Path("/Users/ngotrung/.gemini/antigravity/brain/4db32684-580c-4166-bfe0-6366edf5f461/icons-contact-sheet-v6.png")
    render_contact_sheet(out_png)
