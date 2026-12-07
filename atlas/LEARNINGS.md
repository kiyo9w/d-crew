# Learnings

Mistakes already made on Vowkey (in Antigravity) and D-Crew (in Claude Code). Each one cost a round of rework. Add to this file whenever a review sends a map back.

## Content

- **Don't invent logic.** If the source doesn't say how something works, put it in a red card as a question ("Open: what if nobody accepts?"). Guessing looks confident and is wrong in front of the client.
- **Neither too simple nor too bloated.** The D-Crew "simple" map dropped the detail people needed; the first detailed one buried it in descriptions. Keep every box, cut the sentences: one short label line plus one detail line.
- **A worked example beats a paragraph.** The five cells of real numbers (¥450,000, 32 MH, 36 MH, ¥12,500, 4 MH over) explain step 1 faster than any description.
- When notes explain the map, check every claim against the source. Draft notes slipped in "replaces the Excel shift sheet" and similar lines that nobody said.

## Colour and legend

- **The legend must mean something.** A colour key added "because there has to be one" got rejected. Choose one meaning (D-Crew: loop step), apply it everywhere, and let the legend explain the whole map.
- **Tira's yellow and orange look almost the same.** Never use both for different meanings. Tira's yellow (`#e2a336`) renders tan.
- When a group's colour changes, grep the builder for the old colour. D-Crew's "Who can be asked" heading stayed orange after Cover moved to blue.
- Take the palette from Tira's own JS bundle, not from guesses. Fill is the colour mixed 22% into white; missing stroke is ink `#1e1e1e`; card text takes the stroke colour.
- Dark backgrounds are unreadable on Tira. Use white boards.

## Copy

- No decorative dots or bullets next to text, no `D1` / `L0` style codes, no subtitle under every title, no "X & Y" titles.
- No telegraphic comma dumps ("drops file, unlocks, fills"). Write a short phrase a person would say.
- No `->` arrows or em dashes in labels. The audit rejects them.
- Explanations for the user are in Vietnamese, spoken and fun, with analogies from vibe coding and AI agents. Not historical-figure framings.

## Layout

- Arrows leave from the box itself, never from the board frame.
- Trunks between boards must not cross each other or graze another board. The audit checks this.
- Boards keep at least 80px apart; the D-Crew map uses a 320px gap so trunk labels fit.

## Text size

- The audit runs before fonts are scaled up. The D-Crew builder scales cards by 1.5 and labels by 1.4 afterwards, so text that fit at audit time overflowed in Tira. Check fit at the final size: about `0.49 × fontSize` px per Latin character.
- The user found the first text too small. Err towards bigger text and fewer words.

## Verifying in Tira

- Look at a close-up of every board in the real Tira render. The overview hides overflow.
- Reload after pasting and count elements again; confirm the save survived.
- Tira's vocabulary feature hides some words in the DOM, so text checks through the DOM can miss them. Trust screenshots.
- `bsk drag` fails on Tira ("requires an unused strict observation from cooperate sync"). To get more canvas room, close the sidebar and toggle the Files panel instead of dragging.
- A reload can land on the chat home. Reopen through the project chat, Studio, then the file tab; the Files picker needs a search to find the file.

## Viewer

- Notes keys must match canvas ids. Run this after editing notes:

```bash
python3 - <<'EOF'
import json; m="dcrew"
n=json.load(open(f"maps/{m}/notes.vi.json")); ids={e["id"] for e in json.load(open(f"maps/{m}/canvas.tira.json"))["elements"]}
ok=lambda k: k in ids or f"{k}_frame" in ids
print([k for k in n["notes"] if not k.endswith("*") and not ok(k)], [t for t in n.get("tour",[]) if not ok(t)],
      [t for v in n["notes"].values() for t in v.get("see",[]) if not ok(t)])
EOF
```

All three lists should print empty.

## Testing the viewer with bsk

- `bsk evaluate` and a second `bsk navigate` need a fresh observation: `OBS=$(bsk sync --session <s> --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["observation_id"])')`, then pass `--observation "$OBS"`. Plain clicks only need `bsk sync` first.
- A card's text overlay sits on top of its rect, so `bsk click` on the rect reports "covered". Click `#layer [data-id="<id>_txt"] text` or the card's text instead; the viewer maps it back to the card.
- Fly-to used to zoom so close that the neighbourhood disappeared. Keep at least about 1500 × 800 canvas units in frame.
