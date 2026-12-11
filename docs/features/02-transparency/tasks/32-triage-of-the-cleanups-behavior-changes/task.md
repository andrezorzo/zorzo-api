# 32: Triage of the cleanups' behavior changes

**Status:** in progress

**What to build:** Nothing a visitor sees changes in this task. The review items that the cleanup tasks (19 to 28)
found to change behavior or visible output, or that a review left to the owner, each get André's decision before
any code touches them: fix (a new task, or a later cleanup when the fix is small and the owner says so), accepted risk
(the source task's residual-risk file), or dropped. Added after the breakdown (owner's decision, 2026-12-10):
the cleanups don't decide these items, so they can go ahead without waiting for the triage.

The items are listed in the "Sent to F02-T32" section of each cleanup's plan, one line each with the source file,
the row and the behavior the fix would change. Items from tasks 25 to 27 join when those plans are committed.

Items found outside a cleanup plan (owner's decision, 2026-12-11):
- A corpus post cites `zorzo-site/src/content.config.ts:312`, which no longer holds its anchor (`const corpusPosts`
  sits further down), so `test_corpus_posts` fails that row with `ZORZO_SITE_DIR` set. It was stale before the
  cleanups; F02-T21 and F02-T28 found it. Fixing it changes a corpus post, so it needs a corpus version.

**Decisions owned:**
- Each item's fate, and the tasks the fixes become.

**Decisions consumed from other tasks:**
- Which items change behavior and leave the cleanups (19 to 28, each in its plan).

**Blocked by:** none for the items already in a committed cleanup plan.

- [ ] **AC1** · Every item in a "Sent to F02-T32" section has a recorded decision: a fix task (named), a later
  cleanup, an accepted risk in the source task's residual-risk file, or dropped, with the reason.
- [ ] **AC2** · Each source `review-nits.md` row carries the decision, so no cleanup picks the item up again.
