# F02-T11 manual check (AC1, AC2, AC3, AC4 and AC5, human parts)

The reviewer checks what the HTTP tests can't: the 3D chart, the tooltips, the highlight and the light in a
real browser, with a mouse and with touch, and compares both pages with the prototype
(`../../prototype/screens/dash-*.jpg`, `trace-*.jpg`) at 390, 820 and 1536 px.

## Setup

1. With Postgres up, make a throwaway database, migrate it and seed it with `tools/browser-check/seed.py`
   (traces with spans of every step on each of the last 14 UTC days and older ones without spans, 14
   `budget_daily` rows, a fresh `gateway_states` row whose `models_sha256` is that of
   `config/models.local.yaml`, and one trace with a retrieval of four hits, claims citing two sources, one
   source, a source not among the hits (`#99`) and none, and an `answer` span with a `fallback_reason`; also an
   expired trace, a hidden one and one span of a step the pipeline's order doesn't know); the seed prints that
   trace's id and the path of a JSON file of the values the pages should plot (computed from the rows it wrote,
   by the rules of `docs/lld.md` "Dashboard pages"), and refuses a database whose name lacks "check" or that
   already holds traces, budget rows or a gateway state:

   ```
   docker exec zorzo-postgres-1 createdb -U zorzo zorzo_check
   APP_ENV=local DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo_check uv run python apps/dashboard/manage.py migrate
   uv run python tools/browser-check/seed.py postgresql://zorzo:zorzo@localhost:5432/zorzo_check
   ```

2. Serve it: `APP_ENV=local DATABASE_URL=<that database> uv run gunicorn --chdir apps/dashboard --bind
   127.0.0.1:8001 rag_dashboard.wsgi:application`, and open http://127.0.0.1:8001/dash/?lang=pt and the
   trace's `/dash/t/<id>?lang=pt`. Repeat what follows in English (`?lang=en`) where it says so. The
   automated part of this script runs with `cd tools/browser-check && node check.mjs http://127.0.0.1:8001
   <id> --expected <file>` (setup in `apps/dashboard/AGENTS.md`, its commands table); with `--expected` it also
   checks every plotted value against that file.
3. For touch: the devtools' device toolbar (a touch device at 390 px) and a real phone on the same network
   (bind to the laptop's address instead of 127.0.0.1).

## Script

### Without JavaScript (AC1)

1. Disable JavaScript (devtools, "Disable JavaScript"), reload `/dash/`.
2. The time per step panel shows its table: one row per UTC day of the last 14, today last, one column per
   step in the pipeline's order, "—" where a step had no span; no chart, no legend, no hint.
3. The network panel lists no `three.module.min.*.js` and no script (all blocked).

### Without WebGL (AC1)

1. Start Chrome with `--disable-webgl` (or set `webgl.disabled` to true in Firefox's `about:config`), open
   `/dash/` with JavaScript on.
2. The table stays (as above), and the network panel shows `light.js`, `tips.js` and `steps3d.js` but no
   `three.module.min.*.js`.
3. Re-enable WebGL: the chart replaces the table, with the step legend and the hint; the network panel now
   shows the three.js file (about 171 KB gzipped). The trace and sources pages never fetch it.

### The 3D chart, with a mouse (AC2), at 1536 px

1. A drag left and right turns the chart; it stops turning at the prototype's limits (a yaw between −1.1
   and 0.5 radians, about −63° and 29°) and eases to a stop when released; idle, it sways gently.
2. Hovering a bar lights it and shows "<step> · <day> <value>", the value as the table writes it (compare with
   the table: re-open with JavaScript off, or read it with a screen reader).
3. Leaving the chart hides the value and the bar's light.

### The 3D chart and the columns charts, with touch (AC2), at 390 px

1. The hint reads "ms médios · 14 dias · toque numa barra" ("tap a bar" in English).
2. A tap on a bar shows its value; the chart does not turn on a tap or a swipe.
3. A swipe up or down over the chart scrolls the page.
4. A tap outside the chart, or a scroll, closes the value.
5. On "Perguntas por dia × resultado" and "Gasto diário": a tap on a column shows its day and figures (the
   same as that day's row of the screen-reader table), a tap on another column moves it, a tap outside or a
   scroll closes it. With a mouse the tip follows the pointer, and the browser's own tooltip doesn't show on
   top.

### The trace's timeline tooltip

1. Hover a timeline row (mouse): the tip shows "<step> · começou em <ms>", "duração <ms>" and, on the
   `answer` row, the fallback line in amber. Leaving hides it.
2. With touch: a tap on a row shows it, a tap outside or a scroll closes it.

### The highlight between claims and sources (AC3)

1. With a mouse, hover the claim citing [1] and [2]: its `[1]` and `[2]` marks and the source rows 1 and 2
   light up; nothing else does (the other claim citing [1] stays unlit).
2. Hover source row 1: it lights, with both claims citing it (and their `[1]` marks).
3. Leaving clears it.
4. Hover the claim citing `[3]` and `#99`: source row 3 and its `[3]` mark light; `#99` lights nothing. Hover
   the claim citing none: nothing lights.
5. With touch: tap a claim, lift the finger, scroll the page: the highlight stays. Tap another claim or a
   cited source row: it moves. Tap outside the claims and sources: it clears.

### The light and reduced motion (AC4)

1. The ribbon sits behind the panels and the beam travels along it, lighting the rim of the panel it passes.
2. In the devtools, the `svg.light` element shows `pointer-events: none`; a click on a link or tab drawn over
   it (the "Fontes" tab, a recent question's arrow) reaches the link.
3. Emulate `prefers-reduced-motion: reduce` (devtools, Rendering) and reload: no beam, no lit rim; the still
   ribbon stays; the 3D chart doesn't sway (a drag still turns it).
4. Turn the emulation off, reload, then turn it on while the page is open: the beam stops and every lit rim
   goes dark at once; the chart stops swaying.
5. The same on the trace page (its own ribbon), on `/dash/sources`, and on an expired trace's notice
   (`/dash/t/<any uuid>`).

### Comparison with the prototype (AC5)

1. At 1536 px, compare `/dash/` with `dash-desktop.jpg`: the time per step panel in the middle column between
   questions per day and recent questions, with the 3D bars, the step legend and the axis note; the ribbon and
   beam behind the panels; the tooltips' look (dark box, mono figures in light mint).
2. At 820 px, compare with `dash-tablet.jpg`: the panel fourth, across both columns, 260 px tall.
3. At 390 px, compare with `dash-phone.jpg`: the panel fourth, after questions per day.
4. Compare the trace page with `trace-desktop.jpg`, `trace-tablet.jpg` and `trace-phone.jpg` at the same
   widths, in both languages.
5. At 360 px, nothing scrolls sideways on either page, the time per step table included with JavaScript or
   WebGL off (one card per day below 720 px, each step's figure labelled).

## Accepted differences (plan decisions)

- The chart's columns are the steps that ran in the 14 days, in the pipeline's order, `cache` included
  (decision "Steps of the chart"); the prototype showed seven invented ones.
- The step legend and the hint show only once the chart draws; without it the table stands alone
  ("The chart replaces the table only after it draws"). No "no WebGL" message.
- The topics and cited sources bars keep no tooltip ("Tooltips of the columns charts").
- A scroll doesn't clear the trace's highlight, while the prototype cleared it (decision "Highlight").
- With reduced motion the still ribbon stays (decision "Reduced motion and the ribbon").
- Every public page carries the light, not only the prototype's two (decision "Pages with the light").
- Steps' colors are F02-T01's timeline colors, shared by the bars, the legend and the timeline.
- The step legend wraps under the panel title, as F02-T06's legend of questions per day already does.

## Run of 2026-12-02 (implementer)

A throwaway migrated database (traces on each of the last 30 days, 8 steps of spans on those of the last 14,
14 `budget_daily` rows, a fresh gateway state, and the trace described in Setup, without a corpus, so the
most cited sources panel is empty) served by gunicorn with `APP_ENV=local`; screenshots by headless Chrome
(SwiftShader WebGL) at each width, in `screens/`:

- `dash-desktop-1536.png`, `dash-tablet-820.png`, `dash-phone-390.png` (Portuguese) and `dash-phone-360.png`
  (English): the 3D chart drawn in its cell at each width.
- `dash-desktop-1536-no-webgl.png` (English) and `dash-phone-390-no-webgl.png` (Portuguese), Chrome with
  `--disable-webgl`: the table, and below 720 px one card per day.
- `trace-desktop-1536.png`, `trace-tablet-820.png`, `trace-phone-390.png` (Portuguese) and
  `trace-phone-360.png` (English).
- Seen on the screenshots: the light's ribbon and a lit rim on several panels; nothing cut at the right edge at
  360 px. Seen too, and not from this task: on the trace, the sources' `p.legend` (F02-T12) is laid out as a
  flex row, right-aligned, because the activity page's `.legend` rule (F02-T06) also matches it.
- Left for the owner: every mouse and touch step above, the reduced-motion steps, and the comparison with the
  prototype screens. No criterion is marked passed.

## Run 2 of 2026-12-02 (after review)

The same recipe (a fresh throwaway database seeded the same way, gunicorn, headless Chrome with SwiftShader,
the two runs with `--disable-webgl` too), on the code after the review fixes: the simplify pass (one
`--step-color` per step read by the timeline, the legend and the 3D bars; a global `[hidden]` reset; the
trace's sources paragraph as `p.found-legend`; the light measuring panels only after a scroll or resize; one
material per step in the chart), and the code-review fixes (the rim keeps following the beam inside a panel;
the trace's highlight changes only on a tap, not a swipe; a queued hover probe no longer reopens the chart's
tip after the pointer leaves; one tip open at a time on touch). The ten files in `screens/` are replaced.

- Seen on the screenshots: the trace's sources paragraph now reads as a left-aligned paragraph under the table
  at every width (the flex row of run 1 is gone); the 3D chart, its legend colors and the timeline colors as in
  run 1; the no-WebGL table and its phone cards as in run 1; nothing cut at the right edge at 360 px.
- The changed behaviour (taps, swipes, hover, the rim's motion, reduced motion) doesn't show on a still
  screenshot: every mouse and touch step of the script is still for the owner. No criterion is marked passed.

## Owner's verdict, 2026-12-02

Approved: both pages look and behave as the prototype at the checked widths, with mouse and touch, on the
dashboard served locally with seeded data (laptop and phone on the same network). The headless browser check
(`tools/browser-check`) passed every automated step; the owner asked it to also verify the plotted values.
