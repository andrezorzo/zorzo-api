# Plan for F02-T07: Status

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md) · Prototype:
[prototype](../../prototype/) (`index.html`, panels `p-status` and `p-chain`; `screens/dash-*.jpg`)

The status and active chain panels of `/dash/`, in the third column F02-T06's grid already holds for them.
The API makes its state readable to the dashboard through one row it keeps current: a new table,
`gateway_states`, that the API process rewrites every `STATUS_REFRESH` and on every cooldown change, with the
gateway's `mode()` reason, its active cooldowns, the time it read them and the time after which the row no
longer counts (`fresh_until`). The dashboard reads that row and never recomputes the rule (spec, "Status");
a missing row, or one past `fresh_until`, shows as unknown. The uptime comes from the latest UptimeRobot
snapshot F02-T03 stores, and the active chain from the models file, read by a small reader of the
dashboard's own, as the retention command reads `limits.yaml`.

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given the real API (`POST /api/v1/ask` with the fake provider) whose first free `answer` entry
answers 429 with `Retry-After: 30`, when a question is asked and the gateway state is written, then `/dash/`
shows the mode `normal`, that entry's provider with the entry cooling until the time the Router holds (its
start plus 30 s) and the status `429`, the same entry marked as paused in the active chain, and the time the
state was taken. Given, next, today's `budget_daily` row at the cap and one more refresh, then `/dash/` shows
search-only mode with the reason "today's budget is spent". Given no `gateway_states` row, then the mode,
the providers' state and the cooldowns show as unknown with "no state yet"; given a row past `fresh_until`,
then they show as unknown with the time of that last state, and none of its cooldowns appears in the HTML;
given a row whose cooldowns can't be read, then they show as unknown. Each of these pages answers 200.

**Planned test:** HTTP, `tests/dashboard/test_status_panel.py` (new), "the status shows the API's mode and
cooldowns as of the time they were taken", "a degraded mode shows its reason" and "a missing, stale or
unreadable state shows as unknown".

### AC2

**Mark:** integration test (with one HTTP case, AC1's stale row)

**Scenario:** one per constraint of spec "Status", each met by the mechanism under "Decisions":

1. **Restart.** Given a row written by a process with a cooldown, when a new process (another `process_id`)
   writes its first state with no cooldown, then the row holds the new state; a process that never starts
   leaves the old row, which goes past `fresh_until` and shows as unknown (AC1).
2. **Retention.** Given a `gateway_states` row and `log_events` rows past `RETENTION_LOGS`, when the
   retention command runs, then the log rows are deleted and the gateway state is untouched: the state never
   depends on `log_events`.
3. **Same-cause renewal.** Given an entry cooling for a 429, when the Router renews it for another 429 before
   it ends (a new start, the same status), then no new `cooldown_started` row is written (LLD "6.6 Circuit
   breaker", unchanged) and the next state written carries the new end.
4. **Eval runs.** Given an eval run whose gateway cools an entry (a scripted 429), when the run ends, then
   `gateway_states` is empty, as `log_events` and `alert_states` already are.
5. **Rollback.** Given the migrated schema with a fresh row, when no process writes again (the previous API
   image doesn't know the table), then the row goes past `fresh_until` and the page shows unknown (AC1's
   stale case); the migration only adds a table, so the previous image's startup (it reflects every table)
   and its writes are unchanged.
6. **Changes with no code running.** Given the API idle (no question), then the state is written again
   within `STATUS_REFRESH`; given a cooldown that runs out while idle, then the next state no longer holds
   it; given the clock moved past 00:00 UTC with yesterday's budget at the cap, then the next state's mode is
   normal.
7. **Out-of-order writes.** Given a row written with sequence `n` by a process, when a write of the same
   process with a lower sequence lands after it, then the row keeps `n`; a write of another process always
   replaces the row (restart, 1).

**Planned test:** integration, `tests/core/test_status.py` (new): "a new process's first state replaces the
old one's", "a cooldown renewed for the same cause shows its new end", "the state is written again with
nothing happening", "a cooldown that runs out leaves the next state", "a new UTC day ends the budget's
degraded mode in the next state" and "a late write never replaces a newer one of the same process";
integration, `tests/dashboard/test_retention.py`, "retention leaves the gateway state"; integration,
`tests/evals/test_harness.py`, "an eval run's cooldown writes no gateway state", and `gateway_states` added
to the tables an eval run never reaches; HTTP, AC1's stale case for 1 and 5.

### AC3

**Mark:** HTTP test

**Scenario:** Given `external_snapshots` rows of source `uptimerobot`, kind `uptime`, at two times, when
`/dash/` is fetched, then the status shows the newer one's `uptime_percent` with its window in days and its
`taken_at`; given no such row, then the uptime shows as unavailable. Given the API under test started with a
models file, and the dashboard's `MODELS_FILE` naming the same file, then the active chain lists each stage
of that file in its order, each entry as `provider/model` in chain order, the paid entry marked as paid, and
an empty chain as having no remote entries; given the dashboard's file differing from the one the API runs
with, then the chain shows as unknown; given an unreadable models file, then the chain shows as unavailable
and the page still answers 200.

**Planned test:** HTTP, `tests/dashboard/test_status_panel.py`, "the uptime is the latest snapshot with its
time", "no snapshot, the uptime is unavailable", "the active chain is the models file the API runs with",
"a different models file shows the chain as unknown" and "an unreadable models file leaves the page up";
unit, `tests/dashboard/test_models_file.py` (new), "the reader takes only the chains and refuses a malformed
file".

### AC4

**Mark:** document

**Scenario:** The reviewer reads `docs/lld.md` and finds, in the sections the mechanism touches, the rules of
"Decisions": "2. Components and dependencies" (the ModelGateway `cooldowns` operation and the StatusStore
port), "3. Cross-cutting implementation concepts", "Concurrency and idempotency" (the conditional write),
"4. Data" (`gateway_states`), "6.6 Circuit breaker" (the state written for the dashboard), "6.10 Alerts"
(the refresh runs the alert checks), "6.12 Eval run" (no gateway state), "7. Background processes" (the
refresh), "8. Client", "Dashboard pages" (the status and active chain rules) and "9. Values and
configuration" (`STATUS_REFRESH`, `STATUS_STALE_AFTER`, `MODELS_FILE` read by the dashboard), plus the
library verdict in "1. Code structure"; and in `docs/hld.md` "6.5 Dashboard data", "7. Data" and
"Observability". They are in this plan commit, before the code.

## Contract

### gateway_states · data · new

One row: the API's gateway state as it last wrote it.

| Column | Type | Null | Default | Notes |
| --- | --- | --- | --- | --- |
| `id` | `smallint` | no | `1` (database default) | Primary key; `CHECK (id = 1)`, so the table holds one row |
| `process_id` | `uuid` | no | — | Random per API process start; tells a new process from the one that wrote before |
| `seq` | `bigint` | no | — | Counts up from 1 within a process, one per write |
| `taken_at` | `timestamptz` | no | — | When the API read the mode and the cooldowns (the API's clock, UTC) |
| `fresh_until` | `timestamptz` | no | — | `taken_at + STATUS_STALE_AFTER`; past it the row shows as unknown |
| `mode` | `text` | no | — | `normal` or `degraded`, as `GET /api/healthz` names it |
| `reason` | `text` | yes | — | Null when `normal`; otherwise the ModelGateway `mode` reason: `models_unavailable`, `budget_exhausted` or `quota_exhausted` |
| `cooldowns` | `jsonb` | no | `'[]'` (database default) | The active cooldowns, in models-file order (stage, then chain position): `[{stage, provider, model, status, started_at, until}]`; `status` is the HTTP status that caused it as a string (`"429"`, `"500"`, `"408"`); `started_at` and `until` are ISO 8601 UTC with `Z`. Never the provider's error text |
| `models_sha256` | `text` | no | — | SHA-256 (lowercase hex) of the bytes of the models file the API loaded; see "Chain check" under "Decisions" |

- Primary key `id`; no foreign key, no other unique, no index (one row).
- `CHECK`s, all Django `CheckConstraint`s (no hand-written SQL): `id = 1`; `mode IN ('normal', 'degraded')`;
  `reason IS NULL OR reason IN ('models_unavailable', 'budget_exhausted', 'quota_exhausted')`;
  `(mode = 'normal') = (reason IS NULL)`.
- Not deleted by retention.
- Migration: the next free number on `main` at implementation (F02-T10 adds one in parallel), one
  `CreateModel`, additive.
- The write, in one statement (the rule lives in LLD "Concurrency and idempotency"):
  `INSERT … ON CONFLICT (id) DO UPDATE SET … WHERE gateway_states.process_id <> excluded.process_id OR
  gateway_states.seq < excluded.seq`.

### GET /dash/ · changed

Only the success body changes: the third column gains the status panel (mode with its reason and time,
uptime with its time, each provider of the models file with its state) and the active chain panel. Path and
query parameters, headers, caching and errors stay as F02-T06 froze them.

No API route, stream event or other table changes. `GET /api/healthz` is unchanged.

## Contract verification

- `gateway_states` written by the real API with the mode, reason and cooldowns: AC1.
- `fresh_until` past, or no row: unknown on the page, AC1.
- The conditional write (another process replaces, a lower sequence of the same process doesn't): AC2 (1, 7).
- No row written by an eval run: AC2 (4).
- The row untouched by retention: AC2 (2).
- `models_sha256` matching or not the dashboard's file: AC3.
- `GET /dash/` 200 with the status and active chain panels, the unknown and unavailable states included: AC1,
  AC3.
- The `CHECK`s on `mode` and `reason`: no criterion inserts an invalid row on purpose; the writer only builds
  values from the gateway's own types (`DegradedReason`), and the migration's constraints are checked in the
  end-of-task contract check. No test added for them.

## Decisions

- **One row the API keeps current, not the API's logs, not a call to the API.** The spec's constraints rule
  out reading `log_events`: cooldowns end on restart without a row, rows age out with retention, a same-cause
  renewal writes no row, and the dashboard would recompute the rule. A call from the dashboard to the API is
  ruled out by ADR 0015. So the API writes its state, as read from the gateway, into one row of a new table
  (`gateway_states`), and the dashboard shows it. Discarded: rows in `log_events` (a `status` event every
  refresh, about 5,760 a day at 15 s, mixed into the closed event catalog the Phase 2 `/dash/logs` page will
  show), rows in `external_snapshots` (its name and source `CHECK` are for outside services, and an
  append-only status needs its own retention), Postgres `LISTEN/NOTIFY` (not stored: a page rendered later
  sees nothing).
- **How each constraint of spec "Status" is met** (AC2 proves each one):
  - *Restart:* the state lives in the row, not in the process. A new process writes its own state at start
    (another `process_id`, so the write always lands), and a process that never comes back leaves a row
    that goes past `fresh_until`, shown as unknown.
  - *Retention:* the row is never deleted (one row, rewritten in place), and nothing reads `log_events`.
  - *Same-cause renewal:* the row holds the cooldowns as the Router has them now, with each one's start and
    end, so a renewal shows its new end whether or not a log row was written. A renewal changes the
    gateway's cooldowns, so it wakes the writer like a new cooldown.
  - *Eval runs:* only the API process builds the writer (in its app startup); `build_run_gateway` has none,
    as it already has no `log_events` or `alert_states` writer.
  - *Rollback:* the table is new and additive; the previous image reflects it and never writes it, so the
    row goes stale and the page says unknown, never shows a state the running API doesn't hold.
  - *Changes with no code running:* the API rewrites the row every `STATUS_REFRESH`, shorter than
    `STATUS_STALE_AFTER`, calling `mode()` each time: `mode()` re-reads the Router's cooldowns (a cooldown that
    ran out has left its cache) and today's budget row (a new UTC day reads `normal`).
  - *Out-of-order writes:* one writer task per process writes one state at a time, in order, and the write is
    conditional on (`process_id`, `seq`): a late write of the same process with a lower sequence changes
    nothing, a write of another process always lands. A different process always wins, rather than the later
    start time, so a clock that jumps back at a restart can't lock the row out; two processes never write
    together, since the API runs as one process (`API_WORKERS`) and its writer stops first at shutdown.
- **The writer** (`rag_core.services.status.StatusReporter`, started by the API's lifespan once the warm-up is
  done, just before it serves, from `app.state.gateway`): a loop that takes the state (`gateway.mode()`, then
  `gateway.cooldowns()`), writes it through the StatusStore port, then waits for `STATUS_REFRESH` or a change
  of the gateway's cooldowns, whichever comes first. A write that fails (the database down, a statement past
  `SHORT_STATEMENT_TIMEOUT`) or a `mode()` that raises `StoreUnavailableError` is logged at `warning` and
  skipped; the loop goes on, and the row going stale is the page's signal. At shutdown it is stopped before
  the other closes (cancelled, its in-flight write given the rest of `SHUTDOWN_DRAIN`), with no last write:
  the row going stale says what a shutdown means.
- **The gateway exposes its cooldowns and their changes:** `ModelGateway.cooldowns()` returns the active
  cooldowns as the gateway last read them from the Router (`_note_cooldowns`, run after each call and in
  `mode()`), as `(stage, provider, model, status, started_at, until)` in models-file order, with `until =
  started_at + length`; `_note_cooldowns` sets an `asyncio.Event` whenever what it read differs from what it
  held (a cooldown that started, ended or was renewed). The provider's error text LiteLLM keeps with a
  cooldown (`exception_received`) is never read: the row holds only names from the models file, a status
  code and times.
- **The mode is healthz's, plus the reason:** `mode` is `normal` when `gateway.mode()` returns None, else
  `degraded`, as `rag_core.services.health.check` maps it; `reason` is `mode()`'s value. `deadline` never
  appears: it is a request's reason, not the gateway's.
- **`fresh_until` is written by the API**, so the staleness limit has one owner (the API's constant) and the
  dashboard reads no limit: it compares `fresh_until` with the database's `now()`. The API's clock writes
  `taken_at` and `fresh_until`; the API and Postgres containers run on the same host and read its clock.
- **Calling `mode()` every refresh runs the alert checks** (`budget_exhausted`, `providers_down`) as each
  question and each `GET /api/healthz` already do, at most once per `ALERT_CHECK_INTERVAL` per kind; so an
  incident now opens or closes within a refresh even with no visitor. LLD "6.10 Alerts" says so.
- **The `cooldown_started` and `cooldown_ended` rows stay** as LLD "6.6 Circuit breaker" has them (the event
  log, Phase 2); `/dash/` no longer reads them. The sentence "`/dash/` shows the latest state per provider"
  is replaced by the rule above.
- **What the status panel shows** (prototype `p-status`; the spec's "uptime, which providers are available,
  whether the site is in degraded mode"):
  - the mode: "normal mode", or "search-only mode" with the reason ("models unavailable", "today's budget is
    spent", "free quota exhausted"), then "as of HH:MM:SS UTC" (the date too when it isn't today's);
  - unknown: "state unknown", with "last state at …" when a stale row exists, or "no state yet" without one;
    the stale row's mode and cooldowns are not shown;
  - the uptime: "Uptime <N> d <value>%" with "UptimeRobot · <taken_at>", N the payload's `from`–`to` in
    whole days (so an older snapshot keeps its own window), or "Uptime unavailable" with no snapshot. No
    staleness limit: the spec asks only for its time;
  - each provider used by the models file's chains, in order of first appearance: "available" when none of
    its entries cools, otherwise one line per cooling entry (stage and model, "until HH:MM:SS UTC", the
    status code); with the state unknown, the providers' state is unknown.
  A cooldown is shown as written, even when its `until` has passed at render: the page says the time the
  state was taken, and recomputing the end is the rule the spec keeps out of the dashboard.
- **What the active chain panel shows** (prototype `p-chain`): each stage of the models file in the file's
  order (`route`, `rerank`, `answer`, `judge`, the names the file uses), each entry as `provider/model` in
  chain order with arrows between, the paid entry marked "paid", an entry in the state's cooldowns marked
  paused (its `until` and status in its title); a stage with an empty chain says "no remote entries". Model
  names are shown as the file writes them (the dashboard has no short names). The budget's effect on the
  paid entry is F02-T08's budget panel, not repeated here.
- **The dashboard's models reader** (`rag_dashboard/models_file.py`), like `rag_dashboard/limits.py`: it reads
  `settings.MODELS_FILE` with PyYAML (already a dependency) and takes only `stages.<name>.chain[]` with
  `provider`, `model` and `paid`, checking each is a non-empty string (`paid` a bool); anything else in the
  file is ignored (base URLs, keys' names, prices). It also returns the SHA-256 of the file's bytes.
  `MODELS_FILE` in the dashboard follows the API's rule: the variable, else `config/models.local.yaml` with
  `APP_ENV=local`, else `config/models.yaml` (LLD "Configuration"). The file is read per render (a few KB,
  behind the edge cache). An unreadable or malformed file shows the chain as unavailable, is logged at
  `error`, and never fails the page: the settings already say the pages don't depend on a config file.
- **No library for the refresh, the sharing or a cache** (verdicts recorded in LLD "1. Code structure"):
  - *APScheduler 3.11.3* (2026-06-28; read in the downloaded wheel): an interval job with `max_instances=1`
    and `coalesce` would run the loop, but `AsyncIOExecutor.shutdown` only cancels the running job ("no way
    to honor wait=True"), so the in-flight write can't be given the drain time the API's other background
    work gets; it brings `tzlocal`, for one loop. Discarded.
  - *fastapi-utils 0.8.0* (2024-11-11): `repeat_every` starts the loop with `asyncio.ensure_future` and keeps
    no handle, so it can't be stopped at shutdown nor woken early on a change; two years without a release.
    Discarded.
  - *LiteLLM's Redis-backed cooldowns* (installed 1.108.5, `router_utils/cooldown_cache.py`: the cooldown
    store is a `DualCache` that reads Redis when the Router has one, for sibling replicas): it would share
    the Router's cooldowns, but adds a Redis service, the dashboard would read LiteLLM's internal keys
    (`deployment:<id>:cooldown`) and still need the budget to know the mode (recomputing the rule), and an
    eval run's Router would write the same store. Discarded; it stays the path LLD "6.3 Agent run", process
    model, names for two workers.
  - What stays ours: a loop of about twenty lines with an `asyncio.Event`, using the API's existing
    `BackgroundTasks` drain at shutdown; the single-row upsert, like `alert_states`' conditional insert. No
    cache: the edge cache is the pages' only one (spec, "Caching").
- **Where the code lives:** the port `StatusStore` and the service in the core, the Postgres adapter in
  `rag_core.adapters.status_store`; the dashboard reads the table through a `GatewayState` model in the `data`
  app and `pages/status.py`, with no import of the core (ADR 0015).
- **Migration number:** the next free one on `main` at implementation; if F02-T10's lands first, this one is
  renumbered and re-pointed before merge, which changes no behavior here.
- **Tests as production runs:** the cross-app cases use the real API with the fake provider and the `pages`
  client (DEBUG off), as the trace page tests do; the writer's refresh is shortened in tests through its
  constructor, never by sleeping the real `STATUS_REFRESH`.
- **Refresh and staleness values** (owner's decision, 2026-12-02): `STATUS_REFRESH` 15 s and
  `STATUS_STALE_AFTER` 60 s, code constants in `rag_core/services/status.py` (as `ALERT_CHECK_INTERVAL`), not
  `limits.yaml`, since any change to that file empties the answer cache (LLD "6.9 Answer cache"). 60 s is four
  missed refreshes, so one slow write (`SHORT_STATEMENT_TIMEOUT` 2 s) never flips the page to unknown; 15 s is
  a quarter of `BREAKER_COOLDOWN` (60 s), so most default cooldowns are seen; with `DASH_CACHE_TTL` 60 s, a
  visitor sees a state at most about 75 s old. Discarded: 30 s / 120 s (cooldowns of 60 s often missed),
  5 s / 30 s (three times the writes, and the edge cache still adds 60 s).
- **Chain check** (owner's decision, 2026-12-02): both images carry `config/` (`infra/Dockerfile`), but
  `MODELS_FILE` can differ between the two services, or one app's image can be deployed without the other's.
  So the dashboard follows the API's default rule, and the API also writes `models_sha256` (the SHA-256 of the
  bytes it loaded); the dashboard shows the chain only when its own file's hash matches the row's (fresh or
  stale: the file is what the last API process ran), else "the running chain is unknown". A mismatch is never
  shown as the truth. Discarded: the same `MODELS_FILE` in both services with no check.
- **No "since" on the mode** (owner's decision, 2026-12-02): the prototype's "normal mode · since 28/11" is
  invented data; nothing records when a mode began, and a process can only say since when it has seen it (a
  restart resets it). The mode shows "as of" the time it was taken, which the spec asks for. Discarded: a
  `mode_since` column reset by every restart.
- **Uptime format** (owner's decision, 2026-12-02): one decimal rounded down, `.0` kept (99.96 → "99.9%",
  100 → "100.0%"), so the page never shows more uptime than measured, with the prototype's one decimal.
  `fmt.percent` (half up, `.0` dropped) would read 99.96% as "100%". Discarded: two decimals rounded down,
  `fmt.percent`.

## Files and interfaces

- `apps/dashboard/data/models.py`: `GatewayState` (the columns and `CHECK`s of the contract; `db_default` for
  `id` and `cooldowns`).
- `apps/dashboard/data/migrations/<next>_gateway_state.py` (new): the `CreateModel`.
- `apps/dashboard/rag_dashboard/models_file.py` (new): `ModelsFileError`; `read_chains(path: Path) -> Chains`,
  a dataclass with `stages: list[StageChain]` (name, entries of `provider`, `model`, `paid`) and `sha256: str`.
- `apps/dashboard/rag_dashboard/settings.py`: `MODELS_FILE` (the API's default rule).
- `apps/dashboard/pages/status.py` (new): `status() -> Status`, a dataclass with `state` (mode, reason,
  `taken_at`, cooldowns) or None and why (`missing`, `stale` with its `taken_at`, `unreadable`), `uptime`
  (percent, days, `taken_at`) or None, and `chain` (stages, or `unknown`, or `unavailable`); the row and
  `fresh_until > now()` in one query.
- `apps/dashboard/pages/views.py`: the status and chain context in `_activity_context`; `MODE_REASONS`
  labels.
- `apps/dashboard/pages/format.py`: `uptime(percent)`: one decimal rounded down, `.0` kept.
- `apps/dashboard/pages/templates/pages/activity.html`: the `p-status` and `p-chain` sections in `col-c`.
- `apps/dashboard/pages/static/pages/styles.css`: the panels' inner styles (mode dot, uptime line, providers
  list, chain rows, paused entry), from the prototype; the grid cells exist since F02-T06.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.{po,mo}`: the panels' strings.
- `packages/core/src/rag_core/ports/__init__.py`: `GatewayStateRow` (process id, seq, `taken_at`,
  `fresh_until`, mode, reason, cooldowns, `models_sha256`); `StatusStore` protocol with `async write(row)`.
- `packages/core/src/rag_core/adapters/status_store.py` (new): `PostgresStatusStore(db)`, the conditional
  upsert in `db.short_transaction()`.
- `packages/core/src/rag_core/services/gateway.py`: `cooldowns() -> list[ActiveCooldown]` (stage, provider,
  model, status, `started_at`, `until`), `cooldowns_changed: asyncio.Event`, set by `_note_cooldowns`.
- `packages/core/src/rag_core/services/status.py` (new): `STATUS_REFRESH_S`, `STATUS_STALE_AFTER_S` (refresh
  below staleness, checked by a test); `StatusReporter(gateway, store, models_sha256, clock, refresh_s,
  stale_after_s)` with `start()`, `async stop(timeout)` and `async take() -> GatewayStateRow`.
- `apps/api/src/rag_api/main.py`: the models file's SHA-256 next to `load_models`; the reporter built in the
  lifespan from `app.state.gateway` (so the tests' replaced gateway is the one reported), started before
  `yield`, stopped first at shutdown.
- `apps/evals/AGENTS.md`: `gateway_states` among the tables an eval run never writes.
- Tests: `tests/dashboard/test_status_panel.py` (new), `tests/dashboard/test_models_file.py` (new),
  `tests/core/test_status.py` (new), and the cases of AC2 in `tests/dashboard/test_retention.py` and
  `tests/evals/test_harness.py`.

## Existing tests that change

- `tests/schema/test_migrations.py`: the expected tables and columns gain `gateway_states`.
- `tests/evals/test_harness.py`: the tables an eval run never reaches gain `gateway_states`.
- `tests/dashboard/test_activity_page.py`: none expected; the empty-window case also gets the status panel's
  unknown state and keeps answering 200.

## Data change

None. The row is written by the first API process that starts after the migration.

## Updated documents

- `docs/lld.md`, "1. Code structure", libraries table: a "Gateway state refresh" row (none: an asyncio loop),
  with the discarded candidates.
- `docs/lld.md`, "2. Components and dependencies", ports: ModelGateway's `cooldowns` operation; the
  StatusStore port.
- `docs/lld.md`, "3. Cross-cutting implementation concepts", "Concurrency and idempotency": the gateway
  state's conditional write.
- `docs/lld.md`, "4. Data": `gateway_states` (planned, its shape) and in the standalone tables' list.
- `docs/lld.md`, "6.6 Circuit breaker": the gateway state for the dashboard replaces "`/dash/` shows the
  latest state per provider".
- `docs/lld.md`, "6.10 Alerts": the refresh also runs the alert checks.
- `docs/lld.md`, "6.12 Eval run": an eval run's cooldowns never reach `gateway_states`.
- `docs/lld.md`, "7. Background processes": the gateway state refresh row.
- `docs/lld.md`, "8. Client", "Dashboard pages": the `/dash/` row reads `gateway_states` and the models file;
  a new "Status" bullet.
- `docs/lld.md`, "9. Values and configuration": `STATUS_REFRESH`, `STATUS_STALE_AFTER`; `MODELS_FILE` read
  by the dashboard.
- `docs/hld.md`, "6.5 Dashboard data", "7. Data" and "Observability", metrics: the status comes from the
  state the API writes, not from traces and counters.
- `task.md`: Status "in progress".
