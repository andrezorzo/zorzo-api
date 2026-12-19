/* The value checks of check.mjs (run with --expected <file>, the JSON seed.py writes): the figures the dashboard
   plots must equal the oracle seed.py computed from the rows it wrote. The time per step's table, every bar of
   the 3D chart (its tip, by mouse hover and by tap, and its height against the others of its step), and each
   day's tip of the questions-per-day and daily-spending columns.

   Days are matched by date: the page's rows are the run's last UTC days, and a day the oracle doesn't list (a
   run on a later day than the seed) is expected empty, since the seeded rows keep their dates. */

import smallStepShare from "./small-step-share.json" with { type: "json" };

// Heights: see heightProblems. Measured on the seed with SwiftShader at 1536 px (see HEIGHT_YAW).
export const HEIGHT_TOLERANCE = 0.08; // of the bar's fitted height
export const HEIGHT_TOLERANCE_PX = 1; // for the smallest bars, where a pixel is most of the bar
const SKIP_CAP = 5; // a step's measured bars may be this many fewer than its cells (measured: at most 4)
const SKIP_CAP_TOTAL = 12; // ... and the chart's, over every step (measured: 8)
// A step whose largest value is under this share of the table's largest draws bars of a pixel or two, so it
// isn't fitted: its floor lies between its two neighbours' and its scale is one step deeper than the nearer's.
// Its one owner is small-step-share.json, which seed.py reads too, to keep such a step from the chart's ends.
const { SMALL_STEP_SHARE } = smallStepShare;
// The scale of a step one deeper against the nearer one (measured per step: 0.90 to 1.01).
const K_RATIO = [0.85, 1.05];
// A small bar's height above its interpolated floor against its neighbour's scale: measured 0.2 to 1.7 px over
// (its top face adds to it), never under.
const SMALL_BAR_PX = 2.5;
const SMALL_BAR_UNDER_PX = 0.5;
// A pixel resolves less than a small bar, so on average its bars must stand this far over their scale's height
// (measured: 1.13 px, the top face; the same bars drawn at half their value 0.56 px, at zero 0.36 px).
const SMALL_MEAN_OVER_PX = [0.7, 3];
// A deeper fitted step's floor line against the nearer one's: the spacing per step of depth may only shrink
// (perspective) or stay, by this ratio between two consecutive spacings (measured: 0.53 to 1.67).
const SPACING_RATIO = [0.3, 3];
// The front step's bases below its fitted floor line: the top face seen from above, growing to the right
// (measured 4.1..7.9 px); an offset of 100 ms in every bar adds about 7.7 px.
const BASE_DROP_PX = [2, 10];
const MIN_FIT_BARS = 4; // bars a step needs for its fit; a step with fewer (the unknown step's one) is skipped
const MIN_WIDTH_SHARE = 0.6; // a bar seen narrower than this share of its step's typical width is mostly hidden
const MIN_REPORTED_PX = 7; // the worst error reported is over bars at least this tall
// px between the probes, except at HEIGHT_YAW, probed at 1 px: there some bars show only through 2 px gaps
// between nearer bars, which a coarser grid misses or cuts below their top.
const STRIDE = 3;
const DRAG_PX_PER_RADIAN = 160; // steps3d.js's
const START_YAW = -0.22; // steps3d.js's
const HEIGHT_YAW = 0; // where the bars of one step stand at one depth
const OTHER_YAWS = [-1.1, 0.5]; // steps3d.js's limits, for bars hidden at HEIGHT_YAW
const DAY_MS = 86_400_000;

const label = (iso, lang) => (lang === "pt" ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}` : `${iso.slice(5, 7)}/${iso.slice(8, 10)}`);
/* A figure as the page writes it, without its grouping and with "." as the decimal mark. */
const unlocalize = (text, lang) => {
  const t = text.trim();
  return lang === "pt" ? t.split(".").join("").replace(",", ".") : t.split(",").join("");
};
export const parseMs = (text, lang) => (text.trim() === "—" ? null : Number(unlocalize(text.replace(/\s*ms\s*$/, ""), lang)));
const parseCount = (text, lang) => Number(unlocalize(text, lang));
const micro = (dollars) => Math.round(Number(dollars) * 1e6);
const parseCost = (text, lang) => micro(unlocalize(text.replace(/^\s*US\$\s*/, ""), lang));
const tipParts = (text) => {
  const m = text.match(/^(.+) · (\S+) (.+)$/);
  return m ? { step: m[1], day: m[2], value: m[3] } : null;
};

/* The run's last `count` UTC dates, oldest first. */
function runDays(count) {
  const today = Date.UTC(new Date().getUTCFullYear(), new Date().getUTCMonth(), new Date().getUTCDate());
  return Array.from({ length: count }, (_, i) => new Date(today - (count - 1 - i) * DAY_MS).toISOString().slice(0, 10));
}

/* The oracle's days by date, and what a day it doesn't list should show. */
function oracle(expected) {
  const by = (list) => new Map(list.map((d) => [d.date, d]));
  const steps = by(expected.step_days);
  const questions = by(expected.question_days);
  const spend = by(expected.spend_days);
  const zero = Object.fromEntries([...expected.series, "total"].map((s) => [s, 0]));
  return {
    ms: (date, step) => steps.get(date)?.ms[step] ?? null,
    counts: (date) => questions.get(date)?.counts ?? zero,
    cost: (date) => spend.get(date)?.cost ?? "0",
    estimated: (date) => spend.get(date)?.estimated ?? null, // null: no estimate (F02-T51)
  };
}

/* The oracle's cells with a value, on the days the page shows. */
function expectedCells(expected, table) {
  const dates = new Set(table.rows.map((r) => r.date));
  return expected.step_days
    .filter((d) => dates.has(d.date))
    .flatMap((d) => Object.entries(d.ms).filter(([, v]) => v !== null).map(([step]) => ({ date: d.date, step })));
}

/* V0: the seed's day against the run's; a difference is reported, not failed (days are matched by date). */
export function dayNote(expected) {
  const today = runDays(1)[0];
  const behind = Math.round((Date.parse(today) - Date.parse(expected.today)) / DAY_MS);
  return behind === 0 ? `seeded and run on ${today}` : `seeded on ${expected.today}, run on ${today} (${behind} day(s) later): days after the seed are expected empty`;
}

/* The time per step's table as the page holds it, each row with the run's date at its position. */
const readTable = async (page) => {
  const table = await page.evaluate(() => {
    const t = document.querySelector("table.steps-table");
    if (!t) return null;
    return {
      steps: [...t.querySelectorAll("thead th[data-step]")].map((h) => h.dataset.step),
      rows: [...t.tBodies[0].rows].map((row) => ({
        day: row.cells[0].textContent.trim(),
        cells: [...row.querySelectorAll("td")].map((c) => ({ text: c.textContent.trim(), ms: c.dataset.ms ?? null })),
      })),
    };
  });
  if (table) runDays(table.rows.length).forEach((date, i) => (table.rows[i].date = date));
  return table;
};

export async function checkTable({ page, lang, expected }) {
  const table = await readTable(page);
  if (!table) return [false, "no time per step table"];
  const want = oracle(expected);
  const problems = [];
  if (JSON.stringify(table.steps) !== JSON.stringify(expected.steps)) problems.push(`steps ${table.steps.join(",")} != ${expected.steps.join(",")}`);
  if (table.rows.length !== expected.step_days.length) problems.push(`${table.rows.length} day rows, the window is ${expected.step_days.length}`);
  for (const row of table.rows) {
    if (row.cells.length !== table.steps.length) problems.push(`row "${row.day}" has ${row.cells.length} cells for ${table.steps.length} steps`);
    if (row.day !== label(row.date, lang)) problems.push(`row "${row.day}" isn't ${label(row.date, lang)}`);
    row.cells.forEach((cell, s) => {
      const step = table.steps[s];
      const value = want.ms(row.date, step);
      const ms = cell.ms === null ? null : Number(cell.ms);
      if (parseMs(cell.text, lang) !== value || ms !== value) problems.push(`${step} ${row.day}: "${cell.text}" data-ms=${cell.ms}, expected ${value ?? "—"}`);
    });
  }
  return [problems.length === 0, problems.length ? problems.slice(0, 5).join("; ") : `${table.rows.length} days x ${table.steps.length} steps (the unknown step last), every cell equals the oracle`];
}

const COLUMN_SCALE_TOLERANCE = 0.01; // the spread of a columns chart's height per unit (its heights are rounded to 0.01)
const COLUMN_HEIGHT_SLACK = 0.02; // in the chart's viewBox units, for the smallest segments
const COLUMN_POSITION_SLACK = 0.02; // the same, for where a segment sits (its numbers are rounded to 0.01)

/* The columns chart's tick labels (the first is the top) and the viewBox's height, as the page draws them. */
const readAxis = (page, kind) =>
  page.evaluate(([panel]) => ({
    ticks: [...document.querySelectorAll(`${panel} .y-axis span`)].map((t) => t.textContent.trim()),
    height: document.querySelector(`${panel} svg.plot`).viewBox.baseVal.height,
  }), [kind === "daily" ? ".p-daily" : ".p-spend"]);

/* Each day of a columns chart against the oracle: drawn exactly when it has something to show, one hover and
   tap target (`rect.hit`) per day, its tip (hovered with the mouse, an empty day's included), and its plotted
   segments (`rect.seg`): one per series with a count (the spending: one), as many over the chart as the
   oracle's figures above 0, each as tall as its figure at the chart's one scale, which is the chart's height
   over the axis's top tick; stacked from the bottom, in the series' order, on one baseline; and the columns in
   the days' order along x. */
export async function checkColumns({ page, lang, expected, helpers, kind }) {
  const targets = page.locator(`[data-tip^="${kind}-"]`);
  const n = await targets.count();
  const series = kind === "daily"
    ? await page.evaluate(() => [...document.querySelectorAll(".p-daily .legend .swatch")].map((s) => [...s.classList].find((c) => c.startsWith("series-"))?.slice(7)))
    : null;
  if (series && JSON.stringify(series) !== JSON.stringify(expected.series)) return [false, `legend series ${series.join(",")} != ${expected.series.join(",")}`];
  const days = (kind === "daily" ? expected.question_days : expected.spend_days).length;
  if (n !== days) return [false, `${n} columns, the window is ${days}`];
  const want = oracle(expected);
  const dates = runDays(n);
  const problems = [];
  const scales = []; // [height per unit, height, day] of every plotted segment
  const axis = await readAxis(page, kind); // the chart's height is where every column's stack starts
  let lastX = null; // the x of the last drawn column
  let empty = 0;
  let segmentsDrawn = 0;
  let segmentsWanted = 0; // the oracle's figures above 0
  for (let i = 0; i < n; i++) {
    const date = dates[i];
    const figuresWanted = kind === "daily" ? want.counts(date) : { spent: micro(want.cost(date)) };
    const { segments, hits, outlines } = await targets.nth(i).evaluate((g) => ({
      segments: [...g.querySelectorAll("rect.seg")].map((r) => ({ series: [...r.classList].find((c) => c.startsWith("series-"))?.slice(7),
        x: Number(r.getAttribute("x")), y: Number(r.getAttribute("y")), height: Number(r.getAttribute("height")) })),
      hits: g.querySelectorAll("rect.hit").length,
      outlines: [...g.querySelectorAll("rect.est")].map((r) => Number(r.getAttribute("height"))),
    }));
    if (hits !== 1) problems.push(`column ${i + 1}: ${hits} rect.hit, not 1`);
    const drawn = segments.length > 0;
    const shouldDraw = kind === "daily" ? figuresWanted.total > 0 : figuresWanted.spent > 0;
    if (drawn !== shouldDraw) problems.push(`column ${i + 1} (${label(date, lang)}): drawn=${drawn}, the oracle has ${kind === "daily" ? figuresWanted.total : want.cost(date)}`);
    if (!drawn) empty++;
    const wantedKeys = kind === "daily" ? expected.series.filter((k) => figuresWanted[k] > 0) : figuresWanted.spent > 0 ? ["spent"] : [];
    segmentsDrawn += segments.length;
    segmentsWanted += wantedKeys.length;
    for (const { series: key, height } of segments) {
      const unit = kind === "daily" ? figuresWanted[key] : figuresWanted.spent / 1e6;
      if (!(unit > 0)) problems.push(`column ${i + 1}: a ${key} segment for a figure of ${unit ?? "none"}`);
      else scales.push([height / unit, height, label(date, lang)]);
    }
    // The estimate's outline (F02-T51): one per day with an estimate above 0, none on the others, at the one scale.
    if (kind === "spend") {
      const estimated = want.estimated(date);
      const wantedOutlines = estimated !== null && micro(estimated) > 0 ? 1 : 0;
      if (outlines.length !== wantedOutlines) problems.push(`column ${i + 1} (${label(date, lang)}): ${outlines.length} rect.est, the oracle's estimate is ${estimated ?? "none"}`);
      for (const height of outlines) scales.push([height / (micro(estimated) / 1e6), height, label(date, lang)]);
    }
    // The stack: each segment sits on the one below it (the first on the chart's baseline), all in one column.
    segments.forEach((seg, j) => {
      const below = j ? segments[j - 1].y : axis.height;
      if (Math.abs(seg.y + seg.height - below) > COLUMN_POSITION_SLACK) problems.push(`column ${i + 1}: the ${seg.series} segment ends at ${(seg.y + seg.height).toFixed(2)}, the one below it starts at ${below.toFixed(2)}`);
      if (seg.x !== segments[0].x) problems.push(`column ${i + 1}: segments at different x`);
    });
    if (drawn) {
      if (lastX !== null && !(segments[0].x > lastX)) problems.push(`column ${i + 1}: x ${segments[0].x} isn't after the day before's ${lastX}`);
      lastX = segments[0].x;
    }
    const keys = segments.map((g) => g.series).sort().join(",");
    const wanted = [...wantedKeys].sort().join(",");
    if (keys !== wanted) problems.push(`column ${i + 1}: segments ${keys || "none"}, the oracle's series ${wanted || "none"}`);
    // Every day is hovered, an empty one too: its hit area is the target.
    const { shownOk } = await helpers.hoverTip(page, targets.nth(i));
    const lines = await page.evaluate(() => {
      const tip = document.querySelector(".tip:not([hidden])");
      return tip ? [...tip.children].map((d) => ({ text: d.textContent.trim(), b: d.querySelector("b")?.textContent ?? null })) : [];
    });
    const day = lines[0]?.text;
    if (!shownOk || day !== label(date, lang)) {
      problems.push(`column ${i + 1}: tip day "${day}", expected ${label(date, lang)}`);
      continue;
    }
    const figures = lines.slice(1).map((l) => l.b);
    if (kind === "daily") {
      const counts = want.counts(date);
      const expectedRow = [...series.map((s) => counts[s]), counts.total];
      const got = figures.map((f) => (f === null ? null : parseCount(f, lang)));
      if (JSON.stringify(got) !== JSON.stringify(expectedRow)) problems.push(`${day}: ${JSON.stringify(got)} != ${JSON.stringify(expectedRow)} (${series.join(",")},total)`);
    } else {
      // The spending, then the estimate (the table's second column) when the oracle has one.
      const estimated = want.estimated(date);
      const wantedFigures = [micro(want.cost(date)), ...(estimated !== null ? [micro(estimated)] : [])];
      const got = figures.map((f) => (f === null ? null : parseCost(f, lang)));
      if (JSON.stringify(got) !== JSON.stringify(wantedFigures)) problems.push(`${day}: ${figures.join(",")} != US$ ${want.cost(date)}${estimated !== null ? `, est. US$ ${estimated}` : ""}`);
    }
  }
  if (segmentsDrawn !== segmentsWanted) problems.push(`${segmentsDrawn} rect.seg drawn, the oracle has ${segmentsWanted} figures above 0`);
  await helpers.leave(page);
  const scale = median(scales.map(([u]) => u));
  const top = Math.max(...axis.ticks.map((t) => (kind === "daily" ? parseCount(t, lang) : micro(unlocalize(t.replace(/^\s*US\$\s*/, ""), lang)) / 1e6)));
  if (!(Math.abs(scale - axis.height / top) <= COLUMN_SCALE_TOLERANCE * (axis.height / top))) {
    problems.push(`one scale is ${scale.toFixed(3)} per unit, the chart's height ${axis.height} over its axis top ${top} gives ${(axis.height / top).toFixed(3)}`);
  }
  for (const [u, height, day] of scales) {
    if (Math.abs(u - scale) * (height / u) > Math.max(COLUMN_SCALE_TOLERANCE * height, COLUMN_HEIGHT_SLACK)) {
      problems.push(`${day}: a segment ${height} tall, the chart's scale gives ${((height / u) * scale).toFixed(2)}`);
    }
  }
  return [n > 0 && empty > 0 && problems.length === 0, `${n} days hovered (${empty} empty), one rect.hit each; ${segmentsDrawn} rect.seg drawn for ${segmentsWanted} figures above 0, ${scales.length} at one scale; ${problems.length ? problems.slice(0, 3).join("; ") : "every tip equals the oracle"}`];
}

/* The chart's canvas points `stride` px apart, in viewport coordinates. */
async function gridPoints(page, stride) {
  const r = await page.locator(".steps3d canvas").boundingBox();
  const points = [];
  for (let y = Math.ceil(r.y); y < r.y + r.height; y += stride) {
    for (let x = Math.ceil(r.x); x < r.x + r.width; x += stride) points.push([x, y]);
  }
  return points;
}

/* The tip each point opens, by a pointerup of type touch dispatched on the chart: the handler a tap runs,
   which raycasts at once without waiting for a frame. */
const probe = (page, points) =>
  page.evaluate((points) => {
    const host = document.querySelector(".steps3d");
    const tip = host.querySelector(".tip");
    const out = points.map(([x, y]) => {
      host.dispatchEvent(new PointerEvent("pointerup", { pointerType: "touch", clientX: x, clientY: y, bubbles: true }));
      return tip.hidden ? null : tip.textContent.trim();
    });
    tip.hidden = true;
    return out;
  }, points);

/* The bars a probe every `stride` px finds: per tip, its x range, its top (the highest point seen) with the x
   in the middle of that row's hits, and a point to hover or tap: the middle of its middle row's hits when that
   point hits it too (inside the bar, away from an edge a real pointer could round across), else that row's
   first hit. */
async function findBars(page, stride) {
  const points = await gridPoints(page, stride);
  const tips = await probe(page, points);
  const bars = new Map();
  tips.forEach((text, i) => {
    if (!text) return;
    const [x, y] = points[i];
    const bar = bars.get(text) ?? { text, minX: x, maxX: x, top: y, bottom: y, topXs: [], rows: new Map() };
    bar.minX = Math.min(bar.minX, x);
    bar.maxX = Math.max(bar.maxX, x);
    bar.bottom = Math.max(bar.bottom, y);
    if (y < bar.top) [bar.top, bar.topXs] = [y, []];
    if (y === bar.top) bar.topXs.push(x);
    const row = bar.rows.get(y) ?? { first: x, last: x };
    row.last = x;
    bar.rows.set(y, row);
    bars.set(text, bar);
  });
  for (const bar of bars.values()) {
    bar.x = bar.topXs[Math.floor(bar.topXs.length / 2)];
    bar.width = bar.maxX - bar.minX + stride;
    const ys = [...bar.rows.keys()];
    const mid = ys.reduce((s, y) => s + y, 0) / ys.length;
    const y = ys.reduce((best, y) => (Math.abs(y - mid) < Math.abs(best - mid) ? y : best));
    const { first, last } = bar.rows.get(y);
    bar.centre = [first, y];
    bar.middle = [first + Math.floor((last - first) / (2 * stride)) * stride, y];
    delete bar.rows;
    delete bar.topXs;
  }
  const list = [...bars.values()];
  const middles = await probe(page, list.map((b) => b.middle));
  list.forEach((b, i) => {
    if (middles[i] === b.text) b.centre = b.middle;
    delete b.middle;
  });
  return bars;
}

/* Every bar found, each confirmed with a real input (`act` at its middle point must show its tip). */
async function reachBars(page, helpers, act, stride, known = new Map()) {
  const bars = await findBars(page, stride);
  const misses = [];
  for (const [text, bar] of bars) {
    if (known.has(text)) continue;
    await act(bar.centre);
    if (!(await helpers.tipShows(page, text))) misses.push(text);
  }
  return { bars, misses };
}

/* The value a bar's tip claims against the table and the oracle (the table's text is what a tip should show). */
function valueProblems(texts, table, expected) {
  const want = oracle(expected);
  const problems = [];
  for (const text of texts) {
    const parts = tipParts(text);
    const row = parts && table.rows.find((r) => r.day === parts.day);
    const s = parts ? table.steps.indexOf(parts.step) : -1;
    const cell = row && s >= 0 ? row.cells[s] : null;
    const value = row ? want.ms(row.date, parts.step) : undefined;
    if (!cell || cell.text !== parts.value || parseMs(parts.value, table.lang) !== value) {
      problems.push(`${text}: table ${cell?.text ?? "none"}, expected ${value ?? "none"}`);
    }
  }
  return problems;
}

function missingCells(cells, texts, lang) {
  const seen = [...texts];
  return cells.filter(({ date, step }) => !seen.some((t) => t.startsWith(`${step} · ${label(date, lang)} `)));
}

const median = (values) => [...values].sort((x, y) => x - y)[Math.floor(values.length / 2)];

/* Least squares of the bars' tops on their values and x: top = c + a·x − k·v (a, the floor line's tilt). */
function fit3(bars) {
  const A = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
  const B = [0, 0, 0];
  for (const b of bars) {
    const row = [1, b.x, -b.v];
    for (let i = 0; i < 3; i++) {
      B[i] += row[i] * b.top;
      for (let j = 0; j < 3; j++) A[i][j] += row[i] * row[j];
    }
  }
  const M = A.map((r, i) => [...r, B[i]]);
  for (let i = 0; i < 3; i++) {
    let p = i;
    for (let k = i + 1; k < 3; k++) if (Math.abs(M[k][i]) > Math.abs(M[p][i])) p = k;
    [M[i], M[p]] = [M[p], M[i]];
    for (let k = 0; k < 3; k++) {
      if (k === i) continue;
      const f = M[k][i] / M[i][i];
      for (let j = i; j < 4; j++) M[k][j] -= f * M[i][j];
    }
  }
  const [c, a, k] = M.map((r, i) => r[3] / r[i]);
  return { c, a, k };
}

/* Least squares of y on x through a line: y = c + k·x (closed form). */
function line(points) {
  const n = points.length;
  const mx = points.reduce((s, [x]) => s + x, 0) / n;
  const my = points.reduce((s, [, y]) => s + y, 0) / n;
  const sxx = points.reduce((s, [x]) => s + (x - mx) ** 2, 0);
  const k = points.reduce((s, [x, y]) => s + (x - mx) * (y - my), 0) / sxx;
  return { c: my - k * mx, k };
}

/* The small steps (see SMALL_STEP_SHARE), by the oracle's values for every day and step: the classification
   seed.py applies, not one that depends on which bars the probe found. */
function smallSteps(expected) {
  const largest = Object.fromEntries(expected.steps.map((step) => [step, Math.max(0, ...expected.step_days.map((d) => d.ms[step] ?? 0))]));
  const top = Math.max(...Object.values(largest));
  return new Set(expected.steps.filter((step) => largest[step] < SMALL_STEP_SHARE * top));
}

/* Heights, at HEIGHT_YAW, where each step's bars stand at one depth:
   - per step, top = c + a·x − k·v through the step's floor line c + a·x (the floor tilts on screen: see the
     summary's numbers), every bar within the tolerance of its fitted height;
   - the scale k of each step against the next fitted one: it may only shrink with depth, by the perspective
     bound K_RATIO per step (a scale chosen per step, like each step drawn to its own maximum, fails here);
   - the front step's bars, whose bases nothing hides: each base lies below the step's fitted floor line by the
     top face seen from above (BASE_DROP_PX), so a constant added to every bar, which moves the fitted floor by
     k·offset, shows here. No other fit is made of the bases;
   - a step with fewer than MIN_FIT_BARS visible tops (the unknown step's one) isn't fitted and, with the steps
     whose scale isn't above 0, takes no part in the scales and the floors;
   - small steps (SMALL_STEP_SHARE) aren't fitted: their floor line and scale come from their two neighbours
     (a small step without both, or at an end of the chart, is reported, and left out of the floor placement),
     and their bars must stand over that floor and scale within SMALL_BAR_PX, on average within
     SMALL_MEAN_OVER_PX;
   - placement: each step's bars in date order along x, the steps' floor lines higher on screen with depth, and
     the spacing of the fitted steps' floors per step of depth within SPACING_RATIO of the one before;
   - coverage: each step's measured bars at most SKIP_CAP fewer than the oracle's cells for it, and SKIP_CAP_TOTAL
     fewer over the chart.
   A bar whose top may be hidden is left out: seen much narrower than its step's bars, or with a nearer step's
   bar just above its top. */
async function heightProblems(page, bars, table, cells, small) {
  // Each bar's date from its label (not from its row's place), so a chart drawn in another order shows.
  const dateOf = new Map(runDays(table.rows.length).map((d) => [label(d, table.lang), d]));
  const list = [...bars.values()].map((b) => {
    const parts = tipParts(b.text);
    return { ...b, ...parts, date: dateOf.get(parts.day), index: table.steps.indexOf(parts.step), v: parseMs(parts.value, table.lang) };
  });
  const above = await probe(page, list.map((b) => [b.x, b.top - 1]));
  const widths = {};
  for (const b of list) (widths[b.step] ||= []).push(b.width);
  list.forEach((b, i) => {
    const nearer = above[i] && table.steps.indexOf(tipParts(above[i])?.step) < b.index;
    b.hidden = b.width < MIN_WIDTH_SHARE * median(widths[b.step]) || Boolean(nearer);
  });
  const problems = [];
  const fits = [];
  const notes = [];
  let worst = 0;
  const xRef = median(list.map((b) => b.x));
  let skipped = 0; // measured bars short of the oracle's cells, over every step
  for (const [index, step] of table.steps.entries()) {
    const all = list.filter((b) => b.step === step);
    const byX = [...all].sort((p, q) => p.x - q.x).map((b) => b.date);
    if (byX.some((d, i) => i && !(d > byX[i - 1]))) problems.push(`${step}: bars out of date order along x`);
    const own = all.filter((b) => !b.hidden && b.v !== null);
    const wanted = cells.filter((c) => c.step === step).length;
    skipped += Math.max(0, wanted - own.length);
    if (wanted - own.length > SKIP_CAP) problems.push(`${step}: ${own.length} bars measured of ${wanted} cells (at most ${SKIP_CAP} fewer)`);
    if (own.length < MIN_FIT_BARS) {
      if (wanted >= MIN_FIT_BARS) problems.push(`${step}: only ${own.length} bars with a visible top`);
      continue;
    }
    const span = Math.max(...own.map((b) => b.x)) - Math.min(...own.map((b) => b.x));
    if (small.has(step)) {
      fits.push({ step, index, small: true, span, own });
      continue;
    }
    const { c, a, k } = fit3(own);
    fits.push({ step, index, c, a, k, floor: c + a * xRef, tilt: a * span, own });
    if (!(k > 0)) {
      problems.push(`${step}: taller values don't draw taller bars (scale ${k.toFixed(4)})`);
      continue;
    }
    for (const b of own) {
      const height = c + a * b.x - b.top;
      const fitted = k * b.v;
      const off = Math.abs(height - fitted);
      if (fitted >= MIN_REPORTED_PX) worst = Math.max(worst, off / fitted);
      if (off > Math.max(HEIGHT_TOLERANCE * fitted, HEIGHT_TOLERANCE_PX)) {
        problems.push(`${step} ${b.day}: ${height.toFixed(1)} px for ${b.value}, the fit gives ${fitted.toFixed(1)} px`);
      }
    }
  }
  if (skipped > SKIP_CAP_TOTAL) problems.push(`${skipped} bars unmeasured over the chart (at most ${SKIP_CAP_TOTAL})`);
  notes.push(`bars unmeasured over the chart: ${skipped} (at most ${SKIP_CAP_TOTAL})`);
  // Scales across steps, nearer to deeper; a small step at the scale of its nearest fitted step.
  const scaled = fits.filter((f) => !f.small && f.k > 0);
  for (let i = 1; i < scaled.length; i++) {
    const [p, q] = [scaled[i - 1], scaled[i]];
    const ratio = q.k / p.k;
    const gap = q.index - p.index;
    if (ratio < K_RATIO[0] ** gap || ratio > K_RATIO[1] ** gap) problems.push(`scale ${q.step}/${p.step} ${ratio.toFixed(3)} outside ${(K_RATIO[0] ** gap).toFixed(3)}..${(K_RATIO[1] ** gap).toFixed(3)}`);
  }
  if (!scaled.length) problems.push("no step could be fitted");
  // The floors of the fitted steps, nearer to deeper: the px between two, per step of depth, may only shrink a
  // little from one pair to the next, so one step standing at the wrong depth (the others fitting) shows.
  const spacings = scaled.slice(1).map((f, i) => (scaled[i].floor - f.floor) / (f.index - scaled[i].index));
  for (let i = 1; i < spacings.length; i++) {
    const ratio = spacings[i] / spacings[i - 1];
    if (!(ratio >= SPACING_RATIO[0] && ratio <= SPACING_RATIO[1])) {
      problems.push(`floor spacing at ${scaled[i + 1].step} is ${ratio.toFixed(2)} of the one before (${spacings[i].toFixed(1)} px, outside ${SPACING_RATIO.join("..")})`);
    }
  }
  notes.push(`floor spacing per step of depth (px): ${spacings.map((x) => x.toFixed(1)).join(", ")}`);
  // A small step: its floor line between those of the fitted steps on either side (by depth), not fitted on its
  // own bars, so a constant extra height (a minimum height) shows; both neighbours must be fitted.
  for (const f of fits.filter((f) => f.small)) {
    const before = scaled.find((s) => s.index === f.index - 1);
    const after = scaled.find((s) => s.index === f.index + 1);
    if (!scaled.length) problems.push(`no fitted scale for small step ${f.step}`);
    else if (f.index === 0 || f.index === table.steps.length - 1) {
      problems.push(`small step ${f.step} is at the ${f.index ? "back" : "front"} of the chart: the seed breaks the check's assumption (a small step between two fitted steps), not a page fault`);
    } else if (!before || !after) problems.push(`small step ${f.step}: its neighbours weren't both fitted, its floor can't be placed`);
    if (!before || !after) {
      f.unscaled = true;
      continue;
    }
    // One step deeper than `before`: its scale between before's and after's.
    const [lo, hi] = [before.k * K_RATIO[0], before.k * K_RATIO[1]];
    const [c, a] = [(before.c + after.c) / 2, (before.a + after.a) / 2];
    Object.assign(f, { c, a, k: (lo + hi) / 2, floor: c + a * xRef, tilt: a * f.span });
    const overs = f.own.map((b) => c + a * b.x - b.top - lo * b.v);
    const meanOver = overs.reduce((sum, o) => sum + o, 0) / overs.length;
    notes.push(`small step ${f.step}'s bars over their scale's height: ${meanOver.toFixed(2)} px on average (allowed ${SMALL_MEAN_OVER_PX.join("..")})`);
    if (meanOver < SMALL_MEAN_OVER_PX[0]) problems.push(`small step ${f.step}: its bars stand ${meanOver.toFixed(2)} px over their scale's height on average, under ${SMALL_MEAN_OVER_PX[0]} px (drawn shorter than their values?)`);
    if (meanOver > SMALL_MEAN_OVER_PX[1]) problems.push(`small step ${f.step}: its bars stand ${meanOver.toFixed(2)} px over their scale's height on average, over ${SMALL_MEAN_OVER_PX[1]} px (its floor at the wrong depth?)`);
    for (const b of f.own) {
      const height = c + a * b.x - b.top;
      if (height < lo * b.v - SMALL_BAR_UNDER_PX || height > hi * b.v + SMALL_BAR_PX) {
        problems.push(`${f.step} ${b.day}: ${height.toFixed(1)} px above its floor for ${b.value}, the scale one step deeper than ${before.step} gives ${(lo * b.v).toFixed(1)}..${(hi * b.v).toFixed(1)} px`);
      }
    }
  }
  const placed = fits.filter((f) => !f.unscaled && (f.small || f.k > 0));
  for (let i = 1; i < placed.length; i++) {
    if (!(placed[i].floor < placed[i - 1].floor)) problems.push(`floor of ${placed[i].step} not above ${placed[i - 1].step}'s`);
  }
  const front = fits.find((f) => f.index === 0);
  if (!front || front.small) problems.push(`the front step ${table.steps[0]} wasn't fitted, so no base could be checked`);
  else if (!(front.k > 0)) problems.push(`the front step ${front.step}'s scale ${front.k.toFixed(4)} isn't above 0, so no base could be checked`);
  else {
    // Each base below the fitted floor line by the bar's top face seen from above (a few px); an offset in every
    // bar's value moves the fitted floor by k·offset and shows here.
    const drops = front.own.map((b) => ({ b, drop: b.bottom - (front.c + front.a * b.x) }));
    notes.push(`front step ${front.step}'s bases below its fitted floor: ${Math.min(...drops.map((d) => d.drop)).toFixed(1)}..${Math.max(...drops.map((d) => d.drop)).toFixed(1)} px (allowed ${BASE_DROP_PX.join("..")})`);
    for (const { b, drop } of drops) {
      if (drop < BASE_DROP_PX[0] || drop > BASE_DROP_PX[1]) problems.push(`${front.step} ${b.day}: base ${drop.toFixed(1)} px below the fitted floor (an offset in every bar?)`);
    }
  }
  const hidden = list.filter((b) => b.hidden).length;
  return {
    problems,
    summary: `bars per step: ${fits.map((f) => `${f.step} ${f.own.length}`).join(", ")}; possibly hidden tops left out: ${hidden}; ` +
      `floor tilt across each step (px): ${fits.map((f) => `${f.step} ${f.unscaled ? "n/a" : f.tilt.toFixed(1)}`).join(", ")}; ` +
      `scale k per step: ${fits.map((f) => `${f.step} ${f.unscaled ? "n/a" : f.k.toFixed(4)}${f.small && !f.unscaled ? " (small: neighbours' floor and scale)" : ""}`).join(", ")}; ` +
      `${notes.map((n) => `${n}; `).join("")}worst error of a bar >= ${MIN_REPORTED_PX} px: ${(worst * 100).toFixed(1)}%`,
  };
}

/* Turns the chart from `from` to `to` with a mouse drag (reduced motion, so it doesn't sway). */
async function turn(page, helpers, from, to) {
  await helpers.drag(page, (to - from) * DRAG_PX_PER_RADIAN);
  await helpers.leave(page);
  await helpers.settled(page);
}

/* The 3D chart with a mouse: every bar found at HEIGHT_YAW (then at the limits while a cell is missing), each
   hovered with the real mouse; its tip against the table and the oracle; then the heights at HEIGHT_YAW. */
export async function checkBarsMouse({ page, lang, expected, helpers }) {
  const table = { ...(await readTable(page)), lang };
  await page.locator(".steps3d canvas").scrollIntoViewIfNeeded();
  await helpers.settled(page);
  await turn(page, helpers, START_YAW, HEIGHT_YAW);
  const hover = ([x, y]) => page.mouse.move(x, y);
  const first = await reachBars(page, helpers, hover, 1);
  const found = new Map(first.bars);
  const misses = [...first.misses];
  const cells = expectedCells(expected, table);
  const heights = await heightProblems(page, first.bars, table, cells, smallSteps(expected));
  await helpers.leave(page);
  let yaw = HEIGHT_YAW;
  for (const other of OTHER_YAWS) {
    if (!missingCells(cells, found.keys(), lang).length) break;
    await turn(page, helpers, yaw, other);
    yaw = other;
    const more = await reachBars(page, helpers, hover, STRIDE, found);
    for (const [text, bar] of more.bars) if (!found.has(text)) found.set(text, bar);
    misses.push(...more.misses);
    await helpers.leave(page);
  }
  const values = valueProblems(found.keys(), table, expected);
  const gone = missingCells(cells, found.keys(), lang);
  await helpers.shot(page, "values-bars-mouse");
  return {
    bars: [values.length === 0 && gone.length === 0 && misses.length === 0,
      `${found.size} bars found (${first.bars.size} at yaw ${HEIGHT_YAW}), ${cells.length} cells with a value; ` +
      `tip values != table/oracle: ${values.length ? values.slice(0, 3).join("; ") : "none"}; cells no bar reached: ${gone.length ? gone.map((c) => `${c.step} ${c.date}`).join(", ") : "none"}; ` +
      `real hover didn't show the probed tip: ${misses.length ? misses.slice(0, 3).join("; ") : "none"}`],
    heights: [heights.problems.length === 0, `${heights.summary}; tolerance ${HEIGHT_TOLERANCE * 100}% or ${HEIGHT_TOLERANCE_PX} px; ${heights.problems.length ? heights.problems.slice(0, 4).join("; ") : "every bar within it"}`],
  };
}

/* The 3D chart by touch on the phone (a tap can't turn it): every bar the probe finds, tapped for real. */
export async function checkBarsTouch({ page, lang, expected, helpers }) {
  const table = { ...(await readTable(page)), lang };
  await page.locator(".steps3d canvas").scrollIntoViewIfNeeded();
  await helpers.frames(page, 3);
  const { bars, misses } = await reachBars(page, helpers, ([x, y]) => page.touchscreen.tap(x, y), STRIDE);
  const values = valueProblems(bars.keys(), table, expected);
  await helpers.shot(page, "values-bars-touch");
  return [bars.size > 0 && values.length === 0 && misses.length === 0,
    `${bars.size} of ${expectedCells(expected, table).length} bars reachable at the phone's fixed angle, each tapped; tip values != table/oracle: ${values.length ? values.slice(0, 3).join("; ") : "none"}; tap didn't show the probed tip: ${misses.length ? misses.slice(0, 3).join("; ") : "none"}`];
}
