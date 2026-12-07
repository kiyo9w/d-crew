# D-Crew flow map

A whole-system map of D-Crew for Tira Studio, built with the same engine as the Vowkey Architecture Map.

The map is organised around one idea: D-Crew is a weekly loop. **1. Plan** staff hours, **2. Build shifts**, **3. Cover absences**, **4. Check results**, and the results feed next week's plan. The centre board draws that loop. Each step has its own board, placed around the centre in the same clockwise order, and the rollout plan sits below.

It shows only what the [proposal memo](../proposal/労務管理を考える.md) states. Anything the memo leaves open is a red "Open" card.

## Legend

Each mark has one meaning:

| Mark | Meaning |
|---|---|
| Fill colour (green, tan, blue, purple) | The loop step it belongs to (Plan, Build shifts, Cover, Check) |
| Coloured outline | A link to that step's board |
| Dashed, no colour | An existing system D-Crew links to instead of rebuilding (d3, D-PLAN, attendance) |
| Red | Still open in the proposal |
| P1 to P4 pill | The rollout phase that ships it |

## Canvases

Both live in the D-Crew chat's Studio files in Tira, on the White background:

- `dcrew-flow.mind.json`: the main map (6 boards)
- `dcrew-flow-old.mind.json`: the earlier detailed version (11 boards), kept for reference

## Regenerate

```bash
cd atlas/maps/dcrew-v1
python3 build_dcrew_map.py            # main map: dcrew-flow.tira.json
python3 build_dcrew_map_detailed.py   # earlier version: dcrew-flow-old.tira.json
```

Paste `dcrew-flow.tira.json` into the Tira canvas: select all and delete, then paste it as a native clipboard paste on the board. `capture_tour.py <bsk-session> <out-dir>` captures a zoomed screenshot of each board for review.

| File | Role |
|---|---|
| `build_dcrew_map.py` | Main map: content and layout |
| `build_dcrew_map_detailed.py` | Earlier 11-board version, and the layout audit both scripts use |
| `tira_canvas.py` | Canvas engine taken from the Vowkey generator |
| `tira_icons.py` | Icon library from the Vowkey map |
| `dcrew_icons.py` | D-Crew icons (calendar, chart, clock, store, and others) |
| `dcrew-flow.tira.json`, `dcrew-flow-old.tira.json` | Generated canvases, ready to paste |
