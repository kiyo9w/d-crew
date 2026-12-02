#!/usr/bin/env python3
"""Capture zoomed Tira Studio screenshots of each D-Crew board (bsk session id, out dir)."""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_dcrew_map  # noqa: E402

SID = sys.argv[1]
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
ONLY = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else None


def ev(code):
    s = subprocess.check_output(["bsk", "cooperate", "sync", "--session", SID, "--json"]).decode()
    ctx = json.loads(s)["context_id"]
    out = subprocess.check_output(["bsk", "evaluate", code, "--session", SID, "--context", ctx,
                                   "--expect", '[{"target":".bdBoard","field":"exists","equals":true}]',
                                   "--json"]).decode()
    return json.loads(out)["value"]


def tr():
    t = ev('document.querySelector(".bdSvg > g").getAttribute("transform")')
    m = re.search(r"translate\(([-\d.]+)[,\s]+([-\d.]+)\)\s*scale\(([-\d.]+)\)", t)
    return tuple(map(float, m.groups()))


def viewport():
    return json.loads(ev('(() => { const r = document.querySelector(".bdBoard").getBoundingClientRect();'
                         ' return JSON.stringify({w:r.width,h:r.height}); })()'))


def zoom(out_clicks):
    obs = subprocess.check_output(["bsk", "sync", "--session", SID]).decode()
    reset = re.search(r"(@e\d+)\s+button \"Reset to 100%\"", obs).group(1)
    zout = re.search(r"(@e\d+)\s+button \"Zoom out\"(?! \[ctx)", obs)
    zout = zout.group(1) if zout else re.findall(r"(@e\d+)\s+button \"Zoom out\"", obs)[-1]
    subprocess.run(["bsk", "click", reset, "--session", SID], check=True, stdout=subprocess.DEVNULL)
    for _ in range(out_clicks):
        subprocess.run(["bsk", "click", zout, "--session", SID], check=True, stdout=subprocess.DEVNULL)


def pan(wx, wy, vw, vh):
    for _ in range(8):
        tx, ty, sc = tr()
        dx = round(-((vw / 2 - wx * sc) - tx))
        dy = round(-((vh / 2 - wy * sc) - ty))
        if abs(dx) <= 10 and abs(dy) <= 10:
            return
        subprocess.run(["bsk", "wheel", ".bdBoard", "--delta-x", str(dx), "--delta-y", str(dy),
                        "--session", SID], check=True, stdout=subprocess.DEVNULL)


def main():
    cb = build_dcrew_map.build_all()
    minx = min(e["x"] for e in cb.elements if "x" in e)
    miny = min(e["y"] for e in cb.elements if "y" in e)
    bb = json.loads(ev('(() => { const b = document.querySelector(".bdSvg > g > g").getBBox();'
                       ' return JSON.stringify({x:b.x,y:b.y}); })()'))
    ox, oy = bb["x"] - minx, bb["y"] - miny
    vp = viewport()
    plan = {"sys": 3, "cyc": 4, "rol": 4, "ana": 4, "lab": 4, "ext": 4, "stp": 4, "dli": 4,
            "shf": 4, "emp": 4, "adj": 4}
    for b in cb.board_meta:
        if ONLY and b["key"] not in ONLY:
            continue
        zoom(plan.get(b["key"], 4))
        pan(ox + b["x"] + b["w"] / 2, oy + b["y"] + b["h"] / 2, vp["w"], vp["h"])
        name = OUT / f"{b['key']}.png"
        subprocess.run(["bsk", "screenshot", "--session", SID, "--out", str(name)], check=True,
                       stdout=subprocess.DEVNULL)
        print("captured", name.name)


if __name__ == "__main__":
    main()
