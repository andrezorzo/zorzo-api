# Browser check: F02-T22

Run of `tools/browser-check/check.mjs` on the tightened checks (commits 8 and 9), against the unchanged
dashboard served by gunicorn on 127.0.0.1:8022, on a throwaway database `zorzo_t22_check` seeded by the
tightened `seed.py` (one removed trace included). Playwright 1.64.1, headless chromium (SwiftShader), the
machine under a load average of 35 to 45 from other work.

Result of the last full runs:

- Run with every strengthened check: 45 PASS, 1 FAIL. The one FAIL is `T6 [pt] trace timeline tooltip (mouse)`,
  `page.screenshot: Timeout 30000ms exceeded`.
- The run after it: 44 PASS, 2 FAIL (the same T6 check, and `AC3 [pt] mouse highlight`, the same
  `page.screenshot` timeout).
- The baseline run before any change, same machine, ran 46 PASS, 0 FAIL, and the earlier run of the new checks
  failed only `AC3 [pt] mouse highlight`, again a screenshot timeout.

The failing check changes from run to run and always on a plain `page.screenshot` call that the F02-T22 changes
do not touch, so these are timeouts of a saturated machine, not a finding against the dashboard. Every
strengthened check (the seed's removed trace counted by the dashboard, the floor spacing, the small-step mean,
the unmeasured-bar total, the column stack, order and scale checks, the still-page pairs, the light sampling)
passed in every run. A rerun on a quiet machine is the main session's to do before merge.

Measured values that set the new bounds (`values.mjs`): bars unmeasured over the chart 8 (cap 12); floor
spacing ratio between consecutive steps 0.53 to 1.67 (allowed 0.3..3); small step `cache`'s bars 1.83 px over
their scale's height on average (allowed 0.7..3).

## Table of the run with 45 PASS

| Check | Result | Evidence |
|---|---|---|
| AC1 [pt] WebGL: chart draws, table sr-hidden, three.js fetched | PASS | still: chart 0 px and background 0 px moved between two shots; shown vs hidden: 26503/88960 px differ, 25856 of them near the 9 step colours (share 0.291, needs >0.15), drawn=true; table in DOM (14 rows) sr=true, absolute+clip 0=true, hit-testable=false; legend=true; three requests=1 |
| T6 [pt] columns tooltips (mouse) | PASS | daily-1: "11/11respondida 3não está nas minhas fontes 0recus" hides on leave=true <title>s=0; spend-1: "27/11gasto US$ 0,02525" hides on leave=true <title>s=0 |
| AC2 mouse: hover shows tip, leave hides it | PASS | tip "rerank · 28/11 359 ms"; left to (2,2) outside .steps3d: hidden=true, visible again in 0/10 frames |
| AC4 light SVG: aria-hidden, no text, pointer-events none, links reachable | PASS | aria-hidden=true textLen=0 <text>=0 pointer-events=none tab link hit=true |
| AC4 no reduce: beam moves, rims lit | PASS | beam=true, panels=10; dashoffset -540.839 -> -635.95; a rim lit=true, max --glow=1 |
| AC4 reduce turned on while open: beam stops, rims dark | PASS | beam=true, panels=10; before reduce -154.331 -> -281.15; after reduce -281.15 -> -281.15; lit panels=0 |
| AC4 reduced motion at load (dash): beam still and hidden, no rim glow, ribbon present | PASS | beam=true, panels=10; dashoffset "" -> ""; beam display=none; lit=0; ribbon=true |
| AC2 mouse: drag turns the chart (reduced motion, so no sway) | PASS | tip hidden at the 3 screenshots=true,true,true; idle canvas stable=true; after a 150 px drag changed=true |
| T6 [pt] trace timeline tooltip (mouse) | FAIL | error: page.screenshot: Timeout 30000ms exceeded. |
| AC3 [pt] mouse highlight | PASS | claim[1 2] -> {ref1 ref2 row1 row2}; row1 -> {claim[1 2] claim[1] ref1 ref1 row1}; claim[3] -> {ref3 row3}; claim[] -> {}; claim[1 2] again -> {ref1 ref2 row1 row2}; after leave {} |
| T7 [pt] trace never fetches three.js | PASS | three requests=0 |
| AC4 no reduce (trace): beam moves | PASS | beam=true, panels=4; dashoffset -190.688 -> -220.398 |
| AC4 reduced motion at load (trace): beam still and hidden, no rim glow, ribbon present | PASS | beam=true, panels=4; dashoffset "" -> ""; beam display=none; lit=0; ribbon=true |
| AC1 [en] WebGL: chart draws, table sr-hidden, three.js fetched | PASS | still: chart 0 px and background 0 px moved between two shots; shown vs hidden: 26506/88960 px differ, 25856 of them near the 9 step colours (share 0.291, needs >0.15), drawn=true; table in DOM (14 rows) sr=true, absolute+clip 0=true, hit-testable=false; legend=true; three requests=1 |
| T6 [en] columns tooltips (mouse) | PASS | daily-1: "11/11answered 3not in my sources 0declined 0search" hides on leave=true <title>s=0; spend-1: "11/27spending US$ 0.02525" hides on leave=true <title>s=0 |
| T6 [en] trace timeline tooltip (mouse) | PASS | tip "guard · started at 0 msduration 140 ms"; hidden on leave=true |
| AC3 [en] mouse highlight | PASS | claim[1 2] -> {ref1 ref2 row1 row2}; row1 -> {claim[1 2] claim[1] ref1 ref1 row1}; claim[3] -> {ref3 row3}; claim[] -> {}; claim[1 2] again -> {ref1 ref2 row1 row2}; after leave {} |
| T7 [en] trace never fetches three.js | PASS | three requests=0 |
| AC2 touch: hint reads 'tap a bar' | PASS | hint "ms médios · 14 dias · toque numa barra" |
| AC2 touch: a tap on a bar shows its tip | PASS | tap at (108,458) -> "rerank · 27/11 422 ms" |
| AC2 touch: a scroll closes the chart's tip | PASS | open=true; scrollY 568 -> moved=true; closed=true |
| AC2 touch: a tap outside closes the chart's tip | PASS | open=true; after a tap on #h-steps (outside the charts) closed=true |
| AC2 touch: bar then a questions-per-day column -> one tip | PASS | chart tip open first=true; column on screen=true; open tips: ["columns: 11/11respondida 3não está nas "] |
| AC2 touch: another column moves the tip, a tap outside closes it | PASS | after daily-14: 1 tip(s), "24/11respondida 4não está nas " differs from daily-1's=true; closed after a tap outside=true |
| AC2 touch: the page scrolls over the chart after a tap | PASS | tip open after the tap=true; touch-action=pan-y; touch swipe over the canvas scrollY 568 -> 793; wheel 793 -> 943 |
| AC3 touch: a tap on a claim keeps the highlight | PASS | tap claim[1 2] -> {ref1 ref2 row1 row2} |
| AC3 touch: scrolling keeps it | PASS | scrolled=true; {ref1 ref2 row1 row2} |
| AC3 touch: a swipe from outside claims and sources keeps it | PASS | start (195,253) outside claims/sources; scrollY 894 -> 999; pointercancel +1; {ref1 ref2 row1 row2} |
| AC3 touch: a swipe starting on another claim keeps it | PASS | scrollY 999 -> 1104; pointercancel +1; {ref1 ref2 row1 row2} |
| AC3 touch: a tap on a source row moves it | PASS | tap row3 -> {claim[3] ref3 row3} |
| AC3 touch: a tap elsewhere clears it | PASS | before the tap {claim[3] ref3 row3}; after a tap on the first h2: {} |
| T6 trace timeline tooltip (touch) | PASS | tap -> tip with "começou em"=true; closed after a scroll=true |
| V0 the seed's day and the run's | PASS | seeded and run on 2026-12-10 |
| V1 [pt] time per step table equals the oracle | PASS | 14 days x 9 steps (the unknown step last), every cell equals the oracle |
| V2 [pt] questions-per-day tips equal the oracle (mouse) | PASS | 30 columns hovered, 0 empty day(s) read from the table row; 54 segments at one scale; every tip equals the oracle |
| V3 [pt] daily-spending tips equal the oracle (mouse) | PASS | 14 columns hovered, 0 empty day(s) read from the table row; 14 segments at one scale; every tip equals the oracle |
| V4 3D chart: every bar's tip equals the table and the oracle (mouse hover) | PASS | 113 bars found (111 at yaw 0), 113 cells with a value; tip values != table/oracle: none; cells no bar reached: none; real hover didn't show the probed tip: none |
| V5 3D chart: bar heights follow the values (per step, one depth) | PASS | bars per step: guard 14, route 14, cache 10, retrieve 14, rerank 14, assess 11, answer 14, verify 13; possibly hidden tops left out: 6; floor tilt across each step (px): guard 28.2, route 24.1, cache 14.5, retrieve 18.6, rerank 15.6, assess 15.2, answer 8.8, verify 12.0; scale k per step: guard 0.0767, route 0.0764, cache 0.0726 (small: neighbours' floor and scale), retrieve 0.0693, rerank 0.0670, assess 0.0596, answer 0.0613, verify 0.0542; bars unmeasured over the chart: 8 (at most 12); floor spacing per step of depth (px): 11.1, 9.7, 7.6, 9.1, 4.8, 8.0; small step cache's bars over their scale's height: 1.83 px on average (allowed 0.7..3); front step guard's bases below its fitted floor: 4.5..7.9 px (allowed 2..10); worst error of a bar >= 7 px: 2.6%; tolerance 8% or 1 px; every bar within it |
| V1 [en] time per step table equals the oracle | PASS | 14 days x 9 steps (the unknown step last), every cell equals the oracle |
| V2 [en] questions-per-day tips equal the oracle (mouse) | PASS | 30 columns hovered, 0 empty day(s) read from the table row; 54 segments at one scale; every tip equals the oracle |
| V3 [en] daily-spending tips equal the oracle (mouse) | PASS | 14 columns hovered, 0 empty day(s) read from the table row; 14 segments at one scale; every tip equals the oracle |
| V6 3D chart: every reachable bar's tip equals the oracle (tap, phone) | PASS | 99 of 113 bars reachable at the phone's fixed angle, each tapped; tip values != table/oracle: none; tap didn't show the probed tip: none |
| AC1 no JavaScript: table visible | PASS | table sr=false 540x445px, 14 rows; chart host visible=false; three requests=0 |
| AC1 [pt] no WebGL: table visible, three.js not fetched | PASS | webgl2=false; table sr=false 540x445px; scripts fetched=light.js,tips.js,steps3d.js; three requests=0; chart host visible=false |
| AC1 [en] no WebGL: table visible, three.js not fetched | PASS | webgl2=false; table sr=false 540x445px; scripts fetched=light.js,tips.js,steps3d.js; three requests=0; chart host visible=false |
| T7 no console errors / CSP violations (both pages, both langs, with and without WebGL) | PASS | 0 console errors, 0 page errors, 0 securitypolicyviolation events |
| Real-finger touch | MANUAL | taps and swipes are touch events sent through CDP (Input.dispatchTouchEvent), which go through Chrome's scroll handling; a real phone (momentum, swipe thresholds) can still differ |

45 PASS, 1 FAIL
