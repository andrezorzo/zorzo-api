# 38: Browser tests that don't flake

**Status:** to do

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
