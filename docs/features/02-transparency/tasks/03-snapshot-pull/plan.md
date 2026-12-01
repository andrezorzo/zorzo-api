# Plan for F02-T03: Snapshot pull

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The task adds the snapshot pull of LLD "7. Background processes": a Django command in the dashboard's `data`
app that reads the site's 30-day uptime from the UptimeRobot API and adds it to `external_snapshots`, and the
systemd service and timer under `infra/` that run it every `SNAPSHOT_INTERVAL`. The status page that shows the
figure is F02-T07; the LangSmith part of the same command is F03. Visitors see no change yet.

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given a migrated database holding one older `uptimerobot` snapshot, the UptimeRobot key and
monitor id set, and the fake UptimeRobot server answering the uptime of that monitor (99.93), when the
`pull_snapshots` command runs, then it exits zero, `external_snapshots` holds a new row (`source`
`uptimerobot`, `kind` `uptime`, `payload` `{uptime_percent: 99.93, from, to}` as the fake answered) with a
`taken_at` inside the run's time, the older row stays as it was, and the fake received one
`GET /monitors/<id>/stats/uptime` with `Authorization: Bearer <key>` and a `from` and `to` `UPTIME_WINDOW`
apart, `to` within the run's time.

**Planned test:** integration, `tests/dashboard/test_snapshots.py`, "a good pull adds a snapshot with its
time".

### AC2

**Mark:** integration test

**Scenario:** Given one earlier `uptimerobot` snapshot and the key set, when the pull fails in each of these
ways: the fake answers 500 (`000-013`), 401 (`000-005`) or 429 (`000-014`); it hangs past `SNAPSHOT_TIMEOUT`;
it answers 200 with a body that isn't JSON, or with JSON whose `uptime` is missing or outside 0 to 100; the
endpoint refuses the connection; or the monitor id is missing (no call is made), then the command exits
non-zero, `external_snapshots` holds only the earlier row, unchanged, and `log_events` holds exactly one row:
`level` `warning`, `source` `app`, `component` `snapshot`, `event` `snapshot_failed`, `fields`
`{source: "uptimerobot", error, status, code}` with the error's class, the HTTP status (null without a
response) and UptimeRobot's code (null when the body has none). In every case the key appears in no
`log_events` row, no snapshot and not in the command's output.

**Planned test:** integration, `tests/dashboard/test_snapshots.py`, "a failed pull is logged and keeps the
last snapshot" (parametrized over the failures above).

### AC3

**Mark:** integration test

**Scenario:** Given `UPTIMEROBOT_API_KEY` unset, and then set to an empty string (what compose passes when
`infra/.env` has no value), with the fake UptimeRobot server running and named as the endpoint, when the
command runs, then it exits zero, the fake received no request, and neither `external_snapshots` nor
`log_events` gained a row.

**Planned test:** integration, `tests/dashboard/test_snapshots.py`, "with no key the command makes no call"
(parametrized: unset, empty).

### AC4

**Mark:** unit test

**Scenario:** Given `infra/systemd/zorzo-snapshots.service` and `.timer`, when they are parsed, then the
service is `Type=oneshot`, its `ExecStart` runs `apps/dashboard/manage.py pull_snapshots` in the dashboard
service through `docker compose run --rm --no-deps -T` (so a pull never starts the services the dashboard
depends on), it refuses to start without a `COMPOSE_FILE` (the retention
unit's check) and its `TimeoutStartSec` is below `SNAPSHOT_INTERVAL`; the timer fires every 15 minutes on the
quarter hour in UTC (`SNAPSHOT_INTERVAL`) with `Persistent=true` and names the service. Given
`infra/compose.yaml` and `infra/.env.example`, the dashboard service takes `UPTIMEROBOT_API_KEY` only from the
env file (`${UPTIMEROBOT_API_KEY:-}`, never a literal) and the example file names it without a value. The LLD
row of `UPTIMEROBOT_API_KEY` already gives its production source as a secret.

**Planned test:** unit, `tests/infra/test_systemd_units.py`, "the snapshot timer runs the pull every
SNAPSHOT_INTERVAL", "the snapshot service fails without a compose file"; unit, `tests/infra/test_compose.py`,
"the UptimeRobot key reaches the dashboard only from the env file".

## Contract

No route or stream event is created, changed or removed, and the schema doesn't change: the rows below fit
`external_snapshots` and `log_events` as migration `0001` made them (`source` checks already allow
`uptimerobot` and `app`).

**Snapshot row (`external_snapshots`), new kind:** `source: uptimerobot`, `kind: uptime`, `taken_at` the
database default (`now()` at the insert), `payload: {"uptime_percent": <number 0..100>, "from": "<ISO 8601
UTC>", "to": "<ISO 8601 UTC>"}`; `from` and `to` are the window UptimeRobot reports for the figure. One row per
successful pull, never updated. F02-T07 reads the newest row of this source and kind.

**Failure row (`log_events`), new event:** `level: warning`, `source: app`, `component: snapshot`, `event:
snapshot_failed`, `trace_id` null, `fields: {"source": "uptimerobot", "error": "<exception class>",
"status": <HTTP status or null>, "code": "<UptimeRobot code, NNN-NNN, or null>"}`. LLD "3. Logs" already has
"snapshot failure" in the closed catalog, so the catalog doesn't change; this names its event.

**Command:** `python apps/dashboard/manage.py pull_snapshots`, no arguments. Prints one line per source:
`uptimerobot: added`, `uptimerobot: skipped (no key)` or, on stderr, `uptimerobot: failed (<class>)`; exit 0
when no source failed, 1 otherwise. Environment, besides today's (`DATABASE_URL`, `APP_ENV`,
`DJANGO_SECRET_KEY` outside local): `UPTIMEROBOT_API_KEY` (secret; unset or empty skips the source),
`UPTIMEROBOT_MONITOR_ID` (needed with the key), `UPTIMEROBOT_ENDPOINT` (default
`https://api.uptimerobot.com/v3`).

**External call:** `GET {UPTIMEROBOT_ENDPOINT}/monitors/{UPTIMEROBOT_MONITOR_ID}/stats/uptime?from=<now −
UPTIME_WINDOW>&to=<now>`, header `Authorization: Bearer <key>`; a 200 answer is `MonitorUptimeStatsDto`
(`uptime` 0 to 100, `from`, `to`, plus fields the pull ignores); an error answer carries `{code, message}`
(UptimeRobot's public OpenAPI, `https://cdn.uptimerobot.com/api/openapi.yaml`, read on 2026-12-01).

**Rule values (code), new:** `SNAPSHOT_TIMEOUT` 5 s and `UPTIME_WINDOW` 30 days in `data/snapshots.py`.

## Contract verification

- The snapshot row, its `taken_at` from the database and an older row kept: AC1.
- The request's path, window and Bearer header against the external contract: AC1 (against the fake, written
  from the OpenAPI document; no test calls the real API).
- The failure row, for every failure kind, and no row written on failure: AC2.
- No call and no row without the key: AC3.
- The units and the key's source: AC4.
- The `source` checks of both tables are existing constraints; AC1 and AC2 write through them.

## Decisions

- **Library before own code.**
  - UptimeRobot client: no maintained Python client speaks the v3 API. `pyuptimerobot` (24.0.1, the newest)
    wraps the legacy v2 `getMonitors` over aiohttp; `upytimerobot`, `lazyuptimerobot.py`, `uptimerobotpy` and
    `python-uptimerobot` are older v2 wrappers. One GET with a header needs no client library: ours is a
    function of about twenty lines.
  - HTTP client: **httpx 0.28.1**, the version already in `uv.lock` through the core (released 2024-12-06, past
    the two-week rule), now declared in the dashboard's own dependencies. Checked in the installed code:
    `Client(follow_redirects=False)` is the default, and a redirect would strip `Authorization` on a
    cross-origin hop anyway (`_redirect_headers`); `Timeout(5.0)` sets connect, read, write and pool each to
    5 s, not a total; `HTTPTransport(retries=…)` retries only connection failures, and we keep it at 0, since the
    next run is the retry. Discarded: requests 2.34.2 (also in the lock, transitively; no gain, and the test
    fakes are written against httpx types), `urllib.request` (status, JSON and error handling by hand).
  - Scheduling: a systemd timer, as LLD "1. Code structure" (scheduled jobs) and the retention job already do.
- **UptimeRobot API v3.** Base `https://api.uptimerobot.com/v3`, Bearer token in `Authorization`, JSON. The
  legacy v2 (`POST /v2/getMonitors` with the key in the form body) gets no more updates, per UptimeRobot's own
  legacy page. Free plan: 10 requests a minute; one call per 15 minutes is far below.
- **The key is the account's read-only key** (owner action when creating it in UptimeRobot): the pull only
  reads, and a leaked read-only key can't change or pause monitors. It is read from `UPTIMEROBOT_API_KEY` in
  the dashboard's settings; Django's error reporter already masks settings whose name holds `KEY`.
- **The key is never logged.** It goes only into the request header. The failure row holds the error's class,
  the HTTP status and UptimeRobot's code only when it matches `NNN-NNN`, never a message, a body or a URL; the
  command prints the class only. The dashboard's `LOGGING` sets the `httpx` and `httpcore` loggers to
  `warning`, as LLD "3. Logs" asks, so no request line reaches journald. AC2 checks the key is in no row and no
  output.
- **What counts as a good answer.** HTTP 200, a JSON object, `uptime` a finite number (not a bool) from 0 to
  100, `from` and `to` strings. Anything else is a failure (`InvalidResponse`) and writes no snapshot: a wrong
  figure on the status page is worse than an old one with its time.
- **The window: 30 days**, `UPTIME_WINDOW`, a code constant like `RETENTION_LOCK_TIMEOUT`: the approved
  prototype shows "Uptime 30 d". The pull sends `to` = now (UTC, to the second) and `from` = `to` − 30 days;
  the endpoint accepts up to 90 days. The payload keeps the `from` and `to` UptimeRobot echoes, so the page can
  state the window from the row.
- **Failure handling.** One request, no retry within a run; a timeout, connection error, non-2xx status or bad
  body is caught, no snapshot is written (so the last one stays by construction), one `snapshot_failed` row is
  written and the command exits 1, as retention does, so `systemctl --failed` and journald show the unit
  failed. Level `warning`, not `error`: LLD "3. Logs" keeps `error` for bugs, and a pull fails mostly for
  reasons outside the code (UptimeRobot down, a 429, a revoked key). A 429's `Retry-After` is ignored: the next
  run is 15 minutes away. No alert: LLD "6.10 Alerts" has no kind for it, and the status page shows the
  snapshot's time, so a stale figure is visible. If the database is down, neither row can be written: the exit
  code and the stderr line in journald remain.
- **A key without a monitor id is a failed pull, not a skip** (`error: ConfigError`, no call): a key set by
  the owner means the pull is wanted, so a half configuration must show up in `log_events` and the unit's
  status instead of passing silently.
- **Sources run on their own.** `data/snapshots.py` holds a tuple of sources, each a function that returns the
  rows to add, `None` when its key is missing, or raises; the command runs each, writes its rows or its failure
  row, and prints one line. F03 adds the LangSmith source to the tuple with its own key and kinds; a failure of
  one source never stops the other.
- **Writes through the ORM.** `ExternalSnapshot.objects.create` and `LogEvent.objects.create`: one insert each,
  no delete rules involved, and `taken_at` and `at` come from their database defaults (`db_default=Now()`), so
  the time is the database clock's, the same one the pages compare against.
- **No retention and no index for now.** HLD "7. Data" keeps external snapshots for the trend charts; at 96
  rows a day the table stays small, and F02-T07's "newest row of a source and kind" is cheap without an index.
  The task that adds a trend chart over them adds the index if a query needs it.
- **systemd units** (same shape as the retention units): `infra/systemd/zorzo-snapshots.service`,
  `Type=oneshot`, `Requires=` and `After=docker.service`, `WorkingDirectory=/opt/zorzo-api`, the
  `ExecStartPre` check that `COMPOSE_FILE` is set and exists, `ExecStart=/usr/bin/docker compose run --rm
  --no-deps -T dashboard python apps/dashboard/manage.py pull_snapshots`, `TimeoutStartSec=5min` (well inside
  the interval);
  `zorzo-snapshots.timer` with `OnCalendar=*-*-* *:00/15:00 UTC`, `Persistent=true` (a fresh point at boot
  after the VPS was off), `Unit=zorzo-snapshots.service`. A run still going when the timer fires again is not
  started twice (systemd doesn't restart an activating unit). Installing the units on the VPS stays out of
  scope (spec "Out of scope", production infrastructure), as for retention: the install commands go in a
  comment at the top of each unit.
- **`--no-deps`: a pull never starts another service** (owner's decision, 2026-12-01). F02-T01 splits the
  compose `dashboard` service into a one-shot `migrate` and a page-serving `dashboard`; without `--no-deps`,
  `compose run dashboard` would start the services it depends on, running the migrations every 15 minutes.
  Postgres is always up on the VPS, so the pull needs nothing started for it; if Postgres is down, the run
  fails to connect and exits non-zero, which journald shows. The retention unit gets the same `--no-deps` in
  F02-T01's implementation, not here, so the two tasks don't both edit it.
- **The key reaches the container from the env file.** `infra/compose.yaml`'s dashboard service gets
  `UPTIMEROBOT_API_KEY: ${UPTIMEROBOT_API_KEY:-}` and `UPTIMEROBOT_MONITOR_ID: ${UPTIMEROBOT_MONITOR_ID:-}`, and
  `infra/.env.example` lists both commented out, as it does for LangSmith; locally, without them, the pull
  skips. Accepted: once F02-T01 makes the dashboard service serve pages, the web process holds the read-only
  key too; it never uses or shows it.
- **Tests run the command as a subprocess** against a fresh migrated database, as `test_retention.py` does
  (spec "Testing decisions", seam 3), with `UPTIMEROBOT_ENDPOINT` pointing at the fake. The fake
  (`tests/fakes/uptimerobot.py`) is an httpx handler served by `tests/fakes/server.py` on `127.0.0.1`,
  registered with the fakes stopped after each test; it answers the v3 shapes from the OpenAPI document,
  records each request (path, query, `Authorization`), and has modes for each failure of AC2. No test calls the
  real API, and no `network` test is added: the API needs a real key, and a live check would spend the owner's
  rate limit.
- **The pull reads the site monitor's own uptime** (owner's decision, 2026-12-01):
  `GET /monitors/{id}/stats/uptime`, with the monitor's id in `UPTIMEROBOT_MONITOR_ID` (env file, not a
  secret), so the figure stays the site's even if the account holds other monitors. Discarded:
  `GET /monitors/uptime-stats?timeFrame=DAYS_30`, which needs no id but returns `overallUptime` across every
  monitor of the account, so another monitor's downtime would show as the site's.

## Files and interfaces

- `apps/dashboard/pyproject.toml`: `httpx>=0.28.1`; `uv.lock`: the `rag-dashboard` entry gains it (no version
  changes).
- `apps/dashboard/rag_dashboard/settings.py`: `UPTIMEROBOT_API_KEY: str | None` (empty or blank is `None`),
  `UPTIMEROBOT_MONITOR_ID: str | None`, `UPTIMEROBOT_ENDPOINT: str` (default
  `https://api.uptimerobot.com/v3`); `LOGGING["loggers"]` with `httpx` and `httpcore` at `WARNING`.
- `apps/dashboard/data/snapshots.py` (new): `SNAPSHOT_TIMEOUT`, `UPTIME_WINDOW`; `InvalidResponse`,
  `ConfigError`; `Row(source, kind, payload)`; `pull_uptimerobot(client: httpx.Client) -> list[Row] | None`
  (reads the settings, `None` without a key); `SOURCES: tuple[tuple[str, Puller], ...]`;
  `PullResult(source, added: int, skipped: bool, error: Exception | None)`; `run() -> list[PullResult]` (one
  `httpx.Client` per run, rows written per source); `record_failures(results) -> None`.
- `apps/dashboard/data/management/commands/pull_snapshots.py` (new): `Command(BaseCommand)`; runs the sources,
  prints one line each, records failures, raises `CommandError` on any.
- `infra/systemd/zorzo-snapshots.service`, `infra/systemd/zorzo-snapshots.timer` (new).
- `infra/compose.yaml`: the dashboard service's two `UPTIMEROBOT_*` variables. `infra/.env.example`: both,
  commented.
- `apps/dashboard/AGENTS.md`: the command's row in "Commands"; the tests row covers `tests/dashboard`.
- `tests/fakes/uptimerobot.py` (new): `FakeUptimeRobot` with `mode` (`ok`, `server_error`, `unauthorized`,
  `rate_limited`, `hang`, `garbage`, `no_uptime`, `out_of_range`), `requests: list[httpx.Request]`, `serve() ->
  str`.
- `tests/dashboard/test_snapshots.py` (new): the AC1 to AC3 cases.
- `tests/infra/test_systemd_units.py`: two tests for the snapshot units. `tests/infra/test_compose.py` (new):
  the key's source.

## Existing tests that change

None. The retention unit tests stay as they are; the new unit tests sit beside them.

## Data change

None.

## Updated documents

- `docs/lld.md`:
  - "1. Code structure", libraries: the snapshot pull's HTTP client (httpx) and the discarded options.
  - "4. Data", `external_snapshots`: one row per successful pull, the `uptimerobot`/`uptime` payload, no
    retention.
  - "7. Background processes", Snapshot pull row: the `pull_snapshots` command through `docker compose run`,
    the v3 endpoint, sources on their own, skipped without a key, and the failure row.
  - "9. Values and configuration": `SNAPSHOT_INTERVAL` on the quarter hour; new `SNAPSHOT_TIMEOUT` and
    `UPTIME_WINDOW`; `UPTIMEROBOT_API_KEY` is the read-only key and skips the pull when missing; new
    `UPTIMEROBOT_MONITOR_ID` and `UPTIMEROBOT_ENDPOINT`.
- `docs/features/02-transparency/tasks/03-snapshot-pull/task.md`: Status "in progress".

When the code lands, the Snapshot pull row's status becomes "existing" for the UptimeRobot part, with the
LangSmith part still planned (F03).
