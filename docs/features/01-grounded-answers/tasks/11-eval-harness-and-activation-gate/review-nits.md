# Review nits left for later

Findings the F01-T11 reviews rated as nits (or as test-strength issues), left out of the PR on purpose:
none of them changes behaviour today. A later cleanup task picks them up.

## Wiring and settings

- `apps/evals/src/rag_evals/__main__.py` `_wiring` and `apps/api/src/rag_api/ask.py` `_agent_context`: the
  `AgentContext` field list is written in two places. A core builder that both apps call would keep a new
  field from being missed in one of them.
- `packages/core/src/rag_core/adapters/run_budget.py`: the log-only `LogEventLog`, `LogAlertStore` and
  `LogDefenseLog` live next to `RunBudget` instead of next to their Postgres twins (`event_log.py`,
  `alerts.py`, `defense_log.py`).
- `apps/evals/src/rag_evals/__main__.py`: a second canary generator (`secrets.token_urlsafe`) next to the API's
  `CANARY_PATTERN`; a shared `new_canary()` helper in core would keep one format.
- `apps/ingest/src/rag_ingest/settings.py` and `apps/evals/src/rag_evals/settings.py`: `evals_file` is declared
  twice, and the ingest loads the whole `EvalConfig` for one float (`judge_agreement_min`).
- `apps/ingest/src/rag_ingest/__main__.py`: the gated-activation condition (`app_env != "local"` and an
  activation flag) is computed in `main` and implied again by `go_live`; pass the gate from one place.
- `apps/evals/src/rag_evals/__main__.py`: the classifier and the language detector are warmed even for
  `--layer retrieval`, which uses neither.

## Runner and metrics

- `packages/core/src/rag_core/evals/runner.py` `_ask`: the `sink, started` assignment before the loop is dead
  (the loop always runs at least once).
- `packages/core/src/rag_core/evals/runner.py` `_Generation.unscored`: derived from `faithfulness is None`;
  compute it where it is read.
- `packages/core/src/rag_core/evals/runner.py` `report_lines`: the nested `cross_lingual` branch; flatten the
  metrics into `(label, metric)` pairs first.
- `packages/core/src/rag_core/evals/runner.py` `_retrieval`: the retrieval layer embeds the question again
  (one extra embedding per case); share the end-to-end run's vector.
- `packages/core/src/rag_core/evals/runner.py` `LeakCheck`: lines are taken from the template text, so a line
  holding a `$slot` never matches an answer word for word; render the templates' fixed parts, or drop the
  slotted lines on purpose.
- `packages/core/src/rag_core/evals/runner.py` `_run_case`: only the last turn of a `multi_turn` case is
  measured; an `error` or a leak in an earlier turn goes unseen.
- `packages/core/src/rag_core/evals/runner.py` `run_eval`: a budget first refused on the last case still marks
  the run `stopped`, so a run that measured every case is not stored.
- `packages/core/src/rag_core/evals/datasets.py`: the eval set's version hashes the dataset files but not
  `evals/prompts/faithfulness.md`, and the judge rule of activation compares only `judge_model`; a changed
  judge prompt changes the ruler unseen.

## Tests

- `packages/core/src/rag_core/adapters/eval_store.py` `link`: no direct test that it refuses a failing run, a
  run of another version or an active version; the harness tests reach it only through a passing run.

## From review round 2

- `apps/dashboard/data/migrations/0006_eval_harness.py`: edited in place before merge (adds `app_env`); a local database that applied the earlier 0006 lacks the column. Recreate local databases.
- `infra/compose.yaml` / `apps/ingest/AGENTS.md`: a production ingest must get the same `MODELS_FILE` as the API, or the live `model_config_version` differs and every activation is refused (fails closed). Say so in the ingest `AGENTS.md`.
- `packages/core/src/rag_core/adapters/pgvector_store.py` (newer-run rule): any later stored run overrides the linked one, including a later passing run that did not link; safe because the gate refuses, but worth a direct test.
