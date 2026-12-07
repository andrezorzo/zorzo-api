# LangSmith's stats reply (F03-T06)

The plan asks for one real call before the fake is final, to record the reply's field names and units
("Decisions", "Before the code is merged, one real call checks the reply's shape"). The calls were made by the
main session on 2026-12-04 with the owner's key, on LangSmith's free plan. No value below identifies a project.

## Project lookup

`GET /sessions?name=<project>&limit=1`, header `x-api-key`:

- 200 with an empty list for the configured project. No trace has reached it yet, and LangSmith creates a
  project at its first trace.
- So, until the API sends a trace, the pull's LangSmith source fails as "project not found"
  (`ProjectNotFound`, HTTP 200), logged, with nothing written.

## Run stats

`POST /runs/stats` with `{session: [<id>], is_root: true, start_time: <ISO UTC>}`, on another project of the
account:

- 200, a JSON object whose keys include:
  - `run_count` (int);
  - `latency_p50`, `latency_p99`;
  - `first_token_p50`, `first_token_p99`;
  - `error_rate`;
  - `total_tokens`, `prompt_tokens`, `completion_tokens`;
  - `total_cost` (float);
  - `streaming_rate`;
  - `cost_p50`, `cost_p99`;
  - `run_facets`, `feedback_stats`;
  - token and cost detail objects.
- With `run_count` 0, the latencies and `error_rate` were null.

The pull reads only `run_count`, `latency_p50`, `latency_p99` and `error_rate`.

## Not observed

No project of the account had runs in the last 14 days, so the type of a latency when runs exist was not seen:

- The code expects a number of seconds; the SDK's `TracerSessionResult` types these fields as `timedelta`.
- A different type (a string, an object) fails the pull as `InvalidResponse`, logged, keeping the last snapshot.
- To be checked at the first production traces.

## Rate limit

Rapid repeated `/runs/stats` calls answered 429. One call per `SNAPSHOT_INTERVAL` is far below that.
