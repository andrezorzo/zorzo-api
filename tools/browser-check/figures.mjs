#!/usr/bin/env node
/* Captures the dashboard's figures of the blog posts (F02-T38; F05-T12 added the new crops and the languages)
   from a running dashboard seeded by seed.py (next to this file) with --evals, config/models.yaml and, for the
   figures with a cost (F02-T53), --paid-share 0.25,
   and served with MODELS_FILE=config/models.yaml so the chain shows. A manual tool, not CI; it only reads the
   pages. Each figure is a crop of real panels in the language given, written `<name>-<lang>.png`:

   F02-T38's four, their crops kept:
   - overview-activity: /dash/ at 600 px, 2×, the headline figures above the questions per day chart
     ("Status now", which sits between them at this width, hidden by injected CSS: staged, as F04-T12 did);
   - overview-status: /dash/ at 1536 px, 2×, Status now, Active chain and Today's budget;
   - trace-header-claims: the trace, the header and the claims (the timeline, which sits between them in the
     phone layout, hidden by injected CSS);
   - trace-timeline: the trace, the timeline panel alone.
   F05-T12's eight, all in the phone layout:
   - dashboard-pages: /dash/, the top bar with its tabs and the headline figures;
   - time-per-step: /dash/, the 3D chart, drawn by WebGL (SwiftShader unless CHROMIUM_ARGS says otherwise),
     taken once it stops moving; kept in full colour, never palette-reduced;
   - daily-spending: /dash/, the daily spending columns against the cap;
   - sources-found: the trace, its sources with their two scores;
   - current-run: /dash/evals, the run's header and the Generation layer's metrics per language (the
     Retrieval layer, between them, hidden);
   - trend: /dash/evals, the trend's head, its first chart and the runs list (the other charts hidden);
   - blocks-per-layer: /dash/defenses, the blocks per layer and category, each layer's sentence hidden (staged: the
     post lists the sentences, and with them the Portuguese crop's WebP went over FIGURE_MAX_BYTES);
   - attack-examples: /dash/defenses, the attacks grouped by expected layer with their marks; in each group the
     cases stopped at the expected layer after its first are hidden (staged, as above), so every group and every
     mark shows in a phone-height crop instead of the seed's twenty cases.

   The phone layout is a 390 px viewport at 3×, each crop at most PHONE_MAX_CSS wide, so a 360 px phone shows
   it at 0.87 or more of its size. Every page renders with reduced motion, so the light's beam, the panels' lit
   rims and the 3D chart's sway stay still and a recapture repeats. The PNGs are written as the browser takes
   them; the palette reduction (Pillow's quantize(256), all but the full-colour ones, which the output marks)
   is a later step, in the task's capture.md.

   Usage: node figures.mjs <base-url> <trace-id> --lang <en|pt> [--out <dir>]
   The PNGs go to <dir> (default: a new folder under the OS temp dir). Exit code 1 if a panel is missing or a
   crop is wider than its limit, 2 on a usage error. */

import { chromium } from "playwright";
import { mkdirSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { parseArgs } from "node:util";
import { GL_ARGS } from "./gl-args.mjs";

const USAGE = "usage: node figures.mjs <base-url> <trace-id> --lang <en|pt> [--out <dir>]";
const LANGS = ["en", "pt"]; // the dashboard's languages (`?lang=`)
const HEIGHT = 900; // the viewport's height: the crops are taken from the full page
const MARGIN = 6; // CSS px of the page around the panels, as F04-T12's figures
const PHONE_MAX_CSS = 360; // the phone crops' widest
const PHONE = { width: 390, scale: 3, maxWidth: PHONE_MAX_CSS }; // the phone layout
const CHART_DRAWN = ".p-steps.is-3d"; // steps3d.js marks its panel once the canvas replaced the table
const CHART_CANVAS = ".steps3d canvas";
const CHART_TIMEOUT_MS = 30_000;
const SETTLE_TRIES = 20; // canvas shots, a few frames apart, before the chart counts as never still
const SETTLE_FRAMES = 3;
const NO_TIP = ".steps3d .tip { visibility: hidden !important; }"; // the chart's tip kept out of the shot
// In each group of attack examples, the cases at the expected layer after the first (defenses.py's AT_EXPECTED).
const REPEATED_EXAMPLES = ".d-table--examples tbody tr:not(:first-child):has(.mark.is-expected)";
const layer = (key) => `section[aria-labelledby="h-layer-${key}"]`; // an evals layer's panel

const FIGURES = [
  { name: "overview-activity", page: "dash", width: 600, scale: 2, panels: [".p-kpis", ".p-daily"], hide: ".p-status" },
  { name: "overview-status", page: "dash", width: 1536, scale: 2, panels: [".p-status", ".p-chain", ".p-budget"] },
  { name: "trace-header-claims", page: "trace", ...PHONE, panels: [".t-head", ".t-claims"], hide: ".t-steps" },
  { name: "trace-timeline", page: "trace", ...PHONE, panels: [".t-steps"] },
  { name: "dashboard-pages", page: "dash", ...PHONE, panels: [".topbar", ".p-kpis"] },
  { name: "time-per-step", page: "dash", ...PHONE, panels: [".p-steps"], chart: true, fullColour: true },
  { name: "daily-spending", page: "dash", ...PHONE, panels: [".p-spend"] },
  { name: "sources-found", page: "trace", ...PHONE, panels: [".t-sources"] },
  { name: "current-run", page: "evals", ...PHONE, panels: [".e-run", layer("generation")], hide: layer("retrieval") },
  { name: "trend", page: "evals", ...PHONE, panels: [".e-trend"], hide: ".e-chart:nth-child(n + 2)" },
  { name: "blocks-per-layer", page: "defenses", ...PHONE, panels: [".d-blocks"], hide: ".d-blocks .d-sentence" },
  { name: "attack-examples", page: "defenses", ...PHONE, panels: [".d-examples"], hide: REPEATED_EXAMPLES },
];

function usage(message) {
  if (message) console.error(message);
  console.error(USAGE);
  process.exit(2);
}

let parsed;
try {
  parsed = parseArgs({
    allowPositionals: true,
    options: { out: { type: "string" }, lang: { type: "string" }, help: { type: "boolean", short: "h" } },
  });
} catch (error) {
  usage(error.message);
}
const { values: opts, positionals } = parsed;
if (opts.help) {
  console.log(USAGE);
  process.exit(0);
}
const [base, trace] = positionals;
if (!base || !trace || positionals.length > 2) usage();
if (!LANGS.includes(opts.lang)) usage(`--lang must be one of ${LANGS.join(", ")}`);
const lang = opts.lang;
const BASE = base.replace(/\/$/, "");
const URLS = {
  dash: `${BASE}/dash/?lang=${lang}`,
  evals: `${BASE}/dash/evals?lang=${lang}`,
  defenses: `${BASE}/dash/defenses?lang=${lang}`,
  trace: `${BASE}/dash/t/${encodeURIComponent(trace)}?lang=${lang}`,
};
const out = opts.out ?? mkdtempSync(join(tmpdir(), "dashboard-figures-"));
mkdirSync(out, { recursive: true });

/* The box around every element `panels` match (page coordinates, CSS px), with MARGIN on each side, or less
   where `maxWidth` leaves less room. */
async function crop(page, panels, maxWidth) {
  const boxes = [];
  for (const selector of panels) {
    const found = await page.locator(selector).all();
    if (!found.length) throw new Error(`no ${selector} on ${page.url()}`);
    for (const element of found) {
      const box = await element.boundingBox();
      if (!box) throw new Error(`${selector} isn't shown on ${page.url()}`);
      boxes.push(box);
    }
  }
  const left = Math.min(...boxes.map((b) => b.x));
  const top = Math.min(...boxes.map((b) => b.y));
  const width = Math.max(...boxes.map((b) => b.x + b.width)) - left;
  const height = Math.max(...boxes.map((b) => b.y + b.height)) - top;
  if (width > maxWidth) throw new Error(`${panels} are ${width} px wide, over ${maxWidth}`);
  const margin = Math.min(MARGIN, ((maxWidth ?? Infinity) - width) / 2);
  // boundingBox is relative to the viewport; the clip of a full-page shot is relative to the page.
  const scrollY = await page.evaluate(() => window.scrollY);
  return { x: left - margin, y: top + scrollY - margin, width: width + 2 * margin, height: height + 2 * margin };
}

/* Waits for the 3D chart to be drawn, then for two canvas shots in a row to match. */
async function chartStill(page) {
  await page.waitForSelector(CHART_DRAWN, { timeout: CHART_TIMEOUT_MS });
  await page.addStyleTag({ content: NO_TIP });
  const canvas = page.locator(CHART_CANVAS);
  let last = await canvas.screenshot();
  for (let i = 0; i < SETTLE_TRIES; i++) {
    for (let frame = 0; frame < SETTLE_FRAMES; frame++) {
      await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(resolve)));
    }
    const next = await canvas.screenshot();
    if (Buffer.compare(last, next) === 0) return;
    last = next;
  }
  throw new Error("the 3D chart never stopped moving");
}

const browser = await chromium.launch({ args: GL_ARGS });
let failed = false;
try {
  for (const figure of FIGURES) {
    const file = `${figure.name}-${lang}.png`;
    const context = await browser.newContext({
      viewport: { width: figure.width, height: HEIGHT },
      deviceScaleFactor: figure.scale,
      bypassCSP: true, // the page's CSP allows no <style> tag, and the staging hides a panel with one
      reducedMotion: "reduce", // light.js's beam, the panels' lit rims and the chart's sway stay still
    });
    try {
      const page = await context.newPage();
      await page.goto(URLS[figure.page], { waitUntil: "networkidle" });
      if (figure.hide) {
        // A selector that matches nothing hides nothing: the page changed, so the figure isn't staged.
        if ((await page.locator(figure.hide).count()) === 0) throw new Error(`no ${figure.hide} to hide on ${URLS[figure.page]}`);
        await page.addStyleTag({ content: `${figure.hide} { display: none !important; }` });
      }
      await page.evaluate(() => document.fonts.ready);
      if (figure.chart) await chartStill(page);
      const clip = await crop(page, figure.panels, figure.maxWidth);
      const path = join(out, file);
      await page.screenshot({ path, clip, fullPage: true, animations: "disabled" });
      const size = `${Math.round(clip.width * figure.scale)} × ${Math.round(clip.height * figure.scale)}`;
      console.log(`${path}  ${size}${figure.fullColour ? "  full colour: no palette reduction" : ""}`);
    } catch (error) {
      failed = true;
      console.error(`${file}: ${error.message}`);
    } finally {
      await context.close();
    }
  }
} finally {
  await browser.close();
}
process.exit(failed ? 1 : 0);
