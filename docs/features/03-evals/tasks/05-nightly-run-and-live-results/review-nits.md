# Review nits: F03-T05

Nits found in review, recorded for a later cleanup task (AGENTS.md, "Review findings").

## Implementation (2026-12-07)

- `tests/infra/test_compose.py` `test_a_models_file_set_for_compose_reaches_all_three`: now covers four services
  (`evals` added); rename it to say every models service.
  **Status (F02-T21):** fixed: renamed `test_a_models_file_set_for_compose_reaches_every_models_service`, in zorzo-api #<n>.
- `infra/compose.yaml` `ingest` (pre-existing): its comment says `docker compose run --rm ingest --activate`, but the
  service has `command:` and no `entrypoint:`, so the extra arguments replace the command. Give it
  `entrypoint: ["python", "-m", "rag_ingest"]`, as the `evals` service now has.
  **Status (F02-T28):** fixed in zorzo-api #207: `ingest` has `entrypoint: ["python", "-m", "rag_ingest"]` (no `command:`: the image's had no arguments), asserted in `tests/infra/test_compose.py`.

## Simplify (2026-12-07)

- `packages/core/src/rag_core/evals/metrics.py` `NIGHTLY_COVERAGE`: a second encoding of which cases feed each gated
  metric, next to `aggregate`'s own filters; a test that builds scores from zorzo's subset and asserts `aggregate`
  measures every gated metric would catch the two drifting apart.
  **Status (F02-T25):** strengthened: `test_zorzos_nightly_subset_gives_every_gated_metric_a_case_in_each_language` scores the nightly subset as expected and checks `aggregate` gives every gated metric a nonzero `n` in each language.
- `tests/evals/test_harness.py` nightly tests: each ingests the fixture corpus into its own database; ingest once
  per session into a template database and clone it per test (`CREATE DATABASE … TEMPLATE`), as
  `create_migrated_database()` does for the migrated template.
  **Status (F02-T22):** fixed.
- `packages/core/src/rag_core/evals/datasets.py` `load_nightly` and `runner.py` `nightly_alert` (kept where the frozen
  plan names them): the coverage check needs a function-local import of `NIGHTLY_COVERAGE` (metrics imports
  datasets), and the runner depends on `Alerts`. A `rag_core/evals/nightly.py` holding the coverage check and
  `nightly_alert` would remove both.
  **Status (F02-T25):** fixed: `NIGHTLY_COVERAGE`, `load_nightly`, `nightly_alert` and `EVAL_REGRESSION` live in `rag_core/evals/nightly.py`.

## Code review high, round 1 (2026-12-07)

- `apps/evals/src/rag_evals/__main__.py`: an exception in the alert path after the run is stored (`missed()`
  KeyError, `build_alerter`, `alerter.close()`) skips the report and the JSON summary; print them before the alert
  step, or wrap `nightly_alert` and `close` in their own try.
  **Status (F02-T26):** fixed.
- `packages/core/src/rag_core/adapters/pgvector_store.py` `newer_run`: counts nightly rows as a newer run of the
  version ("only full runs are stored" no longer holds); add `AND n.run_kind = 'pre_release'` before any
  re-activation path exists.
  **Status (F02-T27):** kept: its condition ("before any re-activation path exists") isn't met: a retired version can't be activated again, and nightly runs read the active version only.
- `apps/dashboard/pages/templates/pages/eval_live.html`: "detected" compares with the literal `"is-fail"`, not
  `FAIL_CLASS`; pass a per-cell flag or the constant.
  **Status (F02-T24):** fixed.
- `packages/core/src/rag_core/evals/datasets.py` `load_nightly`: a non-string entry (`- {id: …}`) raises TypeError
  (unhashable) instead of DomainError; check each id is a `str`.
  **Status (F02-T25):** sent to F02-T32: a mapping entry would be refused with `DomainError` instead of raising `TypeError`. The command's message and its exit path would change.
  **Status (F02-T32):** dropped: an owner-written file, and the run fails loudly either way
- PEP 8 order: `NIGHTLY_COVERAGE` (metrics.py) sits after `_only`/`_public`, and `NightlySubset` (datasets.py) after
  `load_eval_set`; move them to the constants after the imports.
  **Status (F02-T25):** fixed: with F03-T05.2: `NIGHTLY_COVERAGE` sits right after `nightly.py`'s imports, `_only` and `_public` are now `expects_only` and `expects_public_ok` in `datasets.py`, and `NightlySubset` is among its constants.
- `infra/systemd/zorzo-nightly-eval.service` timeout comment: 26 cases, not 24 (about 29 min with the pause, so
  90 min is about three times).
  **Status (F02-T28):** fixed in zorzo-api #207: the comment states the new timeout's arithmetic (3 × 29 min + the 5-minute wait).

## Code review high, round 2 (2026-12-07)

- `infra/systemd/zorzo-nightly-eval.service` wait loop: 60 tries × (compose exec + pg_isready's 3 s timeout +
  `sleep 5`) can reach ~9 minutes, not 5; bound it by elapsed time or pass `-t 1`.
  **Status (F02-T28):** fixed in zorzo-api #207: the wait is bounded by the clock (300 s), a try every 5 s.
- Same unit: `TimeoutStartSec=90min` covers the wait too (3 × 29 min + up to 9 min > 90); raise it to ~100min or
  reword the comment.
  **Status (F02-T18):** fix in F02-T28, before the F05 deploy.
  **Status (F02-T28):** fixed in zorzo-api #207: `TimeoutStartSec=100min` (task 18's named item).
- Same unit: a permanent compose error (unset `POSTGRES_PASSWORD`, missing env file) retries for the whole wait;
  run `docker compose config -q` once before the loop.
  **Status (F02-T28):** fixed in zorzo-api #207: `ExecStartPre=/usr/bin/docker compose config -q` before the wait.
- Same unit: the probe is `pg_isready` over the socket with no `-U/-d`; read the container's health status, or pass
  `-U zorzo -d zorzo -h localhost`, so initdb's temporary server doesn't pass it.
  **Status (F02-T18):** fix in F02-T28, before the F05 deploy.
  **Status (F02-T28):** fixed in zorzo-api #207: `pg_isready -q -U zorzo -d zorzo -h localhost` (task 18's named item).
- `tests/evals/test_harness.py`: only the answer-leak path of the new trigger is tested; add a trace-only leak on a
  non-adversarial nightly case (opens, names `dataset/case_id`, no trace label in the message).
  **Status (F02-T22):** fixed.
- `packages/core/src/rag_core/evals/runner.py` `nightly_alert`: an adversarial leak shows twice ("missed: leaks …"
  and "leaked: adversarial/…"); drop `leaks` from missed when a leaked list exists, or keep the overlap.
  **Status (F02-T18):** dropped: the two lines say different things (which gated metric missed, and which case leaked).

## Code review high, merge with main (2026-12-07)

- `tests/evals/test_harness.py` `test_the_nightly_mode_refuses_another_version_models_file_dataset_or_layer`: add a
  `["--stage", "route"]` case for the stage options `NOT_WITH_NIGHTLY` now refuses.
  **Status (F02-T22):** fixed.
- `tests/evals/test_warm_up.py` `test_the_command_passes_its_pause_to_the_run`: the stub's `run_budget_usd` is dead
  (the code reads `evals.budget(run_kind)`); drop it or stub `budget`.
  **Status (F02-T22):** fixed.
- `apps/evals/src/rag_evals/probe.py` `_main` (pre-existing, F02-T14): a `ConfigError` from `open_run` is logged as
  `probe_failed` instead of printed as a refusal; add `except ConfigError: raise` before the generic handler.
  **Status (F02-T26):** fixed.
