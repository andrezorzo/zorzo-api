# F02-T52 residual risk

- **A removed trace's answer keeps being served from the cache until its entry expires.** Removing a trace sets
  `removed_at` and leaves its `answer_cache` row; the foreign key's `SET NULL` fires only when the row is
  deleted. A similar question meanwhile gets the removed answer, on a new cached trace that no longer links to
  the removed one. This predates the task (F02-T52 adds the link, which stays hidden). Found by the security
  review; accepted by the owner on 2026-12-19: removal keeps the cache entry until it expires.
