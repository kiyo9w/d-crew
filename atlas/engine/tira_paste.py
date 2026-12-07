"""Write the browser snippet that pastes a canvas JSON into an open Tira Studio board.

Tira only imports through a real paste event on `.bdBoard`, so the snippet builds a DataTransfer
holding the canvas text and dispatches a synthetic ClipboardEvent. Run it with `bsk evaluate`
after clearing the board (see AGENTS.md, "Paste into Tira").

    python3 engine/tira_paste.py maps/dcrew/canvas.tira.json /tmp/x/paste.js
"""
import json
import sys


def snippet(canvas_text: str) -> str:
    return f"""(() => {{
  const raw = {json.dumps(canvas_text)};
  const dt = new DataTransfer();
  dt.setData('text/plain', raw);
  const el = document.querySelector('.bdBoard');
  el.focus();
  el.dispatchEvent(new ClipboardEvent('paste', {{ clipboardData: dt, bubbles: true, cancelable: true }}));
  return 'pasted:' + JSON.parse(raw).elements.length;
}})()"""


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    with open(src, encoding="utf-8") as f:
        text = f.read()
    with open(out, "w", encoding="utf-8") as f:
        f.write(snippet(text))
    print(f"{out}: pastes {len(json.loads(text)['elements'])} elements")
