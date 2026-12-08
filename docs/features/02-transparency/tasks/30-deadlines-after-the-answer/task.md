# 30: Deadlines after the answer

**Status:** in progress

**What to build:** A visitor whose question reaches `answer` late still gets a verified answer in their language
when one fits in the time left. Task 29 lowered `ANSWER_RESERVE` to 9 s, and its review found that the calls
after `answer` don't all keep time for the judge (`29-latency-of-the-paid-route/residual-risk.md`):

- `repair` calls with the whole `TIMEOUT_ANSWER` and no deadline of its own;
- the contract fallback (`_ask_contract`) runs until the request deadline;
- the language retry already keeps `deadline − TIMEOUT_JUDGE`, but nothing checks that the reserve leaves it
  any time.

Added after the breakdown, from task 29's review (owner's decision, 2026-12-08).

**Decisions owned:**
- The deadline of `repair` and of the contract fallback.
- The startup check tying `ANSWER_RESERVE` to `TIMEOUT_JUDGE`.
- `VERIFY_RESERVE`, the time the calls after the draft leave the judge (owner's decision, 2026-12-08).

**Decisions consumed from other tasks:**
- `ANSWER_RESERVE` 9 s and its sizing rule (29; `docs/lld.md` 6.3 "Deadlines propagate").
- The language retry (17); this task moves its window from `deadline − TIMEOUT_JUDGE` to `deadline − VERIFY_RESERVE`
  (owner's decision, 2026-12-08).

**Blocked by:** 29 Latency of the paid route.

- [ ] **AC1** · `repair` and the contract fallback run under `deadline − VERIFY_RESERVE`, so the judge after them
  always gets its time or the run abstains before the call; tested with a fake clock.
- [ ] **AC2** · Startup refuses an `ANSWER_RESERVE` not greater than `TIMEOUT_JUDGE`, or a `VERIFY_RESERVE` greater
  than `TIMEOUT_JUDGE`, naming the values.
- [ ] **AC3** · `docs/lld.md` records the new deadlines, through the `lld` skill's update mode.
