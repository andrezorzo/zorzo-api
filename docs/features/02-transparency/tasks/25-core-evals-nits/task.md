# 25: Core evals nits

**Status:** in progress

**What to build:** Nothing a visitor sees changes: the code of the eval core gets the review nits recorded
against it fixed, so later tasks start from code that reads the way the reviews asked. The items come from every
`review-nits.md` under `docs/features/` (table rows and bullets alike) whose file is under:

- `packages/core/src/rag_core/evals/`: runner, metrics, judge, stage.

An item marked fixed, obsolete or dropped is already closed. An item task 18 moved out is not this task's. A nit
is a cleanup: if fixing one would change behavior, it goes to task 32 instead (owner's decision, 2026-12-10).
Added after the breakdown, from the count of 2026-12-08 (about 520 live items across 38 files; owner's decision,
2026-12-08).

**Decisions owned:**
- For each item: fix it, keep it with the reason (its own condition is not met), mark it obsolete with the
  reason (the code moved, the case no longer exists), or send it to task 32 with the behavior its fix would
  change.

**Decisions consumed from other tasks:**
- Which items are not cleanup (bugs, behavior changes, items a plan left to the owner) and leave the cleanups
  (18), and their triage when a cleanup sends them (32).

**Blocked by:** 18 Triage of the review items that aren't nits. 15 Eval runs off the free quota (its items on the
judge).

- [ ] **AC1** · Every open item in scope is fixed; kept, with the reason (the item's own condition is not met);
  marked obsolete, with the reason; or sent to F02-T32, with the behavior its fix would change, in the
  `review-nits.md` it came from, each with this task's id.
- [ ] **AC2** · No behavior changes: the full verification passes with no test's expected value changed, except
  a test the item itself asked to strengthen.
