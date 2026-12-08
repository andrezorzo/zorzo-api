# 29: Latency of the paid route

**Status:** in progress

**What to build:** A visitor gets an answer, not a search-only fallback, when the paid `gpt-oss-120b` on
OpenRouter answers first. Task 15's run 1 and task 17's rerun (`17-gated-misses-of-the-paid-route/rerun.md`)
both show the same latency on that route, with task 15's provider sort in place:

- First-token p95 of 8.5 s (en) and 7.6 s (pt) in the rerun, 8.6 s and 8.3 s in run 1.
- 16 of 126 rerun cases ended `degraded`: 11 abstention cases, both résumé tool-timeout faults and 3 others.
  Tool steps ended by the deadline, and `route` timed out at `TIMEOUT_ROUTE` several times.
- The résumé fault cases (`faults/en-timeout-resume`, `faults/pt-timeout-resume`) now reach their tool timeout,
  but the timeout and its retry leave too little time for the answer, so they don't recover.

This task finds where the time goes on that route (route, tool step, assess and reformulate, answer) and fixes
it, so that task 15's full run can pass gates that fail on time alone (owner's decision, 2026-12-08).

**Decisions owned:**
- The fix: provider choice or sort, stage timeouts and `ANSWER_RESERVE`, fewer calls before the answer, or a
  model change for a stage, with the measured effect of each.

**Decisions consumed from other tasks:**
- Eval runs call the paid entry first, and the paid entry's provider sort (15).
- The language retry's time window, `deadline − TIMEOUT_JUDGE` (17; `docs/lld.md` 6.4 "Language check").

**Blocked by:** 17.

- [ ] **AC1** · The time each stage takes on the paid route is measured, and the record in the task folder
  names where the time goes.
- [ ] **AC2** · Abstention cases no longer end `degraded` for time on the paid route; the cases rerun, with the
  run's cost recorded in the task folder.
- [ ] **AC3** · `faults/en-timeout-resume` reaches its tool timeout and recovers, or the case is corrected, with
  the reason recorded (moved from task 17's AC3, owner's decision, 2026-12-08).
- [ ] **AC4** · `docs/lld.md` records any value or rule the fix changes, through the `lld` skill's update mode.
