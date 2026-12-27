# 40: The busy-box close test that doesn't flake

**Status:** in progress

**What to build:** `busy.spec.ts`, "the steps panel's close stops the question and frees the box", fails now and
then under the full suite's load: the click on `#teleClose` times out with "element is not stable" (F05-T04's full
verification, 2026-12-26: 1 failure in the full run, 2 of 10 with `--repeat-each=10`). F05-T38 made the named
flaky tests wait on state with a paused page clock (`stillClock`); this spec doesn't use it, so the panel's
animation can keep the button moving. Find the cause in the trace, not by guess, and fix it at the cause, as
F05-T38 did.

**Decisions owned:** the cause and its fix.

**Decisions consumed from other tasks:** the clock helpers of `tests/e2e/fixtures.ts` (F05-T38); the busy box
(F05-T37).

**Blocked by:** none.

- [ ] **AC1** · The test passes in 20 runs in a row under the full suite's load, with its cause written in a record
  in this folder.
- [ ] **AC2** · No Playwright retry, longer timeout or `waitForTimeout` is added to make it pass; it waits on the
  state it needs.

## Plan

**Size:** small: zorzo-site's tests only; no contract, LLD rule, dependency or high-tier file.

**Cause** (investigated 2026-12-27 from a local run of `busy.spec.ts:110` and `ask.spec.ts:22` with
`--repeat-each=12 --workers=12 --trace=retain-on-failure`: 1 of 12 failed for each). In the trace, the click on
`#teleClose` tried for 24 s and every try ended "element is not stable". The steps panel follows the brain:
`placeTele` (`src/scripts/ui/ask.js`) moves it every frame to the screen point of its anchor chunk. And the brain
sways when the visitor is idle: from 2.5 s after the last input, ramping to full at 5.5 s (`idle` in
`src/scripts/scene/scene.js`, the frame loop). Alone, the click lands within 2.5 s of the Enter, while the brain is
still. Under load, `expectBusy`'s four checks push the click past 2.5 s, the sway starts, and the panel moves on
every frame, so Playwright's stability check (the same box on two frames) never passes. The same cause hits
`ask.spec.ts`'s "a stop cancels the question in flight", which clicks the same button (1 of 12 in the same run).

**Decisions:**

1. **The page's clock starts paused, as in F05-T38.** Both tests call `stillClock(page)` before `goto`. With the
   clock paused, no frame runs while the test checks the box and clicks, so the panel holds still. The question is
   sent with `sendQuestion` (`fixtures.ts`), which waits for the Turnstile stub in real time and runs frames until
   the request leaves. A state after the click that waits on page time (the box freed) is reached with `frames`;
   one that waits on the network (the aborted request) is waited for in real time first, as F05-T38's rule says.
2. **Scope: the two tests that click `#teleClose`.** `ask.spec.ts:22` has the same cause and the same fix, so it
   is included, though the task names only `busy.spec.ts:110` (owner's decision, 2026-12-27).
3. **No product change.** The panel following the brain and the idle sway are intended behavior.
4. **No retry, no longer timeout, no `waitForTimeout`, no `click({force: true})`.** A forced click would skip
   the check that the button is where the visitor would click it.

**AC1** · Mark: Playwright test. Scenario: given the fix, when
`npx playwright test tests/e2e/busy.spec.ts tests/e2e/ask.spec.ts -g "steps panel's close|a stop cancels" --repeat-each=20 --workers=12`
runs, then every run passes; and `flake-cause.md` in this folder gives the cause with the trace evidence and the
before and after numbers. Planned test: the two named tests, unchanged in what they check.

**AC2** · Mark: human review. Scenario: the reviewer reads the diff of `tests/e2e/` and finds no `retries`, no
larger `timeout`, no `waitForTimeout` and no forced click; each wait is on a state (a locator, a request, `frames`).

**Existing tests that change:** `busy.spec.ts` ("the steps panel's close stops the question and frees the box"),
`ask.spec.ts` ("a stop cancels the question in flight"). What each checks stays the same.

**Documents updated:** none (no LLD or HLD rule changes).
