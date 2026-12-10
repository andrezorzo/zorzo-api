# 23: Dashboard views nits

**Status:** in progress

**What to build:** Nothing a visitor sees changes: the code of the dashboard's views gets the review nits
recorded against it fixed, so later tasks start from code that reads the way the reviews asked. The items come
from every `review-nits.md` under `docs/features/` (table rows and bullets alike) whose file is under:

- `apps/dashboard/` Python and static files: views, charts, format, errors, URLs, static assets; not the
  templates or the trace rendering (task 24).

An item marked fixed, obsolete or dropped is already closed. An item task 18 moved out is not this task's. A nit
is a cleanup: if fixing one would change behavior, it goes to task 32 instead (owner's decision, 2026-12-10).
Added after the breakdown, from the count of 2026-12-08 (about 520 live items across 38 files; owner's decision,
2026-12-08).

**Named items from task 18** (owner's decision, 2026-12-09; behavior changes approved):
- F02-T10 `apps/dashboard/data/admin.py`: the traces list loads whole payloads and answers 500 on a payload that
  isn't an object; annotate the question and defer `payload`.

**Decisions owned:**
- For each item: fix it, keep it with the reason (its own condition is not met), or mark it obsolete with the
  reason (the code moved, the case no longer exists).

**Decisions consumed from other tasks:**
- Which items are not cleanup (bugs, behavior changes, items a plan left to the owner) and leave the cleanups
  (18), and their triage when a cleanup sends them (32).

**Blocked by:** 18 Triage of the review items that aren't nits.

- [ ] **AC1** · Every open item in scope is fixed; kept, with the reason (the item's own condition is not met); or
  marked obsolete, with the reason, in the `review-nits.md` it came from, each with this task's id.
- [ ] **AC2** · No behavior changes: the full verification passes with no test's expected value changed, except
  a test the item itself asked to strengthen.
