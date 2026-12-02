/* The value checks of check.mjs (run with --expected <file>, the JSON seed.py writes): the figures the dashboard
   plots must equal the oracle seed.py computed from the rows it wrote. The time per step's table, every bar of
   the 3D chart (its tip, by mouse hover and by tap, and its height against the others of its step), and each
   day's tip of the questions-per-day and daily-spending columns. */

// A bar's height is measured at yaw 0, where the bars of one step stand at one depth, so their screen heights
// are proportional to their values up to perspective. Measured on the seed with SwiftShader at 1536 px: the
// largest error of a bar 7 px or taller against the fit of its step was 5.0%, a 2-5 px bar's 0.44 px.
export const HEIGHT_TOLERANCE = 0.08; // of the bar's fitted height
export const HEIGHT_TOLERANCE_PX = 1; // for the smallest bars, where a pixel is most of the bar
const MIN_FIT_BARS = 4; // measurable bars a step needs for its fit
const MIN_WIDTH_SHARE = 0.6; // a bar seen narrower than this share of its step's typical width is mostly hidden
const DRAG_PX_PER_RADIAN = 160; // steps3d.js's
const START_YAW = -0.22; // steps3d.js's
const OTHER_YAWS = [-1.1, 0.5]; // steps3d.js's limits, for bars hidden at yaw 0

const LABEL = {
  pt: (iso) => `${iso.slice(8, 10)}/${iso.slice(5, 7)}`,
  en: (iso) => `${iso.slice(5, 7)}/${iso.slice(8, 10)}`,
};
const GROUPING = { pt: ".", en: "," };

/* "1.120 ms" (pt) or "1,120 ms" (en) as 1120; "—" as null. */
export function parseMs(text, lang) {
  const t = text.trim();
  if (t === "—") return null;
  return Number(t.replace(/\s*ms$/, "").split(GROUPING[lang]).join(""));
}
const parseCount = (text, lang) => Number(text.trim().split(GROUPING[lang]).join(""));
/* "US$ 0,02525" (pt) or "US$ 0.02525" (en) in millionths of a dollar. */
function parseCost(text, lang) {
  let t = text.trim().replace(/^US\$\s*/, "");
  t = lang === "pt" ? t.split(".").join("").replace(",", ".") : t.split(",").join("");
  return Math.round(Number(t) * 1e6);
}
const micro = (s) => Math.round(Number(s) * 1e6);
const tipParts = (text) => {
  const m = text.match(/^(.+) · (\S+) (.+)$/);
  return m ? { step: m[1], day: m[2], value: m[3] } : null;
};

/* The time per step's table as the page holds it. */
const readTable = (page) =>
  page.evaluate(() => {
    const t = document.querySelector("table.steps-table");
    if (!t) return null;
    const steps = [...t.querySelectorAll("thead th[data-step]")].map((h) => h.dataset.step);
    const rows = [...t.tBodies[0].rows].map((row) => ({
      day: row.cells[0].textContent.trim(),
      cells: [...row.querySelectorAll("td")].map((c) => ({ text: c.textContent.trim(), ms: c.dataset.ms ?? null })),
    }));
    return { steps, rows };
  });

/* The page's last day of the time per step must be the oracle's today (a seed of another UTC day can't match). */
export async function sameDay(expected, page, lang) {
  const table = await readTable(page);
  const last = table?.rows.at(-1)?.day;
  return last === LABEL[lang](expected.today) ? null : `the page's last day is ${last}, the expected file's ${LABEL[lang](expected.today)}`;
}

export async function checkTable({ page, lang, expected }) {
  const table = await readTable(page);
  if (!table) return [false, "no time per step table"];
  const days = Object.keys(expected.step_ms);
  const wantDays = days.map(LABEL[lang]);
  const gotDays = table.rows.map((r) => r.day);
  const problems = [];
  if (JSON.stringify(table.steps) !== JSON.stringify(expected.steps)) problems.push(`steps ${table.steps.join(",")} != ${expected.steps.join(",")}`);
  if (JSON.stringify(gotDays) !== JSON.stringify(wantDays)) problems.push(`days ${gotDays.join(",")} != ${wantDays.join(",")}`);
  let cells = 0;
  table.rows.forEach((row, d) => {
    const want = expected.step_ms[days[d]] ?? {};
    row.cells.forEach((cell, s) => {
      cells++;
      const step = table.steps[s];
      const value = want[step] ?? null;
      const shown = parseMs(cell.text, lang);
      const ms = cell.ms === null ? null : Number(cell.ms);
      if (shown !== value || ms !== value) problems.push(`${step} ${row.day}: "${cell.text}" data-ms=${cell.ms}, expected ${value ?? "—"}`);
    });
  });
  return [problems.length === 0, problems.length ? problems.slice(0, 5).join("; ") : `${table.rows.length} days x ${table.steps.length} steps, ${cells} cells equal the oracle`];
}

/* Every point of the chart's canvas, probed by a pointerup of type touch dispatched on the chart (the handler a
   tap runs, which raycasts at once, without waiting for a frame): the tip each point opens, with its points. */
const probeAll = (page, step = 1) =>
  page.evaluate((step) => {
    const host = document.querySelector(".steps3d");
    const tip = host.querySelector(".tip");
    const r = host.querySelector("canvas").getBoundingClientRect();
    const out = {};
    for (let y = Math.ceil(r.top); y < r.bottom; y += step) {
      for (let x = Math.ceil(r.left); x < r.right; x += step) {
        host.dispatchEvent(new PointerEvent("pointerup", { pointerType: "touch", clientX: x, clientY: y, bubbles: true }));
        if (!tip.hidden) (out[tip.textContent.trim()] ||= []).push([x, y]);
      }
    }
    tip.hidden = true;
    return out;
  }, step);

const probeAt = (page, points) =>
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

/* A bar's point to hover or tap: the one of its points nearest their middle. */
function middle(points) {
  const mx = points.reduce((s, p) => s + p[0], 0) / points.length;
  const my = points.reduce((s, p) => s + p[1], 0) / points.length;
  return points.reduce((best, p) => (Math.hypot(p[0] - mx, p[1] - my) < Math.hypot(best[0] - mx, best[1] - my) ? p : best));
}

/* Turns the chart to `yaw` with a mouse drag from its start yaw (reduced motion, so it doesn't sway). */
async function turnTo(page, helpers, yaw, current) {
  const canvas = page.locator(".steps3d canvas");
  const box = await canvas.boundingBox();
  const cx = box.x + box.width / 2;
  const cy = box.y + box.height / 2;
  const dx = (yaw - current) * DRAG_PX_PER_RADIAN;
  await page.mouse.move(cx, cy);
  await page.mouse.down();
  for (let i = 1; i <= 10; i++) await page.mouse.move(cx + (dx * i) / 10, cy);
  await page.mouse.up();
  await page.mouse.move(2, 2);
  await helpers.settled(page);
}

/* The value a bar's tip claims against the table and the oracle; the table's text is what a tip should show. */
function valueProblems(found, table, expected, lang) {
  const problems = [];
  const days = Object.keys(expected.step_ms);
  for (const text of found) {
    const parts = tipParts(text);
    if (!parts) {
      problems.push(`unreadable tip "${text}"`);
      continue;
    }
    const d = table.rows.findIndex((r) => r.day === parts.day);
    const s = table.steps.indexOf(parts.step);
    const cell = d >= 0 && s >= 0 ? table.rows[d].cells[s] : null;
    const want = d >= 0 ? expected.step_ms[days[d]]?.[parts.step] : undefined;
    if (!cell || cell.text !== parts.value || parseMs(parts.value, lang) !== want) {
      problems.push(`${parts.step} ${parts.day}: tip ${parts.value}, table ${cell?.text ?? "none"}, expected ${want ?? "none"}`);
    }
  }
  return problems;
}

/* Least squares of top = c + a·x − k·v over a step's bars (the floor line c + a·x, the scale k). */
function fit(bars) {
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

const median = (values) => [...values].sort((x, y) => x - y)[Math.floor(values.length / 2)];

/* Heights at yaw 0: each bar's top (its highest visible point), the bars whose top may be hidden left out (seen
   much narrower than their step's bars, or with a nearer step's bar just above their top). */
export async function heightProblems(page, scan, table, lang) {
  const bars = Object.entries(scan).map(([text, points]) => {
    const parts = tipParts(text);
    const top = Math.min(...points.map((p) => p[1]));
    const xs = points.filter((p) => p[1] === top).map((p) => p[0]).sort((a, b) => a - b);
    const all = points.map((p) => p[0]);
    return { ...parts, text, x: xs[Math.floor(xs.length / 2)], top, width: Math.max(...all) - Math.min(...all) + 1, v: parseMs(parts.value, lang) };
  });
  const above = await probeAt(page, bars.map((b) => [b.x, b.top - 1]));
  const widths = {};
  for (const b of bars) (widths[b.step] ||= []).push(b.width);
  bars.forEach((b, i) => {
    const nearer = above[i] && table.steps.indexOf(tipParts(above[i])?.step) < table.steps.indexOf(b.step);
    b.hidden = b.width < MIN_WIDTH_SHARE * median(widths[b.step]) || Boolean(nearer);
  });
  const problems = [];
  const summary = [];
  let worst = 0;
  for (const step of table.steps) {
    const list = bars.filter((b) => b.step === step && !b.hidden && b.v !== null);
    if (list.length < MIN_FIT_BARS) {
      problems.push(`${step}: only ${list.length} bars with a visible top`);
      continue;
    }
    const { c, a, k } = fit(list);
    if (!(k > 0)) {
      problems.push(`${step}: taller values don't draw taller bars (scale ${k.toFixed(4)})`);
      continue;
    }
    for (const b of list) {
      b.h = c + a * b.x - b.top;
      b.pred = k * b.v;
      const off = Math.abs(b.h - b.pred);
      if (b.pred >= 7) worst = Math.max(worst, off / b.pred);
      if (off > Math.max(HEIGHT_TOLERANCE * b.pred, HEIGHT_TOLERANCE_PX)) {
        problems.push(`${step} ${b.day}: ${b.h.toFixed(1)} px for ${b.value}, the fit gives ${b.pred.toFixed(1)} px`);
      }
    }
    for (const x of list) {
      for (const y of list) {
        if (x.v >= y.v * (1 + 2 * HEIGHT_TOLERANCE) && !(x.h > y.h)) problems.push(`${step}: ${x.day} (${x.value}) not taller than ${y.day} (${y.value})`);
      }
    }
    summary.push(`${step} ${list.length}`);
  }
  return { problems, summary: `bars measured per step: ${summary.join(", ")}; hidden tops left out: ${bars.filter((b) => b.hidden).length}; worst error of a bar >= 7 px: ${(worst * 100).toFixed(1)}%` };
}

/* The 3D chart with a mouse: every bar found (at yaw 0, then at the limits for any not seen), each found bar
   hovered with the real mouse, its tip against the table and the oracle; then the heights at yaw 0. */
export async function checkBarsMouse({ page, lang, expected, helpers }) {
  const table = await readTable(page);
  await page.locator(".steps3d canvas").scrollIntoViewIfNeeded();
  await helpers.settled(page);
  let yaw = START_YAW;
  await turnTo(page, helpers, 0, yaw);
  yaw = 0;
  const scan0 = await probeAll(page);
  const found = new Map(Object.entries(scan0).map(([t, p]) => [t, { yaw: 0, points: p }]));
  const hoverMiss = [];
  const hover = async (entries) => {
    for (const [text, { points }] of entries) {
      const [x, y] = middle(points);
      await page.mouse.move(x, y);
      const ok = await helpers.until(page, (want) => {
        const tip = document.querySelector(".steps3d .tip");
        return !tip.hidden && tip.textContent.trim() === want;
      }, text);
      if (!ok) hoverMiss.push(text);
    }
    await page.mouse.move(2, 2);
  };
  await hover([...found]);
  const heights = await heightProblems(page, scan0, table, lang);
  const wanted = Object.entries(expected.step_ms).flatMap(([day, by]) =>
    Object.entries(by).filter(([, v]) => v !== null).map(([step]) => `${step} · ${LABEL[lang](day)}`));
  const missing = () => wanted.filter((key) => ![...found.keys()].some((t) => t.startsWith(`${key} `)));
  for (const other of OTHER_YAWS) {
    if (!missing().length) break;
    await turnTo(page, helpers, other, yaw);
    yaw = other;
    const scan = await probeAll(page);
    const fresh = Object.entries(scan).filter(([t]) => !found.has(t)).map(([t, p]) => [t, { yaw: other, points: p }]);
    fresh.forEach(([t, v]) => found.set(t, v));
    await hover(fresh);
  }
  const values = valueProblems([...found.keys()], table, expected, lang);
  const gone = missing();
  await helpers.shot(page, "values-bars-mouse");
  return {
    bars: [values.length === 0 && gone.length === 0 && hoverMiss.length === 0,
      `${found.size} bars found (${[...found.values()].filter((v) => v.yaw === 0).length} at yaw 0), ${wanted.length} cells with a value; ` +
      `tip values != table/oracle: ${values.length ? values.slice(0, 3).join("; ") : "none"}; cells no bar reached: ${gone.length ? gone.join(", ") : "none"}; ` +
      `real hover didn't show the probed tip: ${hoverMiss.length ? hoverMiss.slice(0, 3).join("; ") : "none"}`],
    heights: [heights.problems.length === 0, `${heights.summary}; tolerance ${HEIGHT_TOLERANCE * 100}% or ${HEIGHT_TOLERANCE_PX} px; ${heights.problems.length ? heights.problems.slice(0, 4).join("; ") : "order and ratios within it"}`],
  };
}

/* The 3D chart by touch on the phone (a tap can't turn it): every bar the probe finds, tapped for real. */
export async function checkBarsTouch({ page, lang, expected, helpers }) {
  const table = await readTable(page);
  await page.locator(".steps3d canvas").scrollIntoViewIfNeeded();
  await helpers.frames(page, 3);
  const scan = await probeAll(page);
  const miss = [];
  for (const [text, points] of Object.entries(scan)) {
    const [x, y] = middle(points);
    await page.touchscreen.tap(x, y);
    const ok = await helpers.until(page, (want) => {
      const tip = document.querySelector(".steps3d .tip");
      return !tip.hidden && tip.textContent.trim() === want;
    }, text);
    if (!ok) miss.push(text);
  }
  const values = valueProblems(Object.keys(scan), table, expected, lang);
  const cells = Object.values(expected.step_ms).flatMap((by) => Object.values(by)).filter((v) => v !== null).length;
  await helpers.shot(page, "values-bars-touch");
  return [Object.keys(scan).length > 0 && values.length === 0 && miss.length === 0,
    `${Object.keys(scan).length} of ${cells} bars reachable at the phone's fixed angle, each tapped; tip values != table/oracle: ${values.length ? values.slice(0, 3).join("; ") : "none"}; tap didn't show the probed tip: ${miss.length ? miss.slice(0, 3).join("; ") : "none"}`];
}

/* Each day's tip of a columns chart, hovered with the mouse, against the oracle. */
export async function checkColumns({ page, lang, expected, helpers, kind }) {
  const targets = page.locator(`[data-tip^="${kind}-"]`);
  const n = await targets.count();
  const series = await page.evaluate(() =>
    [...document.querySelectorAll(".p-daily .legend .swatch")].map((s) => [...s.classList].find((c) => c.startsWith("series-"))?.slice(7)));
  const oracle = kind === "daily" ? expected.questions : expected.spend;
  const byLabel = new Map(Object.keys(oracle).map((iso) => [LABEL[lang](iso), iso]));
  const seen = new Set();
  const problems = [];
  for (let i = 0; i < n; i++) {
    const target = targets.nth(i);
    await target.scrollIntoViewIfNeeded();
    await target.hover({ force: true });
    await helpers.until(page, () => document.querySelectorAll(".tip:not([hidden])").length > 0);
    const lines = await page.evaluate(() => {
      const tip = document.querySelector(".tip:not([hidden])");
      return tip ? [...tip.children].map((d) => ({ text: d.textContent.trim(), b: d.querySelector("b")?.textContent ?? null })) : [];
    });
    const day = lines[0]?.text;
    const iso = byLabel.get(day);
    if (!iso) {
      problems.push(`column ${i + 1}: day "${day}" not in the oracle`);
      continue;
    }
    seen.add(iso);
    const figures = lines.slice(1).map((l) => l.b);
    if (kind === "daily") {
      const want = [...series.map((s) => oracle[iso][s]), oracle[iso].total];
      const got = figures.map((f) => (f === null ? null : parseCount(f, lang)));
      if (series.some((s) => !(s in oracle[iso])) || JSON.stringify(got) !== JSON.stringify(want)) problems.push(`${day}: ${JSON.stringify(got)} != ${JSON.stringify(want)} (${series.join(",")},total)`);
    } else {
      const got = figures.length === 1 && figures[0] !== null ? parseCost(figures[0], lang) : null;
      if (got !== micro(oracle[iso])) problems.push(`${day}: ${figures.join(",")} != US$ ${oracle[iso]}`);
    }
  }
  await page.mouse.move(2, 2);
  const unseen = Object.keys(oracle).filter((iso) => !seen.has(iso));
  return [n > 0 && problems.length === 0 && unseen.length === 0,
    `${n} columns hovered, ${seen.size}/${Object.keys(oracle).length} oracle days; ${problems.length ? problems.slice(0, 3).join("; ") : "every tip equals the oracle"}${unseen.length ? `; days without a column: ${unseen.join(",")}` : ""}`];
}
