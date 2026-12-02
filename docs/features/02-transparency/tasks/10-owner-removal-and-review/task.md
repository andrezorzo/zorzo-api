# 10: Owner removal and review

**Status:** in progress

**What to build:** The owner takes any trace off the public pages in one action, without a deploy: a Django admin action "remove from public view", reachable only through the SSH tunnel, sets the removal and records who removed it. The removed trace answers 410 and leaves the recent questions list within the cache time. The admin also lists the hidden questions for the owner's private review.

**Decisions owned:**
- The Django admin setup (auth, staff user, the only allowed write).
- The `trace_removals` column for who removed the trace.

**Decisions consumed from other tasks:**
- The 410 page (01).
- The recent questions filter (06).

**Blocked by:** 06 Activity page.

- [ ] **AC1** · Through the admin with a logged-in staff user, the action sets `removed_at` and adds a `trace_removals` row with who, when and which trace, in one transaction (seam 2).
- [ ] **AC2** · Afterwards the trace returns 410 and is gone from the recent questions list.
- [ ] **AC3** · No other admin write is allowed; the hidden questions (`public_ok` false) are listed for review.
- [ ] **AC4** · The `trace_removals` change is additive and nullable, and LLD "Data" and "Dashboard pages" are updated.
- [ ] **AC5** · The public dashboard answers 404 on `/dash/admin/`.
