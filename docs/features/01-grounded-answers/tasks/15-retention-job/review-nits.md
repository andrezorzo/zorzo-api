# Review nits left for later

Findings the F01-T15 reviews rated as nits, left out of the PR on purpose: none of them changes behaviour
today. A later cleanup task picks them up.

Each item ends with its status after the F01 nit cleanup (2026-11-28): fixed, with the pull request;
obsolete or dropped, with why; or deferred, with where it goes. The ids are the cleanup triage's.

## Retention job

- `apps/dashboard/data/retention.py`: no index on `questions_log.created_at`, `answer_cache.expires_at` or
  `rate_buckets.refilled_at`, so their steps scan the table each night; cheap at this scale. Add the indexes
  in a migration if the tables grow.
  **Status (T15-1):** deferred: add the indexes in a migration when a table passes about 100k rows.
  **Status (F02-T18):** fix in F02-T31 (owner, 2026-12-09): the indexes go in before the F05 deploy, while there is no production data; this replaces the 100k-row deferral.
  **Status (F02-T31):** fixed for `questions_log` and `answer_cache` in migration `0014_growing_table_indexes` (`questions_log_created_at`, `answer_cache_expires_at`); `rate_buckets` stays unindexed (F02-T31 plan, decision 1: each night deletes about half the table, and an index on `refilled_at` would make every take a non-HOT update).
- `apps/dashboard/data/retention.py` `StepResult.deleted`: counts threads for the `langgraph` step and rows
  for every other step. Name the unit per step, or count rows there too.
  **Status (T15-2):** fixed in zorzo-api #53.
- `apps/dashboard/data/retention.py` `_langgraph`: the `to_regclass` probe is an extra round trip. Fold it
  into the selection query, or accept it.
  **Status (T15-3):** dropped: one round trip a night.
- `apps/dashboard/data/retention.py` `_langgraph`: the idle thread ids come back to the client and are sent
  again as a large `ANY` array to each delete. A single statement with a CTE (`WITH idle AS (SELECT …)
  DELETE … USING idle`) per table, or one data-modifying CTE, avoids it.
  **Status (T15-4):** dropped: the statements are the library's own `prune` (LLD 6.11 says so); the nightly
  scale is small.
- `apps/dashboard/data/retention.py` `run`: `lock_timeout` doesn't cap how long a statement runs, so a big
  chunk cascade under a version delete is bounded only by the unit's `TimeoutStartSec`. An optional
  per-step `statement_timeout`.
  **Status (T15-5):** deferred: `TimeoutStartSec` bounds it at this scale.
- `apps/dashboard/data/retention.py` `MS_PER_S` and `apps/dashboard/data/management/commands/retention.py`
  `LIMITS_STEP`: one-off constants. Inline them with a comment, or keep them.
  **Status (T15-6):** dropped: the PEP 8 rule wants named constants; keep them.
- `apps/dashboard/data/management/commands/retention.py`: `record_failures` is called in two places (limits
  failure and step failures). One exit path that records and raises.
  **Status (T15-7):** fixed in zorzo-api #53.
- `tests/dashboard/test_retention.py`: one raw-SQL seed helper per table. A small table-driven seeder, or
  accept them as explicit.
  **Status (T15-8):** dropped: explicit per-table seeds read fine in tests.
- `packages/core/src/rag_core/limits.py`: the four `retention_*` fields are validated by the core but unused
  there; the parity test in `tests/core/test_limits.py` is what keeps them meaningful.
  **Status (T15-9):** dropped: a note; the parity test that keeps them meaningful is in place.

## systemd units and production

- `infra/systemd/zorzo-retention.service`: `docker compose run` has no `-T`; with no TTY under systemd it
  should detect that itself. Confirm on the first manual start, and add `-T` if it complains.
  **Status (T15-10):** fixed in this PR: `docker compose run --rm -T`.
- `infra/systemd/zorzo-retention.service`: no `OnFailure=` unit and no hardening directives
  (`NoNewPrivileges=`, `ProtectSystem=`, …). Add them with the VPS bootstrap.
  **Status (T15-11):** deferred: to the VPS bootstrap task.
- Production: the database role's `DELETE` grant on the `langgraph` schema's tables isn't verified. Check it
  when the production role is created.
  **Status (T15-12):** deferred: an item of the production database role checklist.
- Production: the production compose file doesn't exist yet, so the unit's `COMPOSE_FILE` drop-in has no
  target. Follow up when that file lands.
  **Status (T15-13):** deferred: follow up when the production compose file lands.

## From review round 2

- `docs/lld.md` (6.11 "Runner" and section 9): names `RETENTION_FLOOR` and `SESSION_TTL_FLOOR`; the code constants are `RETENTION_FLOOR_S` and `SESSION_TTL_FLOOR_S`. Align the names.
  **Status (T15-r2-1):** dropped: the LLD values table names every code constant without its unit suffix;
  aligning only these breaks the convention.
- `tests/core/test_limits.py`: the parity test doesn't assert that `FLOORS` covers every retention name in `RETENTION_NAMES`; a new retention value without a floor would pass. Add `set(RETENTION_NAMES) - {"session_ttl"} <= FLOORS.keys()`.
  **Status (T15-r2-2):** fixed in zorzo-api #53.

## From the cleanup reviews

These were found while reviewing the cleanup itself; they are open.

- `apps/dashboard/data/management/commands/retention.py`: the output "log_events: 1 rows" is always plural;
  cosmetic, and the tests pin it.
  **Status (F02-T32):** dropped: a cron log line only the owner reads
