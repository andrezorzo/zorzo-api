# Review nits left for later

Findings the F02-T11 reviews rated as nits, left out of the PR on purpose: none of them changes a figure a
visitor reads or breaks a fallback. A later cleanup task picks them up.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `apps/dashboard/pages/static/pages/js/steps3d.js` | Only the import and `new WebGLRenderer` are inside the try: a throw in the scene setup leaves an unhandled rejection and a live WebGL context (the table stays). | Wrap the setup in the same try, or catch `draw(...)` and dispose + `loseContext()`. | open |
| `apps/dashboard/pages/static/pages/js/steps3d.js` | Starting a mouse drag leaves the hovered bar's tip and glow in place while the chart turns. | Hide the tip on a mouse pointerdown (the observer then unhovers). | open |
| `apps/dashboard/pages/static/pages/js/steps3d.js` | The tip's left edge is clamped with a fixed `TIP_WIDTH` of 140 px, but a long line is wider, so at 360 px it can be cut at the right edge. | Clamp with `tip.offsetWidth` after unhiding, as `tips.js` `place()` does. | open |
| `tests/dashboard/test_trace_page.py` | PEP 8 house rule: a bare `1000` converts µs to ms. | A named `US_PER_MS` next to `MS`. | open |
| `apps/dashboard/pages/activity.py` | The time per step adds one query per `/dash/` render (14 days, per step and day) that the window's span scan can't share (simplify). | Cache it per UTC day or a short TTL if the page gets slow. | open |
| `apps/dashboard/pages/static/pages/js/steps3d.js` | The sway renders at 60 fps while the chart is on-screen and idle (simplify). | Cap at ~30 fps or stop after a few idle seconds. | open |
| `apps/dashboard/pages/templates/pages/base.html` | Each ribbon and beam path writes the same `d` twice (simplify). | A `<use>` for the ribbon (the beam stays a `<path>` for `getTotalLength`). | open |
| `tests/dashboard/test_budget_page.py` | `spend_rows` matches `<tr[^>]*>`; a new attribute on `<th>` would break it again (simplify). | Parse rows with the HTML helper. | open |
| `apps/dashboard/pages/static/pages/js/trace.js` | A second finger on the screen replaces the tracked touch, so the first finger's tap does nothing (and the second's lift may clear). | Track uncancelled touches per `pointerId` (a Set). | open |
| `apps/dashboard/pages/static/pages/js/trace.js` | A swipe the browser doesn't turn into a scroll (page fits the viewport, horizontal swipe) sends no `pointercancel`, so it counts as a tap. | Also skip the pointerup when the finger moved past a small slop distance. | open |
| `tools/browser-check/check.mjs` | A hand-rolled runner (`attempt`/`check`, PASS/FAIL table, exit code) where `@playwright/test` would give `expect` polling, projects, retries and reports (simplify). | Port to `@playwright/test` if the tool grows. | open |
| `tools/browser-check/check.mjs` | Bars are found by probing a grid over the canvas; a camera or layout change breaks it, and the drag check compares pixels (simplify). | A small hook on the chart (bar screen positions, camera state), if the app ever exposes one. | open |
| `tools/browser-check/check.mjs` | AC1's still-page setup (CSSOM rules, reduced motion, hidden canvas) isn't undone in a `finally`, so a throw leaves later checks in that state. | try/finally around it. | open |
| `tools/browser-check/seed.py` | The throwaway-name guard is a substring match on "check" (`zorzo_checkout` would pass), and argparse accepts abbreviations of `--force-database-name`. | Match `^[a-z0-9_]*_check$`; `allow_abbrev=False`. | open |
| `tools/browser-check/check.mjs` | The comment above `PIXEL_DELTA`/`DRAWN_SHARE` describes `STILL_RULES`. | Move it. | open |
| `tools/browser-check/check.mjs` | Pre-existing in the script: `sampleLight` counts `--glow: "0.000"` as lit. | Count `Number(g) > 0`. | open |
| `tools/browser-check/check.mjs` | "AC4 no reduce: beam moves, rims lit" still samples at a fixed 250 ms gap for 1 s, so a slow headless run can fail it while the light works. | Start with `beamMove()`, then poll `maxGlow` with `until()`. | open |
| `tools/browser-check/check.mjs` | The colour probe accepts any `--step-color` string; an invalid one silently becomes the previous colour (or black). | Set a sentinel `fillStyle` first and fail when it stays. | open |
| `tools/browser-check/check.mjs` | The stillness pairs are only 3 frames apart under a 0.1% tolerance, so a slow drift can pass as still. | Space the second shot by time as well. | open |
| `tools/browser-check/seed.py` | The oracle hardcodes the dashboard's windows (14/30 days) and the pipeline order instead of reading them, so a changed default gives a false FAIL (simplify). | Kept independent of the app on purpose; update both when a window changes. | open |
| `apps/dashboard/pages/templates/pages/activity.html` | A day with zero questions (or zero spending) draws no column, so it has no hover or tap target for its tooltip; its figures are only in the screen-reader table. | A transparent full-height hit area per day — not a `rect` inside the `g[data-tip]` (the browser check counts every rect as a segment), or make the check select only `rect.seg`. | open |
| `tools/browser-check/seed.py` | The oracle drops an outcome outside the known series (as the dashboard does), where the LLD says questions are every trace; removed traces are never seeded, so "hidden and removed ones included" goes untested. | Count every trace in the total, flag unknown outcomes; seed one removed trace. | open |
| `tools/browser-check/seed.py` | The expected file is written after the commit, so a bad `--expected-out` leaves a seeded DB with no oracle that can't be seeded again. | Write the JSON before the transaction ends. | open |
| `tools/browser-check/seed.py` | PEP 8 house rule: bare `timedelta(hours=1)` (expired trace) and `indent=1`. | Named constants. | open |
| `tools/browser-check/values.mjs` | Only the front step's floor is tied to real geometry; an offset on one deeper step's bars is absorbed into its fitted floor, limited only by the floor ordering. | Bound each deeper floor's spacing to its neighbours as measured, or use visible bases where they show. | open |
| `tools/browser-check/values.mjs` | The columns check reads only each segment's height, not its y or x: a stacking bug (segments overlapping from the bottom) or columns out of x order still pass. | Check each segment's y is the running sum and x increases with the day. | open |
| `tools/browser-check/values.mjs` | "One chart scale" is the segments' median and is never compared with the axis's top tick. | Require the median scale = chart height / axis top. | open |
| `tools/browser-check/values.mjs` | The per-step cap (5 unmeasured bars) replaced the chart-wide cap of 12, so ~35 bars could go unmeasured across steps. | Keep a total cap as well. | open |
| `tools/browser-check/values.mjs` | `heightProblems`' doc comment describes a front-step k' fit and an `E_MAX_PX` that the code doesn't have (it bounds the base drop only). | Reword, or add the k' agreement check. | open |
| `apps/dashboard/pages/static/pages/js/light.js` | The light's loop can't pause off-screen: its SVG is fixed at 100vw × 100vh, so it always intersects; a hidden tab pauses it (rAF). | None; recorded. | recorded |
