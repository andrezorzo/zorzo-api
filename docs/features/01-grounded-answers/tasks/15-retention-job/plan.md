# Plan for F01-T15: Retention job

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The task adds the nightly retention job of LLD "6.11 Retention": a Django command in the dashboard's `data`
app that deletes every stored row past its window, and the systemd service and timer under `infra/` that run
it (LLD "7. Background processes"). Visitors see no change.

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given a migrated database with a questions-log row older than `RETENTION_QUESTIONS` and one
inside it, a public trace whose `expires_at` has passed (with spans, and with a questions-log row and a cache
entry that name it) and one that hasn't, a log event older than `RETENTION_LOGS` and one inside it, and a
cache entry whose `expires_at` has passed and one that hasn't, when the `retention` command runs, then each
row past its window is gone (the expired trace with its spans), each row inside its window stays with its
values, and the questions-log row of the deleted trace stays with `trace_id` null. Every row sits at least a
minute away from its limit, so the test never lands on the boundary.

**Planned test:** integration, `tests/dashboard/test_retention.py`, "rows past their window are deleted and
the others stay", "a questions-log row outlives its trace".

### AC2

**Mark:** integration test

**Scenario:** Given versions 1 and 2 `retired` (version 2 activated past `RETENTION_RETIRED_VERSIONS` ago,
version 3 activated inside it), version 3 `active`, a `rejected` version created past the window and one
created inside it, and a `candidate` created past the window, each with documents and chunks, when the
command runs, then version 1 and the old rejected version are gone with their documents and chunks, and
version 2, version 3, the recent rejected version and the candidate keep every row.

**Planned test:** integration, `tests/dashboard/test_retention.py`, "old retired and rejected versions go
with their documents and chunks", "the active version and candidates are never deleted".

### AC3

**Mark:** integration test

**Scenario:** Given a rate bucket refilled 25 hours ago and one refilled 23 hours ago, when the command runs,
then the first is gone and the second stays.

**Planned test:** integration, `tests/dashboard/test_retention.py`, "rate buckets idle for a day are
deleted".

### AC4

**Mark:** integration test

**Scenario:** Given two conversations stored by the library's own saver (`rag_core.agent.memory.checkpointer`,
with rows in `checkpoints`, `checkpoint_blobs` and `checkpoint_writes`): conversation A with every checkpoint
older than `SESSION_TTL`, conversation B with an old checkpoint and a newer one, when the command runs, then
no table of the `langgraph` schema that has a `thread_id` column holds a row of A (the tables are listed from
`information_schema`, so a table a later library version adds is caught), and B keeps every row in every
table. Given a database where the `langgraph` schema doesn't exist, the command succeeds and deletes the rest.

**Planned test:** integration, `tests/dashboard/test_retention.py`, "an idle conversation is deleted from
every langgraph table", "a conversation with a newer checkpoint keeps every row", "a database without the
langgraph schema".

### AC5

**Mark:** integration test

**Scenario:** Given rows of every kind past their window, when the command runs twice, then the second run
reports zero for every step and leaves every table as the first left it. Given another connection holding a
lock on `rate_buckets`, when the command runs, then the other steps delete their rows, the rate step fails at
`RETENTION_LOCK_TIMEOUT`, one `log_events` row (`error`, component `retention`, event `retention_failed`,
`step: rate_buckets`) is written and the command exits non-zero; when the lock is released and the command
runs again, it exits zero and the old bucket is gone. Given a limits file without `session_ttl`, the command
writes one `retention_failed` row (`step: limits`), exits non-zero and deletes nothing.

**Planned test:** integration, `tests/dashboard/test_retention.py`, "a second run deletes nothing more", "a
failed step is logged and the next run catches up", "an invalid limits file stops the run".

### AC6

**Mark:** unit test

**Scenario:** Given `infra/systemd/zorzo-retention.service` and `.timer`, when they are parsed, then the
service is `Type=oneshot` and its `ExecStart` runs `apps/dashboard/manage.py retention` in the dashboard
service through `docker compose run --rm`, and the timer fires daily at `RETENTION_SCHEDULE` in UTC with
`Persistent=true` and names the service. That the command exists is proven by AC1 to AC5.

**Planned test:** unit, `tests/infra/test_systemd_units.py`, "the retention timer runs the command nightly".

### AC7

**Mark:** integration test

**Scenario:** Given a defense event older than `RETENTION_DEFENSE_EVENTS` and one inside it, when the command
runs, then the first is gone and the second stays.

**Planned test:** integration, `tests/dashboard/test_retention.py`, "old defense events are deleted".

## Contract

The contract doesn't change: no route, event or table is created, changed or removed. The job deletes rows
under the delete rules migration `0002` already set.

**Rule values (`limits.yaml`), new:** `retention_questions: 7776000` (90 days), `retention_logs: 1209600`
(14 days), `retention_retired_versions: 2592000` (30 days) and
`retention_defense_events: 7776000` (90 days); all in seconds, from LLD "9. Values and configuration". The
core's `Limits` gains the same fields (it forbids unknown keys); the core doesn't use them.

**Command:** `python apps/dashboard/manage.py retention`, no arguments. Prints one line per step with the
number of rows (threads, for the `langgraph` step) deleted; exit 0 when every step succeeded, 1 otherwise.
Environment: `DATABASE_URL`, `APP_ENV`, `DJANGO_SECRET_KEY` outside local (as today), `LIMITS_FILE` (default
`config/limits.yaml`).

**Failure row:** `log_events` with `level: error`, `source: app`, `component: retention`, `event:
retention_failed`, `fields: {step, error, sqlstate}`; `error` is the exception's class name, `sqlstate` the
Postgres code or null.

## Contract verification

- Delete rules on a trace (spans go, the questions-log row keeps a null `trace_id`): AC1.
- Delete rules on a version (documents and chunks go): AC2.
- The `langgraph` tables' rows of an idle thread, all of them: AC4.
- The failure row: AC5.
- The new limits keys: AC5 (a file without one stops the run) and the existing core limits tests (the API
  loads the real file).

## Decisions

- **Library before own code.**
  - Deleting a thread: `langgraph-checkpoint-postgres` 3.2.1 (the pinned version, checked in the installed
    wheel) has `delete_thread`/`adelete_thread` (three autocommitted `DELETE … WHERE thread_id = %s`, one per
    table) and `prune(thread_ids, strategy="delete")` (the same three as `= ANY(%s)`, in one transaction), on
    `PostgresSaver` and `AsyncPostgresSaver`. It has no way to find idle threads: no TTL in the saver (the
    Postgres *store* has one), and `list` returns checkpoints, not threads by age. A thread's rows: one
    `checkpoints` row per run (`durability="exit"`), its `checkpoint` JSONB holding `ts` (ISO 8601, UTC,
    LangGraph's `create_checkpoint`); `checkpoint_blobs` per channel version; `checkpoint_writes` per pending
    write; all keyed by `thread_id`, with an index each. Which code runs the delete: see below.
  - Scheduling: systemd timers (LLD "1. Code structure", scheduled jobs). Discarded: APScheduler or Celery
    beat (a process always running for one nightly job), cron (no catch-up of a missed run, no journald unit).
  - Reading `limits.yaml` in Django: PyYAML's `safe_load` (already in the lock through the core; declared in
    the dashboard's own dependencies) and a check per value. Discarded: pydantic or pydantic-settings in the
    dashboard (a model for four numbers), django-environ (environment variables, not this file).
  - Batched or scheduled deletes inside Django: no library is needed; the tables are small and each step is
    one `DELETE` statement.
- **The dashboard reads the retention values from `limits.yaml` itself** (owned decision; ADR 0015).
  `rag_dashboard/limits.py` reads `LIMITS_FILE` (setting, default `config/limits.yaml`, the path the image
  already holds under `/app`) only when the command runs, so the dashboard pages never depend on the file.
  It takes the names it needs and requires each to be a finite number above zero (a bool is refused); anything
  else is a `LimitsError`. The file stays the values' only owner; the core validates the whole file at
  startup, and a test checks both readers get the same retention values from the real file. Discarded:
  copying the values into Django settings or environment variables (two owners); stamping an `expires_at` on
  every table (a schema change in four tables and their writers, and `SESSION_TTL` would still be needed for
  the threads).
- **Expired by `expires_at` where the row has one.** Public traces and cache entries are deleted when
  `expires_at < now()`, as LLD 9 already says for traces; "older than `RETENTION_PUBLIC_TRACES`/`CACHE_TTL`" in
  AC1 is the same condition while the value doesn't change, and after a change each row keeps the window it
  was written with. So the command reads only `retention_questions`, `retention_logs`,
  `retention_retired_versions`, `retention_defense_events` and `session_ttl`.
- **Plain SQL deletes, not the ORM.** Django's `QuerySet.delete()` emulates `on_delete` in Python: it would load
  every chunk of a version to delete it, and the rules live in Postgres (migration `0002`), which plain
  `DELETE` lets do the work, as for every other writer.
- **The database clock.** Every condition is `< now() - make_interval(secs => %s)`, the same clock that
  stamps `created_at`, `at` and `expires_at`. Tests age rows by writing old timestamps; the command has no
  `--now` option.
- **Version age is derived, with no new column** (owner's choice, 2026-11-28): rejected by `created_at`
  (only the ingest run that created a version rejects it; F01-T11's eval gate never rejects, a failing eval
  only leaves the candidate unactivated), retired by the `activated_at` of the first later version that was
  activated (the activation transaction retires the old active version and stamps the new one's
  `activated_at` with the same `now()`). Discarded: a `status_changed_at` column (migration `0006`, set by
  `reject` and `activate`): exact for any writer, but a schema and core-adapter change in a task visitors
  don't see, overlapping F01-T11's activation edits. If a later writer rejects a version long after its
  ingest run, that task adds the column.
- **A candidate that is never activated stays** (accepted, out of scope): LLD 6.1 has no transition out of
  `candidate` other than activation or rejection, and AC2 says candidates are never deleted. A candidate whose
  eval failed keeps its documents and chunks until the owner removes it by hand or a later task gives
  candidates an end state; with one candidate per corpus push, the rows are few.
- **Idle thread by the newest checkpoint `ts`.** `SELECT thread_id FROM langgraph.checkpoints GROUP BY
  thread_id HAVING max((checkpoint->>'ts')::timestamptz) < now() - ttl`, over every `checkpoint_ns`, then the
  three deletes for those ids, in one transaction. `ts` is written by LangGraph with each checkpoint; the
  conversation's own `updated_at` sits in a msgpack blob that SQL can't read, and the two differ by one run's
  length at most. Missing schema (`to_regclass('langgraph.checkpoints') IS NULL`): the step deletes nothing.
  Accepted: a visitor returning to a thread in the same instant may lose that turn (the API already reads the
  conversation as empty past `SESSION_TTL`); orphan blobs or writes of a thread with no checkpoint row have no
  time and stay.
- **Steps in their own transactions, with a lock timeout.** Each step runs `SET LOCAL lock_timeout` to
  `RETENTION_LOCK_TIMEOUT` (2 s, a constant in `data/retention.py`, like the API's short-statement bounds) and
  its deletes; a failure is caught, the other steps run, and the failure rows are written at the end, then
  `CommandError` gives exit 1. No `statement_timeout`: deleting a version's chunks may take longer, and the
  unit's `TimeoutStartSec` bounds the whole run. Two runs at once only wait on each other's row locks, so no
  advisory lock.
- **Step order:** limits, then public traces, questions log, log events, defense events, answer cache, rate
  buckets, corpus versions, langgraph threads. The order carries no rule: every step is independent, and the
  delete rules keep each foreign key valid whatever ran before.
- **`RATE_BUCKET_IDLE` is one day, in code.** Deleting a bucket not refilled for a day changes nothing a
  visitor can see: a burst bucket refills within `RATE_IP_WINDOW`, and a day bucket's date has passed. A
  concurrent take that refills the row makes Postgres recheck the `WHERE`, so it isn't deleted.
- **Failure rows carry no message.** Only the exception's class and SQLSTATE: the message could quote a value,
  and the command's own SQL holds none, but the rule stays simple. If the database itself is down, the row
  can't be written: the exit code and the stderr line in journald remain.
- **systemd units** (owned decision): `infra/systemd/zorzo-retention.service`, `Type=oneshot`,
  `Requires=docker.service`, `WorkingDirectory=/opt/zorzo-api` (the repository checkout on the VPS, a
  convention the later VPS bootstrap follows), `Environment=COMPOSE_FILE=infra/compose.yaml` (a drop-in points
  it at the production compose file once there is one), `ExecStart=/usr/bin/docker compose run --rm dashboard
  python apps/dashboard/manage.py retention`, `TimeoutStartSec=15min`; `zorzo-retention.timer` with
  `OnCalendar=*-*-* 03:30:00 UTC`, `Persistent=true` (a night missed while the VPS was off runs at boot). The
  install commands go in a comment at the top of each unit. 03:30 UTC is 00:30 in Brasília, the quietest hour.
  Discarded: running the command in the long-lived API or dashboard container on a schedule (a scheduler in a
  web process); `docker exec` into a running container (the dashboard service is a one-shot migrate today).
- **A thread's rows are deleted by the Django command with plain SQL** (owner's choice, 2026-11-28): the
  same three `DELETE … WHERE thread_id = ANY(%s)` statements as the library's `prune(strategy="delete")`, in
  one transaction. One command, one unit, one image; the idle-thread query reads the library's tables anyway,
  so the coupling to their layout exists whatever deletes; AC4 lists the `langgraph` tables from
  `information_schema`, so a table a later library version adds fails the test in CI. Discarded: a second
  one-shot in the API image calling `AsyncPostgresSaver.aprune` (a second entry point whose settings require
  production secrets it doesn't use, the heavy API image for three statements, two failure paths, and the
  selection SQL still ours); the dashboard depending on `langgraph-checkpoint-postgres` (ADR 0015 names
  pulling LangGraph into the dashboard as the reason that design was rejected).
- **Defense events expire after `RETENTION_DEFENSE_EVENTS`, 90 days** (owner's choice, 2026-11-28; AC7 added
  to the task): LLD 6.11 didn't list `defense_events`, though the HLD ("7. Data") says each of these tables has
  an expiry; 90 days covers `/dash/defenses`' 30-day view with margin, and the rows hold no question.
  Discarded: reusing `RETENTION_LOGS` (14 days, shorter than the 30-day view); no retention (against the HLD).

## Files and interfaces

- `apps/dashboard/pyproject.toml`: `pyyaml>=6` (the lock's version, already resolved).
- `apps/dashboard/rag_dashboard/settings.py`: `LIMITS_FILE: Path` from the environment, default
  `config/limits.yaml`.
- `apps/dashboard/rag_dashboard/limits.py` (new): `LimitsError`; `read_limits(path: Path, names:
  Iterable[str]) -> dict[str, float]`.
- `apps/dashboard/data/retention.py` (new): `RATE_BUCKET_IDLE`, `RETENTION_LOCK_TIMEOUT`; `RETENTION_NAMES`;
  `StepResult(name, deleted, error)`; `run(limits: Mapping[str, float]) -> list[StepResult]`;
  `record_failures(results) -> None` (the `log_events` rows).
- `apps/dashboard/data/management/__init__.py`, `commands/__init__.py`, `commands/retention.py` (new):
  `Command(BaseCommand)`; reads the limits, runs the steps, prints the counts, records failures, raises
  `CommandError` on any.
- `packages/core/src/rag_core/limits.py`, `config/limits.yaml`: `retention_questions`, `retention_logs`,
  `retention_retired_versions`, `retention_defense_events`, seconds, `> 0`.
- `infra/systemd/zorzo-retention.service`, `infra/systemd/zorzo-retention.timer` (new).
- `apps/dashboard/AGENTS.md`: the command's row in "Commands".
- `tests/dashboard/__init__.py`, `tests/dashboard/test_retention.py` (new): a fresh migrated database per test
  (`create_migrated_database`), rows seeded with psycopg, the command run as a subprocess like the migrate
  fixture; threads written through `rag_core.agent.memory.checkpointer` over the adapter's pool.
- `tests/infra/__init__.py`, `tests/infra/test_systemd_units.py` (new).
- `tests/core/test_limits.py`: "the dashboard reads the same retention values as the core".

## Existing tests that change

None. The new limits keys are additions the core loads; tests that hash the limits (the answer cache's
`model_config_version`) compute it from the file.

## Data change

None in the database. Adding keys to `limits.yaml` changes `model_config_version`, so the answer cache starts
empty once after the deploy (LLD "6.9 Answer cache", expiry).

## Updated documents

- `docs/lld.md`:
  - "2. Components and dependencies", Dashboard row: retention command.
  - "3. Logs": `retention failure` in the closed catalog.
  - "4. Data", `langgraph` convention: the retention job deletes idle threads with plain SQL.
  - "6.11 Retention": `defense_events`, `RATE_BUCKET_IDLE`; new items for the runner and
    its reading of `limits.yaml`, the clock and `expires_at`, the delete rules, the version age, idle threads,
    and steps and failures.
  - "7. Background processes", Retention row: the timer, `docker compose run`, catch-up at boot, failure per
    step.
  - "9. Values and configuration": `RETENTION_DEFENSE_EVENTS`, `RATE_BUCKET_IDLE`, `RETENTION_LOCK_TIMEOUT`,
    `RETENTION_SCHEDULE`; `LIMITS_FILE` read by the dashboard.
- `docs/features/01-grounded-answers/tasks/15-retention-job/task.md`: Status "in progress"; AC7 (defense events,
  owner-approved).
