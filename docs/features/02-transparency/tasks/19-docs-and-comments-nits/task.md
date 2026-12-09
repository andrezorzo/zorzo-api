# 19: Docs and comments nits

**Status:** to do

**What to build:** Nothing a visitor sees changes: the code and documents gets the review nits recorded against
it fixed, so later tasks start from code that reads the way the reviews asked. The items come from every
`review-nits.md` under `docs/features/` (table rows and bullets alike) whose file is under:

- `docs/` (the LLD, HLD, specs and prototypes), `domains/` (corpus and eval-set text), `AGENTS.md` files and
  comments, and the items that name no file (prose items);
- comment-only and PEP 8 naming items anywhere, when the fix touches no statement.

An item marked fixed, obsolete or dropped is already closed. An item task 18 moved out is not this task's. A nit
is a cleanup: if fixing one would change behavior, it goes back to task 18's list instead. Added after the
breakdown, from the count of 2026-12-08 (about 520 live items across 38 files; owner's decision, 2026-12-08).

**Named items from task 18** (owner's decision, 2026-12-09; behavior changes approved):
- F02-T01 `infra/compose.yaml`: say in `manual-check.md` that headers are checked on a non-DEBUG run.

**Decisions owned:**
- For each item: fix it, or mark it obsolete with the reason (the code moved, the case no longer exists).

**Decisions consumed from other tasks:**
- Which items are not cleanup (bugs, behavior changes, items a plan left to the owner) and leave the cleanups (18).

**Blocked by:** 18 Triage of the review items that aren't nits.

- [ ] **AC1** · Every open item in scope is fixed, or marked obsolete with the reason, in the `review-nits.md` it
  came from, each with this task's id.
- [ ] **AC2** · No behavior changes: the full verification passes with no test's expected value changed, except
  a test the item itself asked to strengthen.
- [ ] **AC3** · Corpus or eval-set text that changes is a new corpus version only if a pre-release run passes;
  if it would need one, the item waits for the next corpus task instead, with that noted.
