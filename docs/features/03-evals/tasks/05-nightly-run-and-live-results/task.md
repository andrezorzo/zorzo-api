# 05: Nightly run and live results

**Status:** in progress

**What to build:** Every night a subset of the eval set runs on the active version with the models visitors get and is stored as a `nightly` run; André gets the `eval_regression` alert when it misses a gated target and its closing when a nightly run passes again. On `/dash/evals` the live block shows the latest nightly run apart from the pre-release one, with a sentence on why they can differ, a missed target shown as failing with the date it was detected, and a notice when the latest nightly run is older than `EVAL_STALE_AFTER` or missing (spec "Nightly run", "Timer", "Pre-release and live", "Live drop", "Freshness").

**Decisions owned:**
- The nightly subset: its size and which cases, against the providers' free quotas and the eval judge's.

**Decisions consumed from other tasks:**
- The judge calls per answered case (04).
- The current run and the page's sections (01).

**Blocked by:** 01 Evals page with the current results; 04 Answer relevancy, context relevancy and correctness.

- [ ] **AC1** · The eval command's nightly mode runs the subset on the active version with the API's models file, stores it with `run_kind` `nightly`, never links it to a version and never activates anything.
- [ ] **AC2** · A nightly run that misses a gated target opens `eval_regression`, and a passing one closes it (LLD "6.10 Alerts").
- [ ] **AC3** · The systemd unit and timer of the nightly run are in `infra/systemd/`.
- [ ] **AC4** · The page shows the latest `nightly` run apart from the `pre_release` one, with the explaining sentence; a missed target shows as failing with the run's date.
- [ ] **AC5** · The stale notice shows when the latest `nightly` run is older than `EVAL_STALE_AFTER`, or when there is none.
- [ ] **AC6** · The live block is checked at 390, 820 and 1536 px with screenshots in the task folder.
- [ ] **AC7** · LLD "6.12 Eval run" and "7. Background processes" record the nightly run as existing.
