# 26: Evals app nits

**Status:** to do

**What to build:** Nothing a visitor sees changes: the code of the evals app gets the review nits recorded
against it fixed, so later tasks start from code that reads the way the reviews asked. The items come from every
`review-nits.md` under `docs/features/` (table rows and bullets alike) whose file is under:

- `apps/evals/` (probe, wiring, `__main__`, agreement, trace checks, faults), `config/evals.yaml` and `evals/`.

An item marked fixed, obsolete or dropped is already closed. An item task 18 moved out is not this task's. A nit
is a cleanup: if fixing one would change behavior, it goes back to task 18's list instead. Added after the
breakdown, from the count of 2026-12-08 (about 520 live items across 38 files; owner's decision, 2026-12-08).

**Named items from task 18** (owner's decision, 2026-12-09; behavior changes approved):
- F02-T14 `apps/evals/src/rag_evals/__main__.py` `_stage_run`: check the `--results` path is writable before
  `open_run`.

**Decisions owned:**
- For each item: fix it, or mark it obsolete with the reason (the code moved, the case no longer exists).

**Decisions consumed from other tasks:**
- Which items are not cleanup (bugs, behavior changes, items a plan left to the owner) and leave the cleanups (18).

**Blocked by:** 18 Triage of the review items that aren't nits. 15 Eval runs off the free quota (its items on the
probe, wiring and agreement).

- [ ] **AC1** · Every open item in scope is fixed, or marked obsolete with the reason, in the `review-nits.md` it
  came from, each with this task's id.
- [ ] **AC2** · No behavior changes: the full verification passes with no test's expected value changed, except
  a test the item itself asked to strengthen.
