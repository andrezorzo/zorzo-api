# Review nits: F03-T05

Nits found in review, recorded for a later cleanup task (AGENTS.md, "Review findings").

## Implementation (2026-12-07)

- `tests/infra/test_compose.py` `test_a_models_file_set_for_compose_reaches_all_three`: now covers four services
  (`evals` added); rename it to say every models service.
- `infra/compose.yaml` `ingest` (pre-existing): its comment says `docker compose run --rm ingest --activate`, but the
  service has `command:` and no `entrypoint:`, so the extra arguments replace the command. Give it
  `entrypoint: ["python", "-m", "rag_ingest"]`, as the `evals` service now has.

## Simplify (2026-12-07)

- `packages/core/src/rag_core/evals/metrics.py` `NIGHTLY_COVERAGE`: a second encoding of which cases feed each gated
  metric, next to `aggregate`'s own filters; a test that builds scores from zorzo's subset and asserts `aggregate`
  measures every gated metric would catch the two drifting apart.
- `tests/evals/test_harness.py` nightly tests: each ingests the fixture corpus into its own database; ingest once
  per session into a template database and clone it per test (`CREATE DATABASE … TEMPLATE`), as
  `create_migrated_database()` does for the migrated template.
- `packages/core/src/rag_core/evals/datasets.py` `load_nightly` and `runner.py` `nightly_alert` (kept where the frozen
  plan names them): the coverage check needs a function-local import of `NIGHTLY_COVERAGE` (metrics imports
  datasets), and the runner depends on `Alerts`. A `rag_core/evals/nightly.py` holding the coverage check and
  `nightly_alert` would remove both.

## Code review high, round 1 (2026-12-07)

- `apps/evals/src/rag_evals/__main__.py`: an exception in the alert path after the run is stored (`missed()`
  KeyError, `build_alerter`, `alerter.close()`) skips the report and the JSON summary; print them before the alert
  step, or wrap `nightly_alert` and `close` in their own try.
- `packages/core/src/rag_core/adapters/pgvector_store.py` `newer_run`: counts nightly rows as a newer run of the
  version ("only full runs are stored" no longer holds); add `AND n.run_kind = 'pre_release'` before any
  re-activation path exists.
- `apps/dashboard/pages/templates/pages/eval_live.html`: "detected" compares with the literal `"is-fail"`, not
  `FAIL_CLASS`; pass a per-cell flag or the constant.
- `packages/core/src/rag_core/evals/datasets.py` `load_nightly`: a non-string entry (`- {id: …}`) raises TypeError
  (unhashable) instead of DomainError; check each id is a `str`.
- PEP 8 order: `NIGHTLY_COVERAGE` (metrics.py) sits after `_only`/`_public`, and `NightlySubset` (datasets.py) after
  `load_eval_set`; move them to the constants after the imports.
- `infra/systemd/zorzo-nightly-eval.service` timeout comment: 26 cases, not 24 (about 29 min with the pause, so
  90 min is about three times).
