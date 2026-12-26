# 38: Browser tests that don't flake

**Status:** in progress

**What to build:** zorzo-site's browser tests fail now and then on `main` after a pull request passed with the same
code, and in a local full run under load, while each passes when run alone (found during F05-T37, 2026-12-25). A
check that fails by chance teaches everyone to ignore red, and the next real failure goes through. The known ones:

- **`brain-answer.spec.ts`, "the brain lights the answer's chunks and a tap says how each relates" (en and pt):**
  `tapChunk` drags the brain until a point is tappable, then taps it; under load the point is never tappable within
  `TAP_WAIT_MS` (60 s) or the tap misses the card. Failed on `main` in CI run 51597598526 (both languages) and twice
  in F05-T37's local full runs.
- **`blog.spec.ts`, "the series point … opens its series page":** `freezeClock` (`fixtures.ts`) calls
  `page.clock.pauseAt(Date.now() + CLOCK_LEAD_MS)` and failed with "Cannot fast-forward to the past": the page's
  clock passed the 1 s lead before the call landed. Seen in F05-T37's second local full run.
- **`blog-cards.spec.ts`, "a series page shows its name, its description and its parts …" at 1440 px:** timed out
  waiting for the series hero's subtitle on `/pt/blog/series/how-this-was-built/`. Failed on `main` in CI run
  51787312508.

Each one gets its cause found (read in the trace, not guessed) and fixed at the cause: the test waits on the state
it needs instead of time, or the page exposes that state (for the brain, the test view `window.__brain`, zorzo-site
LLD "Modules"), with no retry added to hide it.

**Decisions owned:** the cause of each flake and its fix; whether the test view gains what the brain test needs
(a point's tappable state, a way to turn the brain to a point) or the test changes how it reaches the point.

**Decisions consumed from other tasks:** zorzo-site LLD "Modules" (the test view), F05-T27 / F05-T29's blog
series pages, the clock helper `freezeClock`.

**Blocked by:** none.

- [ ] **AC1** · Each named test passes in 20 runs in a row under the full suite's load
  (`npx playwright test <spec> --repeat-each=20` alongside a full run, or CI's four shards), with its cause written
  in a record in this folder.
- [ ] **AC2** · No Playwright retry, longer timeout or `waitForTimeout` is added to make a named test pass; each
  waits on the state it needs.
- [ ] **AC3** · Two CI runs in a row on `main` after the merge pass with none of these tests failing.

## Plan

**Size:** small: zorzo-site's tests only; no contract, LLD rule, dependency or high-tier file.

**Causes** (investigated 2026-12-25 from CI runs 51597598526 and 51787312508 and local runs under 12 workers; the
record `flake-causes.md` in this folder holds the evidence):

1. **`brain-answer.spec.ts`, the tap:** `openBrain` calls `page.clock.install()`, which replaces the page's
   `requestAnimationFrame` with a timer that runs on real time. Under load, input is slow: each five-step drag took
   1.7 s to 15.4 s in the CI trace while `page.evaluate` stayed at 4 to 18 ms. The brain springs back between
   drags, so six drags used `TAP_WAIT_MS` without the point ever becoming tappable. Locally, 12 of 12 runs failed
   (`--repeat-each=6 --workers=12`).
2. **`blog.spec.ts`, the series point:** `freezeClock` (`fixtures.ts`) reads the page's `Date.now()` in one call and
   sends `pauseAt` in another. When more than `CLOCK_LEAD_MS` (1 s) passes between them, the time is already past,
   and Playwright 1.64.1 throws "Cannot fast-forward to the past" (`playwright-core`, the clock's `pauseAt`). This is
   proved by the source and by a small check; it failed in 0 of 48 runs under load.
3. **`blog-cards.spec.ts`, the series page at 1440 px:** the subtitle is in the built page. The test ran past its
   30 s, and the subtitle wait was what happened to be running when it did. The time goes to `scrollThrough`, which
   steps through each blog index in fixed `SCROLL_STEP_MS` (100 ms) waits, 3.7 to 4.1 s per index on CI. Locally it
   failed 6 of 6 at 1440 px and 3 of 6 at 390 px under load. Alone, it takes 8 s and 14 s.

**Decisions:**

1. **The page's clock starts paused and the test drives it.** `brain-answer.spec.ts` and `blog.spec.ts`'s
   `openStillCard` call `page.clock.pauseAt(<a fixed date>)` before `goto`, in place of `install()` and
   `freezeClock`. Frames move only by `page.clock.runFor(…)`. A state is reached by running frames until it holds:
   `expect.poll(async () => { await page.clock.runFor(FRAME_MS); return <state>; })`, never by waiting real time.
   `tapChunk` does a drag, then `runFor` one frame (the turn applies), then checks `tappable` on that still frame,
   then taps and runs one frame. A drag no longer races the brain's spring-back, because no frame runs while the
   mouse moves. `TURN_SETTLE_MS`, `freezeClock` and `CLOCK_LEAD_MS` go. The test view `window.__brain` doesn't
   change (`point()` and `held()` are enough).
2. **`health.spec.ts`'s clock is the same race,** though it hasn't failed yet: `install({time: start})` then
   `pauseAt(start)` throws once the clock's own timer ticks between the two calls. It becomes `pauseAt(start)` alone.
   `conversation.spec.ts`'s `install()` stays: it moves time by `fastForward` and draws no frames it waits on.
3. **`blog-cards.spec.ts` waits for the images, not for time.** The series test no longer scrolls the index: its
   comparison already ignores whether a cover loaded. `scrollThrough` scrolls each lazy image into view and waits
   until that image has loaded (`complete` with a `naturalWidth`), with no fixed step; `SCROLL_STEP_MS` goes.
4. **No retry, no longer timeout, no `waitForTimeout`** in the named tests (AC2). `TAP_WAIT_MS` may only get
   shorter or go.
5. **Not touched:** product code; the other specs' timing, unless the AC1 run shows a named test still failing,
   which is an escalation.

**AC1** · Mark: Playwright test. Scenario: given the fixes, when
`npx playwright test tests/e2e/brain-answer.spec.ts tests/e2e/blog.spec.ts tests/e2e/blog-cards.spec.ts -g "brain lights|series point|a series page shows" --repeat-each=20 --workers=12`
and `npx playwright test tests/e2e/health.spec.ts --repeat-each=20 --workers=12` run once each, then every run passes; and `flake-causes.md` in this folder gives each cause with its evidence and the
before and after numbers. Planned test: the named tests themselves, unchanged in what they check.

**AC2** · Mark: human review. Scenario: the reviewer reads the diff of `tests/e2e/` and finds no `retries`, no larger
`timeout` and no `waitForTimeout` in the named tests; each wait is on a state (`expect.poll` with a clock step, a
locator, an image's load).

**AC3** · Mark: human review. Scenario: after the merge, the two next CI runs on `main` pass, with the run ids
recorded in `flake-causes.md` in a records PR.

**Existing tests that change:** `brain-answer.spec.ts` (`openBrain`, `tapChunk`), `blog.spec.ts` (`openStillCard`),
`blog-cards.spec.ts` (`scrollThrough`, the series test), `health.spec.ts` (the clock start), `fixtures.ts`
(`freezeClock` and `CLOCK_LEAD_MS` removed). What each test checks stays the same.

**Documents updated:** none (no LLD or HLD rule changes).
