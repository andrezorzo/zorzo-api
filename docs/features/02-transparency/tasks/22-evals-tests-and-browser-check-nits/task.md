# 22: Evals tests and browser-check nits

**Status:** in progress

**What to build:** Nothing a visitor sees changes: the code of the eval tests and the browser check gets the
review nits recorded against it fixed, so later tasks start from code that reads the way the reviews asked. The
items come from every `review-nits.md` under `docs/features/` (table rows and bullets alike) whose file is under:

- `tests/evals/`;
- `tools/browser-check/`.

An item marked fixed, obsolete or dropped is already closed. An item task 18 moved out is not this task's. A nit
is a cleanup: if fixing one would change behavior, it goes back to task 18's list instead. Added after the
breakdown, from the count of 2026-12-08 (about 520 live items across 38 files; owner's decision, 2026-12-08).

**Named items from task 18** (owner's decision, 2026-12-09; behavior changes approved):
- F02-T04 `tests/fakes/record_traces.py`: the docstring says a write failure shows as a short file; fix the
  docstring.

**Decisions owned:**
- For each item: fix it, or mark it obsolete with the reason (the code moved, the case no longer exists).

**Decisions consumed from other tasks:**
- Which items are not cleanup (bugs, behavior changes, items a plan left to the owner) and leave the cleanups (18).

**Blocked by:** 18 Triage of the review items that aren't nits.

- [ ] **AC1** · Every open item in scope is fixed; kept, with the reason (the item's own condition is not met); or
  marked obsolete, with the reason, in the `review-nits.md` it came from, each with this task's id.
- [ ] **AC2** · No behavior changes: the full verification passes with no test's expected value changed, except
  a test the item itself asked to strengthen.
