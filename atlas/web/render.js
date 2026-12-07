// Draws a Tira Studio canvas ("tiramisu-canvas-v3" elements) as SVG, matching Tira's own rules:
// six named colours, fills mixed 22% into white, missing stroke = ink, text takes the stroke colour.
const TiraRender = (() => {
  const SVG = "http://www.w3.org/2000/svg";
  const INK = "#1e1e1e";
  // Copied from Tira's bundle (palette key -> hex). Fill tint uses the same 22% mix Tira applies.
  const PALETTE = {
    red: "#e5484d", orange: "#f76b15", yellow: "#e2a336",
    green: "#30a46c", blue: "#0090ff", purple: "#8e4ec6",
  };
  const FONT = '"Inter", "Noto Sans JP", "Hiragino Sans", system-ui, sans-serif';
  const LINE = 1.3;

  const hex = (name) => PALETTE[name] ?? null;
  const tint = (name) => {
    const c = hex(name);
    if (!c) return null;
    const mix = [1, 3, 5].map((i) => Math.round(parseInt(c.slice(i, i + 2), 16) * 0.22 + 255 * 0.78));
    return `#${mix.map((v) => v.toString(16).padStart(2, "0")).join("")}`;
  };

  const measure = document.createElement("canvas").getContext("2d");
  function wrap(text, fontSize, maxWidth) {
    measure.font = `${fontSize}px ${FONT}`;
    const out = [];
    for (const raw of String(text).split("\n")) {
      if (maxWidth <= 0 || measure.measureText(raw).width <= maxWidth) { out.push(raw); continue; }
      // Break on spaces when there are any, otherwise per character (Japanese).
      const parts = raw.includes(" ") ? raw.split(/(?<= )/) : [...raw];
      let line = "";
      for (const part of parts) {
        if (line && measure.measureText(line + part).width > maxWidth) { out.push(line.trimEnd()); line = part.trimStart(); }
        else line += part;
      }
      out.push(line);
    }
    return out;
  }

  function node(tag, attrs, parent) {
    const n = document.createElementNS(SVG, tag);
    for (const [k, v] of Object.entries(attrs)) if (v !== null && v !== undefined) n.setAttribute(k, v);
    if (parent) parent.appendChild(n);
    return n;
  }

  function strokeAttrs(el, fallbackWidth = 2) {
    const width = el.width ?? fallbackWidth;
    return {
      stroke: width === 0 ? "none" : hex(el.stroke) ?? INK,
      "stroke-width": width,
      "stroke-dasharray": el.dashed ? `${Math.max(4, width * 4)} ${Math.max(3, width * 3)}` : null,
    };
  }

  function textBlock(group, el, centred) {
    const fs = el.fontSize ?? 16;
    const pad = centred ? 4 : 0;
    const lines = wrap(el.text, fs, centred ? el.w - pad * 2 : 0);
    const height = lines.length * fs * LINE;
    const top = centred ? el.y + (el.h - height) / 2 : el.y;
    const t = node("text", {
      x: centred ? el.x + el.w / 2 : el.x,
      "font-size": fs,
      "font-family": FONT,
      fill: hex(el.stroke) ?? INK,
      "text-anchor": centred ? "middle" : "start",
    }, group);
    lines.forEach((line, i) => {
      node("tspan", { x: t.getAttribute("x"), y: top + fs * (i + 0.95) }, t).textContent = line;
    });
  }

  function port(box, side) {
    const { x, y, w, h } = box;
    return { top: [x + w / 2, y], bottom: [x + w / 2, y + h], left: [x, y + h / 2], right: [x + w, y + h / 2] }[side]
      ?? [x + w / 2, y + h / 2];
  }

  function markerFor(defs, colour, cache) {
    const key = colour.replace("#", "");
    if (!cache.has(key)) {
      const m = node("marker", {
        id: `head-${key}`, viewBox: "0 0 10 10", refX: 9, refY: 5,
        markerWidth: 6, markerHeight: 6, orient: "auto-start-reverse",
      }, defs);
      node("path", { d: "M0,0 L10,5 L0,10 z", fill: colour }, m);
      cache.set(key, `url(#head-${key})`);
    }
    return cache.get(key);
  }

  // Returns Map<id, {el, bbox}> for hit-testing and fly-to.
  function render(layer, elements) {
    layer.replaceChildren();
    const svg = layer.ownerSVGElement;
    svg.querySelector("defs")?.remove();
    const defs = node("defs", {});
    svg.prepend(defs);
    const markers = new Map();
    const index = new Map();
    const byId = new Map(elements.map((e) => [e.id, e]));

    for (const el of [...elements].sort((a, b) => (a.z ?? 0) - (b.z ?? 0))) {
      const g = node("g", { "data-id": el.id }, layer);
      let bbox = { x: el.x, y: el.y, w: el.w, h: el.h };

      if (el.type === "rect" || el.type === "diamond" || el.type === "ellipse") {
        const fill = el.fill ? tint(el.fill) : "none";
        const common = { fill, ...strokeAttrs(el) };
        if (el.type === "rect") node("rect", { x: el.x, y: el.y, width: el.w, height: el.h, rx: 2, ...common }, g);
        if (el.type === "ellipse") node("ellipse", { cx: el.x + el.w / 2, cy: el.y + el.h / 2, rx: el.w / 2, ry: el.h / 2, ...common }, g);
        if (el.type === "diamond") {
          const cx = el.x + el.w / 2, cy = el.y + el.h / 2;
          node("polygon", { points: `${cx},${el.y} ${el.x + el.w},${cy} ${cx},${el.y + el.h} ${el.x},${cy}`, ...common }, g);
        }
        if (el.text) textBlock(g, el, true);
      } else if (el.type === "text") {
        textBlock(g, el, false);
      } else if (el.type === "draw") {
        const pts = [];
        for (let i = 0; i < el.points.length; i += 2) pts.push(`${el.x + el.points[i]},${el.y + el.points[i + 1]}`);
        node("polyline", {
          points: pts.join(" "), fill: "none", "stroke-linecap": "round", "stroke-linejoin": "round",
          ...strokeAttrs(el, 2),
        }, g);
      } else if (el.type === "arrow") {
        const end = (ref, side) => (ref.id && byId.has(ref.id) ? port(byId.get(ref.id), side) : [ref.x, ref.y]);
        const [x1, y1] = end(el.start, el.sides?.start);
        const [x2, y2] = end(el.end, el.sides?.end);
        const colour = hex(el.stroke) ?? INK;
        const head = el.head ?? "end";
        const width = el.width ?? 2;
        // Wide transparent line underneath makes thin arrows easy to click.
        node("line", { x1, y1, x2, y2, stroke: "transparent", "stroke-width": Math.max(14, width * 4) }, g);
        node("line", {
          x1, y1, x2, y2, ...strokeAttrs(el, 2),
          "marker-end": head === "end" || head === "both" ? markerFor(defs, colour, markers) : null,
          "marker-start": head === "start" || head === "both" ? markerFor(defs, colour, markers) : null,
        }, g);
        bbox = { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1) };
      }
      index.set(el.id, { el, bbox, g });
    }
    return index;
  }

  return { render, hex, tint, PALETTE };
})();
