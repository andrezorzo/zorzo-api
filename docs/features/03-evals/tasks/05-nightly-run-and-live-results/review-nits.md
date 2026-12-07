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
