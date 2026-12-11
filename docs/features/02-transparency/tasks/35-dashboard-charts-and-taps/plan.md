# Plan for F02-T35: Dashboard charts: 3D steps, taps and activity hit areas

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The owner added this task after the breakdown, from F02-T32's triage (2026-12-11). Its eight items are T32-16 to
T32-21, T32-34 and T32-35 in [F02-T32's plan](../32-triage-of-the-cleanups-behavior-changes/plan.md), from the
`review-nits.md` of F02-T11 (`steps3d.js`, `trace.js`, `activity.html`) and F02-T06 (`styles.css`). The code was
read on `main` at `0ff6de1`. No route, schema or server figure changes. The scripts, one template, the stylesheet,
the columns charts' geometry and the manual browser check (`tools/browser-check/`) change.

The task's criteria name the browser check as their proof. It is the Playwright script F02-T11 built and F02-T22
tightened. It is run by hand against a dashboard seeded by its `seed.py`, and it is not in CI (spec "Testing
decisions": no browser tests on the dashboard in the suite). Each new check below fails when the thing it claims
can't be found or tested, like the existing ones. The run and its PASS/FAIL table go in `browser-check.md` in this
folder.

## Criteria

### AC1

**Mark:** Playwright test (the browser check)

**Scenario:** Given `/dash/` in a WebGL 2 browser, where the check serves three.js through a stand-in module, when
a class the scene setup builds after the renderer (`GridHelper`) throws, then:
- the time per step table stays shown (not `sr`, not clipped) and the chart's host stays hidden;
- the renderer's `dispose` was called (the stand-in's `WebGLRenderer` records it);
- the canvas's context reports `isContextLost()`;
- no `unhandledrejection` event and no page error were reported.

The stand-in re-exports the real file, fetched with a query string the route lets through, and replaces
`GridHelper` with a class that throws.

**Planned test:** `tools/browser-check/check.mjs`, "T35 AC1 [pt] a throw in the scene setup: table shown,
renderer disposed, context lost, no rejection". It runs in its own desktop context.

### AC2

**Mark:** Playwright test (the browser check)

**Scenario:** Given `/dash/` at 1536 px with reduced motion (no sway, so the chart holds still) and the pointer
outside the chart, the check takes a shot of the canvas (unlit). When the mouse hovers a bar, the tip shows and the
canvas differs from the unlit shot, which shows the glow can be seen. Then the mouse button goes down on that bar
without moving. The tip is hidden, and the canvas matches the unlit shot within `STILL_SHARE`, so the glow is gone.
After the button goes up, a mouse move over a bar shows its tip again.

**Planned test:** `check.mjs`, "T35 AC2 [pt] a mouse drag's start hides the tip and the glow".

### AC3

**Mark:** Playwright test (the browser check)

**Scenario:** Given `/dash/` on a 360 px wide touch viewport, the check taps grid points over the chart from the
right edge leftwards until a tap opens the chart's tip. When that tip is wider than 140 px, its box lies inside
the chart host's box, with at most 0.5 px of rounding. If no tap opens a tip wider than 140 px, the check FAILs as
untestable.

**Planned test:** `check.mjs`, "T35 AC3 a wide tip stays inside the chart at 360 px (touch)".

### AC4

**Mark:** Playwright test (the browser check)

**Scenario:** Given `/dash/` at 1536 px without reduced motion, the chart on screen, the pointer outside it and
the check counting the chart's renders (an init script wraps `WebGL2RenderingContext.prototype.clear`, which
three.js calls once per render), when the chart stays idle, then the count follows the owner's rule (decision
"The idle sway"):
- it renders during the first `SWAY_IDLE` after it comes into view (the sway is alive);
- after `SWAY_IDLE` plus a margin, it renders 0 frames over 2 s;
- a pointer move over the chart makes it render again.

The check keeps the LLD's value as its own constant, an independent oracle like `seed.py`'s windows.

**Planned test:** `check.mjs`, "T35 AC4 [pt] the idle chart stops rendering".

### AC5

**Mark:** Playwright test (the browser check)

**Scenario:** Given a trace page on the phone context, the check dispatches synthetic `PointerEvent`s
(`pointerType: "touch"`, their own `pointerId`s and coordinates) on the elements under given points, so no
browser gesture sends a `pointercancel`. Starting with no highlight:
1. **Two fingers.** Finger A goes down on claim[3] and finger B goes down on the first `h2`. B lifts, then A lifts
   on claim[3]. The highlight is `claim[3] ref3 row3`. Today it is empty: B replaced A and cleared on lift.
2. **Past the slop.** A finger goes down on claim[1 2], moves `TAP_SLOP` + 2 px sideways and lifts there, still on
   the claim. The highlight stays `claim[3] ref3 row3`.
3. **Past the slop and back.** The same finger moves `TAP_SLOP` + 2 px, comes back to its start and lifts. The
   highlight stays the same.
4. **Within the slop.** A finger moves `TAP_SLOP` − 2 px and lifts on claim[1 2]. The highlight moves to
   `ref1 ref2 row1 row2`, so the slop doesn't refuse every move.

The existing "AC3 touch" checks, with real CDP touches, still pass: a tap sets the highlight, and swipes keep it.

**Planned test:** `check.mjs`, "T35 AC5 a second finger keeps the first finger's tap" and "T35 AC5 a move past
the slop is not a tap".

### AC6

**Mark:** Playwright test (the browser check), plus a screenshot

**Scenario:** Given `/dash/?window=30` seeded so the topic counts differ in width (an intent with a one-digit count
beside two-digit ones), the check runs at 1536, 390 and 360 px. Every `.hbars svg.track` box starts at the same x
and ends at the same x in every row, within 0.5 px. If every `.n` count has the same rendered width, the check
FAILs as untestable. The topics panel's screenshot at each width goes to `screens/`.

**Planned test:** `check.mjs`, "T35 AC6 [<width>] topic bars line up across rows".

### AC7

**Mark:** Playwright test (the browser check)

**Scenario:** Given `/dash/` seeded with one day of no questions inside the 30-day window and one day of no
spending inside the 14 days (preflight refuses a seed without them):
- **Mouse (V2, V3).** The values checks hover every day, empty days included. Each tip equals the oracle, so an
  empty day's tip shows its day and its zeros (or US$ 0).
- **Touch.** A tap at the middle of the empty day's target shows that day's tip.
- **Segment count.** The checks count segments as `rect.seg` only. Their number equals the oracle's count of
  non-zero figures, as in the run before this task (`54 segments at one scale` on F02-T22's seed, less the empty
  day's), and every day has exactly one `rect.hit`.

**Planned test:** `values.mjs` `checkColumns` (V2 and V3, changed), and `check.mjs`, "T35 AC7 a tap on an empty
day shows its tip (questions, spending)".

### AC8

**Mark:** document

**Scenario:** In `tasks/11-visual-layer/review-nits.md` (T32-16 to T32-21, T32-35) and
`tasks/06-activity-page/review-nits.md` (T32-34), the reviewer finds each row's status reading `fixed (F02-T35)`
in place of `fix in F02-T35 (F02-T32)`, in the Status column.

## Contract

The contract doesn't change: no route, event or table changes. `GET /dash/` keeps its status, headers and CSP.
Its HTML gains one element that a script reads. That coupling is recorded in F02-T11's plan ("What the scripts read
from the HTML"), so it is listed here:

### What the scripts read from the HTML · changed

| Where | Before | After |
| --- | --- | --- |
| Columns of the two columns charts, `g.col-day[data-tip]` | The day's `rect.seg` segments, none for a day with nothing to draw; `tips.js` places the tip from the group's box | First a `rect.hit` over the day's whole slot and the plot's height (transparent, the hover and tap target), then the `rect.seg` segments as before. `tips.js` places the tip above the day's segments, or above the baseline when there are none |

## Contract verification

- `GET /dash/` 200, unchanged status, headers and CSP: the existing HTTP tests in `tests/dashboard/
  test_activity_page.py` ("reads without JavaScript and sends the cache and security headers"), which still pass.
- The `rect.hit` per day and the tip it opens: AC7. As in F02-T11, no pytest asserts on the markup (spec "Testing
  decisions": a test never asserts on template structure).

## Decisions

- **The fallback covers the whole setup (T32-16).** Everything in `draw` after the renderer exists runs in one
  `try`, up to and including the first frame: reading the figures, building the scene, registering the listeners
  and observers, and the first `render`. Any throw takes one failure path:
  - stop the frame loop;
  - disconnect the observers the setup registered;
  - call `renderer.dispose()`;
  - call `WEBGL_lose_context.loseContext()`;
  - put the table back.

  The first-frame `catch { fallBack(); }` of today becomes this path. A context lost later still runs
  `fallBack` (the `webglcontextlost` listener), as now. `draw`'s call site also gets a `.catch` that loses the
  context, so a throw before the renderer exists can't become an unhandled rejection either.
- **A drag's start hides the tip (T32-17).** A mouse `pointerdown` drops the pending probe (`probing = null`)
  and hides the tip. The existing observer then puts the bar's glow back and renders. During a drag `pointermove`
  turns the chart and doesn't probe, as now, so the tip comes back only with the first move after the button goes
  up.
- **The tip's clamp (T32-18).** `TIP_WIDTH` goes away. The left edge is clamped with `tip.offsetWidth`, read after
  the text is set and the tip unhidden, as `tips.js` `place()` already does.
- **What "idle" means for the sway (T32-19).** The chart is idle when no drag is in progress and the ease has
  reached its target. Only then does the owner's rule (decision "The idle sway") apply, so the ease after a release keeps
  its per-frame speed (`EASE` is a share per frame). If the sway stops and resumes, its phase resumes where it
  stopped (a clock that runs only while it sways). This avoids a jump of up to `2 × SWAY` that the ease would show
  as a swing. Reduced motion still means no sway at all.
- **Taps tracked per finger (T32-20, T32-21).** `trace.js` keeps a `Map` from `pointerId` to the point where the
  touch went down:
  - `pointercancel` drops that finger's entry;
  - a `pointermove` farther than `TAP_SLOP` from that point drops it, so a move out and back is not a tap;
  - `pointerup` taps only for a finger still in the map, and removes it.

  A second finger has its own entry, so it neither cancels the first nor is cancelled by it. The slop is measured
  in CSS px (`clientX`/`clientY`), the units the platforms' own slop uses (Android's is 8 dp).
- **The 3D chart's touch tap keeps its rule.** `steps3d.js` probes on a touch `pointerup`, and a horizontal swipe
  on its `touch-action: pan-y` host isn't a scroll either. T32-21 scoped the slop to `trace.js`. The worst case
  there is a bar's value shown after a sideways swipe, which a tap outside closes. Left as is; a later task can add
  it.
- **Topic rows share their columns through `subgrid` (T32-34).** `.hbars` owns the four columns (label, track,
  share, count), the count column being `max-content` over every row. Each `li` spans them with
  `grid-template-columns: subgrid`. The old per-row declaration stays first as the fallback, so a browser without
  subgrid (before Chrome 117, Safari 16, Firefox 71) keeps today's layout. The phone rule changes the same way.
  Discarded: a fixed count width, which cuts or wastes space as counts grow ("9" against "1.240"), and
  `display: contents` on the `li`, which drops the list's semantics in some screen readers.
- **The empty day's target is a `rect.hit`, and the check counts `rect.seg` (T32-35, the decision the task
  owns).** The hit area is a `rect` with class `hit`, the first child of the day's `g` (behind the segments).
  Its fill is transparent in the stylesheet, so it is hit-tested and the CSP stays as it is. The browser check
  selects `rect.seg` wherever it counts or measures segments (`values.mjs` `checkColumns`, the preflight's regex),
  and AC7 also asserts one `rect.hit` per day. `charts.Column` gains the slot (`slot_x`, `slot_width`), and
  `ActivityFrame` gains `columns_height`, so the template writes the hit area from the geometry module like the
  segments. Without JavaScript the group's `<title>` now also shows on an empty day.
- **The hit area's extent.** Decision "Which days get a hit area" below. `tips.js` `place()` anchors on the day's drawn column when the
  target has a `rect.hit`, since the hit area spans the plot's height and its box would push every tip below the
  chart. The trace's timeline rows keep anchoring on their own box.
- **The seed (`tools/browser-check/seed.py`).** It gains:
  - a day with no questions (`EMPTY_QUESTION_DAY_BACK`, past the 14 span days, so the 3D chart is untouched);
  - a day with no `budget_daily` row (`EMPTY_SPEND_DAY_BACK`);
  - one trace whose intent is a rare one (`RARE_INTENT`), so the topic counts differ in width.

  The seed keeps drawing the same random numbers on those days and only skips the insert or overrides the intent,
  so every other figure stays as F02-T22 measured it, and the oracle derives the rest from the ledger as now.
- **No library.** None of this is infrastructure in the sense of `AGENTS.md` "Dependencies". The repository has
  no JavaScript dependencies, and its scripts import nothing (F02-T11's "No imports between our scripts").
  Gesture libraries were considered for the taps: Hammer.js has had no release since 2016, and `@use-gesture`
  targets React. Both would replace about twenty lines with a vendored file. Code stays ours.
- **Constants.** New script values are named module constants with a one-line why, after the declarations at the
  top. The owner's two values carry the LLD's names (`SWAY_IDLE_MS`, `TAP_SLOP_PX`), and the LLD's section 9
  owns them.
- **Overlap with sibling tasks.** None of the parallel tasks edits these scripts or `check.mjs`. The shared files
  are:
  - `apps/dashboard/pages/static/pages/styles.css`: F02-T33 edits the evals rules and F02-T34 the sources
    table's badge. The rules are disjoint, but a merge can conflict on nearby lines.
  - `docs/lld.md`, section 8 "Dashboard pages": F02-T34 may edit the trace's bullets. This task edits "Reading
    without JavaScript" and section 9's table.
  - F02-T38 recaptures the activity figure after this task, on the charts as this task leaves them. If it seeds
    its scene with `tools/browser-check/seed.py`, the new empty days and the rare intent show in its figure.
    Its plan decides the scene.
- **The idle sway (owner's value, 2026-12-11).** The chart stops rendering after an idle `SWAY_IDLE` of 10 s,
  counted from its last wake (its first frame, coming into view, or any pointer event on it), with no frame-rate
  cap. The sway turns at about 1° per second, so any frame rate shows it the same, and only a stop saves a tab left
  open on the dashboard. Discarded: a cap of about 30 fps (the review's suggestion), which runs as long as the
  chart is on screen.
- **The tap slop (owner's value, 2026-12-11).** `TAP_SLOP` is 10 CSS px, a little over Android's 8 dp touch slop,
  so a finger's roll on lift still taps while a deliberate swipe doesn't.
- **Which days get a hit area (owner's decision, 2026-12-11).** Every day gets one, over its whole slot (the
  column plus the gaps on both sides) and the plot's height. The task's goal is "every day of a chart within
  reach", and at 30 days on a 360 px phone a column is about 6 px wide while its slot is about 10 px. It is also
  one rule instead of a branch for empty days. Hovering above a short column, or in the gap beside it, shows that
  day's tip. Discarded: a hit area only on days that draw nothing, as wide as a column, which leaves a non-empty
  day as hard to tap as today.

## Files and interfaces

- `apps/dashboard/pages/static/pages/js/steps3d.js`:
  - `draw` runs its setup and first frame in one `try`, with the failure path described in "Decisions";
  - the mouse `pointerdown` hides the tip;
  - the clamp uses `tip.offsetWidth`, and `TIP_WIDTH` goes away;
  - `frame` follows the idle rule, with a sway clock and a wake on view and pointer events;
  - the entry point adds a `.catch` to the `draw` call.
- `apps/dashboard/pages/static/pages/js/trace.js`: the `Map` of touches, with handlers for `pointerdown`,
  `pointermove`, `pointercancel` and `pointerup`; the header comment says what a tap is.
- `apps/dashboard/pages/static/pages/js/tips.js`: `place()` anchors on the day's `rect.seg` stack, or on the
  baseline, when the target has a `rect.hit`.
- `apps/dashboard/pages/charts.py`: `Column.slot_x` and `Column.slot_width` (set by `stacked_columns`, empty
  rows included), and `ActivityFrame.columns_height`.
- `apps/dashboard/pages/templates/pages/activity.html`: a `rect.hit` first in each `g.col-day` of both columns
  charts.
- `apps/dashboard/pages/static/pages/styles.css`: `.hbars` and `.hbars li` (subgrid, desktop and phone), and
  `.col-day .hit`.
- `tools/browser-check/seed.py`: `EMPTY_QUESTION_DAY_BACK`, `EMPTY_SPEND_DAY_BACK`, `RARE_INTENT`.
- `tools/browser-check/values.mjs`: `checkColumns` hovers every day, counts `rect.seg` and checks one `rect.hit`
  per day.
- `tools/browser-check/check.mjs`:
  - the preflight requires an empty day in each columns chart and counts `rect class="seg"`;
  - the T35 checks of AC1 to AC7, with a 360 px touch context and the three.js stand-in route;
  - the header comment lists them.
- `docs/features/02-transparency/tasks/11-visual-layer/review-nits.md`, `.../06-activity-page/review-nits.md`:
  the statuses (AC8).
- `docs/features/02-transparency/tasks/35-dashboard-charts-and-taps/browser-check.md` and `screens/` (new
  records): the run and the topics screenshots.

## Existing tests that change

- `tools/browser-check/values.mjs` V2 and V3 (`checkColumns`):
  - an empty day is hovered and its tip checked, instead of its screen-reader row being read;
  - segments are `rect.seg`.

  Their summaries change from "N columns hovered, M empty day(s) read from the table row" to every day hovered.
- `tools/browser-check/check.mjs` preflight: the segment regex matches `rect class="seg` after a `rect.hit`.
- No pytest changes. `test_activity_page.py` counts `class="col-day"`, which stays one per day, and its texts are
  unchanged.

## Data change

None. The seed of the manual browser check changes (see "Decisions"), and nothing in a real database does.

## Documents updated

- `docs/lld.md`, section 8 "Dashboard pages", "Reading without JavaScript", "What scripts add": each day of a
  columns chart is a hover and tap target over its slot, empty days included, and its tooltip sits above the day's
  column or its baseline.
- `docs/lld.md`, same section, "3D chart":
  - the table also comes back when the scene's setup fails, with the renderer disposed and the context released;
  - a drag's start hides the value;
  - the idle rule (`SWAY_IDLE`);
  - the trace's tap is tracked per finger and ends within `TAP_SLOP` of where it went down.
- `docs/lld.md`, section 9 "Values and configuration": the rows `SWAY_IDLE` (10 s) and `TAP_SLOP` (10 CSS px),
  the owner's values.
- `docs/lld.md` header: the date.
