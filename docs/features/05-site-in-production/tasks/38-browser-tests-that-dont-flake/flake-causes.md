# F05-T38: why the browser tests flaked

The causes of the zorzo-site browser tests that failed now and then on `main` and in F05-T37's local full runs, each
read in a trace, a CI log or Playwright's source (investigated 2026-12-25), the fix (F05-T38's plan, decisions 1 to
3), and the runs before and after. Playwright is 1.64.1.

## 1. `brain-answer.spec.ts`: the tap never lands

**Test:** "the brain lights the answer's chunks and a tap says how each relates" (en and pt).

**Seen:** CI run 51597598526 (2026-12-24), shard 2: the `pt` test failed twice (first try and retry, "Test timeout of
90000ms exceeded"), the `en` test failed once ("Timeout 60000ms exceeded while waiting on the predicate": `tapChunk`'s
`TAP_WAIT_MS`) and passed on retry. Also twice in F05-T37's local full runs.

**Cause:** `openBrain` called `page.clock.install()`. An installed clock that is not paused runs on real time, and it
replaces the page's `requestAnimationFrame` with a timer on that clock, so the brain kept drawing frames while the
test moved the mouse. Under load, input is slow: in the CI trace each five-step drag took 1.7 s to 15.4 s, while a
`page.evaluate` took 4 to 18 ms. Between drags the released brain springs back to its profile view, so the drags never
added up: six drags used the whole `TAP_WAIT_MS` (60 s) and the point was never tappable. Locally, 12 of 12 runs failed
(`--repeat-each=6 --workers=12`).

**Fix:** the page's clock starts paused before `goto` (`page.clock.pauseAt(<fixed date>)`, `stillClock` in
`fixtures.ts`), and frames move only by `page.clock.runFor(FRAME_MS)`. A state is reached by running one frame per
check until it holds (`frames(page, what, state)` in `fixtures.ts`), bounded by page time: at most `MAX_FRAMES`
(600 frames, 10 s of page time), then it fails naming the state and its last value. `tapChunk` drags, runs one frame
(the turn applies), reads `tappable` on that still frame, taps the point and runs one frame; if the card that opens is
not the chunk's (the scene picks a hub or a nearby chunk first), it closes it and drags again, all within `MAX_TURNS`
drags. No frame runs while the mouse moves, so a drag no longer races the spring-back.
`TURN_SETTLE_MS`, `TAP_WAIT_MS` and the `toPass` around the tap are gone. `window.__brain` is unchanged.

## 2. `blog.spec.ts`: "Cannot fast-forward to the past"

**Test:** "the series point … on … opens its series page" (four cases).

**Seen:** F05-T37's second local full run: `page.clock.pauseAt` threw "Cannot fast-forward to the past".

**Cause:** `freezeClock` (`fixtures.ts`) read the page's `Date.now()` in one call and sent
`pauseAt(that + CLOCK_LEAD_MS)` in another, while the installed clock kept running on real time. When more than
`CLOCK_LEAD_MS` (1 s) passed between the two calls, the target was already in the page clock's past, and Playwright's
`pauseAt` (`_innerFastForwardTo` in `playwright-core`'s clock) throws when the target is behind the clock. Proved by
the source and a small check; under load it failed in 0 of 48 runs, so it is rare, not absent.

**Fix:** `openStillCard` calls `pauseAt(<fixed date>)` before `goto`, so there is no running clock to race. Before
the page exists, Playwright replays `pauseAt` as "set the time and stay paused" (the clock's log), with no
fast-forward check. The test then runs frames until the brain draws (`#stage.gl`), opens the card (`openCard` runs a
frame before each attempt, so a missed tap is tried on a new frame), and runs frames until the card shows (`is-on`). `freezeClock` and `CLOCK_LEAD_MS` are removed.

## 3. `health.spec.ts`: the same race, not yet seen failing

**Test:** "goes offline and recovers by itself".

**Cause:** `page.clock.install({time: start})` then `page.clock.pauseAt(start)`: the installed clock runs on real time
between the two calls, so once it has ticked past `start`, `pauseAt(start)` is a move into the past and throws, as in 2.

**Fix:** `pauseAt` alone (`stillClock`). `conversation.spec.ts`'s `install()` stays: it moves time with `fastForward` and waits
on no frame.

## 4. `blog-cards.spec.ts`: the series page runs out of time

**Test:** "a series page shows its name, its description and its parts as the index's cards, in order, at 1440 px".

**Seen:** CI run 51787312508 (2026-12-25), shard 1: "Test timeout of 30000ms exceeded" while waiting for the series
hero's subtitle on `/pt/blog/series/how-this-was-built/`; the retry also timed out (in a `page.evaluate`).

**Cause:** the subtitle is in the built page; the wait for it was only what happened to be running when the 30 s ran
out. The time went to `scrollThrough`, which walked each page in half-screen steps with a fixed `SCROLL_STEP_MS`
(100 ms) wait per step: 3.7 to 4.1 s per blog index on CI, and the test scrolled both indexes and every series page.
Locally under load it failed 6 of 6 at 1440 px and 3 of 6 at 390 px; alone it took 8 s and 14 s.

**Fix:** the series test no longer scrolls the index (its comparison already ignores whether a cover loaded).
`scrollThrough` scrolls each image of `main` into view and waits until that image has loaded (its `decode()`, which
resolves once it has loaded and rejects if it can't), with no fixed step. `SCROLL_STEP_MS` and the page-wide
`IMAGES_TIMEOUT_MS` (15 s) are removed: each image's wait uses the default expect timeout. After round 3 (below), the
test is split into one test per language (`… in order (en), at 1440 px`, `… (pt) …`), each checking what one language's
pass checked: the test had run past its 30 s once more under load, from its own length (both indexes and every series
page at four to five times its 4.3 s alone), not from a wait.

## 5. `health.spec.ts`: a stream's sources late under load

**Test:** "a question's outcome beats an older health check › a stream keeps the page online after an old check says
offline" (and, with the same exposure, its sibling "a failed question keeps the page offline after an old check says
online").

**Seen:** this task's second AC1 round (repeat 8 of 20 under 12 workers): `#ansSources .src` had 0 of 6 within the
default 5 s; the page snapshot taken afterwards showed the answer with its sources still being added.

**Cause:** the test ran on the real clock, so the brain drew every frame in software while the page streamed the
answer; the six sources then appear one by one on page timers (`sourceList` in `ask.js`, 120 ms apart), and under load
the main thread got to them after the 5 s expect timeout.

**Fix:** both tests start on `stillClock`. What waits on the network is waited for in real time (the page's `ready`,
the Turnstile stub's script, the ask response, the health checks); frames run only for page timers (the stub's token,
the sources). Before the held first health check is released, the test checks the page's time is still under the
health timeout (10 s, `api.js`), so that check is still in flight, not aborted, when its stale answer arrives.

## Runs after the fix (AC1)

Local, 12 cores, branch `feature/f05-t38` of zorzo-site, 2026-12-26. No retries (`retries` is 0 outside CI), no
timeout raised, no `waitForTimeout`. Five rounds: round 1 on the fix as planned (commit `ba11639`); round 2 after the
first review (`bd5ef8f` to `70d2527`); round 3 after the second review and the health fix (`8b5e845` to `f4a185a`);
round 4 after the series test's split per language (`2ee0d46`); round 5 after the third review (`4bbafac`, `ca52fc1`).

**Review fixes.** Round 2: `openCard` runs a frame before each attempt on a still clock (a missed tap repeated on the
same frame until its timeout); `tapChunk` closes a wrong card and turns again (a tap could pick a hub or a nearby
chunk); `frames` is bounded by page time (`MAX_FRAMES`, 600) instead of `expect.poll`'s real-time timeout. Round 3:
`tapChunk` closes a wrong card before the next drag (an open card over the drag's start took the press, so the brain
never turned); network-gated state is waited for in real time and `frames` only runs page time (600 cheap frames could
pass before a response landed, and spinning them moved page timers on); the health tests above (cause 5). Round 5:
`sendQuestion` waits for the Turnstile stub itself (`window.turnstile` was already the page's `#turnstile` element, so
the old check passed before the script loaded); a card is closed, and a drag starts, from a spot of bare canvas
checked with `elementFromPoint` and outside the card (an open card could cover the fixed drag spot, which then took
the closing tap). After round 5, the bare spot also has to be one the scene picks nothing at: after drags a hub or a
chunk can be drawn near a spot (the pick radius is about 22 px times the brain's scale for a hub, 9 for a chunk), and a
tap there opens its card instead of closing one. The test moves the pointer onto each candidate (no frame runs) and
reads the canvas's cursor, which the scene's own pick sets ("pointer" on a point, "grab" on bare canvas); a hub card
opened by that hover is closed before the drag. `window.__brain` is unchanged. With it, the first AC1 command passed
220 of 220 in 3.1 min (commit `a378005`).

| Run | Round 1 | Round 2 | Round 3 | Round 4 | Round 5 |
| --- | --- | --- | --- | --- | --- |
| `npx playwright test tests/e2e/brain-answer.spec.ts tests/e2e/blog.spec.ts tests/e2e/blog-cards.spec.ts -g "brain lights\|series point\|a series page shows" --repeat-each=20 --workers=12` | 180 passed, 3.0 min | 180 passed, 3.3 min | 179 passed, 1 failed, 3.3 min (series page at 1440 px) | 220 passed, 0 failed, 3.3 min (the series test is now four tests) | 220 passed, 0 failed, 3.1 min |
| `npx playwright test tests/e2e/health.spec.ts --repeat-each=20 --workers=12` | 240 passed, 2.6 min | 239 passed, 1 failed, 2.6 min (cause 5) | 240 passed, 2.7 min (also 240 passed, 2.8 min, after `8b5e845` alone) | 240 passed, 0 failed, 2.8 min | 240 passed, 0 failed, 2.7 min |
| the touched specs once, default workers | 34 passed, 43 s | brain-answer 4, blog 12, blog-cards 6, health 12, home 23: all passed | brain-answer 4, blog 12, health 12, home 23: all passed | blog-cards 8 passed | brain-answer 4, health 12, blog 12: all passed |

Per test (12 workers, load average about 63 on 12 cores), runs passed, median / longest:

| Test | Before | Round 1 | Round 2 | Round 3 | Round 4 | Round 5 |
| --- | --- | --- | --- | --- | --- | --- |
| brain lights … (en, pt) | 12 of 12 failed locally (`--repeat-each=6 --workers=12`) | 40/40, 12.2 s / 19.8 s | 40/40, 13.3 s / 21.1 s | 40/40, 13.9 s / 20.1 s | 40/40, 14.1 s / 20.7 s | 40/40, 12.3 s / 18.1 s |
| the series point … (4 cases) | failed once in F05-T37's local run; 0 of 48 under load | 80/80, 5.8 s / 9.4 s | 80/80, 6.4 s / 8.8 s | 80/80, 6.7 s / 10.6 s | 80/80, 7.2 s / 10.1 s | 80/80, 6.3 s / 9.2 s |
| a series page shows … at 1440 px | 6 of 6 failed locally under load | 20/20, 22.8 s / 27.8 s | 20/20, 26.5 s / 28.8 s | 19/20, 25.3 s / 29.6 s | en 20/20, 13.1 s / 16.7 s; pt 20/20, 11.0 s / 13.1 s | en 20/20, 13.2 s / 14.7 s; pt 20/20, 11.7 s / 15.0 s |
| a series page shows … at 390 px | 3 of 6 failed locally under load | 20/20, 13.8 s / 17.0 s | 20/20, 13.7 s / 19.5 s | 20/20, 14.3 s / 16.6 s | en 20/20, 7.8 s / 9.4 s; pt 20/20, 7.5 s / 9.4 s | en 20/20, 7.1 s / 8.1 s; pt 20/20, 6.5 s / 7.5 s |
| goes offline and recovers by itself | (race, not seen failing) | 20/20 | 20/20 | 20/20, 2.9 s / 3.8 s | 20/20, 3.2 s / 4.1 s | 20/20, 2.9 s / 4.2 s |
| a stream keeps the page online … | (cause 5) | 20/20 | 19/20 | 20/20, 10.2 s / 13.4 s | 20/20, 10.3 s / 17.2 s | 20/20, 10.3 s / 13.1 s |
| a failed question keeps the page offline … | (same exposure) | 20/20 | 20/20 | 20/20, 10.5 s / 19.1 s | 20/20, 11.9 s / 17.6 s | 20/20, 11.0 s / 17.3 s |

Alone, the brain test takes 2.5 to 2.7 s and the series page 4.3 s at 1440 px (was 8 s) and 2.9 s at 390 px (was 14 s).
Under the run's load every test is four to five times slower than alone.

**The series page at 1440 px failed once in round 3** (repeat 8 of 20, past its 30 s while waiting for the hero's
subtitle on `/pt/blog/series/how-this-was-built/`, the symptom of CI run 51787312508), with a median of 25 s against 30 s
in rounds 2 and 3. Split per language (cause 4), each half takes 11 to 13 s median and 17 s at most under the same load
in round 4 (15 s at most in round 5), and every run of both AC1 commands passed in rounds 4 and 5.

## AC3: main CI runs after merge

The two CI runs on zorzo-site `main` right after the merge, every job passing (Playwright's four shards, build tests,
edge/browser tests):

| Run | Commit | When (UTC) | Result |
| --- | --- | --- | --- |
| 51976080745 | `6d42c0d`, merge of #61 (this task) | 2026-12-26 16:34 | success |
| 52033181897 | `1470386`, merge of #62 (F05-T04) | 2026-12-27 00:43 | success |
