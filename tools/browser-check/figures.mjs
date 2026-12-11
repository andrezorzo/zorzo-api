#!/usr/bin/env node
/* Captures the figures of the "Reading the dashboard" posts (F02-T38) from a running dashboard seeded by seed.py
   (next to this file) with config/models.yaml, and served with MODELS_FILE=config/models.yaml so the chain
   shows. A manual tool, not CI; it only reads the pages. Each figure is a crop of real panels in English:

   - overview-activity.png: /dash/ at 600 px, 2×, the headline figures above the questions per day chart
     ("Status now", which sits between them at this width, hidden by injected CSS: staged, as F04-T12 did);
   - overview-status.png: /dash/ at 1536 px, 2×, Status now, Active chain and Today's budget;
   - trace-header-claims.png: the trace at 390 px, 3×, the header and the claims (the timeline, which sits
     between them in the phone layout, hidden by injected CSS);
   - trace-timeline.png: the trace at 390 px, 3×, the timeline panel alone.

   The trace crops are at most TRACE_MAX_CSS wide, so a 360 px phone shows them at 0.87 or more of their size.
   The PNGs are written as the browser takes them; the palette reduction (Pillow's quantize(256)) is a later
   step, in the task's capture.md.

   Usage: node figures.mjs <base-url> <trace-id> [--out <dir>]
   The PNGs go to <dir> (default: a new folder under the OS temp dir). Exit code 1 if a panel is missing. */

import { chromium } from "playwright";
import { mkdirSync, mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { parseArgs } from "node:util";

const USAGE = "usage: node figures.mjs <base-url> <trace-id> [--out <dir>]";
const HEIGHT = 900; // the viewport's height: the crops are taken from the full page
const MARGIN = 6; // CSS px of the page around the panels, as F04-T12's figures
const TRACE_MAX_CSS = 360; // the trace crops' widest
const DESKTOP = { width: 1536, scale: 2 };
const ACTIVITY = { width: 600, scale: 2 };
const PHONE = { width: 390, scale: 3 };

const FIGURES = [
  { file: "overview-activity.png", page: "dash", ...ACTIVITY, panels: [".p-kpis", ".p-daily"], hide: ".p-status" },
  { file: "overview-status.png", page: "dash", ...DESKTOP, panels: [".p-status", ".p-chain", ".p-budget"] },
  {
    file: "trace-header-claims.png",
    page: "trace",
    ...PHONE,
    panels: [".t-head", ".t-claims"],
    hide: ".t-steps",
    maxWidth: TRACE_MAX_CSS,
  },
  { file: "trace-timeline.png", page: "trace", ...PHONE, panels: [".t-steps"], maxWidth: TRACE_MAX_CSS },
];

const { values: opts, positionals } = parseArgs({
  allowPositionals: true,
  options: { out: { type: "string" }, help: { type: "boolean", short: "h" } },
});
if (opts.help) {
  console.log(USAGE);
  process.exit(0);
}
const [base, trace] = positionals;
if (!base || !trace) {
  console.error(USAGE);
  process.exit(2);
}
const BASE = base.replace(/\/$/, "");
const URLS = { dash: `${BASE}/dash/?lang=en`, trace: `${BASE}/dash/t/${encodeURIComponent(trace)}?lang=en` };
const out = opts.out ?? mkdtempSync(join(tmpdir(), "dashboard-figures-"));
mkdirSync(out, { recursive: true });

/* The box around `panels` (page coordinates, CSS px), with MARGIN on each side, or less where `maxWidth`
   leaves less room. */
async function crop(page, panels, maxWidth) {
  const boxes = [];
  for (const selector of panels) {
    const box = await page.locator(selector).boundingBox();
    if (!box) throw new Error(`no ${selector} on ${page.url()}`);
    boxes.push(box);
  }
  const left = Math.min(...boxes.map((b) => b.x));
  const top = Math.min(...boxes.map((b) => b.y));
  const width = Math.max(...boxes.map((b) => b.x + b.width)) - left;
  const height = Math.max(...boxes.map((b) => b.y + b.height)) - top;
  const margin = Math.max(0, Math.min(MARGIN, ((maxWidth ?? Infinity) - width) / 2));
  if (maxWidth && width + 2 * margin > maxWidth) throw new Error(`${panels} are ${width} px wide, over ${maxWidth}`);
  // boundingBox is relative to the viewport; the clip of a full-page shot is relative to the page.
  const scrollY = await page.evaluate(() => window.scrollY);
  return { x: left - margin, y: top + scrollY - margin, width: width + 2 * margin, height: height + 2 * margin };
}

/* Hides `selector` by a rule added through the CSSOM, which the page's CSP allows, unlike a <style> tag. */
async function hide(page, selector) {
  await page.evaluate((rule) => {
    const sheet = [...document.styleSheets].find((s) => s.href);
    sheet.insertRule(rule, sheet.cssRules.length);
  }, `${selector} { display: none !important; }`);
}

const browser = await chromium.launch();
let failed = false;
try {
  for (const figure of FIGURES) {
    const context = await browser.newContext({
      viewport: { width: figure.width, height: HEIGHT },
      deviceScaleFactor: figure.scale,
    });
    try {
      const page = await context.newPage();
      await page.goto(URLS[figure.page], { waitUntil: "networkidle" });
      if (figure.hide) await hide(page, figure.hide);
      await page.evaluate(() => document.fonts.ready);
      const clip = await crop(page, figure.panels, figure.maxWidth);
      const path = join(out, figure.file);
      await page.screenshot({ path, clip, fullPage: true, animations: "disabled" });
      console.log(`${path}  ${Math.round(clip.width * figure.scale)} × ${Math.round(clip.height * figure.scale)}`);
    } catch (error) {
      failed = true;
      console.error(`${figure.file}: ${error.message}`);
    } finally {
      await context.close();
    }
  }
} finally {
  await browser.close();
}
process.exit(failed ? 1 : 0);
