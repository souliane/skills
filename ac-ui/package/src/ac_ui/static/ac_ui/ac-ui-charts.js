/*
 * ac-ui-charts.js: optional, dependency-free SVG charts for ac-ui.
 *
 * A chart is a <figure data-ui-chart="line|range|bars|stack"> holding a
 * <figcaption> and a <table> with the numbers. The table is the source and
 * stays on the page as the accessible fallback; the module draws an SVG from
 * it, with a legend, a tooltip and keyboard reading (arrow keys). Re-drawn
 * when the table or the width changes, so swaps and morphs need nothing.
 * Sparklines: <span class="ac-spark" data-ui-spark="3,5,4,8" aria-label="...">.
 */

const SVG = "http://www.w3.org/2000/svg";
const MAX_SERIES = 6;

function s(tag, attrs = {}, ...children) {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) if (v != null) node.setAttribute(k, v);
  node.append(...children.filter((c) => c != null));
  return node;
}

function el(tag, cls, text) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text != null) node.textContent = text;
  return node;
}

const lang = () => document.documentElement.lang || undefined;
const num = (cell) => {
  if (!cell) return Number.NaN;
  const raw = (cell.dataset.value ?? cell.textContent).trim().replace(/−/g, "-").replace(/[^\d.-]/g, "");
  return raw === "" ? Number.NaN : Number(raw);
};

function format(value, fig, compact = false) {
  if (!Number.isFinite(value)) return "–";
  const opts = compact && Math.abs(value) >= 10000 ? { notation: "compact", maximumFractionDigits: 1 } : { maximumFractionDigits: Number(fig.dataset.uiDecimals ?? 2) };
  return `${new Intl.NumberFormat(lang(), opts).format(value)}${fig.dataset.uiUnit || ""}`;
}

/* Read the figure's table: column names, row labels, numbers per column. */
function readTable(fig) {
  const table = fig.querySelector("table");
  if (!table) return null;
  const names = [...table.querySelectorAll("thead th")].map((th) => th.textContent.trim());
  const rows = [...table.querySelectorAll("tbody tr")];
  const labels = rows.map((r) => r.cells[0]?.textContent.trim() ?? "");
  const columns = names.slice(1).map((_, c) => rows.map((r) => num(r.cells[c + 1])));
  return { names, labels, columns };
}

function niceScale(min, max, count = 4) {
  if (min === max) [min, max] = [min - 1, max + 1];
  const rough = (max - min) / count;
  const mag = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((v) => v >= rough);
  const lo = Math.floor(min / step) * step;
  const hi = Math.ceil(max / step) * step;
  const ticks = [];
  for (let v = lo; v <= hi + step / 2; v += step) ticks.push(Number(v.toFixed(10)));
  return { lo, hi, ticks };
}

function pathOf(points) {
  let d = "";
  let pen = false;
  for (const [x, y] of points) {
    if (!Number.isFinite(y)) {
      pen = false;
      continue;
    }
    d += `${pen ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`;
    pen = true;
  }
  return d;
}

function bandOf(xs, lower, upper) {
  const idx = xs.map((_, i) => i).filter((i) => Number.isFinite(lower[i]) && Number.isFinite(upper[i]));
  if (!idx.length) return "";
  const top = idx.map((i) => `${xs[i].toFixed(1)},${upper[i].toFixed(1)}`);
  const bottom = idx.reverse().map((i) => `${xs[i].toFixed(1)},${lower[i].toFixed(1)}`);
  return `M${top.join("L")}L${bottom.join("L")}Z`;
}

function legend(items) {
  const box = el("ul", "ac-chart-legend");
  for (const { name, series, kind } of items) {
    const li = el("li");
    li.append(el("span", `ac-chart-key ac-chart-key-${kind}`), el("span", null, name));
    li.firstChild.dataset.s = series;
    box.append(li);
  }
  return box;
}

/* Tooltip and keyboard reading shared by every chart form. */
function interact(fig, plot, svg, count, read) {
  const tip = el("div", "ac-chart-tip");
  tip.hidden = true;
  plot.append(tip);
  let current = -1;
  const show = (i) => {
    current = Math.max(0, Math.min(count - 1, i));
    const { title, rows, x, y, mark } = read(current);
    const head = el("div", "ac-chart-tip-title", title);
    const list = el("dl");
    for (const [name, value, series, kind = "line"] of rows) {
      const dt = el("dt");
      const key = el("span", `ac-chart-key ac-chart-key-${kind}`);
      key.dataset.s = series;
      dt.append(key, el("span", null, name));
      list.append(el("dd", null, value), dt);
    }
    tip.replaceChildren(head, list);
    tip.hidden = false;
    const left = Math.min(Math.max(x + 12, 0), plot.clientWidth - tip.offsetWidth);
    tip.style.left = `${x + 12 + tip.offsetWidth > plot.clientWidth ? Math.max(0, x - 12 - tip.offsetWidth) : left}px`;
    tip.style.top = `${Math.max(0, y - tip.offsetHeight / 2)}px`;
    mark?.(current);
  };
  const hide = () => {
    tip.hidden = true;
    current = -1;
    read.clear?.();
  };
  svg.setAttribute("tabindex", "0");
  svg.addEventListener("pointermove", (e) => show(read.indexAt(e.offsetX, e.offsetY)));
  svg.addEventListener("pointerleave", hide);
  svg.addEventListener("blur", hide);
  svg.addEventListener("focus", () => show(current < 0 ? count - 1 : current));
  svg.addEventListener("keydown", (e) => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!step) return;
    e.preventDefault();
    show((current < 0 ? count - 1 : current) + step);
  });
}

function frame(fig, height, desc) {
  const plot = el("div", "ac-chart-plot");
  const box = getComputedStyle(fig);
  const inner = fig.clientWidth - parseFloat(box.paddingLeft) - parseFloat(box.paddingRight);
  const width = Math.max(240, inner || 600);
  const caption = fig.querySelector("figcaption");
  if (caption && !caption.id) caption.id = `ui-chart-${Math.random().toString(36).slice(2, 9)}`;
  const svg = s("svg", { class: "ac-chart-svg", width, height, viewBox: `0 0 ${width} ${height}`, role: "img", "aria-labelledby": caption?.id }, s("desc", {}, desc));
  plot.append(svg);
  return { plot, svg, width };
}

/* Line and range charts share the axes. */
function axes(svg, fig, labels, xs, scale, y, m, width) {
  const grid = s("g", { class: "ac-chart-grid" });
  for (const t of scale.ticks) {
    grid.append(s("line", { x1: m.l, x2: width - m.r, y1: y(t), y2: y(t), class: t === 0 ? "ac-chart-base" : null }));
    grid.append(s("text", { x: m.l - 8, y: y(t), "text-anchor": "end", "dominant-baseline": "middle" }, format(t, fig, true)));
  }
  const every = Math.ceil(labels.length / Math.max(2, Math.floor((width - m.l - m.r) / 90)));
  labels.forEach((label, i) => {
    if (i % every === 0 || i === labels.length - 1) {
      const anchor = i === 0 ? "start" : i === labels.length - 1 ? "end" : "middle";
      grid.append(s("text", { x: xs[i], y: y(scale.lo) + 18, "text-anchor": anchor }, label));
    }
  });
  svg.append(grid);
}

function lineChart(fig, data, kind) {
  const { names, labels, columns } = data;
  const range = kind === "range";
  const series = range ? [] : columns.slice(0, MAX_SERIES);
  const values = (range ? columns : series).flat().filter(Number.isFinite);
  const scale = niceScale(Math.min(...values, fig.dataset.uiZero === "false" ? Infinity : 0), Math.max(...values));
  const height = Number(fig.dataset.uiHeight) || 240;
  const m = { t: 12, r: 16, b: 28, l: 12 + Math.max(...scale.ticks.map((t) => format(t, fig, true).length)) * 7 };
  const desc = `${range ? "Range chart" : "Line chart"} with ${labels.length} points; the table below lists every value.`;
  const { plot, svg, width } = frame(fig, height, desc);
  const xs = labels.map((_, i) => m.l + (labels.length < 2 ? 0 : (i * (width - m.l - m.r)) / (labels.length - 1)));
  const y = (v) => m.t + ((scale.hi - v) / (scale.hi - scale.lo)) * (height - m.t - m.b);
  axes(svg, fig, labels, xs, scale, y, m, width);

  /* Range: 3 value columns (low, median, high: one band) or 5 (two bands), then an optional "actual". */
  const two = columns.length >= 5;
  const at = two ? { lo: 0, inLo: 1, mid: 2, inHi: 3, hi: 4, actual: 5 } : { lo: 0, mid: 1, hi: 2, actual: 3 };
  let lines = [];
  const items = [];
  if (range) {
    const ys = columns.map((col) => col.map(y));
    const actual = ys[at.actual];
    svg.append(s("path", { d: bandOf(xs, ys[at.lo], ys[at.hi]), class: `ac-chart-band${two ? " ac-chart-band-outer" : ""}`, "data-s": "1" }));
    if (two) svg.append(s("path", { d: bandOf(xs, ys[at.inLo], ys[at.inHi]), class: "ac-chart-band", "data-s": "1" }));
    lines = [[ys[at.mid], "1", names[at.mid + 1]], ...(actual ? [[actual, "ink", names[at.actual + 1]]] : [])];
    items.push({ name: names[at.mid + 1], series: "1", kind: "line" });
    if (two) items.push({ name: fig.dataset.uiInner || "Middle 50%", series: "1", kind: "band" });
    items.push({ name: fig.dataset.uiOuter || (two ? "Middle 90%" : "Middle 80%"), series: "1", kind: two ? "band-outer" : "band" });
    if (actual) items.unshift({ name: names[at.actual + 1], series: "ink", kind: "line" });
  } else {
    lines = series.map((col, k) => [col.map(y), String(k + 1), names[k + 1]]);
    if (lines.length > 1) items.push(...lines.map(([, k, name]) => ({ name, series: k, kind: "line" })));
  }
  for (const [ys, k] of lines) {
    svg.append(s("path", { d: pathOf(xs.map((x, i) => [x, ys[i]])), class: "ac-chart-line", "data-s": k }));
    const last = ys.findLastIndex(Number.isFinite);
    if (last >= 0) svg.append(s("circle", { cx: xs[last], cy: ys[last], r: 4, class: "ac-chart-dot", "data-s": k }));
  }

  const cross = s("line", { class: "ac-chart-cross", y1: m.t, y2: height - m.b, visibility: "hidden" });
  const marks = lines.map(([, k]) => s("circle", { r: 4, class: "ac-chart-dot", "data-s": k, visibility: "hidden" }));
  svg.append(cross, ...marks);
  const read = (i) => {
    const between = (a, b) => `${format(columns[a][i], fig)} – ${format(columns[b][i], fig)}`;
    const rows = range
      ? [
          ...(columns[at.actual] ? [[names[at.actual + 1], format(columns[at.actual][i], fig), "ink"]] : []),
          [names[at.mid + 1], format(columns[at.mid][i], fig), "1"],
          ...(two ? [[items.at(-2).name, between(at.inLo, at.inHi), "1", "band"]] : []),
          [items.at(-1).name, between(at.lo, at.hi), "1", two ? "band-outer" : "band"],
        ]
      : series.map((col, k) => [names[k + 1], format(col[i], fig), String(k + 1)]);
    return {
      title: labels[i],
      rows: rows.filter(([, v]) => !v.startsWith("– ") && v !== "–" && v !== "– – –"),
      x: xs[i],
      y: m.t + 24,
      mark: () => {
        cross.setAttribute("x1", xs[i]);
        cross.setAttribute("x2", xs[i]);
        cross.setAttribute("visibility", "visible");
        lines.forEach(([ys], k) => {
          const ok = Number.isFinite(ys[i]);
          marks[k].setAttribute("visibility", ok ? "visible" : "hidden");
          if (ok) marks[k].setAttribute("cx", xs[i]), marks[k].setAttribute("cy", ys[i]);
        });
      },
    };
  };
  read.indexAt = (px) => xs.reduce((best, x, i) => (Math.abs(x - px) < Math.abs(xs[best] - px) ? i : best), 0);
  read.clear = () => [cross, ...marks].forEach((n) => n.setAttribute("visibility", "hidden"));
  interact(fig, plot, svg, labels.length, read);
  return [items.length ? legend(items) : null, plot];
}

function roundedBar(x, y, w, h, r) {
  const rr = Math.min(r, w / 2, h / 2);
  return `M${x},${y}h${w - rr}a${rr},${rr} 0 0 1 ${rr},${rr}v${h - 2 * rr}a${rr},${rr} 0 0 1 -${rr},${rr}h-${w - rr}z`;
}

function barsChart(fig, data) {
  const { labels, columns } = data;
  const values = columns[0];
  const max = Math.max(...values.filter(Number.isFinite), 0) || 1;
  const row = 32;
  const height = labels.length * row + 4;
  const { plot, svg, width } = frame(fig, height, `Bar chart with ${labels.length} bars; the table below lists every value.`);
  const labelW = Math.min(width * 0.4, 16 + Math.max(...labels.map((l) => l.length)) * 7);
  const valueW = 12 + Math.max(...values.map((v) => format(v, fig).length)) * 7;
  const scale = (v) => (Math.max(v, 0) / max) * (width - labelW - valueW);
  labels.forEach((label, i) => {
    const y = i * row + 6;
    const w = Math.max(scale(values[i]), 1);
    svg.append(
      s("text", { x: labelW - 10, y: y + 10, "text-anchor": "end", "dominant-baseline": "middle", class: "ac-chart-label" }, label),
      s("path", { d: roundedBar(labelW, y, w, 20, 4), class: "ac-chart-bar", "data-s": "1" }),
      s("text", { x: labelW + w + 6, y: y + 10, "dominant-baseline": "middle", class: "ac-chart-value" }, format(values[i], fig)),
    );
  });
  svg.append(s("line", { x1: labelW, x2: labelW, y1: 0, y2: height, class: "ac-chart-base" }));
  const read = (i) => ({ title: labels[i], rows: [[data.names[1], format(values[i], fig), "1", "rect"]], x: labelW + scale(values[i]), y: i * row + 16 });
  read.indexAt = (_x, py) => Math.max(0, Math.min(labels.length - 1, Math.floor(py / row)));
  interact(fig, plot, svg, labels.length, read);
  return [null, plot];
}

function stackChart(fig, data) {
  const { names } = data;
  const all = data.columns[0].map((v) => (Number.isFinite(v) && v > 0 ? v : 0));
  /* More parts than colours: keep the first MAX_SERIES - 1 and fold the rest into one, so shares stay of the whole. */
  const folded = all.length > MAX_SERIES;
  const values = folded ? [...all.slice(0, MAX_SERIES - 1), all.slice(MAX_SERIES - 1).reduce((a, b) => a + b, 0)] : all;
  const labels = folded ? [...data.labels.slice(0, MAX_SERIES - 1), fig.dataset.uiOther || "Other"] : data.labels;
  const total = values.reduce((a, b) => a + b, 0) || 1;
  const height = 28;
  const { plot, svg, width } = frame(fig, height, `Composition bar with ${values.length} parts; the table below lists every value.`);
  const share = (v) => `${new Intl.NumberFormat(lang(), { maximumFractionDigits: 0 }).format((v / total) * 100)}%`;
  const gap = 2;
  const usable = width - gap * (values.filter(Boolean).length - 1);
  let x = 0;
  const spans = [];
  values.forEach((v, i) => {
    if (!v) return spans.push(null);
    const w = (v / total) * usable;
    svg.append(s("rect", { x, y: 0, width: w, height, rx: 4, class: "ac-chart-bar", "data-s": String(i + 1) }));
    const text = share(v);
    const fits = text.length * 7.5 + 16 < w;
    if (fits) svg.append(s("text", { x: x + 8, y: height / 2, "dominant-baseline": "middle", class: "ac-chart-inside", "data-s": String(i + 1) }, text));
    spans.push([x, w, fits]);
    x += w + gap;
  });
  /* Every part's share in the legend; the bar also shows it inside a part wide enough to hold it. */
  const items = labels.slice(0, MAX_SERIES).map((name, i) => ({ name: `${name} ${share(values[i])}`, series: String(i + 1), kind: "rect" }));
  const read = (i) => ({ title: labels[i], rows: [[names[1], `${format(values[i], fig)} (${share(values[i])})`, String(i + 1), "rect"]], x: (spans[i]?.[0] ?? 0) + (spans[i]?.[1] ?? 0) / 2, y: height + 8 });
  read.indexAt = (px) => Math.max(0, spans.findIndex((sp) => sp && px <= sp[0] + sp[1] + gap));
  interact(fig, plot, svg, values.length, read);
  return [legend(items), plot];
}

const FORMS = { line: lineChart, range: lineChart, bars: barsChart, stack: stackChart };
const sized = new WeakSet();

function draw(fig) {
  const data = readTable(fig);
  const form = FORMS[fig.dataset.uiChart];
  if (!data || !form) return;
  const sig = `${fig.dataset.uiChart}|${fig.clientWidth}|${fig.querySelector("table").textContent}`;
  if (fig.dataset.uiSig === sig && fig.querySelector(".ac-chart-plot")) return;
  fig.dataset.uiSig = sig;
  fig.querySelector(".ac-chart-legend")?.remove();
  fig.querySelector(".ac-chart-plot")?.remove();
  const [key, plot] = form(fig, data, fig.dataset.uiChart);
  const anchor = fig.querySelector(".ac-chart-data") || fig.querySelector("table");
  anchor.before(...[key, plot].filter(Boolean));
  if (!sized.has(fig)) {
    sized.add(fig);
    new ResizeObserver(() => requestAnimationFrame(() => draw(fig))).observe(fig);
  }
}

function spark(node) {
  const values = node.dataset.uiSpark.split(",").map(Number).filter(Number.isFinite);
  if (values.length < 2 || node.dataset.uiSig === node.dataset.uiSpark) return;
  node.dataset.uiSig = node.dataset.uiSpark;
  const w = 96;
  const h = 24;
  const lo = Math.min(...values);
  const span = Math.max(...values) - lo || 1;
  const pts = values.map((v, i) => [(i / (values.length - 1)) * (w - 6) + 3, h - 3 - ((v - lo) / span) * (h - 6)]);
  if (!node.hasAttribute("aria-label")) node.setAttribute("aria-label", `Trend from ${values[0]} to ${values.at(-1)}`);
  node.setAttribute("role", "img");
  const [lx, ly] = pts.at(-1);
  node.replaceChildren(s("svg", { width: w, height: h, viewBox: `0 0 ${w} ${h}`, "aria-hidden": "true" }, s("path", { d: pathOf(pts), class: "ac-spark-line" }), s("circle", { cx: lx, cy: ly, r: 3, class: "ac-spark-dot" })));
}

/** Draw every chart and sparkline under root. Safe to call repeatedly. */
export function drawCharts(root = document) {
  const scope = root?.querySelectorAll ? root : document;
  const find = (sel) => [...(scope.matches?.(sel) ? [scope] : []), ...scope.querySelectorAll(sel)];
  find("figure[data-ui-chart]").forEach(draw);
  find("[data-ui-spark]").forEach(spark);
}

document.addEventListener("ui:init", (event) => drawCharts(event.detail?.root || document));
if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", () => drawCharts(), { once: true });
else drawCharts();
if (window.acUi) window.acUi.drawCharts = drawCharts;
