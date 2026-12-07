# Review nits: F03-T05

Nits found in review, recorded for a later cleanup task (AGENTS.md, "Review findings").

## Implementation (2026-12-07)

- `tests/infra/test_compose.py` `test_a_models_file_set_for_compose_reaches_all_three`: now covers four services
  (`evals` added); rename it to say every models service.
- `infra/compose.yaml` `ingest` (pre-existing): its comment says `docker compose run --rm ingest --activate`, but the
  service has `command:` and no `entrypoint:`, so the extra arguments replace the command. Give it
  `entrypoint: ["python", "-m", "rag_ingest"]`, as the `evals` service now has.
