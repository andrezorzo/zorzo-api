# 40: The busy-box close test that doesn't flake

**Status:** to do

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
