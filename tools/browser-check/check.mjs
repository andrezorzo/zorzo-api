#!/usr/bin/env node
/* Headless browser check of the dashboard's visual layer (F02-T11): the 3D chart and its fallbacks (AC1), the
   chart's mouse and touch behaviour (AC2), the claim/source highlight on the trace (AC3), the light and
   reduced motion (AC4), the columns and timeline tooltips, and console/CSP errors. A manual tool, not CI: it
   needs a running dashboard with seeded data (see docs/features/02-transparency/tasks/11-visual-layer/
   manual-check.md for the seed), and it only reads the pages.

   Usage: node check.mjs <base-url> <trace-id> [--out <dir>]
     or:  BASE_URL=... TRACE_ID=... OUT_DIR=... node check.mjs
   Screenshots go to <dir> (default: <os temp dir>/dashboard-browser-check). Exit code 1 on any FAIL. */

import { chromium } from "playwright";
import { mkdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const USAGE = `usage: node check.mjs <base-url> <trace-id> [--out <dir>]
  e.g. node check.mjs http://127.0.0.1:8001 4f120f33-0520-4791-85a7-0bf584f46475
  (or set BASE_URL, TRACE_ID and OUT_DIR)`;

const argv = process.argv.slice(2);
const positional = [];
let outArg = process.env.OUT_DIR;
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === "--out") outArg = argv[++i];
  else if (argv[i] === "-h" || argv[i] === "--help") {
    console.log(USAGE);
    process.exit(0);
  } else positional.push(argv[i]);
}
const BASE = (positional[0] ?? process.env.BASE_URL ?? "").replace(/\/$/, "");
const TRACE = positional[1] ?? process.env.TRACE_ID ?? "";
if (!BASE || !TRACE) {
  console.error(USAGE);
  process.exit(2);
}
const OUT = outArg ?? join(tmpdir(), "dashboard-browser-check");
mkdirSync(OUT, { recursive: true });

const GL_ARGS = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"];
const NO_GL_ARGS = ["--disable-webgl", "--disable-3d-apis"];
const DESKTOP = { width: 1536, height: 864 };
const PHONE = { viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true, deviceScaleFactor: 2 };
const THREE_RE = /three\.module/;

const dashUrl = (lang) => `${BASE}/dash/?lang=${lang}`;
const traceUrl = (lang) => `${BASE}/dash/t/${TRACE}?lang=${lang}`;

const results = [];
function check(name, pass, evidence) {
  results.push({ name, status: pass === null ? "MANUAL" : pass ? "PASS" : "FAIL", evidence });
  console.log(`${pass === null ? "MANUAL" : pass ? "PASS" : "FAIL"}  ${name} — ${evidence}`);
}
async function attempt(name, fn) {
  try {
    await fn();
  } catch (error) {
    check(name, false, `error: ${String(error.message ?? error).split("\n")[0]}`);
  }
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const frames = (page, n = 2) =>
  page.evaluate(
    (n) => new Promise((r) => { const f = (k) => (k ? requestAnimationFrame(() => f(k - 1)) : r()); f(n); }),
    n,
  );
const shot = (page, name) => page.screenshot({ path: join(OUT, `${name}.png`) });

/* Errors: console errors, page errors and CSP violations (the init script listens for the DOM event). */
const errors = [];
const CSP_HOOK = `document.addEventListener("securitypolicyviolation", (e) => {
  console.error("CSP violation: " + e.violatedDirective + " " + e.blockedURI);
});`;
async function watched(context, label) {
  await context.addInitScript(CSP_HOOK);
  const page = await context.newPage();
  const requests = [];
  page.on("request", (r) => requests.push(r.url()));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(`${label}: ${m.text()}`);
  });
  page.on("pageerror", (e) => errors.push(`${label}: pageerror ${e.message}`));
  return { page, requests };
}

/* Distinct (quantized) colours of a PNG, decoded in a blank page (no CSP there). */
async function colours(helper, buffer) {
  return helper.evaluate(async (b64) => {
    const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
    const bitmap = await createImageBitmap(new Blob([bytes], { type: "image/png" }));
    const canvas = new OffscreenCanvas(bitmap.width, bitmap.height);
    const ctx = canvas.getContext("2d");
    ctx.drawImage(bitmap, 0, 0);
    const data = ctx.getImageData(0, 0, bitmap.width, bitmap.height).data;
    const set = new Set();
    for (let i = 0; i < data.length; i += 4) set.add(((data[i] >> 4) << 8) | ((data[i + 1] >> 4) << 4) | (data[i + 2] >> 4));
    return set.size;
  }, buffer.toString("base64"));
}

const tableState = (page) =>
  page.evaluate(() => {
    const t = document.querySelector("table.steps-table");
    const r = t.getBoundingClientRect();
    const cs = getComputedStyle(t);
    const hit = document.elementFromPoint(r.left + r.width / 2, r.top + Math.min(r.height / 2, 20));
    return { inDom: !!t, sr: t.classList.contains("sr"), w: Math.round(r.width), h: Math.round(r.height), rows: t.tBodies[0].rows.length,
      clipped: cs.position === "absolute" && /rect\(0(px)?,? 0(px)?,? 0(px)?,? 0(px)?\)/.test(cs.clip), hit: t.contains(hit) };
  });
const visibleTips = (page) =>
  page.evaluate(() => [...document.querySelectorAll(".tip:not([hidden])")].map((t) => t.textContent.trim()));
const chartTipVisible = (page) => page.evaluate(() => !document.querySelector(".steps3d .tip").hidden);
const linked = (page) =>
  page.evaluate(() =>
    [...document.querySelectorAll(".is-linked")].map((n) =>
      n.matches("li.claim") ? `claim[${n.dataset.cites}]` : n.matches("tr") ? `row${n.dataset.source}` : `ref${n.dataset.source}`,
    ),
  );

/* Finds a point over a bar by hovering a grid over the canvas with the mouse. */
async function findBar(page) {
  const box = await page.locator(".steps3d canvas").boundingBox();
  for (let fy = 0.35; fy <= 0.9; fy += 0.05) {
    for (let fx = 0.1; fx <= 0.9; fx += 0.04) {
      const x = box.x + box.width * fx;
      const y = box.y + box.height * fy;
      if (y < 0 || y > (page.viewportSize()?.height ?? 9999)) continue;
      await page.mouse.move(x, y);
      await frames(page, 3);
      if (await chartTipVisible(page)) return { x, y };
    }
  }
  return null;
}

/* The same with taps only (the phone has no mouse): the first grid point whose tap opens the chart's tip. */
async function tapBar(page) {
  const box = await page.locator(".steps3d canvas").boundingBox();
  for (let fy = 0.4; fy <= 0.85; fy += 0.05) {
    for (let fx = 0.15; fx <= 0.85; fx += 0.05) {
      const x = box.x + box.width * fx;
      const y = box.y + box.height * fy;
      if (y < 0 || y > (page.viewportSize()?.height ?? 9999)) continue;
      await page.touchscreen.tap(x, y);
      await sleep(60);
      if (await chartTipVisible(page)) return { x, y };
    }
  }
  return null;
}

async function waitFor3d(page) {
  await page.waitForSelector(".panel.is-3d", { timeout: 15000 });
  await frames(page, 3);
}

/* A touch swipe through CDP touch events (the browser turns the move into a scroll and sends pointercancel);
   `dy` < 0 moves the finger up, scrolling the page down. */
async function swipe(page, cdp, x, y, dy) {
  const steps = 10;
  await cdp.send("Input.dispatchTouchEvent", { type: "touchStart", touchPoints: [{ x: Math.round(x), y: Math.round(y) }] });
  for (let i = 1; i <= steps; i++) {
    await cdp.send("Input.dispatchTouchEvent", { type: "touchMove", touchPoints: [{ x: Math.round(x), y: Math.round(y + (dy * i) / steps) }] });
    await sleep(16);
  }
  await cdp.send("Input.dispatchTouchEvent", { type: "touchEnd", touchPoints: [] });
  await sleep(400);
}

/* ---------------------------------------------------------------- WebGL browser */
const gl = await chromium.launch({ args: GL_ARGS });
try {
  for (const lang of ["pt", "en"]) {
    const ctx = await gl.newContext({ viewport: DESKTOP });
    const helper = await ctx.newPage();
    const { page, requests } = await watched(ctx, `dash ${lang} webgl desktop`);
    await page.goto(dashUrl(lang), { waitUntil: "networkidle" });

    await attempt(`AC1 [${lang}] WebGL: chart draws, table sr-hidden, three.js fetched`, async () => {
      await waitFor3d(page);
      const t = await tableState(page);
      const canvasShot = await page.locator(".steps3d canvas").screenshot();
      const n = await colours(helper, canvasShot);
      const three = requests.filter((u) => THREE_RE.test(u));
      const legend = await page.locator(".steps-legend").isVisible();
      await shot(page, `ac1-webgl-${lang}`);
      check(`AC1 [${lang}] WebGL: chart draws, table sr-hidden, three.js fetched`,
        t.inDom && t.sr && t.clipped && !t.hit && n > 20 && three.length === 1 && legend,
        `table in DOM (${t.rows} rows) class sr=${t.sr}, position:absolute + clip rect(0 0 0 0)=${t.clipped}, hit-testable=${t.hit}; canvas ${n} distinct colours; legend visible=${legend}; three requests=${three.length}`);
    });

    await attempt(`T6 [${lang}] columns tooltips (mouse)`, async () => {
      const out = [];
      for (const id of ["daily-1", "spend-1"]) {
        const col = page.locator(`[data-tip="${id}"]`);
        await col.scrollIntoViewIfNeeded();
        const titles = await col.locator(":scope > title").count();
        await col.hover({ force: true });
        await sleep(100);
        const tips = await visibleTips(page);
        await shot(page, `t6-columns-${id}-${lang}`);
        await page.mouse.move(2, 2);
        await sleep(100);
        const after = await visibleTips(page);
        out.push({ id, shown: tips.length === 1 && /\d/.test(tips[0] ?? ""), text: (tips[0] ?? "").slice(0, 60), hidden: after.length === 0, titles });
      }
      check(`T6 [${lang}] columns tooltips (mouse)`, out.every((o) => o.shown && o.hidden && o.titles === 0),
        out.map((o) => `${o.id}: "${o.text}" hidesOnLeave=${o.hidden} <title>s=${o.titles}`).join("; "));
    });

    if (lang === "pt") {
      await attempt("AC2 mouse: hover shows tip, leave hides it", async () => {
        await page.locator(".steps3d").scrollIntoViewIfNeeded();
        const bar = await findBar(page);
        if (!bar) throw new Error("no bar found under the grid of hover points");
        const text = (await page.locator(".steps3d .tip").textContent()).trim();
        await shot(page, "ac2-mouse-hover");
        await page.mouse.move(bar.x, bar.y - 400); // out of the chart
        await sleep(50);
        const samples = [];
        for (let i = 0; i < 10; i++) {
          await frames(page, 1);
          samples.push(await chartTipVisible(page));
        }
        check("AC2 mouse: hover shows tip, leave hides it", /\d/.test(text) && samples.every((v) => !v),
          `tip "${text}" at (${bar.x | 0},${bar.y | 0}); after leaving, visible in 10 frames: ${samples.filter(Boolean).length}`);
      });

      await attempt("AC4 light SVG: aria-hidden, no text, pointer-events none, links reachable", async () => {
        const s = await page.evaluate(() => {
          const svg = document.querySelector("svg.light");
          const tab = document.querySelector("a.tab");
          const r = tab.getBoundingClientRect();
          const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
          return { aria: svg.getAttribute("aria-hidden"), text: svg.textContent.trim().length, texts: svg.querySelectorAll("text").length,
            pe: getComputedStyle(svg).pointerEvents, tabHit: tab.contains(hit) };
        });
        check("AC4 light SVG: aria-hidden, no text, pointer-events none, links reachable",
          s.aria === "true" && s.text === 0 && s.texts === 0 && s.pe === "none" && s.tabHit,
          `aria-hidden=${s.aria} textLen=${s.text} <text>=${s.texts} pointer-events=${s.pe} tab link hit=${s.tabHit}`);
      });

      await attempt("AC4 no reduce: beam moves, rims lit", async () => {
        await page.evaluate(() => scrollTo(0, 0));
        const samples = [];
        for (let i = 0; i < 5; i++) {
          samples.push(await page.evaluate(() => {
            const b = document.querySelector("svg.light path.beam");
            const glows = [...document.querySelectorAll(".panel")].map((p) => Number(p.style.getPropertyValue("--glow") || 0));
            return { off: b.style.strokeDashoffset, maxGlow: Math.max(...glows) };
          }));
          await sleep(250);
        }
        await shot(page, "ac4-light-motion");
        const offs = new Set(samples.map((s) => s.off));
        const maxGlow = Math.max(...samples.map((s) => s.maxGlow));
        check("AC4 no reduce: beam moves, rims lit", offs.size >= 2 && maxGlow > 0,
          `beam stroke-dashoffset samples over 1 s: ${[...offs].join(", ")}; max --glow=${maxGlow}`);
      });
    }
    await ctx.close();

    // Trace page, desktop, mouse.
    const tctx = await gl.newContext({ viewport: DESKTOP });
    const { page: tp, requests: treq } = await watched(tctx, `trace ${lang} webgl desktop`);
    await tp.goto(traceUrl(lang), { waitUntil: "networkidle" });

    await attempt(`T6 [${lang}] trace timeline tooltip (mouse)`, async () => {
      const row = tp.locator(".wf-row[data-tip]").first();
      await row.scrollIntoViewIfNeeded();
      await row.hover();
      await sleep(100);
      const tips = await visibleTips(tp);
      await shot(tp, `t6-timeline-${lang}`);
      await tp.mouse.move(2, 2);
      await sleep(100);
      const after = await visibleTips(tp);
      const want = lang === "pt" ? "começou em" : "started at";
      check(`T6 [${lang}] trace timeline tooltip (mouse)`, tips.length === 1 && tips[0].includes(want) && after.length === 0,
        `tip "${(tips[0] ?? "").replace(/\s+/g, " ")}"; hidden on leave=${after.length === 0}`);
    });

    await attempt(`AC3 [${lang}] mouse highlight`, async () => {
      const claims = tp.locator("li.claim[data-cites]");
      await claims.nth(0).scrollIntoViewIfNeeded();
      await claims.nth(0).hover();
      const a = (await linked(tp)).sort().join(" ");
      await shot(tp, `ac3-mouse-claim-${lang}`);
      await tp.locator('tr[data-source="1"]').hover();
      const b = (await linked(tp)).sort().join(" ");
      await claims.nth(2).hover();
      const c = (await linked(tp)).sort().join(" ");
      await claims.nth(3).hover();
      const d = (await linked(tp)).join(" ");
      await tp.mouse.move(2, 2);
      const e = (await linked(tp)).length;
      const ok = a === "ref1 ref2 row1 row2" && b === "claim[1 2] claim[1] ref1 ref1 row1" && c === "ref3 row3" && d === "" && e === 0;
      check(`AC3 [${lang}] mouse highlight`, ok,
        `claim[1 2] -> {${a}}; row1 -> {${b}}; claim[3] -> {${c}}; claim[] -> {${d}}; after leave: ${e} linked`);
    });
    check(`T7 [${lang}] trace never fetches three.js`, !treq.some((u) => THREE_RE.test(u)), `three requests=${treq.filter((u) => THREE_RE.test(u)).length}`);
    await tctx.close();
  }

  // AC2 drag, with reduced motion so the idle sway doesn't change the picture (a drag still turns it).
  await attempt("AC2 mouse: drag turns the chart", async () => {
    const ctx = await gl.newContext({ viewport: DESKTOP, reducedMotion: "reduce" });
    const { page } = await watched(ctx, "dash pt webgl desktop reduce");
    await page.goto(dashUrl("pt"), { waitUntil: "networkidle" });
    await waitFor3d(page);
    const canvas = page.locator(".steps3d canvas");
    await canvas.scrollIntoViewIfNeeded();
    await sleep(1500); // let the ease settle
    const before = await canvas.screenshot();
    await sleep(400);
    const still = await canvas.screenshot();
    const box = await canvas.boundingBox();
    const cx = box.x + box.width / 2;
    const cy = box.y + box.height / 2;
    await page.mouse.move(cx, cy);
    await page.mouse.down();
    for (let i = 1; i <= 10; i++) await page.mouse.move(cx + i * 15, cy);
    await page.mouse.up();
    await sleep(1500);
    const after = await canvas.screenshot();
    await shot(page, "ac2-mouse-drag");
    const stable = Buffer.compare(before, still) === 0;
    const changed = Buffer.compare(before, after) !== 0;
    check("AC2 mouse: drag turns the chart", stable && changed,
      `idle canvas stable=${stable} (reduced motion, no sway); after a 150 px drag canvas changed=${changed}`);

    // AC4 reduced motion on the dashboard.
    const samples = [];
    for (let i = 0; i < 5; i++) {
      samples.push(await page.evaluate(() => {
        const b = document.querySelector("svg.light path.beam");
        const r = document.querySelector("svg.light .ribbon");
        const glows = [...document.querySelectorAll(".panel")].map((p) => p.style.getPropertyValue("--glow"));
        return { off: b.style.strokeDashoffset, beamDisplay: getComputedStyle(b).display, ribbon: !!r && getComputedStyle(r).display !== "none",
          glow: glows.filter((g) => g && g !== "0").length };
      }));
      await sleep(250);
    }
    await page.evaluate(() => scrollTo(0, 0));
    await shot(page, "ac4-reduced-motion");
    const offs = new Set(samples.map((s) => s.off));
    const s = samples[0];
    check("AC4 reduced motion: beam still and hidden, no rim glow, ribbon present",
      offs.size === 1 && s.beamDisplay === "none" && samples.every((x) => x.glow === 0) && s.ribbon,
      `dashoffset samples=${JSON.stringify([...offs])}; beam display=${s.beamDisplay}; lit panels=${s.glow}; ribbon shown=${s.ribbon}`);

    // Toggle while open: emulate no-preference, then reduce again: the rims go dark at once.
    await page.emulateMedia({ reducedMotion: "no-preference" });
    await sleep(800);
    const moving = await page.evaluate(() => document.querySelector("svg.light path.beam").style.strokeDashoffset);
    await page.emulateMedia({ reducedMotion: "reduce" });
    await frames(page, 2);
    const off1 = await page.evaluate(() => ({
      off: document.querySelector("svg.light path.beam").style.strokeDashoffset,
      lit: [...document.querySelectorAll(".panel")].filter((p) => (p.style.getPropertyValue("--glow") || "0") !== "0").length,
    }));
    await sleep(500);
    const off2 = await page.evaluate(() => document.querySelector("svg.light path.beam").style.strokeDashoffset);
    check("AC4 reduce turned on while open: beam stops, rims dark", moving !== "" && off1.off === off2 && off1.lit === 0,
      `offset while moving=${moving}; after reduce ${off1.off} -> ${off2} (500 ms); lit panels=${off1.lit}`);
    await ctx.close();
  });

  // AC4 reduced motion on the trace page too.
  await attempt("AC4 reduced motion on the trace", async () => {
    const ctx = await gl.newContext({ viewport: DESKTOP, reducedMotion: "reduce" });
    const { page } = await watched(ctx, "trace pt webgl reduce");
    await page.goto(traceUrl("pt"), { waitUntil: "networkidle" });
    const a = await page.evaluate(() => document.querySelector("svg.light path.beam")?.style.strokeDashoffset);
    await sleep(1000);
    const b = await page.evaluate(() => ({
      off: document.querySelector("svg.light path.beam")?.style.strokeDashoffset,
      lit: [...document.querySelectorAll(".panel")].filter((p) => (p.style.getPropertyValue("--glow") || "0") !== "0").length,
      ribbon: !!document.querySelector("svg.light .ribbon"),
    }));
    check("AC4 reduced motion on the trace", a === b.off && b.lit === 0 && b.ribbon, `dashoffset ${JSON.stringify(a)} -> ${JSON.stringify(b.off)}; lit=${b.lit}; ribbon=${b.ribbon}`);
    await ctx.close();
  });

  // AC2 touch on the dashboard.
  {
    const ctx = await gl.newContext(PHONE);
    const { page } = await watched(ctx, "dash pt webgl phone");
    const cdp = await ctx.newCDPSession(page);
    await page.goto(dashUrl("pt"), { waitUntil: "networkidle" });
    await attempt("AC2 touch: hint, tap shows tip, scroll closes, tap outside closes", async () => {
      await waitFor3d(page);
      const hint = (await page.locator(".steps3d .axis-note").textContent()).trim();
      // Put the questions-per-day columns near the top, so the chart below is on screen too.
      await page.evaluate(() => {
        const cols = document.querySelector('[data-tip="daily-1"]').closest(".columns");
        scrollTo(0, scrollY + cols.getBoundingClientRect().top - 60);
      });
      await sleep(300);
      const bar = await tapBar(page);
      if (!bar) throw new Error("no bar found on the phone layout");
      await page.touchscreen.tap(bar.x, bar.y);
      await sleep(150);
      const tapTip = await chartTipVisible(page);
      const tapText = (await page.locator(".steps3d .tip").textContent()).trim();
      await shot(page, "ac2-touch-tap");
      const sBefore = await page.evaluate(() => scrollY);
      await page.evaluate(() => scrollBy(0, 40));
      await sleep(200);
      const sAfter = await page.evaluate(() => scrollY);
      const afterScroll = await chartTipVisible(page);
      await page.evaluate(() => scrollBy(0, -40));
      await sleep(200);
      await page.touchscreen.tap(bar.x, bar.y);
      await sleep(150);
      const reopened = await chartTipVisible(page);
      const head = await page.locator("#h-steps").boundingBox();
      await page.touchscreen.tap(head.x + 5, head.y + head.height / 2);
      await sleep(150);
      const afterOutside = await chartTipVisible(page);
      check("AC2 touch: hint, tap shows tip, scroll closes, tap outside closes",
        hint.includes("toque numa barra") && tapTip && !afterScroll && reopened && !afterOutside,
        `hint "${hint}"; tap -> tip "${tapText}" (${tapTip}); after scroll (scrollY ${sBefore}->${sAfter}) visible=${afterScroll}; re-tap=${reopened}; after tap outside visible=${afterOutside}`);

      // One tip open: tap a bar, then a questions-per-day column.
      await page.touchscreen.tap(bar.x, bar.y);
      await sleep(150);
      const col = await page.locator('[data-tip="daily-1"]').boundingBox();
      const inView = col.y > 0 && col.y + col.height < 844;
      await page.touchscreen.tap(col.x + col.width / 2, col.y + col.height - 3);
      await sleep(150);
      const tips = await page.evaluate(() =>
        [...document.querySelectorAll(".tip:not([hidden])")].map((t) => (t.closest(".steps3d") ? "chart: " : "columns: ") + t.textContent.trim().slice(0, 40)));
      await shot(page, "ac2-touch-one-tip");
      check("AC2 touch: bar then column -> one tip", inView && tips.length === 1 && tips[0].startsWith("columns"),
        `column on screen=${inView}; open tips: ${JSON.stringify(tips)}`);
      // Tap another column moves it, tap outside closes.
      const col2 = await page.locator('[data-tip="daily-14"]').boundingBox().catch(() => null);
      let moved = "n/a";
      if (col2) {
        await page.touchscreen.tap(col2.x + col2.width / 2, col2.y + col2.height - 3);
        await sleep(150);
        moved = JSON.stringify(await visibleTips(page)).slice(0, 80);
      }
      await page.touchscreen.tap(head.x + 5, head.y + head.height / 2);
      await sleep(150);
      const left = (await visibleTips(page)).length;
      check("AC2 touch: column tip moves on another column, tap outside closes", left === 0 && moved !== "[]",
        `after tapping daily-14: ${moved}; after tap outside: ${left} tips open`);

      // The page still scrolls over the chart after a tap: a touch swipe, and a wheel.
      await page.touchscreen.tap(bar.x, bar.y);
      await sleep(150);
      const y0 = await page.evaluate(() => scrollY);
      await swipe(page, cdp, bar.x, bar.y, -200);
      const y1 = await page.evaluate(() => scrollY);
      const box = await page.locator(".steps3d canvas").boundingBox();
      await page.mouse.move(box.x + box.width / 2, Math.max(box.y + 20, 20));
      await page.mouse.wheel(0, 150);
      await sleep(300);
      const y2 = await page.evaluate(() => scrollY);
      const touchAction = await page.evaluate(() => getComputedStyle(document.querySelector(".steps3d")).touchAction);
      check("AC2 touch: page scrolls over the chart after a tap", y1 > y0 && y2 !== y1,
        `touch-action=${touchAction}; synthesized touch swipe over canvas scrollY ${y0} -> ${y1}; wheel ${y1} -> ${y2}`);
    });
    await ctx.close();
  }

  // AC3 touch on the trace.
  await attempt("AC3 touch highlight", async () => {
    const ctx = await gl.newContext(PHONE);
    const { page } = await watched(ctx, "trace pt webgl phone");
    const cdp = await ctx.newCDPSession(page);
    await page.goto(traceUrl("pt"), { waitUntil: "networkidle" });
    await page.evaluate(() => {
      window.__cancels = 0;
      document.addEventListener("pointercancel", () => window.__cancels++);
    });
    const claims = page.locator("li.claim[data-cites]");
    await claims.nth(0).scrollIntoViewIfNeeded();
    await page.evaluate(() => scrollBy(0, -150));
    await sleep(200);
    let b = await claims.nth(0).boundingBox();
    await page.touchscreen.tap(b.x + 20, b.y + b.height / 2);
    await sleep(150);
    const tapped = (await linked(page)).sort().join(" ");
    await shot(page, "ac3-touch-tap");
    await page.evaluate(() => scrollBy(0, 60));
    await sleep(200);
    const afterScroll = (await linked(page)).sort().join(" ");
    // A swipe that starts outside claims and sources: if it ended as a tap it would clear the highlight.
    const c0 = await page.evaluate(() => window.__cancels);
    const sy0 = await page.evaluate(() => scrollY);
    await swipe(page, cdp, 195, 420, -120);
    const sy1 = await page.evaluate(() => scrollY);
    const c1 = await page.evaluate(() => window.__cancels);
    const afterSwipeOut = (await linked(page)).sort().join(" ");
    // A swipe that starts on another claim: if it ended as a tap it would move the highlight there.
    b = await claims.nth(2).boundingBox();
    let afterSwipeOn = "claim[3] off screen";
    if (b && b.y > 0 && b.y < 800) {
      await swipe(page, cdp, b.x + 20, b.y + b.height / 2, 120);
      afterSwipeOn = (await linked(page)).sort().join(" ");
    }
    const c2 = await page.evaluate(() => window.__cancels);
    await shot(page, "ac3-touch-after-swipe");
    // Tap a cited source row: moves. Tap elsewhere: clears.
    const row = page.locator('tr[data-source="3"]');
    await row.scrollIntoViewIfNeeded();
    await sleep(150);
    const rb = await row.boundingBox();
    await page.touchscreen.tap(rb.x + 20, rb.y + rb.height / 2);
    await sleep(150);
    const moved = (await linked(page)).sort().join(" ");
    const target = await page.locator("h2").first();
    await target.scrollIntoViewIfNeeded();
    const tb = await target.boundingBox();
    await page.touchscreen.tap(tb.x + 5, tb.y + tb.height / 2);
    await sleep(150);
    const cleared = (await linked(page)).length;
    const want = "ref1 ref2 row1 row2";
    check("AC3 touch highlight",
      tapped === want && afterScroll === want && afterSwipeOut === want && (afterSwipeOn === want || afterSwipeOn.includes("off screen")) &&
        moved === "claim[3] ref3 row3" && cleared === 0,
      `tap claim[1 2] -> {${tapped}}; after scroll {${afterScroll}}; swipe from blank (scrollY ${sy0}->${sy1}, pointercancel +${c1 - c0}) {${afterSwipeOut}}; swipe from claim[3] (pointercancel total +${c2 - c0}) {${afterSwipeOn}}; tap row3 -> {${moved}}; tap h2 -> ${cleared} linked`);
    await ctx.close();
  });

  // Trace timeline tooltip on touch.
  await attempt("T6 trace timeline tooltip (touch)", async () => {
    const ctx = await gl.newContext(PHONE);
    const { page } = await watched(ctx, "trace pt webgl phone tip");
    await page.goto(traceUrl("pt"), { waitUntil: "networkidle" });
    const row = page.locator(".wf-row[data-tip]").first();
    await row.scrollIntoViewIfNeeded();
    const b = await row.boundingBox();
    await page.touchscreen.tap(b.x + b.width / 2, b.y + b.height / 2);
    await sleep(150);
    const shown = await visibleTips(page);
    await page.evaluate(() => scrollBy(0, 30));
    await sleep(200);
    const afterScroll = (await visibleTips(page)).length;
    check("T6 trace timeline tooltip (touch)", shown.length === 1 && afterScroll === 0, `tap -> ${JSON.stringify(shown)}; after scroll ${afterScroll} open`);
    await ctx.close();
  });
} finally {
  await gl.close();
}

/* ---------------------------------------------------------------- No JavaScript (same browser type, own launch) */
{
  const browser = await chromium.launch({ args: GL_ARGS });
  try {
    const ctx = await browser.newContext({ viewport: DESKTOP, javaScriptEnabled: false });
    const page = await ctx.newPage();
    const requests = [];
    page.on("request", (r) => requests.push(r.url()));
    await page.goto(dashUrl("pt"), { waitUntil: "networkidle" });
    await attempt("AC1 no JavaScript: table visible", async () => {
      const t = await tableState(page);
      const host = await page.locator(".steps3d").isVisible();
      await page.locator("table.steps-table").scrollIntoViewIfNeeded();
      await shot(page, "ac1-no-js");
      check("AC1 no JavaScript: table visible", !t.sr && t.w > 100 && t.rows === 14 && !host && !requests.some((u) => THREE_RE.test(u)),
        `table sr=${t.sr} ${t.w}x${t.h}px, ${t.rows} rows; chart host visible=${host}; three requests=${requests.filter((u) => THREE_RE.test(u)).length}`);
    });
    await ctx.close();
  } finally {
    await browser.close();
  }
}

/* ---------------------------------------------------------------- No WebGL browser */
const nogl = await chromium.launch({ args: NO_GL_ARGS });
try {
  for (const lang of ["pt", "en"]) {
    const ctx = await nogl.newContext({ viewport: DESKTOP });
    const { page, requests } = await watched(ctx, `dash ${lang} no-webgl`);
    await page.goto(dashUrl(lang), { waitUntil: "networkidle" });
    await sleep(1000);
    await attempt(`AC1 [${lang}] no WebGL: table visible, three.js not fetched`, async () => {
      const t = await tableState(page);
      const webgl2 = await page.evaluate(() => !!document.createElement("canvas").getContext("webgl2"));
      const scripts = ["light.js", "tips.js", "steps3d.js"].filter((s) => requests.some((u) => u.includes(s)));
      const three = requests.filter((u) => THREE_RE.test(u)).length;
      const host = await page.locator(".steps3d").isVisible();
      await page.locator("table.steps-table").scrollIntoViewIfNeeded();
      await shot(page, `ac1-no-webgl-${lang}`);
      check(`AC1 [${lang}] no WebGL: table visible, three.js not fetched`, !webgl2 && !t.sr && t.w > 100 && three === 0 && scripts.length === 3 && !host,
        `webgl2 available=${webgl2}; table sr=${t.sr} ${t.w}x${t.h}px; scripts fetched=${scripts.join(",")}; three requests=${three}; chart host visible=${host}`);
    });
    const tp = await ctx.newPage();
    tp.on("console", (m) => m.type() === "error" && errors.push(`trace ${lang} no-webgl: ${m.text()}`));
    tp.on("pageerror", (e) => errors.push(`trace ${lang} no-webgl: pageerror ${e.message}`));
    await tp.goto(traceUrl(lang), { waitUntil: "networkidle" });
    await sleep(500);
    await ctx.close();
  }
} finally {
  await nogl.close();
}

check("T7 no console errors / CSP violations (both pages, both langs, with and without WebGL)", errors.length === 0,
  errors.length ? errors.slice(0, 5).join(" | ") : "0 console errors, 0 page errors, 0 securitypolicyviolation events");
check("Real-finger touch scrolling semantics", null,
  "taps and swipes are emulated touch events sent through CDP (Input.dispatchTouchEvent), which go through Chrome's gesture/scroll pipeline; a real phone (momentum, slop thresholds) can still differ");

console.log(`\nScreenshots: ${OUT}\n`);
console.log("| Check | Result | Evidence |\n|---|---|---|");
for (const r of results) console.log(`| ${r.name} | ${r.status} | ${r.evidence.replace(/\|/g, "\\|")} |`);
const failed = results.filter((r) => r.status === "FAIL").length;
console.log(`\n${results.filter((r) => r.status === "PASS").length} PASS, ${failed} FAIL`);
process.exit(failed ? 1 : 0);
