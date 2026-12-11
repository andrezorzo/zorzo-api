# Browser check: F02-T35

Run of `tools/browser-check/check.mjs` with the T35 checks, against the dashboard at commit `54a84ad`. The dashboard
was served by gunicorn on 127.0.0.1:8035 (`APP_ENV=local`). The database was a throwaway `zorzo_t35_check`,
migrated and seeded by the changed `seed.py`: one day with no questions (20 days back), one day with no
spending (9 days back), and one question with the rare intent `contact`. The browser was Playwright 1.64.1's
headless chromium with SwiftShader, at about 3 to 4 WebGL frames a second, on a machine with a load average
of about 10.

Result of the record run: **57 PASS, 0 FAIL** (one `MANUAL` row, as before).

## Before the fix (red)

The same checks were run against `main`'s scripts, template and stylesheet, with the new seed: **40 PASS, 17 FAIL**.
Every T35 check failed:
- AC1: `dispose calls=0; context lost=false; unhandledrejection=1; page errors=1`.
- AC2: with the button down the tip stayed and 189 px still differed from the unlit chart.
- AC3: a 146 px tip ran from x 198 to 344 in a chart ending at 338.
- AC4: 7 renders in 2 s at 12 s after the last wake.
- AC5: a second finger cleared the first finger's tap, and a 12 px move still tapped.
- AC6, at every width: with a count of "12.345" in one row, that row's bar ended 12 px short.
- AC7: no `rect.hit`.
- V2 and V3: the empty day couldn't be hovered.
- T7: the forced throw's page error.

A few unrelated checks failed through `page.screenshot` timeouts under load, as in F02-T22's record.

## Notes

- **AC5's expected highlight.** The plan's scenario writes the highlight after the two-finger tap on claim[3] as
  `claim[3] ref3 row3`. A tap on a claim highlights that claim's marks and source rows, not the claim itself:
  F02-T11's mouse check reads `ref3 row3` for claim[3], and `claim[3] ref3 row3` is what a tap on source row 3
  gives. The check expects `ref3 row3`, the result of a tap on claim[3].
- **AC6's widths.** The seed's counts are 39, 34, 26, 23 and 1. Even the two-digit ones are narrower than the count
  column's 30 px minimum, so the old per-row grid already lined them up. To cover "whatever the counts' widths",
  the check also writes "12.345" into the first row's count and measures again: before the fix, that row's bar
  ended 12 px short. The seeded case still fails as untestable when every count has the same width.
- **AC4's ease after the stop.** When `SWAY_IDLE` has passed, the sway's phase holds and the chart keeps easing to
  that still yaw until it is within `STILL`. `EASE` is a share per frame, so that tail is a number of frames:
  61 on SwiftShader (18 s at its frame rate), an estimated 45 at 60 fps (under a second). The check allows 120
  renders after `SWAY_IDLE` and then requires 2 s with none.
- **AC7 and Chrome's touch adjustment.** A tap on an empty day first went to the day before's column (first run after the fix: tip
  "20/11" for the empty 21/11). Chrome's touch adjustment moves a tap to a nearby element it takes as a tap
  target, and an element styled by `:hover` counts as one. The days with columns qualified through
  `.col-day:hover .seg`, but the empty day's lone `rect.hit` didn't. The stylesheet now also names
  `.col-day:hover .hit`, with a comment that the AC7 tap catches its removal.
- **AC1's stand-in.** three.js's `WebGLRenderer` sets `dispose` as an own property in its constructor, so the
  stand-in wraps that property instead of overriding the method.

## Screens

- `screens/t35-ac6-topics-1536.png`, `-390.png`, `-360.png`: the topics panel at each width, the seeded counts
  (before the "12.345" write).
- `screens/t35-ac3-wide-tip-360.png`: the 146 px tip inside the chart at 360 px.
- `screens/t35-ac7-touch-daily.png`, `screens/t35-ac7-touch-spend.png`: the empty days' tips after a tap.
- `screens/t35-ac1-scene-throws.png`: the table shown after the forced throw.

## Table of the record run

| Check | Result | Evidence |
|---|---|---|
| AC1 [pt] WebGL: chart draws, table sr-hidden, three.js fetched | PASS | still: chart 0 px and background 0 px moved between two shots; shown vs hidden: 26503/88960 px differ, 25856 of them near the 9 step colours (share 0.291, needs >0.15), drawn=true; table in DOM (14 rows) sr=true, absolute+clip 0=true, hit-testable=false; legend=true; three requests=1 |
| T6 [pt] columns tooltips (mouse) | PASS | daily-1: "12/11respondida 3não está nas minhas fontes 0recus" hides on leave=true <title>s=0; spend-1: "28/11gasto US$ 0,02525" hides on leave=true <title>s=0 |
| AC2 mouse: hover shows tip, leave hides it | PASS | tip "rerank · 29/11 359 ms"; left to (2,2) outside .steps3d: hidden=true, visible again in 0/10 frames |
| AC4 light SVG: aria-hidden, no text, pointer-events none, links reachable | PASS | aria-hidden=true textLen=0 <text>=0 pointer-events=none tab link hit=true |
| AC4 no reduce: beam moves, rims lit | PASS | beam=true, panels=10; dashoffset -490.787 -> -528.427; a rim lit=true |
| AC4 reduce turned on while open: beam stops, rims dark | PASS | beam=true, panels=10; before reduce -64.7368 -> -100.403; after reduce -126.167 -> -126.167; lit panels=0 |
| AC4 reduced motion at load (dash): beam still and hidden, no rim glow, ribbon present | PASS | beam=true, panels=10; dashoffset "" -> ""; beam display=none; lit=0; ribbon=true |
| AC2 mouse: drag turns the chart (reduced motion, so no sway) | PASS | tip hidden at the 3 screenshots=true,true,true; idle canvas stable=true; after a 150 px drag changed=true |
| T6 [pt] trace timeline tooltip (mouse) | PASS | tip "guard · começou em 0 msduração 140 ms"; hidden on leave=true |
| AC3 [pt] mouse highlight | PASS | claim[1 2] -> {ref1 ref2 row1 row2}; row1 -> {claim[1 2] claim[1] ref1 ref1 row1}; claim[3] -> {ref3 row3}; claim[] -> {}; claim[1 2] again -> {ref1 ref2 row1 row2}; after leave {} |
| T7 [pt] trace never fetches three.js | PASS | three requests=0 |
| AC4 no reduce (trace): beam moves | PASS | beam=true, panels=4; dashoffset -529.259 -> -549.066 |
| AC4 reduced motion at load (trace): beam still and hidden, no rim glow, ribbon present | PASS | beam=true, panels=4; dashoffset "" -> ""; beam display=none; lit=0; ribbon=true |
| AC1 [en] WebGL: chart draws, table sr-hidden, three.js fetched | PASS | still: chart 0 px and background 0 px moved between two shots; shown vs hidden: 26506/88960 px differ, 25856 of them near the 9 step colours (share 0.291, needs >0.15), drawn=true; table in DOM (14 rows) sr=true, absolute+clip 0=true, hit-testable=false; legend=true; three requests=1 |
| T6 [en] columns tooltips (mouse) | PASS | daily-1: "11/12answered 3not in my sources 0declined 0search" hides on leave=true <title>s=0; spend-1: "11/28spending US$ 0.02525" hides on leave=true <title>s=0 |
| T6 [en] trace timeline tooltip (mouse) | PASS | tip "guard · started at 0 msduration 140 ms"; hidden on leave=true |
| AC3 [en] mouse highlight | PASS | claim[1 2] -> {ref1 ref2 row1 row2}; row1 -> {claim[1 2] claim[1] ref1 ref1 row1}; claim[3] -> {ref3 row3}; claim[] -> {}; claim[1 2] again -> {ref1 ref2 row1 row2}; after leave {} |
| T7 [en] trace never fetches three.js | PASS | three requests=0 |
| AC2 touch: hint reads 'tap a bar' | PASS | hint "ms médios · 14 dias · toque numa barra" |
| AC2 touch: a tap on a bar shows its tip | PASS | tap at (108,458) -> "rerank · 28/11 422 ms" |
| AC2 touch: a scroll closes the chart's tip | PASS | open=true; scrollY 568 -> moved=true; closed=true |
| AC2 touch: a tap outside closes the chart's tip | PASS | open=true; after a tap on #h-steps (outside the charts) closed=true |
| AC2 touch: bar then a questions-per-day column -> one tip | PASS | chart tip open first=true; column on screen=true; open tips: ["columns: 12/11respondida 3não está nas "] |
| AC2 touch: another column moves the tip, a tap outside closes it | PASS | after daily-14: 1 tip(s), "25/11respondida 4não está nas " differs from daily-1's=true; closed after a tap outside=true |
| AC2 touch: the page scrolls over the chart after a tap | PASS | tip open after the tap=true; touch-action=pan-y; touch swipe over the canvas scrollY 568 -> 793; wheel 793 -> 943 |
| T35 AC7 a tap on an empty day shows its tip (questions) | PASS | daily-10 (21/11): 10.1x172.0 px target, under its middle daily-10; tip after the tap ["21/11respondida 0não está nas minhas fon"] |
| T35 AC7 a tap on an empty day shows its tip (spending) | PASS | spend-5 (02/12): 19.1x172.0 px target, under its middle spend-5; tip after the tap ["02/12gasto US$ 0"] |
| AC3 touch: a tap on a claim keeps the highlight | PASS | tap claim[1 2] -> {ref1 ref2 row1 row2} |
| AC3 touch: scrolling keeps it | PASS | scrolled=true; {ref1 ref2 row1 row2} |
| AC3 touch: a swipe from outside claims and sources keeps it | PASS | start (195,253) outside claims/sources; scrollY 894 -> 999; pointercancel +1; {ref1 ref2 row1 row2} |
| AC3 touch: a swipe starting on another claim keeps it | PASS | scrollY 999 -> 1104; pointercancel +1; {ref1 ref2 row1 row2} |
| AC3 touch: a tap on a source row moves it | PASS | tap row3 -> {claim[3] ref3 row3} |
| AC3 touch: a tap elsewhere clears it | PASS | before the tap {claim[3] ref3 row3}; after a tap on the first h2: {} |
| T6 trace timeline tooltip (touch) | PASS | tap -> tip with "começou em"=true; closed after a scroll=true |
| T35 AC5 a second finger keeps the first finger's tap | PASS | start {}; finger A down on claim[3], finger B down and up on an h2 -> {}; A up -> {ref3 row3} |
| T35 AC5 a move past the slop is not a tap | PASS | start {ref3 row3}; down on claim[1 2], moved 12 px to claim[1 2], lifted -> {ref3 row3} (want {ref3 row3}); down on claim[1 2], out 12 px and back, lifted -> {ref3 row3} (want {ref3 row3}); down on claim[1 2], moved 8 px, lifted -> {ref1 ref2 row1 row2} (want {ref1 ref2 row1 row2}) |
| T35 AC1 [pt] a throw in the scene setup: table shown, renderer disposed, context lost, no rejection | PASS | stand-in GridHelper threw=true; table sr=false clipped=false 540x445px 14 rows; chart host shown=false, is-3d=false; dispose calls=1; context lost=true; unhandledrejection=0; page errors=0 |
| T35 AC2 [pt] a mouse drag's start hides the tip and the glow | PASS | hovered bar at (692,466): 189/88960 px lit; button down: tip hidden=true, 0 px differ from the unlit chart (at most 88); after the button went up a move shows the tip=true |
| T35 AC3 a wide tip stays inside the chart at 360 px (touch) | PASS | tap at (280,374) -> "answer · 11/12 948 ms", 146.0 px wide; tip box [192.0,340.2,338.0,370.9] in the chart's [22.0,270.2,338.0,530.2]=true |
| T35 AC4 [pt] the idle chart stops rendering | PASS | renders in the 2000 ms after the pointer left: 6; after 10000 ms (SWAY_IDLE) 61 more (the ease to the held sway, at most 120), the last 28.2 s after the last wake, then none for 2000 ms=true; in the 2000 ms after a move over the chart: 10 |
| T35 AC6 [1536] topic bars line up across rows | PASS | 5 rows, counts 39 (14.0 px), 34 (14.0 px), 26 (14.0 px), 23 (14.0 px), 1 (7.0 px): bars x 198.0..198.0 to 360.0..360.0; with "12.345" in the first row: x 198.0..198.0 to 348.0..348.0 |
| T35 AC6 [390] topic bars line up across rows | PASS | 5 rows, counts 39 (14.0 px), 34 (14.0 px), 26 (14.0 px), 23 (14.0 px), 1 (7.0 px): bars x 152.0..152.0 to 266.0..266.0; with "12.345" in the first row: x 152.0..152.0 to 254.0..254.0 |
| T35 AC6 [360] topic bars line up across rows | PASS | 5 rows, counts 39 (14.0 px), 34 (14.0 px), 26 (14.0 px), 23 (14.0 px), 1 (7.0 px): bars x 152.0..152.0 to 236.0..236.0; with "12.345" in the first row: x 152.0..152.0 to 224.0..224.0 |
| V0 the seed's day and the run's | PASS | seeded and run on 2026-12-11 |
| V1 [pt] time per step table equals the oracle | PASS | 14 days x 9 steps (the unknown step last), every cell equals the oracle |
| V2 [pt] questions-per-day tips equal the oracle (mouse) | PASS | 30 days hovered (1 empty), one rect.hit each; 52 rect.seg drawn for 52 figures above 0, 52 at one scale; every tip equals the oracle |
| V3 [pt] daily-spending tips equal the oracle (mouse) | PASS | 14 days hovered (1 empty), one rect.hit each; 13 rect.seg drawn for 13 figures above 0, 13 at one scale; every tip equals the oracle |
| V4 3D chart: every bar's tip equals the table and the oracle (mouse hover) | PASS | 113 bars found (111 at yaw 0), 113 cells with a value; tip values != table/oracle: none; cells no bar reached: none; real hover didn't show the probed tip: none |
| V5 3D chart: bar heights follow the values (per step, one depth) | PASS | bars per step: guard 14, route 14, cache 10, retrieve 14, rerank 14, assess 11, answer 14, verify 13; possibly hidden tops left out: 6; floor tilt across each step (px): guard 28.2, route 24.1, cache 14.5, retrieve 18.6, rerank 15.6, assess 15.2, answer 8.8, verify 12.0; scale k per step: guard 0.0767, route 0.0764, cache 0.0726 (small: neighbours' floor and scale), retrieve 0.0693, rerank 0.0670, assess 0.0596, answer 0.0613, verify 0.0542; bars unmeasured over the chart: 8 (at most 12); floor spacing per step of depth (px): 11.1, 9.7, 7.6, 9.1, 4.8, 8.0; small step cache's bars over their scale's height: 1.83 px on average (allowed 0.7..3); front step guard's bases below its fitted floor: 4.5..7.9 px (allowed 2..10); worst error of a bar >= 7 px: 2.6%; tolerance 8% or 1 px; every bar within it |
| V1 [en] time per step table equals the oracle | PASS | 14 days x 9 steps (the unknown step last), every cell equals the oracle |
| V2 [en] questions-per-day tips equal the oracle (mouse) | PASS | 30 days hovered (1 empty), one rect.hit each; 52 rect.seg drawn for 52 figures above 0, 52 at one scale; every tip equals the oracle |
| V3 [en] daily-spending tips equal the oracle (mouse) | PASS | 14 days hovered (1 empty), one rect.hit each; 13 rect.seg drawn for 13 figures above 0, 13 at one scale; every tip equals the oracle |
| V6 3D chart: every reachable bar's tip equals the oracle (tap, phone) | PASS | 99 of 113 bars reachable at the phone's fixed angle, each tapped; tip values != table/oracle: none; tap didn't show the probed tip: none |
| AC1 no JavaScript: table visible | PASS | table sr=false 540x445px, 14 rows; chart host visible=false; three requests=0 |
| AC1 [pt] no WebGL: table visible, three.js not fetched | PASS | webgl2=false; table sr=false 540x445px; scripts fetched=light.js,tips.js,steps3d.js; three requests=0; chart host visible=false |
| AC1 [en] no WebGL: table visible, three.js not fetched | PASS | webgl2=false; table sr=false 540x445px; scripts fetched=light.js,tips.js,steps3d.js; three requests=0; chart host visible=false |
| T7 no console errors / CSP violations (both pages, both langs, with and without WebGL) | PASS | 0 console errors, 0 page errors, 0 securitypolicyviolation events |
| Real-finger touch | MANUAL | taps and swipes are touch events sent through CDP (Input.dispatchTouchEvent), which go through Chrome's scroll handling; a real phone (momentum, swipe thresholds) can still differ |

57 PASS, 0 FAIL
