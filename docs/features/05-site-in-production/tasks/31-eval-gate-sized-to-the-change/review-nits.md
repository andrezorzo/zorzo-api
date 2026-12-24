# Review nits (F05-T31)

Recorded for a later cleanup task; none changes behavior.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/evals/sweep.py` (`sweep`) | Each swept case embeds its question twice, once per version. | A `retrieval.search` variant that takes a precomputed embedding, so both versions share one. |
| `packages/core/src/rag_core/ingest/pipeline.py` (`activate`, `ShortRunFacts`) | `ShortRunFacts` mirrors `choose_scope`'s inputs, `activation_refusal` raises `ValueError` when a short run comes without them, and `read_baseline` reads the active linked run that `activate` already read. | A scope helper that reads the candidate's side and calls `choose_scope`, used by both the eval command and `activate`; let `read_baseline` take the active run already read. |
| `apps/evals/src/rag_evals/__main__.py` (`_scope`, `_main`) | `_scope` returns `(scope, active)`, and `_main` tests `active is not None` only to narrow its type: a short scope always has a baseline. | Carry the baseline's version on `Scope` and drop the tuple. |
| `packages/core/src/rag_core/evals/scope.py` (`Scope`) | `cases` and `case_keys` hold the same selection twice, `total` is derivable, and a full scope fills every field positionally. | Derive `cases` from `case_keys`, give the full-run fields defaults so `forced_full` is `Scope("full", (FORCED,))`. |
| `apps/evals/src/rag_evals/wiring.py`, `packages/core/src/rag_core/evals/config.py` (`budget`) | The weekly run is `run_kind` `nightly` (plan-fixed), so `EvalConfig.budget` takes `whole_set` to undo the kind, and `RunConfig` carries `nightly`, `base_set` and `weekly`. | Pick the budget in `RunConfig.budget()` alone, on whether the run asks the nightly subset, and drop `whole_set`. |
| `packages/core/src/rag_core/evals/nightly.py` (`RUN_NAMES`) | The alert kind is chosen in `__main__` and mapped back to a run name through a dict. | Derive the name next to the kind, or pass both. |
| `packages/core/src/rag_core/adapters/pgvector_store.py` (`run_cases`) | Builds `<dataset>/<id>` by hand; `case_key` owns that format. | Use `rag_core.evals.metrics.case_key`, if the adapter may import it, or name the format in one shared place. |
| `packages/core/src/rag_core/evals/scope.py` (`_digest`) | The canonical-JSON SHA-256 recipe is also in `models_config.config_version`. | A shared `canonical_digest(value, chars)`. |
| `apps/dashboard/pages/evals.py` (`_run_header`) | A short run's header counts its asked cases with one more query per render. | Store the asked count in the run's `metrics.scope` at save time and read it from the row. |
| `tests/evals/test_scope.py`, `tests/evals/test_short_run.py`, `tests/evals/conftest.py` | About ten sites build `<dataset>/<id>` by hand. | Use `case_key`, keeping one literal as the format's contract check. |
| `tests/evals/test_nightly.py` (`test_the_alert_goes_out_when_the_short_run_cant_be_read`) | It proves the alert goes out, but not that `short_run_unread` logs the error's type only. | Raise with a marker in the message, capture the log, and assert the marker and any traceback are absent. |
| `apps/evals/src/rag_evals/wiring.py` (`rerank_warmup_failed`) | Pre-existing: logs the full traceback of a local level's warm-up failure; `retrieval.rerank` now logs the type only. | Log `error=type(exc).__name__` there too. |
