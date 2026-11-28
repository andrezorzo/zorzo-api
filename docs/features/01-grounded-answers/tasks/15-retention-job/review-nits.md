# Review nits left for later

Findings the F01-T15 reviews rated as nits, left out of the PR on purpose: none of them changes behaviour
today. A later cleanup task picks them up.

## Retention job

- `apps/dashboard/data/retention.py`: no index on `questions_log.created_at`, `answer_cache.expires_at` or
  `rate_buckets.refilled_at`, so their steps scan the table each night; cheap at this scale. Add the indexes
  in a migration if the tables grow.
- `apps/dashboard/data/retention.py` `StepResult.deleted`: counts threads for the `langgraph` step and rows
  for every other step. Name the unit per step, or count rows there too.
- `apps/dashboard/data/retention.py` `_langgraph`: the `to_regclass` probe is an extra round trip. Fold it
  into the selection query, or accept it.
- `apps/dashboard/data/retention.py` `_langgraph`: the idle thread ids come back to the client and are sent
  again as a large `ANY` array to each delete. A single statement with a CTE (`WITH idle AS (SELECT …)
  DELETE … USING idle`) per table, or one data-modifying CTE, avoids it.
- `apps/dashboard/data/retention.py` `run`: `lock_timeout` doesn't cap how long a statement runs, so a big
  chunk cascade under a version delete is bounded only by the unit's `TimeoutStartSec`. An optional
  per-step `statement_timeout`.
- `apps/dashboard/data/retention.py` `MS_PER_S` and `apps/dashboard/data/management/commands/retention.py`
  `LIMITS_STEP`: one-off constants. Inline them with a comment, or keep them.
- `apps/dashboard/data/management/commands/retention.py`: `record_failures` is called in two places (limits
  failure and step failures). One exit path that records and raises.
- `tests/dashboard/test_retention.py`: one raw-SQL seed helper per table. A small table-driven seeder, or
  accept them as explicit.
- `packages/core/src/rag_core/limits.py`: the four `retention_*` fields are validated by the core but unused
  there; the parity test in `tests/core/test_limits.py` is what keeps them meaningful.

## systemd units and production

- `infra/systemd/zorzo-retention.service`: `docker compose run` has no `-T`; with no TTY under systemd it
  should detect that itself. Confirm on the first manual start, and add `-T` if it complains.
- `infra/systemd/zorzo-retention.service`: no `OnFailure=` unit and no hardening directives
  (`NoNewPrivileges=`, `ProtectSystem=`, …). Add them with the VPS bootstrap.
- Production: the database role's `DELETE` grant on the `langgraph` schema's tables isn't verified. Check it
  when the production role is created.
- Production: the production compose file doesn't exist yet, so the unit's `COMPOSE_FILE` drop-in has no
  target. Follow up when that file lands.

## From review round 2

- `docs/lld.md` (6.11 "Runner" and section 9): names `RETENTION_FLOOR` and `SESSION_TTL_FLOOR`; the code constants are `RETENTION_FLOOR_S` and `SESSION_TTL_FLOOR_S`. Align the names.
- `tests/core/test_limits.py`: the parity test doesn't assert that `FLOORS` covers every retention name in `RETENTION_NAMES`; a new retention value without a floor would pass. Add `set(RETENTION_NAMES) - {"session_ttl"} <= FLOORS.keys()`.
