# 26: Evals app nits

**Status:** in progress

**What to build:** Nothing a visitor sees changes: the code of the evals app gets the review nits recorded
against it fixed, so later tasks start from code that reads the way the reviews asked. The items come from every
`review-nits.md` under `docs/features/` (table rows and bullets alike) whose file is under:

- `apps/evals/` (probe, wiring, `__main__`, agreement), `config/evals.yaml` and `evals/`. The trace checks and
  the faults (`rag_core/evals/trace_checks.py`, `faults.py`) are task 25's, which owns that folder (owner's
  decision, 2026-12-12).

An item marked fixed, obsolete or dropped is already closed. An item task 18 moved out is not this task's. A nit
is a cleanup: if fixing one would change behavior, it goes to task 32's list instead (owner's decision,
2026-12-12). Added after the breakdown, from the count of 2026-12-08 (about 520 live items across 38 files;
owner's decision, 2026-12-08).

**Named items from task 18** (owner's decision, 2026-12-09; behavior changes approved):
- F02-T14 `apps/evals/src/rag_evals/__main__.py` `_stage_run`: check the `--results` path is writable before
  `open_run`.

**Decisions owned:**
- For each item: fix it, keep it with the reason, mark it obsolete with the reason (the code moved, the case no
  longer exists), or send it to task 32.

**Decisions consumed from other tasks:**
- Which items are not cleanup (bugs, behavior changes, items a plan left to the owner) and leave the cleanups (18,
  then 32).

**Blocked by:** 18 Triage of the review items that aren't nits. 15 Eval runs off the free quota (its items on the
probe, wiring and agreement).

- [ ] **AC1** · Every open item in scope is fixed; kept, with the reason (the item's own condition is not met);
  marked obsolete, with the reason; or sent to F02-T32, with the behavior its fix would change, in the
  `review-nits.md` it came from, each with this task's id (owner's decision, 2026-12-12).
- [ ] **AC2** · No behavior changes: the full verification passes with no test's expected value changed, except
  a test the item itself asked to strengthen.
