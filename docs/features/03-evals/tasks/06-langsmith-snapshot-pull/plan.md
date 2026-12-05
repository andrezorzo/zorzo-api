# Plan for F03-T06: LangSmith snapshot pull

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The snapshot pull command gains a LangSmith source. Each run it reads the project's root runs over the last `LANGSMITH_STATS_WINDOW` and stores four figures as one `external_snapshots` row: traces, median and p99 latency, and error rate. `/dash/evals` shows the newest of those rows in a short "Traced in LangSmith" section at the end, with the time the figures were taken. It says that every answer is also traced in LangSmith and gives the figures.

The pull runs on its own, as UptimeRobot's does:
- it is skipped without the key;
- a failure is logged and keeps the last snapshot;
- UptimeRobot's pull is unaffected either way.

## Criteria

### AC1

**Mark:** integration test

**Scenario:** A fake LangSmith server answers the project lookup and the run stats, and a fake UptimeRobot server answers too. When the operator runs `manage.py pull_snapshots`:

- **Good pull:**
  - a new `external_snapshots` row has source `langsmith`, kind `project_stats`, and the payload `{runs, latency_p50_s, latency_p99_s, error_rate, from, to}` with the fake's figures and the window as UTC `Z` times;
  - the request carries the key in `x-api-key`, asks for root runs only and starts at `to − LANGSMITH_STATS_WINDOW`;
  - UptimeRobot's row is added as before.
- **Failed pull:** the fake answers 500, or a body that isn't the expected figures (a negative count, an error rate above 1, missing fields), or the project isn't found. Then:
  - no LangSmith row is written, so the last one stays;
  - one `log_events` row is written: `snapshot_failed`, `source` `langsmith`, the error's class and the HTTP status, never a body or a message;
  - UptimeRobot's row is still added;
  - the command exits with an error.
- **Missing configuration:**
  - without `LANGSMITH_API_KEY`, LangSmith gets no call, the command prints "langsmith: skipped (no key)", and UptimeRobot is pulled;
  - with the key but no `LANGSMITH_PROJECT`, the LangSmith source fails as a configuration error, with no call.

**Planned test:** integration, `tests/dashboard/test_snapshots.py`:
- "a good LangSmith pull adds its project stats";
- "a failed LangSmith pull is logged and keeps the last snapshot" (parametrized by failure);
- "without the LangSmith key no call is made";
- "a key without a project fails the LangSmith source";
- "one source's failure doesn't stop the other".

### AC2

**Mark:** HTTP test, plus document

**Scenario:** Two LangSmith snapshots are stored, an older and a newer one. When the visitor opens `/dash/evals`, then:
- the "Traced in LangSmith" section shows the newest snapshot's figures:
  - traces as a count;
  - median and p99 latency in seconds;
  - error rate as a share;
  - the window in days, from the payload;
  - its `taken_at` (UTC).
- `lang=pt` shows the Portuguese text.
- With zero traces, the latency and error rate show as "no data", never 0.
- With no LangSmith snapshot, the section says that no LangSmith figures were pulled yet, and the rest of the page is unchanged.
- The section shows also with no active version.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "the LangSmith section shows the newest snapshot with its time" and "without a LangSmith snapshot the section says so".

**Document:** the reviewer finds the LLD and HLD lines listed under "Updated documents" matching this plan, in this plan commit.

## Contract

### external_snapshots · dashboard · altered (no migration)

| Item | Before | After |
| --- | --- | --- |
| Rows | `uptimerobot` / `uptime` | Also `langsmith` / `project_stats`, payload `{runs: int ≥ 0, latency_p50_s: number ≥ 0 or null, latency_p99_s: number ≥ 0 or null, error_rate: number 0–1 or null, from, to}`; the nulls only with `runs` 0 |

The `source` CHECK already allows `langsmith`, and `kind` has no constraint.

### log_events · dashboard · altered (no migration)

| Item | Before | After |
| --- | --- | --- |
| `snapshot_failed` fields | `source` `uptimerobot` | Also `source` `langsmith`; `code` is always null for it, since LangSmith has no error code like UptimeRobot's |

### Environment · dashboard · altered

| Variable | Before | After |
| --- | --- | --- |
| `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT` | Read by the API only (the dashboard service doesn't get them in `infra/compose.yaml`) | Also the dashboard's, for the pull |
| `LANGSMITH_ENDPOINT` | API only | Also the dashboard's; unset is `https://api.smith.langchain.com`; the tests point it at a fake |

### GET /dash/evals · altered

| Item | Before | After |
| --- | --- | --- |
| Success response | Results, trend, failures, flipped results, datasets | Also the "Traced in LangSmith" section, last |

## Contract verification

- `external_snapshots` LangSmith row and its payload: AC1 (good pull).
- `snapshot_failed` row with `source` `langsmith`: AC1 (failed pull).
- The dashboard's LangSmith variables (key, project, endpoint): AC1 (no key, no project, the fake endpoint).
- `GET /dash/evals` with the section, empty and filled: AC2.

## Decisions

- **The owner's choice (2026-12-04):** pull the project stats and show them on `/dash/evals`, as proof that LangSmith runs in production. The alternatives were:
  - not building the pull, since the figures repeat `/dash/`'s and no PRD story asks for them;
  - building it without a page.
- **Library verdict for the client:**
  - **langsmith SDK 0.14.17 (in the lock through the core): not used by the dashboard.**
    - Read in the installed code: `Client.request_with_retries` retries on its own, against the pull's rule that the next run is the retry.
    - `get_run_stats` resolves project names in a `ThreadPoolExecutor`, and returns the stats as a raw `dict`, so it validates nothing for us.
    - It would also be a new dependency of `apps/dashboard`, which never imports the core (ADR 0015).
  - **httpx: kept.** LLD section 1, "Snapshot pull HTTP client", already chose it for this command. The source makes two calls:
    - `GET {LANGSMITH_ENDPOINT}/sessions?name=<project>&limit=1`, for the project id (an empty list is "project not found");
    - `POST {LANGSMITH_ENDPOINT}/runs/stats` with `{session: [id], is_root: true, start_time}`.

    Both use the `x-api-key` header, as the SDK sends it, and the existing client: `SNAPSHOT_TIMEOUT`, no redirects, no retries.
- **Root runs only:** one root run is one question's trace (the LangSmith sink builds one run tree per request, LLD "TraceSink"), so `runs` reads as questions traced.
- **`LANGSMITH_STATS_WINDOW` = 14 days (owner's decision, 2026-12-04):** LangSmith keeps traces for 14 days on its free plan (HLD "7. Data", "Full traces"), so a longer window would count runs that are gone. `UPTIME_WINDOW`'s 30 days was the alternative.
- **The reply is validated, as UptimeRobot's is:**
  - a count that isn't a non-negative integer;
  - a latency that isn't a non-negative number (null allowed only with zero runs);
  - an error rate outside 0–1;
  - a non-JSON body.

  Any of these raises `InvalidResponse`, so nothing is written and the last snapshot stays. The fields are read as `run_count`, `latency_p50`, `latency_p99` and `error_rate`.
- **Before the code is merged, one real call checks the reply's shape.** The SDK's code doesn't pin `/runs/stats`'s reply (it returns the JSON as is). Before AC1's fake is final, the implementation makes one call to LangSmith with the owner's key, which is free on the free plan, and records the field names and units in the task folder (`langsmith-reply.md`) with no values that identify the project. The key must be in `infra/.env` first.
- **No experiment results (owner's decision, 2026-12-04):** the spec says "project stats and experiment results", but the eval harness sends nothing to LangSmith (eval runs are stored in Postgres, LLD "6.12 Eval run"), so there is no experiment to pull. The LLD and HLD lines that said "experiment results" are narrowed to the project stats. Sending eval runs to LangSmith as experiments would be new harness behaviour, outside this task.
- **The section, last on the page:**
  - one sentence: every answer is also traced in LangSmith, LangChain's observability tool, and these are its figures for the window;
  - the four figures, with the time they were taken;
  - with no snapshot: "No LangSmith figures were pulled yet.";
  - no staleness rule: like the uptime, the time is shown, and the reader judges it (HLD "6.5 Dashboard data").

  It names no project and links nowhere, since the LangSmith project is private.
- **Page tests seed rows with SQL**, as F03-T01–T03's. **Pull tests use a fake LangSmith server**, as UptimeRobot's (`tests/fakes/`).
- **The implementation PR is high tier:** it adds the three variables to the dashboard service in `infra/compose.yaml` (environment wiring). The owner reads that diff and authorizes the PR by name.

## Files and interfaces

- `apps/dashboard/data/snapshots.py`:
  - `pull_langsmith(client) -> list[Row] | None` and its validation;
  - `LANGSMITH`, `PROJECT_STATS_KIND` and `LANGSMITH_STATS_WINDOW` constants;
  - `SOURCES` gains it, after UptimeRobot;
  - `ConfigError` for a key without a project.
- `apps/dashboard/rag_dashboard/settings.py`: `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, `LANGSMITH_ENDPOINT`.
- `apps/dashboard/pages/evals.py`: `_langsmith()`, which returns the newest snapshot's figures or None, and the context key `langsmith`.
- `apps/dashboard/pages/templates/pages/evals.html`, and a new `eval_langsmith.html` include.
- `apps/dashboard/pages/static/pages/styles.css`, if the figures need more than the existing panel styles.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`.
- `infra/compose.yaml`: the dashboard service gains `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT` and `LANGSMITH_ENDPOINT`.
- `infra/.env.example`: the comment on the LangSmith lines names the pull too.
- `tests/fakes/langsmith.py`: answers `GET /sessions` and `POST /runs/stats`, next to the ingest endpoint it already fakes.
- `tests/dashboard/test_snapshots.py` and `tests/dashboard/test_evals_page.py`.

## Existing tests that change

- `tests/dashboard/test_snapshots.py`: the tests that count the command's output lines, or assert that no call was made, now see two sources. Their LangSmith key is unset, so LangSmith is skipped and UptimeRobot's behaviour is asserted as before.

## Data change

None.

## Updated documents

- `docs/lld.md`, header: date. `docs/hld.md`, header: date.
- `docs/lld.md`, section 1, row "Snapshot pull HTTP client": the langsmith SDK discarded for the pull, with the reasons above.
- `docs/lld.md`, "4. Data", row `external_snapshots`: the `langsmith` / `project_stats` row and its payload (planned, F03-T06), replacing "LangSmith kinds come with F03".
- `docs/lld.md`, "7. Background processes", row "Snapshot pull":
  - LangSmith's two calls, root runs over `LANGSMITH_STATS_WINDOW`, project stats only;
  - the failure row's `code` null for LangSmith;
  - a key without a project fails the source.
- `docs/lld.md`, "8. Client", "Dashboard pages":
  - the `/dash/evals` row: the LangSmith section;
  - a new "LangSmith figures" bullet: newest snapshot, the four figures, "no data" with zero runs, the empty sentence (planned, F03-T06).
- `docs/lld.md`, "9. Values and configuration": `LANGSMITH_STATS_WINDOW` = 14 days, in code (`data/snapshots.py`).
- `docs/lld.md`, environment variables: `LANGSMITH_ENDPOINT` also the dashboard's; the `LANGSMITH_API_KEY` / `LANGSMITH_PROJECT` line says the dashboard's pull reads them too.
- `docs/hld.md`, "6.5 Dashboard data", and the integrations row "LangSmith": project stats only ("experiment results" removed); the diagram labels "stats pull every 15 min (REST)" stay.
