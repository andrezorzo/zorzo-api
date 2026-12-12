# Review nits (F03-T06)

Findings recorded for a later cleanup task, not fixed here (AGENTS.md, "Review findings").

## Simplify (2026-12-05)

- `apps/dashboard/data/models.py`, `ExternalSnapshot`: no index for the newest-row read that `/dash/` and `/dash/evals` run each render (about 70k rows a year). Suggested fix: `Index(fields=["source", "kind", "-taken_at", "-id"])`, in a migration (high tier).
  **Status (F02-T18):** fix in F02-T31 (owner, 2026-12-09), before the F05 deploy.
  **Status (F02-T31):** fixed in migration `0014_growing_table_indexes` (`external_snapshots_newest` on `source, kind, -taken_at, -id`).
- `apps/dashboard/pages/evals.py` `_langsmith` and `pages/status.py` `_uptime`: the same newest-snapshot query and window-in-days rule twice (`DAY` vs `DAY_S`). Suggested fix: shared `latest_snapshot(source, kind)` and `window_days(payload)`.
  **Status (F02-T23):** fixed.
- `apps/dashboard/pages/evals.py`: `LANGSMITH`, `PROJECT_STATS_KIND` repeat `data/snapshots.py`'s constants, as `status.py` repeats `UPTIMEROBOT`. Suggested fix: import them in both pages.
  **Status (F02-T23):** fixed.
- The "valid run count" rule is written in `snapshots._project_stats` and in `evals._langsmith`. Suggested fix: one shared check.
  **Status (F02-T23):** fixed.
- `eval_langsmith.html` formats `taken_at` with `|date:"Y-m-d H:i"`, while the uptime's time goes through `views._clock`. Suggested fix: one formatter, if the difference isn't wanted.
  **Status (F02-T24):** sent to F02-T32.
  **Status (F02-T32):** dropped: both read as UTC times; taste
- `tests/dashboard/test_evals_page.py` `seed_stats` mirrors `test_status_panel.py` `seed_uptime`. Suggested fix: one conftest helper `(source, kind, payload, taken_at)`.
  **Status (F02-T20):** fixed in F02-T20 (`seed_snapshot` in `tests/dashboard/conftest.py`)
- `tests/dashboard/test_snapshots.py` `LANGSMITH_FAILURES`: 19 rows of 6-tuples, mostly the same defaults. Suggested fix: split transport/lookup cases from a stats-only `id -> overrides` table.
  **Status (F02-T20):** fixed in F02-T20 (the transport and lookup cases in `LANGSMITH_FAILURES`, the stats replies in `INVALID_STATS`, one shared assertion)
- `ProjectNotFound(InvalidResponse)` inherits the message "invalid answer (HTTP 200)" for a valid but empty lookup (the message is never logged). Suggested fix: a base error with its own reason if more such cases come.
  **Status (F02-T23):** kept: no other such case has come.
- Skipped, plan-fixed: the project id is looked up on every pull (two calls, LLD "Snapshot pull").
  **Status (F02-T19):** obsolete: a finding its review skipped as plan-fixed; it asks for no fix.

## Code review high (2026-12-05)

- `apps/dashboard/pages/evals.py` `_langsmith`: an unreadable newest row (bad window or count, only possible by hand) shows "No LangSmith figures were pulled yet." even when older valid rows exist. Suggested fix: fall back to the newest readable row, or another sentence.
  **Status (F02-T32):** accepted risk (residual-risk.md)
- `apps/dashboard/pages/evals.py`: `RUNS_MIN` repeats `data/snapshots.py`'s (see the constants nit above). Suggested fix: import it, or one shared count check.
  **Status (F02-T23):** fixed.
- `apps/dashboard/AGENTS.md`, `pull_snapshots` row: still says the pull is skipped without `UPTIMEROBOT_API_KEY`; each source is skipped without its own key, and a LangSmith key without `LANGSMITH_PROJECT` fails. High tier (AGENTS.md): for the owner.
  **Status:** fixed in bugfix/langsmith-review-calls: each source is skipped without its own key, and a LangSmith key without `LANGSMITH_PROJECT` fails that source.
- Plan-fixed, for the owner: the pull rejects a reply with `run_count` above 0 and a null latency or error rate (all the window's root runs still pending), though the page already shows such figures as no data.
  **Status:** fixed in bugfix/langsmith-review-calls (owner, 2026-12-05): a null latency or error rate is valid with any run count; a missing key stays invalid; LLD `external_snapshots` and "7. Background processes" updated.
  **Status (F02-T18):** dropped: already fixed (see the status above).
- Reverted in review: an `end_time` bound on the stats request, which the real API wasn't checked against and the plan's request body doesn't hold; `to` is taken just before the call.
  **Status (F02-T19):** obsolete: it records a change reverted in review, and the owner closed the same question in the next item.
- Plan-fixed, for the owner: the stored `to` is the pull's clock, while the stats query has no end bound (the plan's body), so runs arriving within the call's milliseconds may count. Suggested fix: an `end_time` bound once a real call confirms LangSmith's meaning for it, in the LLD and a new plan.
  **Status:** closed, no change (owner, 2026-12-05): no `end_time` bound; the LLD "7. Background processes" snapshot pull row now says the stored `to` is the pull's time and the stats query has only a start bound (bugfix/langsmith-review-calls).
  **Status (F02-T18):** dropped: already decided (see the status above).
- `tests/dashboard/test_snapshots.py`, good pull: `"to": payload["to"]` compares `to` with itself in the dict assertion (the explicit checks below cover it). Suggested fix: leave `to` out of the dict comparison.
  **Status (F02-T20):** fixed in F02-T20
- Pre-existing, for the owner: the API accepts `LANGSMITH_API_KEY` without `LANGSMITH_PROJECT` and traces to LangSmith's `default` project, so the one-project-per-environment rule isn't enforced there (only the pull fails). Suggested fix: the API refuses to start, or logs an error, on a key without a project.
  **Status:** fixed in bugfix/langsmith-review-calls (owner, 2026-12-05): the API refuses to start with a key and no project, in any environment; LLD "Environment variables" updated.
  **Status (F02-T18):** dropped: already fixed (see the status above).
- `docs/lld.md`, `LANGSMITH_PROJECT` row: `zorzo-dev-br-production` is set by the VPS's env file, outside the repo; nothing in the repo carries it but the LLD and the example's comment. Suggested fix: point to the deploy step that writes the VPS env file, once it exists.
  **Status (F02-T19):** fixed: the row points to the Deploy row of "7. Background processes", where the VPS env file is planned.
- `infra/.env.example`, `LANGSMITH_PROJECT` line: the VPS note is a trailing comment on the value line; loaders that don't strip inline comments (`docker run --env-file`, systemd `EnvironmentFile=`) would read it into the value. Compose v2 and `set -a; . infra/.env` strip it. Suggested fix: move the note to the comment lines above.
  **Status:** fixed in bugfix/langsmith-review-calls: the VPS note is in the comment lines above.
- Pre-existing: the example leaves `LANGSMITH_PROJECT` commented with the key, so uncommenting only the key still traces to `default` (see the API enforcement nit above). Suggested fix: leave the project line uncommented, harmless without a key.
  **Status:** obsolete after bugfix/langsmith-review-calls: uncommenting only the key now stops the API at startup instead of tracing to `default`; the example says so.

## Code review high, bugfix/langsmith-review-calls (2026-12-05)

- `apps/dashboard/data/snapshots.py`, `_project_stats`: a reply with `run_count` 0 that omits the latency or error-rate keys is now refused (before, `.get` read them as null). The real zero-run reply sends explicit nulls (`langsmith-reply.md`), so nothing breaks today. Suggested fix: a `run_count` 0 plus missing-key case in `LANGSMITH_FAILURES`, if the owner wants it pinned.
  **Status (F02-T23):** kept: the owner hasn't asked to pin it.
- `tests/dashboard/test_snapshots.py`, `test_pending_runs_store_their_figures_as_null`: no case nulls all three figures with runs above 0 (the simplify dropped it as overlapping the zero-run test). Suggested fix: add the all-null case back.
  **Status (F02-T20):** fixed in F02-T20
- `docs/lld.md` and the docstrings state that LangSmith answers null figures with runs when they are pending; `langsmith-reply.md` never saw a reply with runs. Suggested fix: word it as expected, to confirm at the first production traces.
  **Status (F02-T19):** fixed: the LLD `external_snapshots` row and the `_project_stats` docstring say it is expected, to confirm at the first production traces.
- `apps/dashboard/AGENTS.md`, `pull_snapshots` row, and `infra/.env.example`: restate the LLD's per-source key rule and the project names. Suggested fix: point to LLD "7. Background processes" and "Environment variables".
  **Status (F02-T28):** fixed in zorzo-api #207: both point to LLD "7. Background processes" and "9. Values and configuration", "Environment variables".
- Pre-existing: `tests/conftest.py` `api_settings` reads LangSmith settings from the ambient environment; with `infra/.env` sourced, API tests trace to the real project, or fail on a key without a project. Suggested fix: default `langsmith_api_key` and `langsmith_project` to None in `api_settings`.
  **Status (F02-T18):** fix in F02-T21: pin the `langsmith_*` settings in `api_settings`. Fixed in zorzo-api #<n>. (F02-T21)
- `docs/lld.md`, "LangSmith figures": one rewritten line runs to 129 characters in a paragraph wrapped near 110. Suggested fix: rewrap.
  **Status (F02-T19):** fixed: the line is rewrapped.
