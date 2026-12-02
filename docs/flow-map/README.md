# D-Crew flow map

A whole-system map of D-Crew for Tira Studio, drawn with the same engine and layout as the Vowkey Architecture Map: a centre System Map, the weekly cycle above it, the rollout below it, and one coloured board per domain on each side.

It shows only what the [proposal memo](../proposal/労務管理を考える.md) states. Anything the memo leaves open appears as a red "Open question" card.

Two canvases live in the D-Crew chat's Studio files in Tira, both on the White background:

- `dcrew-flow.mind.json`: the simple overview (weekly loop, open questions, rollout)
- `dcrew-flow-old.mind.json`: the earlier detailed version, one board per domain

## Regenerate

```bash
cd docs/flow-map
python3 build_dcrew_map.py            # simple overview: dcrew-flow.tira.json
python3 build_dcrew_map_detailed.py   # detailed version: dcrew-flow-old.tira.json
```

Paste `dcrew-flow.tira.json` into the Tira canvas: select all and delete, then paste it as a native clipboard paste on the board. `capture_tour.py <bsk-session> <out-dir>` captures a zoomed screenshot of each board for review.

| File | Role |
|---|---|
| `build_dcrew_map.py` | Simple overview: content, layout, and the audit |
| `build_dcrew_map_detailed.py` | Detailed version (11 boards) |
| `tira_canvas.py` | Canvas engine taken from the Vowkey generator |
| `tira_icons.py` | Icon library from the Vowkey map |
| `dcrew_icons.py` | D-Crew icons (calendar, chart, clock, store, and others) |
| `dcrew-flow.tira.json`, `dcrew-flow-old.tira.json` | Generated canvases, ready to paste |
