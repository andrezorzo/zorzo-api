# 32: An eval run that resumes after a crash

**Status:** to do

**What to build:** an eval run stores its results only at the end, so a kill throws away every case already scored.
On 2026-12-23 the first production run (`rag_evals --version 2`, F05-T03) was killed three times before it ran
(once with its SSH session, twice by the kernel, F05-T30), each time from zero. Split off from F05-T31 (owner's
decision, 2026-12-23), so the gate sized to the change ships first.

**Owner's decision (2026-12-23):** a run records each case as it finishes, and a run started again for the same
version, eval set and config takes the scored cases and runs only the rest.

**Decisions owned:**
- Where a partial run's cases are kept (the `eval_runs` tables with an unfinished state, or apart until the run
  ends), and how only finished runs count for activation and the dashboard.
- How a resumed run proves its stored cases belong to the same version, eval set, models config and judge, and how
  long a partial run may wait to be resumed.
- Whether a resumed run's spend and its judge's providers add up across the parts.

**Decisions consumed from other tasks:** F05-T31's short and full runs (both resume the same way); LLD section 6.12's
stored run.

**Blocked by:** F05-T31. **Blocks:** none.

- [ ] **AC1** · A run killed after some cases and started again for the same version takes the stored cases and runs
  only the rest, and its verdict equals an uninterrupted run's over the same results; checked by tests.
- [ ] **AC2** · A run started for another version, eval set, models config or judge starts from zero, and a partial
  run never links to a candidate; checked by tests.
