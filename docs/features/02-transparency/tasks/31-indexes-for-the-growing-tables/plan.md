# Plan for F02-T31: Indexes for the growing tables

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

One additive migration, `0014_growing_table_indexes`, adds a btree index for each read the task names. The
indexes are declared in the models' `Meta.indexes` and the migration is generated, with no hand-written SQL.
No query, page or job changes: the retention job and the two pages send the same SQL as before, and the
planner picks the new indexes on its own. Sources: F01-T15 `review-nits.md` ("Retention job", first item)
and F03-T06 `review-nits.md` ("Simplify", first item), both marked "fix in F02-T31" by the F02-T18 triage.

**What the real queries are** (checked in the code on `origin/main` 017bae7):

| Read | Where | SQL shape | Index it needs |
| --- | --- | --- | --- |
| Retention, `questions_log` step | `data/retention.py`, `OlderThan` | `DELETE FROM questions_log WHERE created_at < now() - make_interval(secs => %s)` | `(created_at)` |
| Retention, `answer_cache` step | same | `DELETE … WHERE expires_at < now() - make_interval(secs => 0.0)` | `(expires_at)` |
| Retention, `rate_buckets` step | same | `DELETE … WHERE refilled_at < now() - make_interval(secs => 86400.0)` | none: decision 1 |
| Newest uptime, `/dash/` | `pages/status.py`, `_uptime` | `WHERE kind = 'uptime' AND source = 'uptimerobot' ORDER BY taken_at DESC, id DESC LIMIT 1` | `(source, kind, taken_at DESC, id DESC)` |
| Newest LangSmith stats, `/dash/evals` | `pages/evals.py`, `_langsmith` | the same with `langsmith` / `project_stats` | the same index |

The other retention steps already have an index on their date: `public_traces.expires_at`,
`log_events.at` and `defense_events.created_at` (`db_index=True`, migration 0001). The answer cache lookup
(`rag_core/adapters/answer_cache.py`, `LOOKUP`) filters on `expires_at > now()` but orders by embedding
distance, so it keeps the HNSW index (checked below).

**EXPLAIN on the local Postgres** (pgvector/pgvector:pg17, the image CI uses; a scratch database migrated to
0013, seeded, `ANALYZE`d, then dropped; 2026-12-09):

| Table and seed | Without the index | With it |
| --- | --- | --- |
| `questions_log`, 91 days at 5, 20 and 100 rows a day (455, 1,820, 9,100 rows; one day past `RETENTION_QUESTIONS`) | Seq Scan (cost 23, 91, 453) | Index Scan (cost 8.4, 8.6, 13) |
| `answer_cache`, 61 days at 5 and 20 entries a day (305, 1,220; `CACHE_TTL` 60 days, so one day expired) | Seq Scan (cost 18, 70) | Index Scan (cost 8.2, 8.6) |
| `rate_buckets`, half idle past a day, 2,000 and 20,000 rows | Seq Scan (cost 58, 578) | Seq Scan (58); Bitmap Index Scan (533) |
| `rate_buckets`, 1% idle past a day, 20,000 rows | Seq Scan (578) | Bitmap Index Scan (241) |
| `external_snapshots`, both sources every 15 min for 1, 30 and 365 days (192, 5,760, 70,080 rows) | Seq Scan + Sort under Limit (cost 6.1, 179, 2,171) | Index Scan under Limit (cost 0.6, 0.5, 0.7) |

The 70,080 rows are a year at `SNAPSHOT_INTERVAL` (15 min) for the two sources: 2 × 96 × 365, the task's
"about 70k a year". An ascending `(source, kind, taken_at, id)` index gave the same plan as the descending
one (scanned backward). The answer cache lookup's plan was the same with and without the `expires_at` index
at 305 rows (Seq Scan + Sort) and at 1,220 rows (HNSW Index Scan).

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given an empty database, when the Django migrations run, then `questions_log_created_at`,
`answer_cache_expires_at` and `external_snapshots_newest` exist with exactly the definitions in "Contract",
and no index of `rate_buckets` covers `refilled_at`. Given a migrated database, when it is migrated back to
`data` 0013, then the three indexes are gone and every other index and every row are as before; when rows are
written to the three tables at 0013 and the database is migrated forward again, then the three indexes are
back and the rows are unchanged.

**Planned test:** integration, `tests/schema/test_migrations.py`, "the growing tables have their indexes"
(the definitions from `pg_get_indexdef`, written out in the test as the contract below, not read from the
models) and "the index migration applies over the current schema and reverses cleanly" (a database of its
own from `create_migrated_database`; `manage.py migrate data 0013` and then `manage.py migrate` as
subprocesses, as `tests/conftest.py` runs the first migration; compares the `pg_indexes` set and the rows
before and after each step).

### AC2

**Mark:** integration test, plus the full verification

**Scenario:** Given a migrated database seeded with the shape a nightly run and a page render meet, then
`ANALYZE`d: `questions_log` with 91 days of rows at 20 a day (one day past `RETENTION_QUESTIONS`),
`answer_cache` with 61 days of entries at 20 a day and a 60-day `expires_at` (one day expired),
`external_snapshots` with both sources every 15 minutes for 30 days.
When the retention job's steps run in process and `/dash/` and `/dash/evals` are rendered through Django's
test client, with every statement captured, then `EXPLAIN (FORMAT JSON)` of each captured statement on
these tables has a scan node on its new index: the `questions_log` and `answer_cache` deletes on
`questions_log_created_at` and `answer_cache_expires_at`, both newest-snapshot reads on
`external_snapshots_newest`. The deletes remove exactly the rows past their window, and both pages show the
newest snapshot's figures, as before. Given the same `answer_cache` rows, the cache lookup's plan never
uses `answer_cache_expires_at`. Given the task's diff, the full verification passes and no existing test's
expected value changed (the diff of `tests/` only adds).

**Planned test:** integration, `tests/dashboard/test_growing_table_indexes.py` (new), "the retention steps
and the newest-snapshot reads use the new indexes" and "the answer cache lookup keeps its plan"; the
reviewer checks the `tests/` diff for changed expected values.

### AC3

**Mark:** document

**Scenario:** The reviewer opens `docs/lld.md` "4. Data" and finds, in the notes of `questions_log`,
`answer_cache` and `external_snapshots`, each new index by name and the read it serves, in the
`rate_buckets` note why it has no index on `refilled_at` (decisions 1 and 2), and the "Where each fact lives"
owner of the schema unchanged. In
`docs/features/01-grounded-answers/tasks/15-retention-job/review-nits.md` and
`docs/features/03-evals/tasks/06-langsmith-snapshot-pull/review-nits.md`, the index items carry a
`**Status (F02-T31):** fixed …` line naming the migration.

## Contract

### questions_log · zorzo · altered

- Columns, keys and checks: unchanged.
- Index **new**: `questions_log_created_at`, btree on `(created_at)`. Read by the retention job's
  `questions_log` step (LLD "6.11 Retention").

### answer_cache · zorzo · altered

- Columns, keys and checks: unchanged.
- Index **new**: `answer_cache_expires_at`, btree on `(expires_at)`. Read by the retention job's
  `answer_cache` step. The lookup keeps `answer_cache_embedding_hnsw`.

### external_snapshots · zorzo · altered

- Columns, keys and checks: unchanged.
- Index **new**: `external_snapshots_newest`, btree on `(source, kind, taken_at DESC, id DESC)`. Read by
  the newest-row reads of `/dash/` (uptime) and `/dash/evals` (LangSmith stats).

Migration: `apps/dashboard/data/migrations/0014_growing_table_indexes.py`, generated by `makemigrations`
from the models' `Meta.indexes`: one `AddIndex` per index, atomic, no `RunSQL`. Reversing it drops the
indexes and nothing else. No route, event or stored JSON changes.

## Contract verification

- Each new index exists with its columns and order, from an empty database: AC1.
- The migration applies over the 0013 schema with rows, and reverses, leaving every other index and row:
  AC1.
- `questions_log_created_at` serves the `questions_log` delete: AC2.
- `answer_cache_expires_at` serves the `answer_cache` delete and isn't picked by the cache lookup: AC2.
- `rate_buckets` gets no index (decision 1): AC1 checks no index of it covers `refilled_at`.
- `external_snapshots_newest` serves both newest-snapshot reads: AC2.

## Decisions

- **No library to choose:** no infrastructure. Django's `models.Index` and the generated `AddIndex` do the
  whole job. Django 5.2's `django.contrib.postgres.operations.AddIndexConcurrently` (checked in the installed
  source: `atomic = False`, refuses to run inside a transaction) is the tool for a live table; it isn't used,
  per the next decision.
- **A plain `AddIndex`, not `CONCURRENTLY`:** the task's own premise. There is no production database yet
  (F05-T03's AC1, buying and provisioning the VPS, is still open), so the first `migrate` of F05-T05's
  deploy builds the indexes on empty tables. A plain `CREATE INDEX` keeps the migration atomic and reversible in one transaction. If a
  production database with rows exists by the time this task merges, the migration becomes
  `AddIndexConcurrently` with `atomic = False`, and that is a plan change for the owner.
- **Explicit names in `Meta.indexes`, not `db_index=True`:** the task owns the names, and AC2's test and the
  LLD cite them; `db_index=True` would give a generated hash suffix (as `public_traces_expires_at_d297a628`).
  The composite index needs `Meta.indexes` anyway. The three older date indexes keep their generated names:
  renaming them touches tables outside this task.
- **The names:** `<table>_<column>` for the single-column indexes, as the HNSW and GIN indexes are named
  (`answer_cache_embedding_hnsw`, `chunks_tsv_gin`), and `external_snapshots_newest` for the composite one,
  after the read it serves; every name is within Django's 30-character limit.
- **Column order of the composite index:** the two equality columns first, then the sort columns in the
  read's order and direction: `(source, kind, taken_at DESC, id DESC)`, as AC1 and the F03-T06 nit write it.
  The ascending form gave the same plan (scanned backward), so the descending one is kept for matching the
  criterion and the `ORDER BY`. `source` before `kind` follows the criterion; both are equality filters, so
  the order between them doesn't change the plan.
- **What "shows an index scan" accepts:** a plan node of type `Index Scan`, `Index Only Scan` or `Bitmap
  Index Scan` whose `Index Name` is the new index. A bitmap scan reads through the same index, and the
  planner picks it over a plain index scan by the share of rows, not by anything this task controls.
- **AC2 captures the statements the code really sends:** the test runs `data.retention.run` and renders the
  two pages under `django.test.utils.CaptureQueriesContext`, picks the statements on the three tables and
  explains each. Django's psycopg 3 backend binds on the client, so the captured text is the executed SQL
  (`last_executed_query` returns `cursor._query.query`). No SQL is copied into the test, so a later
  refactor of the reads (the F03-T06 nit for a shared `latest_snapshot`) keeps the test valid. The deletes
  run before the `EXPLAIN`; the plan still comes from the statistics taken before them.
- **Seed sizes:** the smallest seeds tried above already picked the index (455, 305 and 192 rows); the test
  uses four times or more each (1,820, 1,220 and 5,760 rows), in the shape the job meets (one day past the
  window). No planner setting (`enable_seqscan`) is changed: the test proves the index is chosen, not only
  usable.
- **The answer cache lookup is checked too:** the new `expires_at` index sits on a table whose lookup also
  filters on `expires_at`. After a nightly retention run the filter keeps nearly every row, so the index
  offers no cheaper path, and the measured plan didn't change. AC2's second test explains `LOOKUP` (imported
  from `rag_core.adapters.answer_cache`, as `tests/dashboard/test_retention.py` already imports the core) on
  the seeded table and asserts `answer_cache_expires_at` is absent from it.
- **Write cost:** each index adds one index entry per insert: one per question (`questions_log`), one per
  cache write (`answer_cache`), one per pull per source (`external_snapshots`, 192 a day). The cache hit's
  `UPDATE … SET hits = hits + 1` changes no indexed column, so it stays a HOT update.
  `rate_buckets` would have been the exception: decision 1.
- **Backward compatible:** indexes only; the image before this migration reads and writes as before
  (`apps/dashboard/AGENTS.md`, migrations stay backward compatible).
- **Decision 1 (owner, 2026-12-09): no index on `rate_buckets.refilled_at`.** Decided: (a), drop it.
  - What the code does: each question's take (`rag_core/adapters/rate_limit.py`, `TAKE`) updates
    `refilled_at` on up to four rows; retention deletes rows not refilled for a day, once a night. A row
    lives 24 to 48 hours after its last take, so with steady traffic of one-off visitors a night's run
    deletes about half the table. That follows from the schedule, not from a traffic figure.
  - Measured: at that share the planner keeps the sequential scan at 2,000 rows and picks the index by a
    small margin at 20,000 (cost 533 against 578); only a 1% share (not the steady state) shows a clear
    index plan. An index on `refilled_at` also makes every take a non-HOT update: in the scratch database,
    200 takes on 100 rows were 200 HOT updates without the index and 0 with it.
  - Decided (a): the index doesn't serve the step it was meant for, and it costs every take an extra index
    write and a non-HOT update. The owner changed AC1 (three indexes, without `rate_buckets.refilled_at`),
    AC2 (the retention steps are the `questions_log` and `answer_cache` ones) and the task's first bullet;
    the LLD `rate_buckets` note records why it has no index, and the F01-T15 nit is marked fixed for two
    tables with that reason for the third.
  - Alternative (b), keep it as AC1 first read: AC2's test would seed `rate_buckets` with a 1% idle share
    to show the index scan, proving the index usable but not that the nightly run uses it.
- **Decision 2 (owner, 2026-12-09): the LLD names each index and the read it serves.** Decided: (a). AC3 asks `docs/lld.md` to list the indexes where it
  describes the tables, while "4. Data" says "Columns, types, constraints and indexes live in the
  migrations" and the LLD skill keeps the shape of what exists out of the document.
  - (a) **Name and purpose only** (decided): each table's note names the index and the read it serves
    ("`created_at` is indexed (`questions_log_created_at`) for the retention step"), which the migration
    can't say; the full definition stays in the migration. The LLD already notes an index this way
    (`corpus_versions`: "unique partial index"). AC3's text holds as written.
  - Alternative (b), the full definitions in the LLD: a second copy of the migration with nothing checking it, against
    the "Never in two places" rule.
  - Alternative (c), reword AC3 to leave the LLD out: the reason each index exists would then live only in this plan and
    the review nits.

## Files and interfaces

- `apps/dashboard/data/models.py`: `Meta.indexes` gains
  `models.Index(fields=["created_at"], name="questions_log_created_at")` on `QuestionLog`,
  `models.Index(fields=["expires_at"], name="answer_cache_expires_at")` next to the HNSW index on
  `AnswerCache`, `models.Index(fields=["source", "kind", "-taken_at", "-id"], name="external_snapshots_newest")`
  on `ExternalSnapshot`. A short comment on each says which read uses it, and one on `RateBucket` says why
  it has none (decision 1).
- `apps/dashboard/data/migrations/0014_growing_table_indexes.py` (new): generated by `manage.py
  makemigrations data -n growing_table_indexes`, depends on `0013_document_status`; `makemigrations --check`
  reports no changes afterwards (it reports none on `origin/main` today).
- `tests/schema/test_migrations.py`: the two AC1 tests and the written-out index definitions.
- `tests/dashboard/test_growing_table_indexes.py` (new): the seed helpers, the capture-and-explain helper
  (`index_names(plan) -> set[str]`, walking the JSON plan's `Plans`) and the two AC2 tests.
- No change to `data/retention.py`, `pages/status.py`, `pages/evals.py` or the core.

## Existing tests that change

None. The new tests are added; no existing assertion changes (AC2).

## Data change

None. The indexes are built by the migration from the rows present, with no seed or backfill.

## Documents updated

Approved by the owner (2026-12-09, decisions 1 and 2) and written in the plan commit through the `lld`
skill's update mode, with the header date set to 2026-12-09.

- `docs/lld.md`, header: date 2026-12-09.
- `docs/lld.md`, "4. Data", table notes:
  - `questions_log`: "For eval curation; outlives its trace (`trace_id` set null); outcome as its trace's;
    `created_at` is indexed (`questions_log_created_at`) for the retention step (section 6.11)".
  - `answer_cache`: "Looked up by embedding similarity (ADR 0014); `answer` holds the claims as they were sent
    (section 6.9); `expires_at` is indexed (`answer_cache_expires_at`) for the retention step (section
    6.11), and the lookup still goes through the embedding's index".
  - `rate_buckets` (empty before): "No index on `refilled_at`: a row is deleted between `RATE_BUCKET_IDLE`
    and a day more after its last take (the job runs daily, section 6.11), so with steady traffic each night
    deletes about half the table, where a scan is the cheaper plan, and since every take changes
    `refilled_at` (section 6.7), an index on it would turn each take into a non-HOT update".
  - `external_snapshots`: after "Not deleted by retention: kept for the trend charts (HLD "7. Data")", add
    "; indexed (`external_snapshots_newest`) for the newest row of a source and kind, which `/dash/` and
    `/dash/evals` read (section 8, "Dashboard pages")".
- `docs/hld.md`: no change (it records no index).
- In the task PR (records, not the plan commit): the `**Status (F02-T31):** fixed …` lines in the F01-T15
  and F03-T06 `review-nits.md` files (AC3), and the task's Status "done".
