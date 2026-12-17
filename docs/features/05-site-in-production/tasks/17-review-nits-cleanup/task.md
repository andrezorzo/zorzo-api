# 17: Review nits cleanup

**Status:** in progress

**What to build:** Nothing a visitor sees changes: the review nits recorded since the F02 cleanups (F02-T19 to
T28) get fixed, so later tasks start from code that reads the way the reviews asked. The items are every open
item (one with no status yet) in these `review-nits.md` files, about 43 at the count of 2026-12-17 (owner's
decision, 2026-12-17):

- zorzo-site: F05-T11 (blog post page design), F05-T12 (post covers and figures), F05-T13 (results tables fit the
  column) and F05-T16 (search and AI discovery);
- zorzo-api: F02-T33 (evals page texts and layout), F02-T38 (recapture dashboard post figures) and F02-T40 (tests
  in parallel).

Every `review-nits.md` written after that count is in scope too; the plan commit is the cutoff.

A nit is a cleanup: if fixing one would change behavior (visible output included), or a review left it to the
owner, it is not fixed here. The plan lists it as an open decision for the owner, who fixes it here, moves it to a
task of its own, or drops it (as F02-T28 did, without a separate triage task).

**Decisions owned:**
- For each item: fix it, keep it with the reason (its own condition is not met), or mark it obsolete with the
  reason (the code moved, the case no longer exists).

**Decisions consumed from other tasks:** none.

**Blocked by:** none.

- [ ] **AC1** · Every open item in scope is fixed, kept with the reason, or marked obsolete with the reason, in
  the `review-nits.md` it came from, each with this task's id; an item the owner moved or dropped says so.
- [ ] **AC2** · No behavior changes: the full verification of each repository passes with no test's expected
  value changed, except a test the item itself asked to strengthen.
- [ ] **AC3** · zorzo-site changes go in a zorzo-site PR, with zorzo-site's verification; zorzo-api changes and
  the statuses go in a zorzo-api PR.
