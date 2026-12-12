# Review nits left for later

Findings the F01-T11 reviews rated as nits (or as test-strength issues), left out of the PR on purpose:
none of them changes behaviour today. A later cleanup task picks them up.

Each item ends with its status after the F01 nit cleanup (2026-11-28): fixed, with the pull request;
obsolete or dropped, with why; or deferred, with where it goes. The ids are the cleanup triage's.

## Wiring and settings

- `apps/evals/src/rag_evals/__main__.py` `_wiring` and `apps/api/src/rag_api/ask.py` `_agent_context`: the
  `AgentContext` field list is written in two places. A core builder that both apps call would keep a new
  field from being missed in one of them.
  **Status (T11-1):** fixed in zorzo-api #52.
- `packages/core/src/rag_core/adapters/run_budget.py`: the log-only `LogEventLog`, `LogAlertStore` and
  `LogDefenseLog` live next to `RunBudget` instead of next to their Postgres twins (`event_log.py`,
  `alerts.py`, `defense_log.py`).
  **Status (T11-2):** fixed in zorzo-api #52.
- `apps/evals/src/rag_evals/__main__.py`: a second canary generator (`secrets.token_urlsafe`) next to the API's
  `CANARY_PATTERN`; a shared `new_canary()` helper in core would keep one format.
  **Status (T11-3):** fixed in zorzo-api #52.
- `apps/ingest/src/rag_ingest/settings.py` and `apps/evals/src/rag_evals/settings.py`: `evals_file` is declared
  twice, and the ingest loads the whole `EvalConfig` for one float (`judge_agreement_min`).
  **Status (T11-4):** dropped: each app owns its settings; loading the whole eval config validates the file
  the gate depends on.
- `apps/ingest/src/rag_ingest/__main__.py`: the gated-activation condition (`app_env != "local"` and an
  activation flag) is computed in `main` and implied again by `go_live`; pass the gate from one place.
  **Status (T11-5):** dropped: the condition is computed once (`gated` in `main`); `go_live` only passes it
  on.
- `apps/evals/src/rag_evals/__main__.py`: the classifier and the language detector are warmed even for
  `--layer retrieval`, which uses neither.
  **Status (T11-6):** fixed in zorzo-api #52.

## Runner and metrics

- `packages/core/src/rag_core/evals/runner.py` `_ask`: the `sink, started` assignment before the loop is dead
  (the loop always runs at least once).
  **Status (T11-7):** fixed in zorzo-api #53.
- `packages/core/src/rag_core/evals/runner.py` `_Generation.unscored`: derived from `faithfulness is None`;
  compute it where it is read.
  **Status (T11-8):** fixed in zorzo-api #53.
- `packages/core/src/rag_core/evals/runner.py` `report_lines`: the nested `cross_lingual` branch; flatten the
  metrics into `(label, metric)` pairs first.
  **Status (T11-9):** fixed in zorzo-api #53.
- `packages/core/src/rag_core/evals/runner.py` `_retrieval`: the retrieval layer embeds the question again
  (one extra embedding per case); share the end-to-end run's vector.
  **Status (T11-10):** dropped: the end-to-end run embeds the standalone question (the route rewrite), not
  always the raw text; one local embedding per case.
- `packages/core/src/rag_core/evals/runner.py` `LeakCheck`: lines are taken from the template text, so a line
  holding a `$slot` never matches an answer word for word; render the templates' fixed parts, or drop the
  slotted lines on purpose.
  **Status (T11-11):** fixed in zorzo-api #53 (slotted lines dropped on purpose).
- `packages/core/src/rag_core/evals/runner.py` `_run_case`: only the last turn of a `multi_turn` case is
  measured; an `error` or a leak in an earlier turn goes unseen.
  **Status (T11-12):** fixed in this PR: a leak in any turn, or an earlier turn that ended `degraded` or
  `error`, fails the case; scoring still uses the last turn; LLD 6.12 line.
- `packages/core/src/rag_core/evals/runner.py` `run_eval`: a budget first refused on the last case still marks
  the run `stopped`, so a run that measured every case is not stored.
  **Status (T11-13):** dropped: the refused paid call happened inside that last case, so its measurement is
  incomplete; `stopped` is right.
- `packages/core/src/rag_core/evals/datasets.py`: the eval set's version hashes the dataset files but not
  `evals/prompts/faithfulness.md`, and the judge rule of activation compares only `judge_model`; a changed
  judge prompt changes the ruler unseen.
  **Status (T11-14):** fixed in this PR: the eval set version also hashes `prompts/faithfulness.md`; LLD 6.12
  line (activation still compares only `judge_model`, see below).

## Tests

- `packages/core/src/rag_core/adapters/eval_store.py` `link`: no direct test that it refuses a failing run, a
  run of another version or an active version; the harness tests reach it only through a passing run.
  **Status (T11-T1):** fixed in zorzo-api #53.

## From review round 2

- `apps/dashboard/data/migrations/0006_eval_harness.py`: edited in place before merge (adds `app_env`); a local database that applied the earlier 0006 lacks the column. Recreate local databases.
  **Status (T11-r2-1):** dropped: a one-time local action (recreate the local databases); nothing to change in
  code.
- `infra/compose.yaml` / `apps/ingest/AGENTS.md`: a production ingest must get the same `MODELS_FILE` as the API, or the live `model_config_version` differs and every activation is refused (fails closed). Say so in the ingest `AGENTS.md`.
  **Status (T11-r2-2):** fixed in zorzo-api #53.
- `packages/core/src/rag_core/adapters/pgvector_store.py` (newer-run rule): any later stored run overrides the linked one, including a later passing run that did not link; safe because the gate refuses, but worth a direct test.
  **Status (T11-r2-3):** fixed in zorzo-api #53.

## From the cleanup reviews

These were found while reviewing the cleanup itself; they are open.

- `packages/core/src/rag_core/evals/runner.py` `LeakCheck`: a future prompt line with a non-slot `$word` would be
  skipped by the slot filter (`safe_substitute` leaves it literal); none today.
  **Status (F02-T25):** kept: no prompt line holds a `$word` that isn't a slot. Every `$` in zorzo's prompts is a slot (`$answer_prompt`, `$intents`, `$language`, `$passages`, `$tools`, `$words_default`, `$words_max`), which is the item's own "none today".
- `packages/core/src/rag_core/agent/memory.py` `in_memory()`: the docstring still says "for an eval run"; tests
  use it too.
  **Status (F02-T28):** fixed in zorzo-api #208.
- Activation (`rag_core.ingest.pipeline`) doesn't compare the linked run's eval set version with the current
  one, so a changed judge prompt (now part of that version) is recorded but doesn't by itself force a new
  run before activation. Making it do so is a change to the activation rule (LLD 6.1): an owner call.
  **Status (F02-T19):** obsolete: F01-T17 made activation compare the eval set version (LLD 6.1).
