"""Extra icons (first drawn for the D-Crew map) for Tira Studio canvases.

Registers extra icons into `tira_icons.ICON_REGISTRY` (the Vowkey map's icon
library). Every icon is drawn on a 24x24 grid with the same IconCanvas
primitives and the 7 legal Tira colours, so it renders natively in Tira Studio.
"""

import tira_icons as ti


def _ic_calendar(c, color=None):
    """Shift calendar: orange header band, dark frame, binder rings, one highlighted day."""
    c.solid_rect(3.0, 4.6, 18.0, 4.4, color="orange", border="orange", border_w=1.0)
    c.box_crisp(3.0, 4.6, 18.0, 16.4, stroke=None, fill=None, width=1.8)
    c.line(7.6, 2.4, 7.6, 6.4, stroke=None, width=2.0)
    c.line(16.4, 2.4, 16.4, 6.4, stroke=None, width=2.0)
    for gx in (9.0, 15.0):
        c.line(gx, 9.0, gx, 21.0, stroke=None, width=0.9)
    c.line(3.0, 15.0, 21.0, 15.0, stroke=None, width=0.9)
    c.solid_rect(9.8, 15.8, 4.4, 4.4, color="yellow", border="orange", border_w=1.0)


def _ic_chart(c, color=None):
    """Productivity chart: dark axes and three rising bars."""
    c.solid_rect(5.6, 13.0, 3.6, 6.8, color="blue", border="blue", border_w=0.8)
    c.solid_rect(10.6, 9.4, 3.6, 10.4, color="green", border="green", border_w=0.8)
    c.solid_rect(15.6, 5.0, 3.6, 14.8, color="purple", border="purple", border_w=0.8)
    c.line(3.2, 2.8, 3.2, 21.2, stroke=None, width=1.8)
    c.line(3.2, 21.2, 21.4, 21.2, stroke=None, width=1.8)


def _ic_clock(c, color=None):
    """Working-hours clock: blue face, dark rim, hands at four o'clock."""
    c.ellipse(12.0, 12.0, 9.0, stroke=None, fill="blue", width=1.9)
    for ang in (0, 90, 180, 270):
        import math
        a = math.radians(ang)
        c.line(12.0 + 7.0 * math.cos(a), 12.0 + 7.0 * math.sin(a),
               12.0 + 8.2 * math.cos(a), 12.0 + 8.2 * math.sin(a), stroke=None, width=1.4)
    c.line(12.0, 12.0, 12.0, 6.2, stroke=None, width=2.0)
    c.line(12.0, 12.0, 16.2, 14.4, stroke=None, width=2.0)
    c.solid_dot(12.0, 12.0, 1.2, color=None)


def _ic_store(c, color=None):
    """Supermarket: red-orange striped awning, dark shop body, blue glass door."""
    c.solid_bar(2.6, 21.4, 6.2, 4.8, "red")
    for sx in (6.4, 12.0, 17.6):
        c.line(sx, 4.2, sx, 8.4, stroke="yellow", width=2.0)
    c.box_crisp(3.8, 9.2, 16.4, 11.8, stroke=None, fill=None, width=1.8)
    c.solid_rect(9.6, 13.0, 4.8, 8.0, color="blue", border=None, border_w=1.2)
    c.solid_rect(5.4, 11.6, 2.8, 3.2, color="blue", border=None, border_w=1.0)
    c.solid_rect(15.8, 11.6, 2.8, 3.2, color="blue", border=None, border_w=1.0)


def _ic_hq(c, color=None):
    """Head office tower: dark outline, purple windows, entrance."""
    c.box_crisp(5.2, 2.6, 13.6, 18.6, stroke=None, fill=None, width=1.8)
    for wy in (5.4, 9.4, 13.4):
        for wx in (7.6, 13.0):
            c.solid_rect(wx, wy, 3.4, 2.4, color="purple", border="purple", border_w=0.6)
    c.solid_rect(10.2, 17.0, 3.6, 4.2, color=None, border=None, border_w=0.8)
    c.line(2.4, 21.4, 21.6, 21.4, stroke=None, width=1.8)


def _ic_staff(c, color=None):
    """Two staff members side by side (dark front figure, green back figure)."""
    c.solid_dot(15.6, 5.4, 2.6, color="green")
    c.line(15.6, 8.2, 15.6, 14.2, stroke="green", width=2.0)
    c.line(11.8, 10.8, 19.4, 10.8, stroke="green", width=1.8)
    c.line(15.6, 14.2, 12.8, 20.4, stroke="green", width=1.8)
    c.line(15.6, 14.2, 18.4, 20.4, stroke="green", width=1.8)
    c.solid_dot(8.4, 6.6, 2.9, color=None)
    c.line(8.4, 9.6, 8.4, 15.8, stroke=None, width=2.2)
    c.line(4.2, 12.4, 12.6, 12.4, stroke=None, width=2.0)
    c.line(8.4, 15.8, 5.2, 22.0, stroke=None, width=2.0)
    c.line(8.4, 15.8, 11.6, 22.0, stroke=None, width=2.0)


def _ic_swap(c, color=None):
    """Cover swap: two bold orange arrows chasing each other."""
    c.arc(12.0, 12.0, 8.0, 8.0, 200, 340, steps=10, stroke="orange", width=2.6)
    c.poly_sharp([(17.4, 4.2), (19.6, 9.2), (14.4, 9.8)], stroke="orange", width=2.4)
    c.arc(12.0, 12.0, 8.0, 8.0, 20, 160, steps=10, stroke=None, width=2.6)
    c.poly_sharp([(6.6, 19.8), (4.4, 14.8), (9.6, 14.2)], stroke=None, width=2.4)


def _ic_plan(c, color=None):
    """Staffing plan clipboard: dark board, green clip, lines, green tick."""
    c.box_crisp(4.2, 4.0, 15.6, 18.0, stroke=None, fill=None, width=1.8)
    c.solid_rect(8.6, 2.2, 6.8, 3.6, color="green", border=None, border_w=1.2)
    for ly in (9.4, 12.8):
        c.line(7.0, ly, 17.0, ly, stroke=None, width=1.3)
    c.poly_sharp([(7.4, 16.8), (9.8, 19.2), (14.6, 14.6)], stroke="green", width=2.4)


def _ic_yen(c, color=None):
    """Gross profit coin: gold disc, orange rim, dark yen sign."""
    c.ellipse(12.0, 12.0, 9.2, stroke="orange", fill="yellow", width=1.9)
    c.line(8.2, 6.6, 12.0, 12.0, stroke=None, width=2.0)
    c.line(15.8, 6.6, 12.0, 12.0, stroke=None, width=2.0)
    c.line(12.0, 12.0, 12.0, 18.2, stroke=None, width=2.0)
    c.line(8.6, 12.6, 15.4, 12.6, stroke=None, width=1.6)
    c.line(8.6, 15.4, 15.4, 15.4, stroke=None, width=1.6)


def _ic_deli(c, color=None):
    """Deli box (bento): dark tray, orange fried food, green salad, yellow rice."""
    c.box_crisp(2.6, 6.4, 18.8, 13.2, stroke=None, fill=None, width=1.9)
    c.line(12.0, 6.4, 12.0, 19.6, stroke=None, width=1.2)
    c.line(12.0, 13.0, 21.4, 13.0, stroke=None, width=1.2)
    c.solid_rect(4.4, 8.4, 5.8, 9.4, color="yellow", border="yellow", border_w=0.8)
    c.solid_dot(16.6, 9.8, 2.2, color="orange")
    c.solid_dot(16.6, 16.2, 2.0, color="green")


def _ic_question(c, color=None):
    """Open question: red disc outline with dark question mark."""
    c.ellipse(12.0, 12.0, 9.4, stroke="red", fill="red", width=2.0)
    c.arc(12.0, 9.2, 3.4, 3.2, 180, 380, steps=10, stroke=None, width=2.2)
    c.line(13.6, 11.8, 12.0, 13.6, stroke=None, width=2.2)
    c.line(12.0, 13.6, 12.0, 14.8, stroke=None, width=2.2)
    c.solid_dot(12.0, 17.8, 1.3, color=None)


NEW_ICONS = {
    "calendar": (24, 24, _ic_calendar),
    "chart":    (24, 24, _ic_chart),
    "clock":    (24, 24, _ic_clock),
    "store":    (24, 24, _ic_store),
    "hq":       (24, 24, _ic_hq),
    "staff":    (24, 24, _ic_staff),
    "swap":     (24, 24, _ic_swap),
    "plan":     (24, 24, _ic_plan),
    "yen":      (24, 24, _ic_yen),
    "deli":     (24, 24, _ic_deli),
    "question": (24, 24, _ic_question),
}

ti.ICON_REGISTRY.update(NEW_ICONS)
ti.ICON_NAMES = tuple(ti.ICON_REGISTRY.keys())
