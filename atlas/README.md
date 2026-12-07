# D-Crew flow atlas

The interactive map of the D-Crew weekly loop, brought over from the local `flow-atlas` project (commit `82099ae`, 2026-12-03). The Vowkey map and the Qoloa workspace that live next to it there stayed behind.

- `engine/`: shared generator (`tira_canvas.py`), icons, and `audit.py`, which checks for overflowing text and arrows crossing boxes.
- `maps/dcrew/`: `build.py`, the generated `canvas.tira.json`, and the Vietnamese notes `notes.vi.json`.
- `maps/dcrew-v1/`: the first flow map, kept as it arrived from the original D-Crew docs repo.
- `web/`: the viewer. Click a box and the side column explains it; "Học từ đầu" walks the tour order.

Open the viewer through a server, since the page reads JSON:

```bash
python3 -m http.server 8765
```

Then open `http://127.0.0.1:8765/atlas/web/`.

Regenerate the canvas with `python3 atlas/maps/dcrew/build.py`. It must print `0 errors`.
