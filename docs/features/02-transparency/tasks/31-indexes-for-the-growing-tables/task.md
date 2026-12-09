# 31: Indexes for the growing tables

**Status:** in progress

**What to build:** Nothing a visitor sees changes now. Two kinds of query keep scanning tables that only grow,
and this task indexes them:

- the nightly retention job deletes from `questions_log` and `answer_cache` by date with no index on that date
  (F01-T15 review nit); `rate_buckets` stays unindexed, since each night deletes about half of it and an index
  would make every rate-limit take a non-HOT update (owner's decision, 2026-12-09, in the plan);
- `/dash/` and `/dash/evals` read the newest `external_snapshots` row on every cache miss, ordered by
  `-taken_at, -id`, and retention never deletes those rows (about 70k a year; F03-T06 review nit).

The indexes go in before the F05 deploy. With no production data yet, the migration costs nothing; after the
deploy it would need `CREATE INDEX CONCURRENTLY` on live tables. This replaces F01-T15's "add the indexes when a
table passes about 100k rows" (owner's decision, 2026-12-09). Added after the breakdown, by task 18's triage.

**Decisions owned:**
- The index on each table and column, and its name.

**Blocked by:** 18 Triage of the review items that aren't nits.

- [ ] **AC1** · One migration indexes `questions_log.created_at`, `answer_cache.expires_at` and
  `external_snapshots (source, kind, -taken_at, -id)`; it applies to an empty database and to one with the
  current schema, and reverses cleanly.
- [ ] **AC2** · The `questions_log` and `answer_cache` retention steps and the newest-snapshot reads use the new
  indexes (`EXPLAIN` on a seeded table shows an index scan), with no change in what they return: the full
  verification passes with no test's expected value changed.
- [ ] **AC3** · `docs/lld.md` lists the indexes where it describes those tables, and the F01-T15 and F03-T06
  review items are marked fixed with this task's id.
