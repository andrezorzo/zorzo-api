# 07: Status

**Status:** in progress

**What to build:** An evaluator sees on `/dash/` that the system runs in production and how it copes: the degraded mode with its reason and the provider cooldowns as the API itself holds them, with the time they were taken (unknown when old or missing), the uptime with its snapshot time (or unavailable), and the active chain of models per step. How the API makes its state readable to the dashboard is decided in this task's plan, against the constraints of spec "Pages", "Status".

**Decisions owned:**
- How the API exposes its mode and cooldowns to the dashboard, and the staleness limit (LLD "9. Values and configuration", "6.6 Circuit breaker", "Dashboard pages", and "4. Data" if a table is added).
- How the dashboard reads the models file for the active chain.

**Decisions consumed from other tasks:**
- The `/dash/` grid and panel order (06).
- Base template, tokens, `lang` and responsive base (01).

**Blocked by:** 06 Activity page.

- [ ] **AC1** · The mode shown is the API's `mode` as of the time it was taken, with its reason; the cooldowns are the gateway's active ones; a state older than the limit, or missing, shows as unknown.
- [ ] **AC2** · The plan handles each constraint of spec "Status" (restart, retention, same-cause renewal, eval runs, rollback, changes with no code running, out-of-order writes), and the tests prove the ones the mechanism can meet.
- [ ] **AC3** · The uptime shows the latest snapshot with its time, or unavailable without one; the active chain matches the models file the API runs with.
- [ ] **AC4** · The LLD sections the mechanism touches are updated in this task.
