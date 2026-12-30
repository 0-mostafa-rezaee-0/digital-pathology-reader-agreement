// Small SVG charts. Every label goes in as text, never as HTML, because reader names come from the
// visitor's own file.

const NS = "http://www.w3.org/2000/svg";

function node(name, attributes = {}, text = null) {
  const el = document.createElementNS(NS, name);
  for (const [key, value] of Object.entries(attributes)) el.setAttribute(key, value);
  if (text !== null) el.textContent = text;
  return el;
}

/** Marks with a `data-tip` attribute show it on hover, touch and keyboard focus. */
export function installTooltip(tip) {
  const show = (event) => {
    const mark = event.target.closest?.("[data-tip]");
    tip.hidden = !mark;
    if (!mark) return;
    tip.textContent = mark.getAttribute("data-tip");
    const box = mark.getBoundingClientRect();
    const x = event.clientX || box.left + box.width / 2;
    const y = event.clientY || box.top;
    tip.style.left = `${Math.max(8, Math.min(x + 12, window.innerWidth - tip.offsetWidth - 8))}px`;
    tip.style.top = `${Math.max(8, y - tip.offsetHeight - 10)}px`;
  };
  document.addEventListener("pointermove", show);
  document.addEventListener("focusin", show);
  document.addEventListener("scroll", () => { tip.hidden = true; }, { passive: true });
}

/** Round steps for an axis. */
export function ticks(low, high, count = 5) {
  const raw = (high - low) / count;
  const power = 10 ** Math.floor(Math.log10(raw));
  const step = [1, 2, 5, 10].map((m) => m * power).find((s) => s >= raw * 0.999);
  const out = [];
  for (let i = Math.ceil(low / step - 1e-9); i * step <= high + 1e-9 * step; i += 1) {
    out.push(Number((i * step).toPrecision(12)));
  }
  return out;
}

function frame(box, height, label) {
  const width = Math.max(300, Math.min(box.clientWidth || 640, 760));
  const svg = node("svg", { viewBox: `0 0 ${width} ${height}`, role: "img", "aria-label": label });
  box.replaceChildren(svg);
  return { svg, width };
}

const short = (text, room) => (text.length > room ? `${text.slice(0, room - 1)}…` : text);

function leftRoom(names, width) {
  const longest = Math.min(Math.max(...names.map((n) => n.length)), width < 460 ? 15 : 24);
  return { left: 12 + longest * 7.2, letters: longest };
}

/** One row per name: a dot, and up to two intervals. */
export function rowsChart(box, rows, { low, high, format, label, zero = null, margin = null }) {
  const top = 8;
  const step = 26;
  const height = top + rows.length * step + 30;
  const { svg, width } = frame(box, height, label);
  const { left, letters } = leftRoom(rows.map((r) => r.name), width);
  const right = width - 16;
  const x = (v) => left + ((Math.max(low, Math.min(high, v)) - low) / (high - low)) * (right - left);
  const bottom = top + rows.length * step;
  for (const t of ticks(low, high, width < 460 ? 4 : 6)) {
    svg.append(node("line", { class: "grid", x1: x(t), x2: x(t), y1: top, y2: bottom }));
    svg.append(node("text", { class: "tick", x: x(t), y: bottom + 18, "text-anchor": "middle" }, format(t)));
  }
  if (zero !== null) svg.append(node("line", { class: "axis", x1: x(zero), x2: x(zero), y1: top, y2: bottom }));
  if (margin !== null) svg.append(node("line", { class: "margin", x1: x(margin), x2: x(margin), y1: top, y2: bottom }));
  rows.forEach((row, i) => {
    const y = top + (i + 0.5) * step;
    const kind = row.strong ? "s1" : "s0";
    svg.append(node("text", { x: left - 10, y: y + 4, "text-anchor": "end" }, short(row.name, letters)));
    if (row.wide) svg.append(node("line", { class: `line ${kind}`, x1: x(row.wide[0]), x2: x(row.wide[1]), y1: y, y2: y }));
    if (row.narrow) svg.append(node("line", { class: `thick ${kind}`, x1: x(row.narrow[0]), x2: x(row.narrow[1]), y1: y, y2: y }));
    svg.append(node("circle", { class: `dot ${kind}`, cx: x(row.value), cy: y, r: 6 }));
    svg.append(node("rect", { class: "hit", x: 0, y: y - step / 2, width, height: step, "data-tip": row.tip, tabindex: 0 }));
  });
}

/** One bar per reader, split by category. */
export function sharesChart(box, readers, shares, labels, shade, label) {
  const top = 4;
  const step = 26;
  const { svg, width } = frame(box, top + readers.length * step + 30, label);
  const { left, letters } = leftRoom(readers, width);
  const x = (v) => left + v * (width - 16 - left);
  const bottom = top + readers.length * step;
  readers.forEach((name, j) => {
    const y = top + j * step + 3;
    svg.append(node("text", { x: left - 10, y: y + 15, "text-anchor": "end" }, short(name, letters)));
    let at = 0;
    labels.forEach((category, c) => {
      const share = shares[c][j];
      const from = x(at);
      at += share;
      const span = x(at) - from;
      if (span <= 0) return;
      svg.append(node("rect", {
        class: shade(c), x: from, y, width: Math.max(0.5, span - 2), height: step - 6, rx: 2, tabindex: 0,
        "data-tip": `${name}: ${category} on ${Math.round(share * 100)}% of cases`,
      }));
    });
  });
  for (const t of width < 460 ? [0, 0.5, 1] : [0, 0.25, 0.5, 0.75, 1]) {
    svg.append(node("text", { class: "tick", x: x(t), y: bottom + 18, "text-anchor": t === 1 ? "end" : "middle" }, `${t * 100}%`));
  }
}

const plain = (v) => String(v).replace("-", "−");

/** Points on two axes, with optional lines ({class, points, name, nameAt}). */
export function planeChart(box, { points, lines = [], xRange, yRange, xName, yName, format = plain, label }) {
  const height = 300;
  const { svg, width } = frame(box, height, label);
  const [left, right, top, bottom] = [48, width - 12, 22, height - 40];
  const x = (v) => left + ((v - xRange[0]) / (xRange[1] - xRange[0])) * (right - left);
  const y = (v) => bottom - ((v - yRange[0]) / (yRange[1] - yRange[0])) * (bottom - top);
  for (const t of ticks(...yRange, 5)) {
    svg.append(node("line", { class: "grid", x1: left, x2: right, y1: y(t), y2: y(t) }));
    svg.append(node("text", { class: "tick", x: left - 6, y: y(t) + 4, "text-anchor": "end" }, format(t, "y")));
  }
  for (const t of ticks(...xRange, 5)) {
    svg.append(node("text", { class: "tick", x: x(t), y: bottom + 16, "text-anchor": "middle" }, format(t, "x")));
  }
  svg.append(node("text", { class: "tick", x: right, y: bottom + 34, "text-anchor": "end" }, xName));
  svg.append(node("text", { class: "tick", x: 4, y: 12 }, yName));
  for (const line of lines) {
    svg.append(node("polyline", {
      class: line.class, fill: "none",
      points: line.points.map(([a, b]) => `${x(a).toFixed(1)},${y(b).toFixed(1)}`).join(" "),
    }));
    if (line.name) {
      const [a, b] = line.points[line.nameAt ?? line.points.length - 1];
      svg.append(node("text", { class: "tick", x: Math.min(x(a), right) - 4, y: y(b) - 6, "text-anchor": "end" }, line.name));
    }
  }
  for (const p of points) {
    svg.append(node("circle", {
      class: `dot ${p.class ?? "s1 faint"}`, cx: x(p.x), cy: y(p.y), r: p.r ?? 5, "data-tip": p.tip ?? "",
    }));
  }
}

/** Dots stacked over their value: one dot per draw. */
export function stackChart(box, values, { low, high, margin, format, label }) {
  const height = 190;
  const { svg, width } = frame(box, height, label);
  const bottom = height - 28;
  const x = (v) => 16 + ((v - low) / (high - low)) * (width - 32);
  const size = 8;
  const columns = new Map();
  const place = values.map((v) => {
    const column = Math.round((x(v) - 16) / size);
    const level = columns.get(column) ?? 0;
    columns.set(column, level + 1);
    return [column, level];
  });
  const tallest = Math.max(1, ...columns.values());
  const rise = Math.min(size, (bottom - 12) / tallest);
  for (const t of ticks(low, high, width < 460 ? 4 : 6)) {
    svg.append(node("text", { class: "tick", x: x(t), y: bottom + 18, "text-anchor": "middle" }, format(t)));
  }
  svg.append(node("line", { class: "axis", x1: 8, x2: width - 8, y1: bottom, y2: bottom }));
  svg.append(node("line", { class: "margin", x1: x(-margin), x2: x(-margin), y1: 4, y2: bottom }));
  place.forEach(([column, level], i) => {
    const last = i === values.length - 1;
    svg.append(node("circle", {
      class: `dot ${last ? "s1" : "s0"}`, cx: 16 + column * size, cy: bottom - 5 - level * rise, r: 4.5,
      "data-tip": `Index ${format(values[i])}`,
    }));
  });
}
