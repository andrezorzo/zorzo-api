# 08: Budget

**Status:** in progress

**What to build:** An evaluator sees cost is under control: today's paid spending against `DAILY_BUDGET_USD` on a gauge with the paid cutoff marked, the daily spending of the recent days against the cap, and the average cost per answer over the headline window. The page tests also prove that a trace's cost matches what its request recorded in `budget_daily`.

**Decisions consumed from other tasks:**
- The server-side chart library (06).
- The `/dash/` grid, panel order and the `window` parameter (06).
- The cost format (01).

**Blocked by:** 06 Activity page.

- [ ] **AC1** · With `budget_daily` rows seeded, the gauge shows today's spending against the cap with the cutoff mark, also above half the cap and above the cap.
- [ ] **AC2** · The daily spending chart shows the recent UTC days against the cap; the average cost per answer follows `?window=`.
- [ ] **AC3** · With the fake provider, a trace's cost equals what its request settled in `budget_daily` on each settle path spec "Testing decisions" (seam 1) lists.
- [ ] **AC4** · Human review: the budget panels match the prototype at the three widths.
