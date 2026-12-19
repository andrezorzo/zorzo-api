#!/usr/bin/env node
/* Headless browser check of the dashboard's visual layer (F02-T11): the 3D chart and its fallbacks (AC1), the
   chart's mouse and touch behaviour (AC2), the claim/source highlight on the trace (AC3), the light and
   reduced motion (AC4), the columns and timeline tooltips, and console/CSP errors. The T35 checks (F02-T35):
   a throw in the 3D chart's scene setup (AC1, three.js served through a stand-in module), a drag's start
   hiding the chart's tip and glow (AC2), a wide tip inside the chart at 360 px (AC3), the idle chart
   stopping (AC4, its renders counted), the trace's taps per finger and within the slop (AC5, synthetic touch
   pointers), the topic bars lined up across rows (AC6) and a tap on an empty day (AC7). A manual tool, not CI: it
   needs a running dashboard seeded by seed.py (next to this file), and it only reads the pages. Each check
   fails when the thing it claims can't be found or tested.

   With --expected <file> (the JSON seed.py writes and names on stdout), it also checks that the plotted values
   equal the ones seed.py computed from the rows it wrote (values.mjs).

   Usage: node check.mjs <base-url> <trace-id> [--out <dir>] [--expected <file>]
     or:  BASE_URL=... TRACE_ID=... OUT_DIR=... EXPECTED=... node check.mjs
   Screenshots go to <dir> (default: a new folder under the OS temp dir). CHROMIUM_ARGS replaces the
   SwiftShader flags (e.g. CHROMIUM_ARGS="--ignore-gpu-blocklist" for a real GPU). Exit code 1 on any FAIL. */

import { chromium } from "playwright";
import { mkdirSync, mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { parseArgs } from "node:util";
import { GL_ARGS } from "./gl-args.mjs";
import { checkBarsMouse, checkBarsTouch, checkColumns, checkTable, dayNote } from "./values.mjs";

const USAGE = `usage: node check.mjs <base-url> <trace-id> [--out <dir>] [--expected <file>]
  e.g. node check.mjs http://127.0.0.1:8001 <the trace id seed.py printed> --expected <the file it named>
  (or set BASE_URL, TRACE_ID, OUT_DIR and EXPECTED; CHROMIUM_ARGS overrides the SwiftShader flags)`;

const { values: opts, positionals } = parseArgs({
  allowPositionals: true,
  options: { out: { type: "string" }, expected: { type: "string" }, help: { type: "boolean", short: "h" } },
});
if (opts.help) {
  console.log(USAGE);
  process.exit(0);
}
const BASE = (positionals[0] ?? process.env.BASE_URL ?? "").replace(/\/$/, "");
const TRACE = positionals[1] ?? process.env.TRACE_ID ?? "";
if (!BASE || !TRACE) {
  console.error(USAGE);
  process.exit(2);
}
const outArg = opts.out ?? process.env.OUT_DIR;
const expectedArg = opts.expected ?? process.env.EXPECTED;
let EXPECTED = null;
if (expectedArg) {
  try {
    EXPECTED = JSON.parse(readFileSync(expectedArg, "utf8"));
  } catch (error) {
    console.error(`can't read the expected values ${expectedArg}: ${error.message}`);
    process.exit(2);
  }
}

const NO_GL_ARGS = ["--disable-webgl", "--disable-3d-apis"];
const DESKTOP = { viewport: { width: 1536, height: 864 } };
const PHONE = { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 };
const NARROW = { ...PHONE, viewport: { width: 360, height: 800 } }; // the narrowest phone the layout serves
const LANGS = ["pt", "en"];
// The pages' localized strings the checks look for.
const COPY = {
  pt: { touchHint: "toque numa barra", started: "começou em" },
  en: { touchHint: "tap a bar", started: "started at" },
};
const STEP_DAYS = 14; // rows of the time per step table
const WAIT_MS = 3000; // the longest wait for a state (a tip, a class, a scroll)
const STILL_MS = 1000; // how long a still beam must stay still
const STILL_GAP_MS = 500; // between the two shots of a pair that must match: frames alone are close in time
const SWIPE_PX = 120;
const DRAG_PX = 150;
const DRAG_STEPS = 10;
const SETTLE_TRIES = 15; // screenshots of the chart until two in a row match
const PIXEL_DELTA = 16; // levels of a channel that count as a changed pixel
// The chart counts as drawn when this share of its canvas area changes to a step's colour (within STEP_DISTANCE,
// RGB). Measured on the seed with SwiftShader: real bars 0.275, every bar at its minimum height 0.067, no bars 0.
const DRAWN_SHARE = 0.15;
const STEP_DISTANCE = 80;
const STILL_SHARE = 0.001; // two shots of a still area differ in at most this share of pixels
const NOT_A_COLOR = "#010203"; // a canvas's fillStyle before a step colour is set: it stays when the colour is invalid
// Hides what moves behind the chart (the light and the panels' lit rims) while its drawing is compared.
const STILL_RULES = ["svg.light { display: none !important; }", ".panel::before, .panel::after { display: none !important; }"];
// F02-T35. The owner's values come from docs/lld.md section 9, kept here as an oracle independent of the scripts.
const SWAY_IDLE_MS = 10_000; // `SWAY_IDLE`: the idle chart stops rendering this long after it last woke
// Past SWAY_IDLE the chart still eases to the held sway's yaw: a number of frames, not of seconds (EASE is a share
// per frame). Measured: 64 frames on SwiftShader's 3 to 4 frames a second, where the sway's lag is widest; an estimated
// 45 at 60 fps by steps3d.js's EASE and STILL. It must stop within this many renders. The wait is capped too, for a
// browser too slow to draw them (about one frame a second): the check then says the cap ended it.
const EASE_TAIL_FRAMES = 120;
const EASE_WAIT_MS = 150_000;
const COUNT_MS = 2000; // how long the chart's renders are counted, and how long it must render none to have stopped
const POLL_MS = 250; // between two reads of the render count
const TAP_SLOP_PX = 10; // `TAP_SLOP`: the farthest a finger may move and still tap on the trace
const SLOP_STEP_PX = 2; // past or within the slop, by this much
const OLD_TIP_WIDTH = 140; // the fixed width steps3d.js clamped its tip with: AC3 needs a wider tip
const EDGE_SLACK = 0.5; // px of rounding between two boxes' edges
const WIDE_COUNT = "12.345"; // a topic count wider than the seed's, written into one row
const NO_TIP = ".steps3d .tip { visibility: hidden !important; }"; // the chart's tip kept out of its canvas shots
const REAL_THREE = "real"; // the query parameter the three.js stand-in fetches the real module with

const dashUrl = (lang) => `${BASE}/dash/?lang=${lang}`;
const traceUrl = (lang) => `${BASE}/dash/t/${TRACE}?lang=${lang}`;
const fileOf = (url) => new URL(url).pathname.split("/").pop();
const isThree = (url) => fileOf(url).startsWith("three.module");

/* ------------------------------------------------------------------------------------------- results */
const results = [];
function check(name, pass, evidence) {
  const status = pass === null ? "MANUAL" : pass ? "PASS" : "FAIL";
  results.push({ name, status, evidence });
  console.log(`${status}  ${name} — ${evidence}`);
}
/* Runs one check: `fn` returns [pass, evidence]; an error is a FAIL with its message. */
async function attempt(name, fn) {
  try {
    const [pass, evidence] = await fn();
    check(name, pass, evidence);
  } catch (error) {
    check(name, false, `error: ${String(error.message ?? error).split("\n")[0]}`);
  }
}

/* ------------------------------------------------------------------------------------------- preflight */
async function preflight() {
  const missing = [];
  const get = async (url) => {
    try {
      const response = await fetch(url);
      if (response.ok) return response.text();
      missing.push(`${url} answered ${response.status}`);
    } catch (error) {
      missing.push(`${url}: ${error.cause?.code ?? error.message}`);
    }
    return "";
  };
  const dash = await get(dashUrl("pt"));
  const trace = await get(traceUrl("pt"));
  const start = dash.indexOf('class="steps-table"');
  const table = start < 0 ? "" : dash.slice(start, dash.indexOf("</table>", start));
  const rows = (table.match(/<th scope="row"/g) ?? []).length;
  if (rows !== STEP_DAYS) missing.push(`time per step table has ${rows} day rows, not ${STEP_DAYS}`);
  for (const id of ["daily-1", "daily-14", "spend-1"]) if (!dash.includes(`data-tip="${id}"`)) missing.push(id);
  if (![...table.matchAll(/data-ms="([\d.]+)"/g)].some((m) => Number(m[1]) > 0)) missing.push("no time per step cell above 0 ms");
  for (const kind of ["daily", "spend"]) {
    // Each day's segments (`rect.seg`), after its hit area (`rect.hit`, F02-T35); the estimate outline (`rect.est`) after them is not spend.
    const days = [...dash.matchAll(new RegExp(`data-tip="${kind}-\\d+">(?:<title>[^<]*</title>)?(?:<rect class="hit"[^>]*>)?((?:<rect class="seg[^>]*>)*)(?:<rect class="est[^>]*>)*</g>`, "g"))];
    const heights = days.flatMap((m) => [...m[1].matchAll(/height="([\d.]+)"/g)].map((h) => Number(h[1])));
    if (!heights.some((h) => h > 0)) missing.push(`no ${kind} column segment with a height`);
    if (!days.some((m) => m[1] === "")) missing.push(`no ${kind} day without segments`);
  }
  for (const cites of ["1 2", "1", "3", ""]) if (!trace.includes(`data-cites="${cites}"`)) missing.push(`claim citing [${cites}]`);
  for (const n of ["1", "2", "3"]) if (!trace.includes(`data-source="${n}"`)) missing.push(`source row ${n}`);
  if (!/class="wf-row"[^>]*data-tip=/.test(trace)) missing.push("timeline rows with tips");
  if (missing.length) {
    console.error(`seed missing or different (run seed.py on a fresh database): ${missing.join("; ")}`);
    process.exit(1);
  }
}

/* ------------------------------------------------------------------------------------------- helpers */
const errors = [];
// Every page reports CSP violations as console errors, and counts pointercancel events.
const INIT = `document.addEventListener("securitypolicyviolation", (e) => {
  console.error("CSP violation: " + e.violatedDirective + " " + e.blockedURI);
});
window.__cancels = 0;
document.addEventListener("pointercancel", () => window.__cancels++, true);
window.__rejections = 0;
addEventListener("unhandledrejection", () => window.__rejections++);`;
// Counts the 3D chart's renders: three.js clears the canvas once per render.
const COUNT_RENDERS = `window.__renders = 0;
const clear = WebGL2RenderingContext.prototype.clear;
WebGL2RenderingContext.prototype.clear = function (...args) { window.__renders++; return clear.apply(this, args); };`;

/* A context with one watched page; `fn` gets { page, requests, ctx }. Errors (a navigation included) become a
   FAIL under `label`, and the context always closes. */
async function withContext(browser, options, label, fn) {
  const ctx = await browser.newContext(options);
  try {
    await ctx.addInitScript(INIT);
    const page = await ctx.newPage();
    const requests = [];
    page.on("request", (r) => requests.push(r.url()));
    page.on("console", (m) => m.type() === "error" && errors.push(`${label}: ${m.text()}`));
    page.on("pageerror", (e) => errors.push(`${label}: pageerror ${e.message}`));
    await fn({ page, requests, ctx });
  } catch (error) {
    check(`${label}: setup`, false, `error: ${String(error.message ?? error).split("\n")[0]}`);
  } finally {
    await ctx.close();
  }
}

const frames = (page, n = 2) =>
  page.evaluate(
    (n) => new Promise((r) => { const f = (k) => (k ? requestAnimationFrame(() => f(k - 1)) : r()); f(n); }),
    n,
  );
/* Waits for a state in the page; false when it doesn't come within WAIT_MS. */
const until = (page, fn, arg) =>
  page.waitForFunction(fn, arg, { timeout: WAIT_MS }).then(() => true, () => false);
const shot = (page, name) => page.screenshot({ path: join(OUT, `${name}.png`) });
const scrollY = (page) => page.evaluate(() => scrollY);
const visibleTips = (page) =>
  page.evaluate(() => [...document.querySelectorAll(".tip:not([hidden])")].map((t) => t.textContent.trim()));
const chartTipVisible = (page) => page.evaluate(() => !document.querySelector(".steps3d .tip").hidden);
const chartTipHidden = (page) => until(page, () => document.querySelector(".steps3d .tip").hidden);
const linked = (page) =>
  page.evaluate(() =>
    [...document.querySelectorAll(".is-linked")]
      .map((n) => (n.matches("li.claim") ? `claim[${n.dataset.cites}]` : n.matches("tr") ? `row${n.dataset.source}` : `ref${n.dataset.source}`))
      .sort()
      .join(" "),
  );
const linkedIs = (page, want) =>
  until(page, (want) => {
    const names = [...document.querySelectorAll(".is-linked")].map((n) =>
      n.matches("li.claim") ? `claim[${n.dataset.cites}]` : n.matches("tr") ? `row${n.dataset.source}` : `ref${n.dataset.source}`);
    return names.sort().join(" ") === want;
  }, want);

/* Whether the element at (x, y) lies outside `selector` (and the point is on screen). */
const outside = (page, x, y, selector) =>
  page.evaluate(([x, y, selector]) => {
    const hit = document.elementFromPoint(x, y);
    return !!hit && !hit.closest(selector);
  }, [x, y, selector]);

/* A point of the viewport outside `selector`, checked with elementFromPoint. */
async function outsidePoint(page, selector) {
  const { width, height } = page.viewportSize();
  const candidates = [[2, 2], [width - 2, 2], [2, height / 2], [width - 2, height / 2], [2, height - 2], [width / 2, 2]];
  for (const [x, y] of candidates) if (await outside(page, x, y, selector)) return { x, y };
  throw new Error(`no point of the viewport outside ${selector}`);
}

/* A tap on a point outside `selector`, verified first. */
async function tapOutside(page, selector, locator) {
  const box = await locator.boundingBox();
  const x = box.x + 4;
  const y = box.y + box.height / 2;
  if (!(await outside(page, x, y, selector))) throw new Error(`tap point is inside ${selector}`);
  await page.touchscreen.tap(x, y);
}

/* The light: the first beam, the ribbon, and how many panels there are and how many are lit. */
const sampleLight = (page) =>
  page.evaluate(() => {
    const beam = document.querySelector("svg.light path.beam");
    const ribbon = document.querySelector("svg.light .ribbon");
    const panels = [...document.querySelectorAll(".panel")];
    const glows = panels.map((p) => p.style.getPropertyValue("--glow"));
    return {
      beam: !!beam,
      off: beam ? beam.style.strokeDashoffset : null,
      display: beam ? getComputedStyle(beam).display : null,
      ribbon: !!ribbon && getComputedStyle(ribbon).display !== "none",
      count: panels.length,
      lit: glows.filter((g) => Number(g) > 0).length,
      maxGlow: Math.max(0, ...glows.map((g) => Number(g || 0))),
    };
  });

/* Two light samples: now, and once the beam's offset has changed (headless SwiftShader draws only a few frames
   a second, so a fixed gap can fall between two frames); `moved` is false when it doesn't change in WAIT_MS. */
async function beamMove(page) {
  const a = await sampleLight(page);
  const moved = await until(page, (off) => document.querySelector("svg.light path.beam").style.strokeDashoffset !== off, a.off);
  return { a, b: await sampleLight(page), moved };
}

const PROBE_ROWS = [0.5, 0.25, 0.75, 0.1, 0.9]; // where pointOn tries a target, as fractions of its height

const STILL_FRAMES = 2; // frames the page's scroll position must hold before a hover or tap
const SETTLE_MS = 10_000; // the longest wait for the page to stop scrolling (a few frames at SwiftShader's rate)

/* Waits until the page's scroll position (both axes) holds for STILL_FRAMES frames; throws when it hasn't after
   SETTLE_MS (still moving, or no frames coming). */
async function settleScroll(page) {
  const settled = await page.evaluate(([still, ms]) => new Promise((resolve) => {
    let done = false;
    const finish = (value) => { done = true; resolve(value); };
    setTimeout(() => finish(false), ms); // a timer, so the limit holds when no frame comes
    let last = `${scrollX},${scrollY}`;
    let held = 0;
    const tick = () => {
      if (done) return;
      const now = `${scrollX},${scrollY}`;
      held = now === last ? held + 1 : 0;
      last = now;
      if (held >= still) finish(true);
      else requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }), [STILL_FRAMES, SETTLE_MS]);
  if (!settled) throw new Error(`the page's scroll position didn't hold for ${STILL_FRAMES} frames within ${SETTLE_MS} ms`);
}

/* Scrolls `locator` into view on a still page, and waits for that scroll to end: tips.js closes every tip on scroll,
   and a scroll's event lands a frame after the move, so a hover or tap during a scroll (this one, or a fling or wheel
   left over from an earlier step, which could also carry the target away) would have its tip closed. */
async function intoView(page, locator) {
  await settleScroll(page);
  await locator.scrollIntoViewIfNeeded();
  await settleScroll(page);
}

/* A point on the target's middle column where elementFromPoint hits it or a child; throws naming the cover
   otherwise (a forced hover would hide a covered target). */
async function pointOn(locator) {
  const found = await locator.evaluate((target, rows) => {
    const r = target.getBoundingClientRect();
    const x = r.left + r.width / 2;
    const y = rows.map((f) => r.top + r.height * f).find((y) => target.contains(document.elementFromPoint(x, y)));
    if (y !== undefined) return { x, y };
    const el = document.elementFromPoint(x, r.top + r.height / 2);
    return { covered: el ? `${el.tagName.toLowerCase()}.${[...el.classList].join(".")}` : "nothing" };
  }, PROBE_ROWS);
  if (found.covered) throw new Error(`tip target covered by ${found.covered} at its centre`);
  return found;
}

/* Hovers a tip target, then leaves to a point outside every target: the tip shown, and hidden after. */
async function hoverTip(page, locator) {
  await intoView(page, locator);
  const { x, y } = await pointOn(locator);
  await page.mouse.move(x, y);
  const shownOk = await until(page, () => document.querySelectorAll(".tip:not([hidden])").length > 0);
  const tips = await visibleTips(page);
  const away = await outsidePoint(page, "[data-tip], .steps3d");
  return {
    tips,
    shownOk,
    leave: async () => {
      await page.mouse.move(away.x, away.y);
      return until(page, () => document.querySelectorAll(".tip:not([hidden])").length === 0);
    },
  };
}

/* The first point of a grid over the chart's canvas where the pointer opens the chart's tip, by mouse hover or
   by tap (a tap that opens it leaves it open). */
/* The points of a grid of `cols` by `rows` over the chart, as fractions of its box: each column's x from
   `columnX`, the rows evenly from `y0` to `y1`. `rowsFirst` walks each row left to right from the top;
   otherwise each column from the right, top to bottom. */
function gridPoints(cols, rows, columnX, [y0, y1], rowsFirst) {
  const point = (ix, iy) => [columnX(ix), y0 + ((y1 - y0) * iy) / (rows - 1)];
  const points = [];
  if (rowsFirst) {
    for (let iy = 0; iy < rows; iy++) for (let ix = 0; ix < cols; ix++) points.push(point(ix, iy));
  } else {
    for (let ix = cols - 1; ix >= 0; ix--) for (let iy = 0; iy < rows; iy++) points.push(point(ix, iy));
  }
  return points;
}

// The default scan: 15 columns over the chart's middle 70%, 10 rows over its lower part, row by row.
const SCAN_COLS = 15;
const SCAN_ROWS = 10;
const [SCAN_X0, SCAN_X1] = [0.15, 0.85];
const SCAN_Y = [0.4, 0.85]; // the rows' span, the T35 AC3 scan's too
const SCAN_GRID = gridPoints(
  SCAN_COLS,
  SCAN_ROWS,
  (ix) => SCAN_X0 + ((SCAN_X1 - SCAN_X0) * ix) / (SCAN_COLS - 1),
  SCAN_Y,
  true,
);

/* Hovers or taps the chart at each point of `grid` (as `gridPoints` gives them) until `accept(page)` gives a
   value: by default the default scan, until the tip shows. Returns the point and that value, or null; a point
   outside the viewport is skipped. */
async function scanGrid(page, pointer, grid = SCAN_GRID, accept = chartTipVisible) {
  const box = await page.locator(".steps3d canvas").boundingBox();
  const height = page.viewportSize().height;
  for (const [fx, fy] of grid) {
    const x = box.x + box.width * fx;
    const y = box.y + box.height * fy;
    if (y < 0 || y > height) continue;
    if (pointer === "mouse") await page.mouse.move(x, y);
    else await page.touchscreen.tap(x, y);
    await frames(page, pointer === "mouse" ? 3 : 1);
    const found = await accept(page);
    if (found) return { x, y, found };
  }
  return null;
}

/* A touch swipe through CDP touch events (the browser turns the move into a scroll and sends pointercancel);
   `dy` < 0 moves the finger up, scrolling the page down. */
async function swipe(page, cdp, x, y, dy) {
  const at = (i) => [{ x: Math.round(x), y: Math.round(y + (dy * i) / DRAG_STEPS) }];
  await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: at(0) });
  for (let i = 1; i <= DRAG_STEPS; i++) {
    await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: at(i) });
    await frames(page, 1);
  }
  await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
  await frames(page, 3);
}

/* How many pixels of two same-size PNGs differ by more than PIXEL_DELTA in a channel (`changed`), and how many of
   those are, in `a`, within STEP_DISTANCE of one of `colors` (`near`); decoded in a blank page of the context
   (compositing alone shifts a few levels, so equal-looking shots aren't byte-equal). */
async function pixelDiff(ctx, a, b, colors = []) {
  const blank = await ctx.newPage();
  try {
    return await blank.evaluate(async ([a, b, delta, colors, distance, notAColor]) => {
      const pixels = async (b64) => {
        const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
        const bitmap = await createImageBitmap(new Blob([bytes], { type: "image/png" }));
        const canvas = new OffscreenCanvas(bitmap.width, bitmap.height);
        const g = canvas.getContext("2d");
        g.drawImage(bitmap, 0, 0);
        return g.getImageData(0, 0, bitmap.width, bitmap.height).data;
      };
      const probe = new OffscreenCanvas(1, 1).getContext("2d");
      const rgb = colors.map((color) => {
        probe.fillStyle = notAColor;
        probe.fillStyle = color;
        if (probe.fillStyle === notAColor) throw new Error(`step colour "${color}" isn't a colour the canvas reads`);
        probe.fillRect(0, 0, 1, 1);
        return [...probe.getImageData(0, 0, 1, 1).data.slice(0, 3)];
      });
      const [pa, pb] = [await pixels(a), await pixels(b)];
      let changed = 0;
      let near = 0;
      let max = 0;
      for (let i = 0; i < pa.length; i += 4) {
        const d = Math.max(Math.abs(pa[i] - pb[i]), Math.abs(pa[i + 1] - pb[i + 1]), Math.abs(pa[i + 2] - pb[i + 2]));
        max = Math.max(max, d);
        if (d <= delta) continue;
        changed++;
        if (rgb.some(([r, g, b]) => Math.hypot(pa[i] - r, pa[i + 1] - g, pa[i + 2] - b) < distance)) near++;
      }
      return { changed, near, total: pa.length / 4, max };
    }, [a.toString("base64"), b.toString("base64"), PIXEL_DELTA, colors, STEP_DISTANCE, NOT_A_COLOR]);
  } finally {
    await blank.close();
  }
}

/* A mouse drag across the chart's canvas from its middle, `dx` px to the right. */
async function drag(page, dx) {
  const box = await page.locator(".steps3d canvas").boundingBox();
  const cx = box.x + box.width / 2;
  const cy = box.y + box.height / 2;
  await page.mouse.move(cx, cy);
  await page.mouse.down();
  for (let i = 1; i <= DRAG_STEPS; i++) await page.mouse.move(cx + (dx * i) / DRAG_STEPS, cy);
  await page.mouse.up();
}

/* The mouse moved to a point outside the charts. */
async function leave(page) {
  const away = await outsidePoint(page, "[data-tip], .steps3d");
  await page.mouse.move(away.x, away.y);
}

/* Whether the chart's tip comes to show `text`. */
const tipShows = (page, text) =>
  until(page, (want) => {
    const tip = document.querySelector(".steps3d .tip");
    return !tip.hidden && tip.textContent.trim() === want;
  }, text);

/* Screenshots of the chart's canvas until two in a row match (the eased turn has stopped). */
async function settled(page) {
  const canvas = page.locator(".steps3d canvas");
  let last = await canvas.screenshot();
  for (let i = 0; i < SETTLE_TRIES; i++) {
    await frames(page, 3);
    const next = await canvas.screenshot();
    if (Buffer.compare(last, next) === 0) return next;
    last = next;
  }
  throw new Error("the chart never stopped moving");
}

const tableState = (page) =>
  page.evaluate(() => {
    const t = document.querySelector("table.steps-table");
    const r = t.getBoundingClientRect();
    const cs = getComputedStyle(t);
    const hit = document.elementFromPoint(r.left + r.width / 2, r.top + Math.min(r.height / 2, 20));
    return {
      sr: t.classList.contains("sr"),
      w: Math.round(r.width),
      h: Math.round(r.height),
      rows: t.tBodies[0].rows.length,
      clipped: cs.position === "absolute" && /rect\(0(px)?,? 0(px)?,? 0(px)?,? 0(px)?\)/.test(cs.clip),
      hit: t.contains(hit),
    };
  });

/* Runs `fn` on a page held still: reduced motion, and the STILL_RULES and `extra` rules added through the CSSOM
   (which the page's CSP allows, unlike a <style> tag); undone in `finally`, whatever happens in between. */
async function heldStill(page, extra, fn) {
  let added = 0;
  try {
    await page.emulateMedia({ reducedMotion: "reduce" });
    added = await page.evaluate((rules) => {
      const sheet = [...document.styleSheets].find((s) => s.href);
      rules.forEach((rule) => sheet.insertRule(rule, sheet.cssRules.length));
      return rules.length;
    }, [...STILL_RULES, ...extra]);
    return await fn();
  } finally {
    await page.evaluate((n) => {
      const sheet = [...document.styleSheets].find((s) => s.href);
      for (let i = 0; i < n; i++) sheet.deleteRule(sheet.cssRules.length - 1);
    }, added);
    await page.emulateMedia({ reducedMotion: "no-preference" });
  }
}

/* How many times the 3D chart renders over `ms` (COUNT_RENDERS). */
async function rendersOver(page, ms) {
  const before = await page.evaluate(() => window.__renders);
  await sleep(ms);
  return (await page.evaluate(() => window.__renders)) - before;
}

/* A synthetic touch pointer event of finger `id` at (x, y), dispatched on the element there, so no browser
   gesture sends a pointercancel; returns the claim or source row under the point, "" when there is none. */
const finger = (page, type, id, x, y) =>
  page.evaluate(([type, id, x, y]) => {
    const target = document.elementFromPoint(x, y);
    if (!target) throw new Error(`no element at (${x}, ${y})`);
    target.dispatchEvent(new PointerEvent(type, { pointerId: id, pointerType: "touch", clientX: x, clientY: y, bubbles: true, cancelable: true, composed: true }));
    const node = target.closest("li.claim[data-cites], tr[data-source]");
    return node ? (node.matches("li.claim") ? `claim[${node.dataset.cites}]` : `row${node.dataset.source}`) : "";
  }, [type, id, x, y]);

/* The three.js stand-in of T35 AC1: the real module (fetched with REAL_THREE, which the route lets through), its
   WebGLRenderer recording `dispose`, and a GridHelper (built by the scene setup after the renderer) that throws. */
const threeStandIn = (real) => `import * as THREE from ${JSON.stringify(real)};
export * from ${JSON.stringify(real)};
export class WebGLRenderer extends THREE.WebGLRenderer {
  constructor(...args) {
    super(...args);
    const dispose = this.dispose; // an own property three.js sets in its constructor, not a method to override
    this.dispose = () => { globalThis.__disposed = (globalThis.__disposed ?? 0) + 1; return dispose.call(this); };
  }
}
export class GridHelper {
  constructor() { globalThis.__thrown = true; throw new Error("forced throw in the scene setup (T35 AC1)"); }
}`;

/* ------------------------------------------------------------------------------------------- run */
await preflight();
const OUT = outArg ? (mkdirSync(outArg, { recursive: true }), outArg) : mkdtempSync(join(tmpdir(), "dashboard-browser-check-"));
const want12 = "ref1 ref2 row1 row2";

const gl = await chromium.launch({ args: GL_ARGS });
let renderer = "unknown";
try {
  const probe = await gl.newPage();
  renderer = await probe.evaluate(() => {
    const ctx = document.createElement("canvas").getContext("webgl2");
    if (!ctx) return "no WebGL 2";
    const info = ctx.getExtension("WEBGL_debug_renderer_info");
    return info ? ctx.getParameter(info.UNMASKED_RENDERER_WEBGL) : ctx.getParameter(ctx.RENDERER);
  });
  await probe.close();
  console.log(`GL: ${renderer} (args: ${GL_ARGS.join(" ")})`);

  for (const lang of LANGS) {
    await withContext(gl, DESKTOP, `dash ${lang} desktop`, async ({ page, requests, ctx }) => {
      await page.goto(dashUrl(lang), { waitUntil: "networkidle" });

      await attempt(`AC1 [${lang}] WebGL: chart draws, table sr-hidden, three.js fetched`, async () => {
        await page.waitForSelector(".panel.is-3d", { timeout: WAIT_MS * 5 });
        const away = await outsidePoint(page, ".steps3d");
        await page.mouse.move(away.x, away.y);
        const canvas = page.locator(".steps3d canvas");
        await canvas.scrollIntoViewIfNeeded();
        // Everything else in the area held still (heldStill): no sway, no beam, no lit rim.
        const blank = (on) => page.evaluate((on) => (document.querySelector(".steps3d canvas").style.visibility = on ? "hidden" : ""), on);
        const box = await canvas.boundingBox();
        let shown, shownAgain, hidden, hiddenAgain;
        await heldStill(page, [], async () => {
          try {
            await settled(page);
            shown = await page.screenshot({ clip: box });
            await frames(page, 3);
            await sleep(STILL_GAP_MS);
            shownAgain = await page.screenshot({ clip: box });
            await blank(true);
            await frames(page, 2);
            hidden = await page.screenshot({ clip: box });
            await frames(page, 3);
            await sleep(STILL_GAP_MS);
            hiddenAgain = await page.screenshot({ clip: box });
          } finally {
            await blank(false);
          }
        });
        const colors = await page.evaluate(() =>
          [...document.querySelectorAll(".steps-legend .swatch")].map((w) => getComputedStyle(w).getPropertyValue("--step-color").trim()));
        const chartMoved = await pixelDiff(ctx, shown, shownAgain);
        const backgroundMoved = await pixelDiff(ctx, hidden, hiddenAgain);
        const still = chartMoved.changed <= chartMoved.total * STILL_SHARE && backgroundMoved.changed <= backgroundMoved.total * STILL_SHARE;
        const diff = await pixelDiff(ctx, shown, hidden, colors);
        const drew = still && colors.length > 0 && diff.near > diff.total * DRAWN_SHARE;
        const t = await tableState(page);
        const three = requests.filter(isThree).length;
        const legend = await page.locator(".steps-legend").isVisible();
        await shot(page, `ac1-webgl-${lang}`);
        return [
          drew && t.sr && t.clipped && !t.hit && t.rows === STEP_DAYS && three === 1 && legend,
          `still: chart ${chartMoved.changed} px and background ${backgroundMoved.changed} px moved between two shots; shown vs hidden: ${diff.changed}/${diff.total} px differ, ${diff.near} of them near the ${colors.length} step colours (share ${(diff.near / diff.total).toFixed(3)}, needs >${DRAWN_SHARE}), drawn=${drew}; table in DOM (${t.rows} rows) sr=${t.sr}, absolute+clip 0=${t.clipped}, hit-testable=${t.hit}; legend=${legend}; three requests=${three}`,
        ];
      });

      await attempt(`T6 [${lang}] columns tooltips (mouse)`, async () => {
        const out = [];
        for (const id of ["daily-1", "spend-1"]) {
          const col = page.locator(`[data-tip="${id}"]`);
          const titles = await col.locator(":scope > title").count();
          const tip = await hoverTip(page, col);
          await shot(page, `t6-columns-${id}-${lang}`);
          const hidden = await tip.leave();
          out.push({ id, ok: tip.shownOk && tip.tips.length === 1 && /\d/.test(tip.tips[0]), text: (tip.tips[0] ?? "").slice(0, 50), hidden, titles });
        }
        return [out.every((o) => o.ok && o.hidden && o.titles === 0),
          out.map((o) => `${o.id}: "${o.text}" hides on leave=${o.hidden} <title>s=${o.titles}`).join("; ")];
      });

      if (lang !== "pt") return;

      await attempt("AC2 mouse: hover shows tip, leave hides it", async () => {
        await page.locator(".steps3d").scrollIntoViewIfNeeded();
        const bar = await scanGrid(page, "mouse");
        if (!bar) throw new Error("no bar found under the grid of hover points");
        const text = (await page.locator(".steps3d .tip").textContent()).trim();
        await shot(page, "ac2-mouse-hover");
        const away = await outsidePoint(page, ".steps3d");
        await page.mouse.move(away.x, away.y);
        const hid = await chartTipHidden(page);
        const back = [];
        for (let i = 0; i < 10; i++) {
          await frames(page, 1);
          back.push(await chartTipVisible(page));
        }
        return [/\d/.test(text) && hid && back.every((v) => !v),
          `tip "${text}"; left to (${away.x},${away.y}) outside .steps3d: hidden=${hid}, visible again in ${back.filter(Boolean).length}/10 frames`];
      });

      await attempt("AC4 light SVG: aria-hidden, no text, pointer-events none, links reachable", async () => {
        // The items before may have scrolled the tabs out of the viewport, where elementFromPoint finds nothing.
        await page.locator("a.tab").first().scrollIntoViewIfNeeded();
        const s = await page.evaluate(() => {
          const svg = document.querySelector("svg.light");
          const tab = document.querySelector("a.tab");
          if (!svg || !tab) return null;
          const r = tab.getBoundingClientRect();
          const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
          return { aria: svg.getAttribute("aria-hidden"), text: svg.textContent.trim().length, texts: svg.querySelectorAll("text").length,
            pe: getComputedStyle(svg).pointerEvents, tabHit: tab.contains(hit) };
        });
        if (!s) throw new Error("svg.light or a.tab missing");
        return [s.aria === "true" && s.text === 0 && s.texts === 0 && s.pe === "none" && s.tabHit,
          `aria-hidden=${s.aria} textLen=${s.text} <text>=${s.texts} pointer-events=${s.pe} tab link hit=${s.tabHit}`];
      });

      await attempt("AC4 no reduce: beam moves, rims lit", async () => {
        await page.evaluate(() => scrollTo(0, 0));
        const { a, b, moved } = await beamMove(page);
        // A rim lights when the beam reaches its panel: wait for it, as for the beam's own move.
        const lit = await until(page, () =>
          [...document.querySelectorAll(".panel")].some((p) => Number(p.style.getPropertyValue("--glow")) > 0));
        await shot(page, "ac4-light-motion");
        return [a.beam && a.count > 0 && moved && a.off !== b.off && lit,
          `beam=${a.beam}, panels=${a.count}; dashoffset ${a.off} -> ${b.off}; a rim lit=${lit}`];
      });

      await attempt("AC4 reduce turned on while open: beam stops, rims dark", async () => {
        const { a, b, moved } = await beamMove(page);
        await page.emulateMedia({ reducedMotion: "reduce" });
        await frames(page, 2);
        const c = await sampleLight(page);
        await sleep(STILL_MS);
        const d = await sampleLight(page);
        return [a.beam && a.count > 0 && moved && a.off !== b.off && c.off === d.off && c.lit === 0 && d.lit === 0,
          `beam=${a.beam}, panels=${a.count}; before reduce ${a.off} -> ${b.off}; after reduce ${c.off} -> ${d.off}; lit panels=${d.lit}`];
      });

      await attempt("AC4 reduced motion at load (dash): beam still and hidden, no rim glow, ribbon present", async () => {
        await page.reload({ waitUntil: "networkidle" }); // still emulating reduce
        const a = await sampleLight(page);
        await sleep(STILL_MS);
        const b = await sampleLight(page);
        await shot(page, "ac4-reduced-motion");
        return [a.beam && a.count > 0 && a.off === b.off && a.display === "none" && a.lit === 0 && b.lit === 0 && a.ribbon,
          `beam=${a.beam}, panels=${a.count}; dashoffset ${JSON.stringify(a.off)} -> ${JSON.stringify(b.off)}; beam display=${a.display}; lit=${b.lit}; ribbon=${a.ribbon}`];
      });

      await attempt("AC2 mouse: drag turns the chart (reduced motion, so no sway)", async () => {
        await page.waitForSelector(".panel.is-3d", { timeout: WAIT_MS * 5 });
        const canvas = page.locator(".steps3d canvas");
        await canvas.scrollIntoViewIfNeeded();
        const away = await outsidePoint(page, ".steps3d");
        await page.mouse.move(away.x, away.y);
        const hidden = [await chartTipHidden(page)];
        const before = await settled(page);
        await sleep(STILL_MS / 2);
        hidden.push(await chartTipHidden(page));
        const still = await canvas.screenshot();
        await drag(page, DRAG_PX);
        await page.mouse.move(away.x, away.y);
        hidden.push(await chartTipHidden(page));
        const after = await settled(page);
        await shot(page, "ac2-mouse-drag");
        const stable = Buffer.compare(before, still) === 0;
        const changed = Buffer.compare(before, after) !== 0;
        return [stable && changed && hidden.every(Boolean),
          `tip hidden at the 3 screenshots=${hidden.join(",")}; idle canvas stable=${stable}; after a ${DRAG_PX} px drag changed=${changed}`];
      });
    });

    await withContext(gl, DESKTOP, `trace ${lang} desktop`, async ({ page, requests }) => {
      await page.goto(traceUrl(lang), { waitUntil: "networkidle" });

      await attempt(`T6 [${lang}] trace timeline tooltip (mouse)`, async () => {
        const tip = await hoverTip(page, page.locator(".wf-row[data-tip]").first());
        await shot(page, `t6-timeline-${lang}`);
        const hidden = await tip.leave();
        const text = (tip.tips[0] ?? "").replace(/\s+/g, " ");
        return [tip.shownOk && tip.tips.length === 1 && text.includes(COPY[lang].started) && hidden,
          `tip "${text}"; hidden on leave=${hidden}`];
      });

      await attempt(`AC3 [${lang}] mouse highlight`, async () => {
        const claims = page.locator("li.claim[data-cites]");
        await claims.nth(0).scrollIntoViewIfNeeded();
        await claims.nth(0).hover();
        await linkedIs(page, want12);
        const a = await linked(page);
        await shot(page, `ac3-mouse-claim-${lang}`);
        await page.locator('tr[data-source="1"]').hover();
        await linkedIs(page, "claim[1 2] claim[1] ref1 ref1 row1");
        const b = await linked(page);
        await claims.nth(2).hover();
        await linkedIs(page, "ref3 row3");
        const c = await linked(page);
        await claims.nth(3).hover();
        await linkedIs(page, "");
        const d = await linked(page);
        await claims.nth(0).hover();
        await linkedIs(page, want12);
        const again = await linked(page);
        const away = await outsidePoint(page, "li.claim, tr[data-source]");
        await page.mouse.move(away.x, away.y);
        await linkedIs(page, "");
        const e = await linked(page);
        return [a === want12 && b === "claim[1 2] claim[1] ref1 ref1 row1" && c === "ref3 row3" && d === "" && again === want12 && e === "",
          `claim[1 2] -> {${a}}; row1 -> {${b}}; claim[3] -> {${c}}; claim[] -> {${d}}; claim[1 2] again -> {${again}}; after leave {${e}}`];
      });

      await attempt(`T7 [${lang}] trace never fetches three.js`, async () => {
        const n = requests.filter(isThree).length;
        return [n === 0, `three requests=${n}`];
      });

      if (lang !== "pt") return;
      await attempt("AC4 no reduce (trace): beam moves", async () => {
        const { a, b, moved } = await beamMove(page);
        return [a.beam && a.count > 0 && moved && a.off !== b.off, `beam=${a.beam}, panels=${a.count}; dashoffset ${a.off} -> ${b.off}`];
      });

      await attempt("AC4 reduced motion at load (trace): beam still and hidden, no rim glow, ribbon present", async () => {
        await page.emulateMedia({ reducedMotion: "reduce" });
        await page.reload({ waitUntil: "networkidle" });
        const a = await sampleLight(page);
        await sleep(STILL_MS);
        const b = await sampleLight(page);
        return [a.beam && a.count > 0 && a.off === b.off && a.display === "none" && a.lit === 0 && b.lit === 0 && a.ribbon,
          `beam=${a.beam}, panels=${a.count}; dashoffset ${JSON.stringify(a.off)} -> ${JSON.stringify(b.off)}; beam display=${a.display}; lit=${b.lit}; ribbon=${a.ribbon}`];
      });
    });
  }

  // Touch: one phone context, the dashboard first, then the trace.
  await withContext(gl, PHONE, "phone", async ({ page, ctx }) => {
    const cdp = await ctx.newCDPSession(page);
    await page.goto(dashUrl("pt"), { waitUntil: "networkidle" });
    await page.waitForSelector(".panel.is-3d", { timeout: WAIT_MS * 5 });
    const tipOf = (selector) => page.evaluate((s) => document.querySelector(s)?.textContent.trim() ?? null, selector);
    const head = page.locator("#h-steps");
    let bar = null;
    /* The bar found by the tap scan, back at the scroll position it was found at. */
    /* The bar found by the tap scan, back at the scroll position it was found at, tapped; the chart sways, so
       when the tap misses it the scan finds a bar again (a tap that opens the tip leaves it open). */
    const openBar = async () => {
      if (!bar) throw new Error("no bar found on the phone layout");
      await page.evaluate((y) => scrollTo(0, y), bar.scroll);
      if (!(await until(page, (y) => scrollY === y, bar.scroll))) throw new Error("can't scroll back to the bar");
      await frames(page, 2);
      await page.touchscreen.tap(bar.x, bar.y);
      if (await until(page, () => !document.querySelector(".steps3d .tip").hidden)) return bar;
      const found = await scanGrid(page, "touch");
      if (!found) throw new Error("no bar under the grid any more");
      bar = { ...found, scroll: bar.scroll };
      return bar;
    };

    await attempt("AC2 touch: hint reads 'tap a bar'", async () => {
      const hint = (await page.locator(".steps3d .axis-note").textContent()).trim();
      return [hint.includes(COPY.pt.touchHint), `hint "${hint}"`];
    });

    await attempt("AC2 touch: a tap on a bar shows its tip", async () => {
      // The questions-per-day columns near the top, so the chart below is on screen too.
      await page.evaluate(() => {
        const cols = document.querySelector('[data-tip="daily-1"]').closest(".columns");
        scrollTo(0, scrollY + cols.getBoundingClientRect().top - 60);
      });
      await frames(page, 2);
      const found = await scanGrid(page, "touch");
      bar = found && { ...found, scroll: await scrollY(page) };
      const text = await tipOf(".steps3d .tip");
      await shot(page, "ac2-touch-tap");
      return [!!bar && /\d/.test(text ?? ""), bar ? `tap at (${bar.x | 0},${bar.y | 0}) -> "${text}"` : "no tap on the grid opened the tip"];
    });

    await attempt("AC2 touch: a scroll closes the chart's tip", async () => {
      const { x, y } = await openBar();
      const open = await until(page, () => !document.querySelector(".steps3d .tip").hidden);
      const y0 = await scrollY(page);
      await page.evaluate(() => scrollBy(0, 40));
      const scrolled = await until(page, (y0) => scrollY !== y0, y0);
      const closed = await chartTipHidden(page);
      await page.evaluate(() => scrollBy(0, -40));
      await until(page, (y0) => scrollY === y0, y0);
      return [open && scrolled && closed, `open=${open}; scrollY ${y0} -> moved=${scrolled}; closed=${closed}`];
    });

    await attempt("AC2 touch: a tap outside closes the chart's tip", async () => {
      const { x, y } = await openBar();
      const open = await until(page, () => !document.querySelector(".steps3d .tip").hidden);
      await tapOutside(page, "[data-tip], .steps3d", head);
      const closed = await chartTipHidden(page);
      return [open && closed, `open=${open}; after a tap on #h-steps (outside the charts) closed=${closed}`];
    });

    let firstColumnTip = null;
    await attempt("AC2 touch: bar then a questions-per-day column -> one tip", async () => {
      const { x, y } = await openBar();
      const open = await until(page, () => !document.querySelector(".steps3d .tip").hidden);
      const col = await page.locator('[data-tip="daily-1"]').boundingBox();
      const inView = col.y > 0 && col.y + col.height < PHONE.viewport.height;
      await page.touchscreen.tap(col.x + col.width / 2, col.y + col.height - 3);
      await until(page, () => document.querySelector(".steps3d .tip").hidden);
      const tips = await page.evaluate(() =>
        [...document.querySelectorAll(".tip:not([hidden])")].map((t) => ({ chart: !!t.closest(".steps3d"), text: t.textContent.trim() })));
      await shot(page, "ac2-touch-one-tip");
      firstColumnTip = tips.length === 1 && !tips[0].chart ? tips[0].text : null;
      return [open && inView && firstColumnTip !== null,
        `chart tip open first=${open}; column on screen=${inView}; open tips: ${JSON.stringify(tips.map((t) => (t.chart ? "chart: " : "columns: ") + t.text.slice(0, 30)))}`];
    });

    await attempt("AC2 touch: another column moves the tip, a tap outside closes it", async () => {
      if (firstColumnTip === null) throw new Error("the first column's tip didn't open");
      const col2 = page.locator('[data-tip="daily-14"]');
      if (!(await col2.count())) throw new Error("column daily-14 missing");
      const b = await col2.boundingBox();
      await page.touchscreen.tap(b.x + b.width / 2, b.y + b.height - 3);
      const moved = await until(page, (first) => {
        const open = [...document.querySelectorAll(".tip:not([hidden])")];
        return open.length === 1 && open[0].textContent.trim() !== first;
      }, firstColumnTip);
      const tips = await visibleTips(page);
      await tapOutside(page, "[data-tip], .steps3d", head);
      const closed = await until(page, () => document.querySelectorAll(".tip:not([hidden])").length === 0);
      return [moved && closed, `after daily-14: ${tips.length} tip(s), "${(tips[0] ?? "").slice(0, 30)}" differs from daily-1's=${moved}; closed after a tap outside=${closed}`];
    });

    await attempt("AC2 touch: the page scrolls over the chart after a tap", async () => {
      const { x, y } = await openBar();
      const open = await until(page, () => !document.querySelector(".steps3d .tip").hidden);
      const y0 = await scrollY(page);
      await swipe(page, cdp, x, y, -2 * SWIPE_PX);
      const swiped = await until(page, (y0) => scrollY > y0, y0);
      const y1 = await scrollY(page);
      const box = await page.locator(".steps3d canvas").boundingBox();
      await page.mouse.move(box.x + box.width / 2, Math.max(box.y + 20, 20));
      await page.mouse.wheel(0, 150);
      const wheeled = await until(page, (y1) => scrollY !== y1, y1);
      const y2 = await scrollY(page);
      const touchAction = await page.evaluate(() => getComputedStyle(document.querySelector(".steps3d")).touchAction);
      return [open && swiped && wheeled, `tip open after the tap=${open}; touch-action=${touchAction}; touch swipe over the canvas scrollY ${y0} -> ${y1}; wheel ${y1} -> ${y2}`];
    });

    for (const kind of ["daily", "spend"]) {
      await attempt(`T35 AC7 a tap on an empty day shows its tip (${kind === "daily" ? "questions" : "spending"})`, async () => {
        const id = await page.evaluate((kind) =>
          [...document.querySelectorAll(`[data-tip^="${kind}-"]`)].find((g) => !g.querySelector("rect.seg"))?.dataset.tip ?? null, kind);
        if (!id) throw new Error(`no ${kind} day without segments`);
        const hit = page.locator(`[data-tip="${id}"] > rect.hit`);
        if (!(await hit.count())) throw new Error(`${id} has no rect.hit`);
        await intoView(page, hit);
        const b = await hit.boundingBox();
        const [x, y] = [b.x + b.width / 2, b.y + b.height / 2];
        const under = await page.evaluate(([x, y]) => document.elementFromPoint(x, y)?.closest("[data-tip]")?.dataset.tip ?? null, [x, y]);
        const day = await page.evaluate((id) => document.getElementById(id).cells[0].textContent.trim(), id);
        await page.touchscreen.tap(x, y);
        const shown = await until(page, (day) => {
          const open = [...document.querySelectorAll(".tip:not([hidden])")];
          return open.length === 1 && open[0].firstElementChild?.textContent.trim() === day;
        }, day);
        const tips = await visibleTips(page);
        await shot(page, `t35-ac7-touch-${kind}`);
        const away = await outsidePoint(page, "[data-tip], .steps3d");
        await page.touchscreen.tap(away.x, away.y);
        await until(page, () => document.querySelectorAll(".tip:not([hidden])").length === 0);
        return [under === id && shown, `${id} (${day}): ${b.width.toFixed(1)}x${b.height.toFixed(1)} px target, under its middle ${under}; tip after the tap ${JSON.stringify(tips.map((t) => t.slice(0, 40)))}`];
      });
    }

    // The trace, same phone context.
    await page.goto(traceUrl("pt"), { waitUntil: "networkidle" });
    const claims = page.locator("li.claim[data-cites]");
    const claimOrSource = "li.claim, tr[data-source]";
    const cancels = () => page.evaluate(() => window.__cancels);

    await attempt("AC3 touch: a tap on a claim keeps the highlight", async () => {
      await claims.nth(0).scrollIntoViewIfNeeded();
      const b = await claims.nth(0).boundingBox();
      await page.touchscreen.tap(b.x + 20, b.y + b.height / 2);
      const ok = await linkedIs(page, want12);
      await shot(page, "ac3-touch-tap");
      return [ok, `tap claim[1 2] -> {${await linked(page)}}`];
    });

    await attempt("AC3 touch: scrolling keeps it", async () => {
      const y0 = await scrollY(page);
      await page.evaluate(() => scrollBy(0, 60));
      const moved = await until(page, (y0) => scrollY !== y0, y0);
      await frames(page, 2);
      const now = await linked(page);
      return [moved && now === want12, `scrolled=${moved}; {${now}}`];
    });

    await attempt("AC3 touch: a swipe from outside claims and sources keeps it", async () => {
      // A start point outside claims and sources: if the swipe ended as a tap it would clear the highlight.
      const { width, height } = PHONE.viewport;
      let start = null;
      for (let y = height * 0.3; y < height * 0.9 && !start; y += 20) {
        if (await outside(page, width / 2, y, claimOrSource)) start = { x: width / 2, y };
      }
      if (!start) throw new Error("no start point outside claims and sources");
      const c0 = await cancels();
      const y0 = await scrollY(page);
      await swipe(page, cdp, start.x, start.y, -SWIPE_PX);
      const grew = await until(page, (y0) => scrollY > y0, y0);
      const c1 = await cancels();
      const now = await linked(page);
      return [grew && c1 > c0 && now === want12,
        `start (${start.x},${start.y | 0}) outside claims/sources; scrollY ${y0} -> ${await scrollY(page)}; pointercancel +${c1 - c0}; {${now}}`];
    });

    await attempt("AC3 touch: a swipe starting on another claim keeps it", async () => {
      // If this swipe ended as a tap it would move the highlight to claim[3].
      await claims.nth(2).scrollIntoViewIfNeeded();
      const b = await claims.nth(2).boundingBox();
      const x = b.x + 20;
      const y = b.y + b.height / 2;
      const onClaim = await page.evaluate(([x, y]) => !!document.elementFromPoint(x, y)?.closest('li.claim[data-cites="3"]'), [x, y]);
      if (!onClaim) throw new Error("the swipe's start point isn't on claim[3]");
      const c0 = await cancels();
      const y0 = await scrollY(page);
      await swipe(page, cdp, x, y, -SWIPE_PX);
      const grew = await until(page, (y0) => scrollY > y0, y0);
      const c1 = await cancels();
      const now = await linked(page);
      await shot(page, "ac3-touch-after-swipe");
      return [grew && c1 > c0 && now === want12, `scrollY ${y0} -> ${await scrollY(page)}; pointercancel +${c1 - c0}; {${now}}`];
    });

    await attempt("AC3 touch: a tap on a source row moves it", async () => {
      const row = page.locator('tr[data-source="3"]');
      await row.scrollIntoViewIfNeeded();
      const b = await row.boundingBox();
      await page.touchscreen.tap(b.x + 20, b.y + b.height / 2);
      const ok = await linkedIs(page, "claim[3] ref3 row3");
      return [ok, `tap row3 -> {${await linked(page)}}`];
    });

    await attempt("AC3 touch: a tap elsewhere clears it", async () => {
      const h2 = page.locator("h2").first();
      await h2.scrollIntoViewIfNeeded();
      await frames(page, 2);
      const before = await linked(page);
      await tapOutside(page, claimOrSource, h2);
      const ok = await linkedIs(page, "");
      return [before !== "" && ok, `before the tap {${before}}; after a tap on the first h2: {${await linked(page)}}`];
    });

    await attempt("T6 trace timeline tooltip (touch)", async () => {
      const row = page.locator(".wf-row[data-tip]").first();
      await intoView(page, row);
      const b = await row.boundingBox();
      await page.touchscreen.tap(b.x + b.width / 2, b.y + b.height / 2);
      const shown = await until(page, (want) => [...document.querySelectorAll(".tip:not([hidden])")].some((t) => t.textContent.includes(want)), COPY.pt.started);
      const y0 = await scrollY(page);
      await page.evaluate(() => scrollBy(0, 30));
      await until(page, (y0) => scrollY !== y0, y0);
      const closed = await until(page, () => document.querySelectorAll(".tip:not([hidden])").length === 0);
      return [shown && closed, `tap -> tip with "${COPY.pt.started}"=${shown}; closed after a scroll=${closed}`];
    });

    // T35 AC5: synthetic touch pointers, each finger with its own pointerId.
    const claim3 = "ref3 row3"; // what a tap on claim[3] highlights (AC3 mouse: its mark and its source row)
    const middleLeft = async (locator) => {
      await intoView(page, locator);
      const b = await locator.boundingBox();
      return { x: Math.round(b.x + 20), y: Math.round(b.y + b.height / 2) };
    };
    await attempt("T35 AC5 a second finger keeps the first finger's tap", async () => {
      const a = await middleLeft(claims.nth(2));
      const heading = await page.evaluate(() => {
        const h2 = [...document.querySelectorAll("h2")].find((h) => {
          const r = h.getBoundingClientRect();
          return r.top >= 0 && r.bottom <= innerHeight;
        });
        if (!h2) return null;
        const r = h2.getBoundingClientRect();
        return { x: Math.round(r.left + 4), y: Math.round(r.top + r.height / 2) };
      });
      if (!heading) throw new Error("no h2 on screen beside claim[3]");
      if (await finger(page, "pointerdown", 21, heading.x, heading.y)) throw new Error("the h2 point is on a claim or source");
      await finger(page, "pointerup", 21, heading.x, heading.y); // a tap there clears any highlight
      const before = await linked(page);
      const onA = await finger(page, "pointerdown", 22, a.x, a.y);
      await finger(page, "pointerdown", 23, heading.x, heading.y);
      await finger(page, "pointerup", 23, heading.x, heading.y);
      const afterB = await linked(page);
      await finger(page, "pointerup", 22, a.x, a.y);
      const ok = await linkedIs(page, claim3);
      return [before === "" && onA === "claim[3]" && ok,
        `start {${before}}; finger A down on ${onA}, finger B down and up on an h2 -> {${afterB}}; A up -> {${await linked(page)}}`];
    });

    await attempt("T35 AC5 a move past the slop is not a tap", async () => {
      const start = await linked(page);
      const p = await middleLeft(claims.nth(0));
      const past = TAP_SLOP_PX + SLOP_STEP_PX;
      const within = TAP_SLOP_PX - SLOP_STEP_PX;
      const out = [];
      // Past the slop, lifted there.
      let on = await finger(page, "pointerdown", 31, p.x, p.y);
      const offAt = await finger(page, "pointermove", 31, p.x + past, p.y);
      await finger(page, "pointerup", 31, p.x + past, p.y);
      await frames(page, 2);
      out.push({ what: `down on ${on}, moved ${past} px to ${offAt}, lifted`, now: await linked(page), want: start });
      // Past the slop and back, lifted at the start.
      on = await finger(page, "pointerdown", 32, p.x, p.y);
      await finger(page, "pointermove", 32, p.x + past, p.y);
      await finger(page, "pointermove", 32, p.x, p.y);
      await finger(page, "pointerup", 32, p.x, p.y);
      await frames(page, 2);
      out.push({ what: `down on ${on}, out ${past} px and back, lifted`, now: await linked(page), want: start });
      // Within the slop: a tap.
      on = await finger(page, "pointerdown", 33, p.x, p.y);
      await finger(page, "pointermove", 33, p.x + within, p.y);
      await finger(page, "pointerup", 33, p.x + within, p.y);
      await linkedIs(page, want12);
      out.push({ what: `down on ${on}, moved ${within} px, lifted`, now: await linked(page), want: want12 });
      return [start === claim3 && on === "claim[1 2]" && offAt === "claim[1 2]" && out.every((o) => o.now === o.want),
        `start {${start}}; ${out.map((o) => `${o.what} -> {${o.now}} (want {${o.want}})`).join("; ")}`];
    });
  });

  /* ----------------------------------------------------------------------------------------- F02-T35 */
  await withContext(gl, DESKTOP, "dash pt scene throws", async ({ page, ctx }) => {
    await ctx.route((url) => isThree(url.href) && !url.searchParams.has(REAL_THREE), (route) => {
      const real = new URL(route.request().url());
      real.searchParams.set(REAL_THREE, "1");
      return route.fulfill({ contentType: "text/javascript", body: threeStandIn(real.href) });
    });
    await page.goto(dashUrl("pt"), { waitUntil: "networkidle" });
    await attempt("T35 AC1 [pt] a throw in the scene setup: table shown, renderer disposed, context lost, no rejection", async () => {
      const thrown = await until(page, () => globalThis.__thrown === true);
      await frames(page, 3);
      await sleep(STILL_GAP_MS); // a rejection's or a page error's report is asynchronous
      const s = await page.evaluate(() => ({
        disposed: globalThis.__disposed ?? 0,
        lost: document.querySelector(".steps3d canvas").getContext("webgl2")?.isContextLost() ?? null,
        host: !document.querySelector(".steps3d").hidden,
        is3d: document.querySelector(".p-steps").classList.contains("is-3d"),
        rejections: window.__rejections,
      }));
      const t = await tableState(page);
      const pageErrors = errors.filter((e) => e.startsWith("dash pt scene throws: pageerror"));
      await page.locator("table.steps-table").scrollIntoViewIfNeeded();
      await shot(page, "t35-ac1-scene-throws");
      return [thrown && !t.sr && !t.clipped && t.rows === STEP_DAYS && !s.host && !s.is3d && s.disposed > 0 && s.lost === true && s.rejections === 0 && pageErrors.length === 0,
        `stand-in GridHelper threw=${thrown}; table sr=${t.sr} clipped=${t.clipped} ${t.w}x${t.h}px ${t.rows} rows; chart host shown=${s.host}, is-3d=${s.is3d}; dispose calls=${s.disposed}; context lost=${s.lost}; unhandledrejection=${s.rejections}; page errors=${pageErrors.length}`];
    });
  });

  await withContext(gl, { ...DESKTOP, reducedMotion: "reduce" }, "dash pt drag start", async ({ page, ctx }) => {
    await page.goto(dashUrl("pt"), { waitUntil: "networkidle" });
    await page.waitForSelector(".panel.is-3d", { timeout: WAIT_MS * 5 });
    await attempt("T35 AC2 [pt] a mouse drag's start hides the tip and the glow", async () => {
      await page.locator(".steps3d canvas").scrollIntoViewIfNeeded();
      await leave(page);
      return heldStill(page, [NO_TIP], async () => {
        const unlit = await settled(page);
        const bar = await scanGrid(page, "mouse");
        if (!bar) throw new Error("no bar found under the grid of hover points");
        const lit = await settled(page);
        await page.mouse.down();
        const hidden = await chartTipHidden(page);
        const pressed = await settled(page);
        await page.mouse.up();
        await page.mouse.move(bar.x + 1, bar.y);
        const back = await until(page, () => !document.querySelector(".steps3d .tip").hidden);
        const glow = await pixelDiff(ctx, unlit, lit);
        const gone = await pixelDiff(ctx, unlit, pressed);
        const glowShown = glow.changed > glow.total * STILL_SHARE;
        const glowGone = gone.changed <= gone.total * STILL_SHARE;
        return [glowShown && hidden && glowGone && back,
          `hovered bar at (${bar.x | 0},${bar.y | 0}): ${glow.changed}/${glow.total} px lit; button down: tip hidden=${hidden}, ${gone.changed} px differ from the unlit chart (at most ${Math.floor(gone.total * STILL_SHARE)}); after the button went up a move shows the tip=${back}`];
      });
    });
  });

  await withContext(gl, { ...NARROW, reducedMotion: "reduce" }, "dash pt 360", async ({ page }) => {
    await page.goto(dashUrl("pt"), { waitUntil: "networkidle" });
    await page.waitForSelector(".panel.is-3d", { timeout: WAIT_MS * 5 });
    await attempt("T35 AC3 a wide tip stays inside the chart at 360 px (touch)", async () => {
      const COLS = 30;
      const ROWS = 8;
      await page.locator(".steps3d").scrollIntoViewIfNeeded();
      await frames(page, 2);
      const opened = [];
      // The tip a tap opened, when wider than OLD_TIP_WIDTH; every opened tip's width is kept for the report.
      const wide = async (page) => {
        const m = await page.evaluate(() => {
          const host = document.querySelector(".steps3d");
          const tip = host.querySelector(".tip");
          if (tip.hidden) return null;
          const [t, h] = [tip.getBoundingClientRect(), host.getBoundingClientRect()];
          return { text: tip.textContent.trim(), width: t.width, t: [t.left, t.top, t.right, t.bottom], h: [h.left, h.top, h.right, h.bottom] };
        });
        if (m) opened.push(m.width);
        return m && m.width > OLD_TIP_WIDTH ? m : null;
      };
      // Columns from the right edge, where a wide tip has the least room, each from the top.
      const grid = gridPoints(COLS, ROWS, (ix) => (ix + 0.5) / COLS, SCAN_Y, false);
      const hit = await scanGrid(page, "touch", grid, wide);
      if (!hit) {
        return [false, `untestable: no tap opened a tip wider than ${OLD_TIP_WIDTH} px (widths seen: ${opened.map((w) => w.toFixed(0)).join(",") || "none"})`];
      }
      const { x, y, found: m } = hit;
      await shot(page, "t35-ac3-wide-tip-360");
      const inside = m.t[0] >= m.h[0] - EDGE_SLACK && m.t[1] >= m.h[1] - EDGE_SLACK && m.t[2] <= m.h[2] + EDGE_SLACK && m.t[3] <= m.h[3] + EDGE_SLACK;
      const r = (a) => a.map((v) => v.toFixed(1)).join(",");
      return [inside, `tap at (${x | 0},${y | 0}) -> "${m.text}", ${m.width.toFixed(1)} px wide; tip box [${r(m.t)}] in the chart's [${r(m.h)}]=${inside}`];
    });
  });

  await withContext(gl, DESKTOP, "dash pt idle", async ({ page, ctx }) => {
    await ctx.addInitScript(COUNT_RENDERS);
    await page.goto(dashUrl("pt"), { waitUntil: "networkidle" });
    await page.waitForSelector(".panel.is-3d", { timeout: WAIT_MS * 5 });
    await attempt("T35 AC4 [pt] the idle chart stops rendering", async () => {
      const canvas = page.locator(".steps3d canvas");
      await canvas.scrollIntoViewIfNeeded();
      const box = await canvas.boundingBox();
      const centre = [box.x + box.width / 2, box.y + box.height / 2];
      await page.mouse.move(...centre);
      await leave(page); // the last pointer event on the chart: its last wake
      const woke = Date.now();
      const early = await rendersOver(page, COUNT_MS);
      await sleep(Math.max(0, woke + SWAY_IDLE_MS - Date.now()));
      // From SWAY_IDLE on: when the count last changed, until it holds for COUNT_MS or the ease's tail runs out.
      const counted = () => page.evaluate(() => window.__renders);
      const atIdle = await counted();
      let [count, changed] = [atIdle, Date.now()];
      while (Date.now() - changed < COUNT_MS && count - atIdle <= EASE_TAIL_FRAMES && Date.now() < woke + SWAY_IDLE_MS + EASE_WAIT_MS) {
        await sleep(POLL_MS);
        const now = await counted();
        if (now !== count) [count, changed] = [now, Date.now()];
      }
      const stopped = Date.now() - changed >= COUNT_MS && count - atIdle <= EASE_TAIL_FRAMES;
      const capped = !stopped && count - atIdle <= EASE_TAIL_FRAMES; // still easing when the wait ran out
      await page.mouse.move(...centre);
      const again = await rendersOver(page, COUNT_MS);
      await leave(page);
      return [early > 0 && stopped && again > 0,
        `renders in the ${COUNT_MS} ms after the pointer left: ${early}; after ${SWAY_IDLE_MS} ms (SWAY_IDLE) ${count - atIdle} more (the ease to the held sway, at most ${EASE_TAIL_FRAMES}), the last ${((changed - woke) / 1000).toFixed(1)} s after the last wake, then none for ${COUNT_MS} ms=${stopped}${capped ? ` (the ${EASE_WAIT_MS} ms wait ran out first: too few frames a second to tell)` : ""}; in the ${COUNT_MS} ms after a move over the chart: ${again}`];
    });
  });

  for (const [name, options] of [["1536", DESKTOP], ["390", PHONE], ["360", NARROW]]) {
    await withContext(gl, options, `dash pt topics ${name}`, async ({ page }) => {
      await page.goto(`${BASE}/dash/?window=30&lang=pt`, { waitUntil: "networkidle" });
      await attempt(`T35 AC6 [${name}] topic bars line up across rows`, async () => {
        const measure = () => page.evaluate(() => [...document.querySelectorAll(".hbars li")].map((li) => {
          const track = li.querySelector("svg.track").getBoundingClientRect();
          const count = document.createRange();
          count.selectNodeContents(li.querySelector(".n"));
          return { left: track.left, right: track.right, count: li.querySelector(".n").textContent.trim(), countWidth: count.getBoundingClientRect().width };
        }));
        const spread = (values) => Math.max(...values) - Math.min(...values);
        const aligned = (rows) => spread(rows.map((r) => r.left)) <= EDGE_SLACK && spread(rows.map((r) => r.right)) <= EDGE_SLACK;
        const topics = page.locator(".p-topics");
        await topics.scrollIntoViewIfNeeded();
        await topics.screenshot({ path: join(OUT, `t35-ac6-topics-${name}.png`) });
        const seeded = await measure();
        if (seeded.length < 2) throw new Error(`${seeded.length} topic rows`);
        if (spread(seeded.map((r) => r.countWidth)) <= EDGE_SLACK) {
          return [false, `untestable: every count is ${seeded[0].countWidth.toFixed(1)} px wide (${seeded.map((r) => r.count).join(",")})`];
        }
        // And whatever the counts' widths: one row's count made wider than the seed's.
        await page.evaluate((wide) => (document.querySelector(".hbars li .n").textContent = wide), WIDE_COUNT);
        const widened = await measure();
        const r = (rows) => `x ${Math.min(...rows.map((x) => x.left)).toFixed(1)}..${Math.max(...rows.map((x) => x.left)).toFixed(1)} to ${Math.min(...rows.map((x) => x.right)).toFixed(1)}..${Math.max(...rows.map((x) => x.right)).toFixed(1)}`;
        return [aligned(seeded) && aligned(widened),
          `${seeded.length} rows, counts ${seeded.map((x) => `${x.count} (${x.countWidth.toFixed(1)} px)`).join(", ")}: bars ${r(seeded)}; with "${WIDE_COUNT}" in the first row: ${r(widened)}`];
      });
    });
  }

  if (EXPECTED) {
    const helpers = { settled, until, frames, shot, hoverTip, visibleTips, drag, leave, tipShows };
    /* A reduced-motion context on the dashboard in `lang`, its chart drawn, for `fn`. */
    const valuesContext = (label, options, lang, fn) =>
      withContext(gl, { ...options, reducedMotion: "reduce" }, label, async ({ page }) => {
        await page.goto(dashUrl(lang), { waitUntil: "networkidle" });
        await page.waitForSelector(".panel.is-3d", { timeout: WAIT_MS * 5 });
        await fn({ page, lang, expected: EXPECTED, helpers });
      });
    check("V0 the seed's day and the run's", true, dayNote(EXPECTED));
    for (const lang of LANGS) {
      await valuesContext(`values ${lang} desktop`, DESKTOP, lang, async (args) => {
        await attempt(`V1 [${lang}] time per step table equals the oracle`, () => checkTable(args));
        await attempt(`V2 [${lang}] questions-per-day tips equal the oracle (mouse)`, () => checkColumns({ ...args, kind: "daily" }));
        await attempt(`V3 [${lang}] daily-spending tips equal the oracle (mouse)`, () => checkColumns({ ...args, kind: "spend" }));
        if (lang !== "pt") return;
        let bars = null;
        await attempt("V4 3D chart: every bar's tip equals the table and the oracle (mouse hover)", async () => {
          bars = await checkBarsMouse(args);
          return bars.bars;
        });
        await attempt("V5 3D chart: bar heights follow the values (per step, one depth)", async () => {
          if (!bars) throw new Error("the bars weren't mapped");
          return bars.heights;
        });
      });
    }
    await valuesContext("values pt phone", PHONE, "pt", async (args) => {
      await attempt("V6 3D chart: every reachable bar's tip equals the oracle (tap, phone)", () => checkBarsTouch(args));
    });
  }

  await withContext(gl, { ...DESKTOP, javaScriptEnabled: false }, "dash pt no-js", async ({ page, requests }) => {
    await page.goto(dashUrl("pt"), { waitUntil: "networkidle" });
    await attempt("AC1 no JavaScript: table visible", async () => {
      const t = await tableState(page);
      const host = await page.locator(".steps3d").isVisible();
      await page.locator("table.steps-table").scrollIntoViewIfNeeded();
      await shot(page, "ac1-no-js");
      const three = requests.filter(isThree).length;
      return [!t.sr && t.w > 100 && t.rows === STEP_DAYS && !host && three === 0,
        `table sr=${t.sr} ${t.w}x${t.h}px, ${t.rows} rows; chart host visible=${host}; three requests=${three}`];
    });
  });
} finally {
  await gl.close();
}

/* No WebGL: its own launch, after the WebGL browser has closed. */
const nogl = await chromium.launch({ args: NO_GL_ARGS });
try {
  for (const lang of LANGS) {
    await withContext(nogl, DESKTOP, `dash ${lang} no-webgl`, async ({ page, requests }) => {
      await page.goto(dashUrl(lang), { waitUntil: "networkidle" });
      await attempt(`AC1 [${lang}] no WebGL: table visible, three.js not fetched`, async () => {
        const t = await tableState(page);
        const webgl2 = await page.evaluate(() => !!document.createElement("canvas").getContext("webgl2"));
        const scripts = ["light.js", "tips.js", "steps3d.js"].filter((s) => requests.some((u) => fileOf(u) === s));
        const three = requests.filter(isThree).length;
        const host = await page.locator(".steps3d").isVisible();
        await page.locator("table.steps-table").scrollIntoViewIfNeeded();
        await shot(page, `ac1-no-webgl-${lang}`);
        return [!webgl2 && !t.sr && t.w > 100 && three === 0 && scripts.length === 3 && !host,
          `webgl2=${webgl2}; table sr=${t.sr} ${t.w}x${t.h}px; scripts fetched=${scripts.join(",")}; three requests=${three}; chart host visible=${host}`];
      });
    });
    await withContext(nogl, DESKTOP, `trace ${lang} no-webgl`, async ({ page }) => {
      await page.goto(traceUrl(lang), { waitUntil: "networkidle" });
    });
  }
} finally {
  await nogl.close();
}

check("T7 no console errors / CSP violations (both pages, both langs, with and without WebGL)", errors.length === 0,
  errors.length ? errors.slice(0, 5).join(" | ") : "0 console errors, 0 page errors, 0 securitypolicyviolation events");
check("Real-finger touch", null,
  "taps and swipes are touch events sent through CDP (Input.dispatchTouchEvent), which go through Chrome's scroll handling; a real phone (momentum, swipe thresholds) can still differ");

console.log(`\nGL: ${renderer}\nScreenshots: ${OUT}\n`);
console.log("| Check | Result | Evidence |\n|---|---|---|");
for (const r of results) console.log(`| ${r.name} | ${r.status} | ${r.evidence.replace(/\|/g, "\\|")} |`);
const failed = results.filter((r) => r.status === "FAIL").length;
console.log(`\n${results.filter((r) => r.status === "PASS").length} PASS, ${failed} FAIL`);
process.exit(failed ? 1 : 0);
