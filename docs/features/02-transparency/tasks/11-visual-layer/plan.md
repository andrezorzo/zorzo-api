# Plan for F02-T11: Visual layer

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md) · Prototype:
[prototype](../../prototype/) (`index.html` panel `p-steps` and the `.light` SVG, `trace.html`, `assets/app.js`
`steps3d` and `stackedBars`, `assets/trace.js`, `assets/light.js`, `assets/styles.css`, `screens/`)

The visual layer on top of the server HTML: the time per step × day panel of `/dash/` (its figures as a table
the server renders, which F02-T06's grid has a cell for and no task filled yet), the 3D chart in three.js that
replaces the table when WebGL 2 is there, the tooltips of the columns charts and of the trace's timeline, the
highlight between a claim and its sources on the trace, and the light. How three.js is vendored and loaded is
decided here. No API, schema or route changes; `/dash/` gains a panel and the pages gain scripts.

## Criteria

### AC1

**Mark:** HTTP test, human review

**Scenario:** Given traces and their `trace_spans` seeded with SQL on known UTC days inside the last
`STEP_DAYS` (two spans of one step on one day, so the cell is their mean; a step missing on one day), a trace
created the day before the first day, and a trace past `expires_at`, when the evaluator opens `/dash/`, then
the time per step panel holds a table with one row per UTC day of the last `STEP_DAYS` (today the last), one
column per step (decision "Steps of the chart"), each cell the mean of LLD "Dashboard pages", "Time per step"
as text in F02-T01's millisecond format with the whole-ms value in `data-ms`, "—" where the step had no span;
the older and the expired traces' spans count nowhere; `?window=7` shows the same table; and the chart's host
is in the HTML, `hidden`, with `data-three` naming the collected three.js file. Given no span in the last
`STEP_DAYS`, the panel says so, with no table and no host. Human part: in a browser with WebGL 2 the chart
replaces the table; with JavaScript off, and with WebGL off (`chrome --disable-webgl`, or
`webgl.disabled` in Firefox), the table stays and three.js is not fetched (the network panel).

**Planned test:** HTTP, `tests/dashboard/test_activity_page.py`, "the time per step shows each step's mean per
UTC day as a table" and "with no step in the last days the panel says so"; the existing "every static file the
activity page names exists" also follows `data-three`; human, `manual-check.md` steps "Without JavaScript" and
"Without WebGL".

### AC2

**Mark:** human review

**Scenario:** The reviewer opens `/dash/` with seeded spans at 1536 px with a mouse: a drag turns the chart
within the prototype's limits, hovering a bar lights it and shows "step · day value" read from the table, and
leaving the chart hides it; at 390 px in the browser's touch emulation and on a real phone: a tap on a bar
shows its value, a swipe over the chart scrolls the page (it doesn't turn the chart), and a tap outside the
chart or a scroll closes the value. The same touch rules hold for the columns charts' tooltips. Spec "Testing
decisions" puts the visual layer under human review, with no browser tests on the dashboard.

### AC3

**Mark:** human review

**Scenario:** On a trace with claims citing two sources and one claim citing none, the reviewer hovers a claim
with a mouse: its cited source rows and its `[n]` marks light up, and nothing else; hovering a cited source
row lights it and every claim citing it; leaving clears it. With touch, a tap on a claim keeps its highlight
after the finger lifts and while the page scrolls, until the next tap (on another claim or source, which
moves it, or outside, which clears it). A claim whose source is not among the hits (a cached answer's `#id`)
lights nothing.

### AC4

**Mark:** HTTP test, human review

**Scenario:** Given `/dash/` and a trace page, when they are fetched, then the light is an SVG with
`aria-hidden="true"` and `focusable="false"` that holds no text (the page's visible text is the same with it
removed), and each page's scripts are external modules under `/dash/static/`, with no inline script or style
and the CSP unchanged. Human part: the light ignores the pointer (a click through it reaches the panel or
link under it, the devtools show `pointer-events: none`); with `prefers-reduced-motion: reduce` emulated
before load and switched on after load, the beam stops and no panel rim lights, and the 3D chart doesn't
sway (decisions "Reduced motion" and "Reduced motion and the ribbon"); the still ribbon stays.

**Planned test:** HTTP, `tests/dashboard/test_activity_page.py` and `tests/dashboard/test_trace_page.py`, "the
light is decorative" and the existing "reads without JavaScript and sends the cache and security headers"
(changed, see "Existing tests that change"); human, `manual-check.md` step "Reduced motion".

### AC5

**Mark:** human review

**Scenario:** The reviewer opens `/dash/` (with seeded traces, spans, budget rows and a gateway state) and a
trace with claims, sources and a fallback, in both languages, at 390, 820 and 1536 px with a mouse and with
touch (emulation and a real phone), and compares them with `prototype/screens/dash-*.jpg` and
`trace-*.jpg`: the time per step panel in its F02-T06 cell at each width with the 3D bars, legend and axis
note; the light's ribbon and beam behind the panels and the rims it lights; the tooltips' look; no sideways
scroll at 360 px, the table of the time per step included (one card per day below 720 px). The accepted
differences are listed in `manual-check.md`, from this plan's decisions. The script and the screenshots are
in the task folder (`manual-check.md`, `screens/`).

## Contract

### GET /dash/ · changed

| Item | Before | After |
| --- | --- | --- |
| Success response | `200 text/html`: the activity, status and budget panels | The same, plus the time per step panel (the table of LLD "Dashboard pages", "Time per step", and the chart's `hidden` host), the light SVG, and three module scripts: `pages/js/light.js`, `pages/js/tips.js`, `pages/js/steps3d.js` |

### GET /dash/t/<id> · changed

| Item | Before | After |
| --- | --- | --- |
| Success response (200) | The trace page | The same, plus the light SVG, the attributes the highlight and the timeline's tooltips read (below), and three module scripts: `pages/js/light.js`, `pages/js/tips.js`, `pages/js/trace.js` |

The 404 and 410 notices and `/dash/sources` gain the light SVG and `pages/js/light.js` (decision "Pages with the light").
Authentication, parameters, headers (the CSP included) and errors don't change on any route.

### Static files · new

Served by WhiteNoise under `/dash/static/` with hashed names, cached as immutable (LLD "Dashboard pages").

| Path under `pages/static/` | What it is |
| --- | --- |
| `pages/vendor/three/three.module.min.js` | three.js 0.170.0, byte for byte the npm file `zorzo-site` vendors (SHA-256 in LLD "1. Code structure", "Dashboard 3D chart") |
| `pages/vendor/three/LICENSE` | three.js's MIT license |
| `pages/js/light.js` | the beam along the ribbon and the rims it lights |
| `pages/js/tips.js` | the tooltips of `[data-tip]` targets, and closing every `.tip` on a tap outside or a scroll |
| `pages/js/steps3d.js` | the 3D chart of the time per step |
| `pages/js/trace.js` | the highlight between claims and sources |

### What the scripts read from the HTML · new

Written by the templates, read by the scripts; no other coupling between the two.

| Where | Attribute or element | Read by | Meaning |
| --- | --- | --- | --- |
| Time per step host `div.steps3d` | `hidden`, `data-three` | `steps3d.js` | Shown when the chart draws; the hashed URL of three.js for the dynamic `import()` |
| Inside the host | `canvas` (`aria-hidden`), `div.tip` (`hidden`), `.axis-note` with `data-touch` | `steps3d.js` | The drawing surface, the value box, and the touch wording of the hint (the mouse wording is its text) |
| Time per step table `table.steps-table` | `th[scope=col][data-step]`, `th[scope=row]`, `td[data-ms]` | `steps3d.js` | The steps (columns), the days (rows, their text the label), each value in whole ms (no attribute: no span) |
| Legend of the time per step | `.swatch.step-<step>` (`hidden` until the chart draws) | `steps3d.js` | Each bar's color, read from the swatch's computed `background-color`, so colors stay in the stylesheet |
| Columns of the two columns charts | `g[data-tip="<id>"]` on each day's group | `tips.js` | The id of that day's row in the chart's screen-reader table: the tip shows its `th`, then each column header with its cell |
| Timeline rows of the trace | `li.wf-row[data-tip="<id>"]` and a `<template id>` per row | `tips.js` | The tip's lines, written by the server (decision "Timeline tooltip") |
| Claims of the trace | `li.claim[data-cites="<n> <n>"]`, `.ref[data-source="<n>"]` | `trace.js` | The numbers of the hits the claim cites (only those among the hits) |
| Cited source rows | `tr[data-source="<n>"]` | `trace.js` | The hit's number |
| Light | `svg.light` with `path.beam` | `light.js` | The beam paths (`pathLength="1000"`) and the panels (`.panel`) whose rims it lights, through `--glow`, `--gx`, `--gy` |

## Contract verification

- `GET /dash/` 200 with the time per step table, its figures and the empty state; the same with `?window=7`;
  the chart's host with `data-three` naming a collected file: AC1.
- `GET /dash/` and `GET /dash/t/<id>` 200 with the light decorative and the scripts external modules under
  `/dash/static/`, no inline script or style, CSP unchanged: AC4.
- Each new static file the pages name is collected under its hashed name (`src` and `data-three`): AC1, by
  the existing static-file tests of the activity and trace pages, which follow the new names.
- The attributes the scripts read: no test reads them as structure (spec "Testing decisions": a test never
  asserts on template structure); the behaviour they drive is AC1's, AC2's and AC3's human review, and a
  missing attribute shows there as a chart, tooltip or highlight that doesn't work.

## Decisions

- **three.js: version, vendoring and loading** (the decision this task owns; LLD "1. Code structure",
  libraries, "Dashboard 3D chart"). The spec names the library and its version ("the version `zorzo-site`
  vendors"), so there is no library search for the chart itself; what's ours is how it ships:
  - **Version 0.170.0**, released 2024-10-31 (well past two weeks). `zorzo-site`'s file is byte for byte the
    npm `three@0.170.0/build/three.module.min.js` (SHA-256 `08fd7545…c39e7`, checked against the registry's
    file on 2026-12-02), MIT, 691 KB (171 KB gzipped). It is copied, not linked, because the dashboard image
    builds from this repository only (ADR 0010). 0.170.0 is the last release whose ES module is one file with
    no `import` (0.171 moves most of it to `three.core.js`), which the loading below relies on; a later
    upgrade to a two-file release revisits it.
  - **Served from `/dash/static/`** by WhiteNoise with a hashed name, like the fonts, with no CDN (spec,
    "Identity"; a CDN would add an origin to the CSP and a third party to every visit).
  - **Loaded only when it can draw:** `steps3d.js` checks for WebGL 2 first (three.js 0.170 dropped WebGL 1)
    and only then runs `import(host.dataset.three)`, the hashed URL the template writes with `{% static %}`.
    The trace and sources pages, and browsers without WebGL 2, never download it.
  - **No imports between our scripts:** each script is a standalone module (`<script type="module" src>`:
    strict mode, deferred, no globals). Django's `ManifestStaticFilesStorage` doesn't rewrite JavaScript
    `import` paths unless `support_js_module_import_aggregation` is on (checked in the installed Django 5.2.19,
    `contrib/staticfiles/storage.py`), and that switch is experimental, applies to every `.js` collected
    (the admin's included) and fails `collectstatic` on a path it can't resolve. With no static imports and
    three.js's URL taken from the HTML, every file the browser asks for is a hashed name, and the storage
    stays as it is. Discarded: an import map (it must be an inline `<script>`, which the CSP forbids;
    external import maps aren't supported), turning on the import rewriting (above), a bundler such as
    esbuild (a JavaScript build step and toolchain the repository doesn't have, for four small files).
  - **A cached page after a deploy:** a page the edge cached up to `DASH_CACHE_TTL` before a deploy may name
    hashes the new image no longer has; its scripts then 404, and the page stays as the server HTML (the
    table, no light), which is the no-JavaScript reading. Accepted.
- **CSP-clean scripts** (LLD "Dashboard pages", "Reading without JavaScript"): no `eval`, `new Function`,
  `innerHTML`, `insertAdjacentHTML`, `setAttribute("style", …)` or `style.cssText`; tooltip content is
  copied with `textContent` and `cloneNode`/`template.content`; positions and the light's custom properties
  are set through `element.style` properties and `setProperty`, which `style-src 'self'` doesn't block (only
  `style` attributes and `<style>` elements are inline styles). three.js 0.170 has no `eval` or
  `new Function` (searched in the vendored file), and `renderer.setSize(w, h, false)` leaves the canvas's
  style alone. The CSP doesn't change. The code review checks this list on the diff.
- **No interface text in the scripts:** every string a script shows comes from the HTML (table cells and
  headers, `data-touch`, the timeline's `<template>`), so the translation catalogs stay the one owner of both
  languages and the scripts format no number. The hint's mouse wording is the element's text; the touch
  wording (`(pointer: coarse)`) is its `data-touch`.
- **Tests: no new tool.** Spec "Testing decisions" puts the visual layer (layout, the 3D chart with mouse and
  touch, the light and its reduced-motion switch) under human review with a manual script and screenshots,
  and says browser tests aren't added to the dashboard for it. The repository runs only pytest; the one
  browser test tool in the project is `zorzo-site`'s Playwright 1.64.1, which runs against the site, not the
  dashboard. So the HTTP tests prove what the server writes (the figures, the light's attributes, the
  scripts as external files, the static names), and AC2, AC3 and the behaviour parts of AC1 and AC4 are
  human review in `manual-check.md`. A JavaScript unit runner (Node's `node --test`, Vitest) was considered
  and left out: the scripts hold no rule worth testing apart from the browser (the figures and formats are
  the server's), and it would add Node to this repository's toolchain.
- **Time per step: the figure** (LLD "Dashboard pages", "Time per step"). The mean of the step's span
  `latency_ms` per UTC day, from the prototype's axis note ("ms médios · 14 dias"); 14 UTC days, today
  included, from spec "Pages" (`STEP_DAYS` in LLD "9. Values and configuration", like `SPEND_DAYS`); over the
  rows of LLD "Activity figures" (not past `expires_at`, hidden and removed included: a mean shows no
  question), grouped by the trace's `created_at` day like the questions per day; rounded half up to whole ms
  (`fmt.milliseconds`). It doesn't follow `window`, as the spec gives it its own 14 days. One SQL query
  (`avg` grouped by step and day over a join of `trace_spans` and `public_traces`), in `pages/activity.py`.
- **The table's shape:** one row per day and one column per step, so below 720 px it becomes one card per day
  with each step's figure labelled (spec "Layout per width": tables become one card per row; 14 columns of
  days would not fit 360 px). With no span in the 14 days the panel shows "No step times in the last 14
  days yet." and no table and no host, so the script does nothing.
- **The chart replaces the table only after it draws:** the panel gets `is-3d` (a class, set by the script)
  and the host loses `hidden` after the first frame renders; the table then stays in the page with the `sr`
  class for screen readers and the canvas is `aria-hidden`, the pattern of F02-T06's columns charts. On a
  failed import, a failed renderer or `webglcontextlost`, the class comes off and the table is back. No
  "no WebGL" message: the table is the answer (the prototype's message pointed to a table that wasn't on
  its page).
- **The 3D chart's look and motion are the prototype's** (`app.js`, `steps3d`): camera, lights, bar size and
  gaps, the floor grid, the height scale on the largest mean, the yaw limits and drag speed, the idle sway,
  the hovered bar's glow, the device pixel ratio capped at 2, the camera moved back on narrow panels. Days
  run along x, steps along z. The bar's tip text is "<step> · <day> <value>", from the column header, the
  row header and the cell.
- **Touch rules, one place:** `tips.js` closes every `.tip` on a touch `pointerdown` outside a tip target or
  the chart, and on `scroll`; `steps3d.js` only opens its own. The chart host keeps `touch-action: pan-y`
  and captures the pointer only for a mouse, so a swipe scrolls (AC2). The columns charts' tooltips follow
  the same rules as the chart's.
- **Tooltips of the columns charts** read their day's row of the chart's screen-reader table (already in
  the HTML, F02-T06 and F02-T08), so they add no figure; the script removes each group's `<title>` when it
  attaches, so the browser's own tooltip doesn't show on top. Without JavaScript the `<title>` stays, as
  today. The topics and cited sources bars keep no tooltip (the prototype gives them only a `title`, and
  their figures are visible text).
- **Highlight** (AC3, prototype `trace.js`): mouse, the highlight follows the pointer; touch, a tap sets it
  until the next tap. A scroll doesn't clear it: AC3 says "until the next tap", while the prototype also
  clears on scroll; the criterion wins. The highlight is the `is-linked` class, styled in the sheet; the
  claims and sources keep their text marks (`[n]`), so nothing depends on the highlight to be understood.
- **Light** (prototype `light.js`, `styles.css`): the SVG with the prototype's ribbon and beam paths per page
  (the trace has its own), its gradient stops colored by classes (house style: no presentation colors in the
  templates), `pointer-events: none`, behind the columns; the beam's period, phase, dash, reach and the rim's
  radial glow are the prototype's. Without JavaScript the ribbon shows and the beam sits off screen (its dash
  starts before the viewport), as in the prototype.
- **Reduced motion:** with `prefers-reduced-motion: reduce` at load, `light.js` doesn't start its loop and the
  sheet hides `.beam`; switched on later, the `change` event stops the loop and resets every `--glow` to 0;
  the 3D chart doesn't sway (it still turns on a drag, which the visitor causes). The still ribbon stays
  (decision "Reduced motion and the ribbon").
- **Animation frames only while useful:** the 3D chart renders while it moves (drag, easing, sway) and stops
  when still or off screen (an `IntersectionObserver`), and both loops pause in a hidden tab (the browser's
  `requestAnimationFrame` already does). Not visible to the visitor; it saves a phone's battery.
- **Step colors** extend F02-T01's `step-<step>` classes to the legend swatches, so the 3D bars, the legend and
  the trace's timeline share one color per step.
- **Code layout:** `pages/activity.py` gains `STEP_DAYS` and `step_times(now) -> StepTimes`; `views.py` adds it
  to the `/dash/` context and the timeline row's start (decision "Timeline tooltip"); the templates gain
  the panel, the light and the attributes; four scripts and the vendored three.js under `pages/static/pages/`.
- **Steps of the chart** (owner's decision, 2026-12-02): every step that has a span in the 14 days is a
  column, in the pipeline's order (`guard`, `route`, `cache`, `retrieve`, `rerank`, `assess`, `reformulate`,
  `answer`, `verify`, `repair`, `finish`, the stream schema's), and a step the order doesn't know goes last, as
  stored. The prototype's seven were invented data; this shows what ran, and only the order is kept in
  `pages/activity.py` (`STEP_ORDER`), since the dashboard doesn't import `core`. Discarded: the prototype's
  seven always shown (it hides `cache` and the rare steps).
- **Reduced motion and the ribbon** (owner's decision, 2026-12-02): with `prefers-reduced-motion` only the
  moving part of the light is off, the beam and the rims it lights; the still ribbon stays, as in the
  prototype's sheet and story 40 ("the pages' animated light off"). AC4's text says so (approved by the owner
  with this decision; the AC keeps its ID). Discarded: hiding the whole light.
- **Pages with the light** (owner's decision, 2026-12-02): every public page carries it through `base.html`
  (`/dash/`, the trace, `/dash/sources` and the 404/410 notices), the pages other than the trace with
  `/dash/`'s ribbon paths. The sources and notice pages then load `light.js` (a few KB, never three.js), and
  their "no script" assertions change like the other pages'. Discarded: only the prototype's two pages.
- **Timeline tooltip** (owner's decision, 2026-12-02): the prototype's content, "<step> · started at <ms>",
  "duration <ms>" and the fallback line. The start (ms after the first span, F02-T01's millisecond format)
  becomes a server figure, written in the row's `<template>` and as screen-reader text in the row, so it is
  in the HTML without JavaScript. Discarded: only what the row already shows (the start is the one figure
  the bar shows only by position).

## Files and interfaces

- `apps/dashboard/pages/activity.py`: `STEP_DAYS = 14`, `STEP_ORDER` (the pipeline order, decision "Steps of
  the chart"), `STEPS_SQL`; `step_times(now: datetime | None = None) -> StepTimes`, a dataclass with
  `steps: list[str]` and `days: list[StepDay]` (`day: date`, `ms: list[int | None]`, one per step).
- `apps/dashboard/pages/views.py`: `_activity_context` adds the time per step (steps, rows with the formatted
  and the whole-ms value per cell, the three.js URL is the template's `{% static %}`); `_Row` gains `start`
  (formatted ms) for the timeline tooltip (decision "Timeline tooltip").
- `apps/dashboard/pages/templates/pages/base.html`: the light SVG (block `light`, the trace overriding its
  paths) and a `scripts` block, on every public page (decision "Pages with the light").
- `apps/dashboard/pages/templates/pages/activity.html`: the `p-steps` section in `col-b` between questions per
  day and recent questions (legend, host, table, empty state); `data-tip` on the columns' groups and ids on
  their screen-reader rows; the three scripts.
- `apps/dashboard/pages/templates/pages/trace.html`: `data-cites` on claims, `data-source` on refs and cited
  rows, `data-tip` and a `<template>` per timeline row; the trace's ribbon paths; its scripts.
- `apps/dashboard/pages/static/pages/js/light.js`, `tips.js`, `steps3d.js`, `trace.js` (new): ES modules, no
  exports or imports, each starting on load.
- `apps/dashboard/pages/static/pages/vendor/three/three.module.min.js`, `LICENSE` (new, copied from
  `zorzo-site/assets/vendor/three/`).
- `apps/dashboard/pages/static/pages/styles.css`: the light (ribbon, beam, rim glow on `.panel::before` /
  `::after`), `.tip`, `.steps3d` and `.is-3d`, the steps table and its cards below 720 px, legend swatches per
  step, `is-linked`, the reduced-motion rules; the header comment loses "come later (F02-T11)".
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.{po,mo}`: "Time per step × day", the hint's mouse and
  touch wording ("mean ms · 14 days · drag to turn", "… · tap a bar"), the table's caption and "day" header,
  the empty state, and the timeline tooltip's "started at" and "duration".
- `tests/dashboard/test_activity_page.py`, `tests/dashboard/test_trace_page.py` (and
  `test_sources_page.py`, decision "Pages with the light").
- `docs/features/02-transparency/tasks/11-visual-layer/manual-check.md` and `screens/` (written during
  implementation).

## Existing tests that change

- `test_the_activity_page_reads_without_javascript_and_sends_the_cache_and_security_headers`
  (`test_activity_page.py`), the trace page's matching test (`test_trace_page.py`, the `"<script" not in html`
  assertion) and, with the light on every page, `test_sources_page.py`'s: "no `<script`" becomes "every
  `<script>` is `type="module"` with a `src` under `/dash/static/` and has no body", since the pages now load
  scripts on top; the no-inline-style and CSP assertions stay.
- `test_every_static_file_the_activity_page_names_exists` and `test_every_static_file_the_pages_name_exists`:
  the link pattern also follows `data-three`, and the activity case seeds spans so the chart's host is on the
  page.

## Data change

None.

## Updated documents

- `docs/lld.md`, "1. Code structure", libraries: new row "Dashboard 3D chart" (three.js 0.170.0, the file and
  SHA-256, MIT, served by WhiteNoise, why this version, discarded options).
- `docs/lld.md`, "8. Client", "Dashboard pages": the `/dash/` row's "stacked latency per step" becomes the
  time per step × day of the last `STEP_DAYS` UTC days; new bullet "Time per step" (the figure and the step
  set); the bullet "Reading without JavaScript" gains, as `planned` (F02-T11), what scripts add, the CSP rules
  for scripts, the 3D chart's loading and fallbacks, and the light (every public page; with reduced motion
  only the beam and the rims it lights are off). As the owner decided on 2026-12-02.
- `docs/lld.md`, "9. Values and configuration": the `STEP_DAYS` row (14 days).
- `docs/hld.md`: no change; "6.5 Dashboard data" keeps describing server-rendered pages, and the scripts add
  no part, integration or protocol.
- `task.md`: Status "in progress"; AC4's text says only the light's moving part is off with
  `prefers-reduced-motion` (decision "Reduced motion and the ribbon").
