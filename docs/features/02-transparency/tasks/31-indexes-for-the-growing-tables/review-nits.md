# Review nits (F02-T31)

Recorded during the task's reviews, for a later cleanup task; not fixed here.

## Simplify and code review (2026-12-09)

| File | Problem | Suggested fix |
| --- | --- | --- |
| tests/dashboard/test_growing_table_indexes.py `count` | Fourth `SELECT count(*)` helper (tests/evals/test_harness.py, test_retention `ids`) | One shared count helper in tests/conftest.py |
| tests/dashboard/test_growing_table_indexes.py `DELETED_A_TABLE` | Equals `ROWS_A_DAY` (one day deleted per table); two names for one value | `DELETED_A_TABLE = ROWS_A_DAY` |
| tests/dashboard/test_growing_table_indexes.py statement count loop | Hand-rolled dict counting | `collections.Counter` over matched table names |
| tests/schema/test_migrations.py rate_buckets check | Catalog join (`pg_index`/`pg_attribute`) to prove no index covers `refilled_at` | `pg_indexes.indexdef` text check **Status (F02-T21):** fixed: one check on `pg_indexes.indexdef` for `refilled_at`, in zorzo-api #<n>. |
| tests/dashboard/test_growing_table_indexes.py `TABLE` regex | Every captured statement naming a table is counted and must use the index; an unrelated new query on these tables breaks the test with a misleading message | Match the known statements (retention deletes, newest reads) instead of any statement naming the table |
| tests/dashboard/test_growing_table_indexes.py `explained`, `count` | New connection per statement/call (~6) | Hold one connection for the assertion phase |
| tests/schema/test_migrations.py reversibility test | Three migrate subprocesses (full, reverse, forward) | Migrate an empty database to 0013, write rows, forward, reverse; or in-process `call_command` |
| tests/schema/test_migrations.py `_rows` | `SELECT *` pulls the 1024-dim embedding | Select the compared columns **Status (F02-T21):** fixed: `_rows` selects the compared columns (`COMPARED_COLUMNS`), in zorzo-api #<n>. |
| tests/dashboard/test_growing_table_indexes.py lookup test | Asserts only that `answer_cache_expires_at` is absent; doesn't assert `answer_cache_embedding_hnsw` is used, and explains LOOKUP without `SET LOCAL hnsw.iterative_scan` (beyond AC2's wording: owner call) | Also assert the HNSW index is in the plan, under the real session settings |
| tests/schema/test_migrations.py rate_buckets check | Looks only at key columns (`indkey`); an expression or partial index on `refilled_at` passes | Also check `pg_get_indexdef` / `indexprs` / `indpred` for `refilled_at` **Status (F02-T21):** fixed: the `indexdef` text check covers key, expression and predicate, in zorzo-api #<n>. |
| tests/dashboard/test_growing_table_indexes.py `TABLE` regex | Only the first table after FROM/INTO/UPDATE; a JOINed indexed table is never explained | `re.findall` including JOIN, or fail on unattributed mentions |
| tests/schema/test_migrations.py, tests/dashboard/test_growing_table_indexes.py | PEP 8 (AGENTS.md): constants mid-file (`GROWING_TABLE_INDEXES`, `BEFORE_INDEXES`, `INDEXED_TABLES`); bare numbers `ARRAY[1024]`, `'60 days'`, `'v1'`, `96 * 30`, `'1 minute'` | Move constants under the imports; name the numbers (`EMBEDDING_DIM`, `SNAPSHOTS_A_DAY`, …) **Status (F02-T21):** fixed: the constants sit under the imports and the numbers are named, in both files, in zorzo-api #<n>. |
| tests/schema/test_migrations.py reversibility test | Runs the plan's `migrate data 0013` + plain `migrate` from head, so a later `data` migration (0015+) is reversed and reapplied inside it, and an irreversible one breaks this test | When 0015 lands, pin the test to 0014 (owner call: the plan fixes the steps) |
| tests/dashboard/test_growing_table_indexes.py seed docstrings | Sizes written as bare numbers ("91 days at 20 rows") instead of the constants | Point at `QUESTION_DAYS`, `ROWS_A_DAY`, `CACHE_DAYS`, … or drop the numbers |
| tests/schema/test_migrations.py `_migrate` | `check=True` + `capture_output=True`: a failing step hides Django's stderr | Re-raise with `exc.stderr`, or assert on the return code with stderr in the message **Status (F02-T21):** fixed: `_migrate` asserts the return code with Django's stderr in the message, in zorzo-api #<n>. |
| tests/dashboard/test_growing_table_indexes.py `client` | Leaves Django bound to a database `db` drops afterwards; safe while every later in-process user calls `bind_dashboard` | Teardown that closes the connections or re-binds |
