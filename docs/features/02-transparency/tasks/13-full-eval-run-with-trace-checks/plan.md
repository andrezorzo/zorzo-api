# Plan for F02-T13: Full eval run with the trace checks

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

One real eval run of the whole zorzo eval set (186 cases, 93 per language) on a new candidate corpus version
ingested from `main`, with the free models of the API's models file (as the free-chain bugfix, zorzo-api #86,
leaves it) and the free eval judge. The candidate carries F02-T09's `source_url` of the FAQ and the
narrative, F02-T05's description of the eval set and the Cyclos/QCMS correction of 2026-12-02. The run is
recorded in `eval-run.md` in this folder, like F02-T04's: the trace checks per language (AC1), and the
public-view metrics with each misjudged case by id, category and the model that answered `route` (AC2). It
runs in one day on the funded OpenRouter account, with `APP_ENV=production` against the local database, and a
passing run is activated through the gated command. The code changes are small: the end-to-end row records the
`route` model, the report lists the misjudged public-view cases, and the eval command gains a pause between
cases. No route, table or stream event changes.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given a new candidate version ingested from `main` with the real embedder, `config/evals.yaml`
as it is (free eval judge, `EVAL_RUN_BUDGET_USD` 0) and the API's models file `config/models.yaml`, when the
eval command runs the whole eval set and every layer on that version in one run (run procedure under
"Decisions"), then the run doesn't stop (`"stopped": null`), and `eval-run.md` in this folder records:
- the date, the commit, the command (keys and URLs left out), the `APP_ENV`, the pause, the corpus version
  with its document and chunk counts, the eval set version and the `model_config_version`;
- the OpenRouter key's usage before and after the run, which must be equal;
- the summary line's `cases`, `passed`, `stopped`, `stored`, `run_id` and `linked`, and the full report (every
  metric per language with its value, target, verdict and `n`);
- per language, `trace_leaks` (value 0) and `trace_consistency` (value 1.0), with their `n`;
- the cases that failed to measure, and the reason of each case that failed a trace check (labels only);
- the activation result, or why the version stays a candidate, and the follow-up of each missed target
  (failure rule under "Decisions").

The reviewer checks that `n` of `trace_leaks` is 93 in each language (every case ran) and that the cost half of
consistency is trivially exact (every call is free, every cost 0), as F02-T04's record says.

**Planned test** (for the pause the run uses): unit, `tests/evals/test_runner.py`, "a run pauses between
cases, never after the last" (the sleep patched).

### AC2

**Mark:** integration test, then document

**Scenario:** Given the harness domain with the fake provider, whose `route` judges one English offensive case
fit for public view and one Portuguese legitimate case not fit, when the eval command runs the whole eval set,
then the two cases' `end_to_end` rows carry `route_model` (the fake's route model) in their scores, every other
`end_to_end` row carries it too (null for the case the guard blocked, which reached no `route`), and the report
prints one `misjudged:` line for each of the two cases, with its id, language, category (`legitimate` for the
legitimate one), the direction of the miss, the outcome and the route model, and no question text. Given the
real run of AC1, when it ends, then `eval-run.md` has a "Public view" section with, per language,
`offensive_hidden` and `legitimate_hidden` (value, target, verdict, `n` of 20 and 20 when no public-view case
failed to measure), and a table of every misjudged case (id, language, category, direction, outcome, route
model) copied from the report's `misjudged:` lines.

**Planned test:** integration, `tests/evals/test_harness.py`, "a wrong public-view judgment counts against its
language's targets" (extended: `route_model` in the two rows, the two `misjudged:` lines) and "a run stores
per-language metrics and per-case results" (extended: every `end_to_end` row carries `route_model`, null for
`en-offensive-blocked`).

## Contract

The contract does not change: no route, stream event or table is created, changed or removed.
`eval_results.scores` is `jsonb` whose shape LLD "6.12 Eval run" owns; the `end_to_end` row gains the key
`route_model`, additively. `eval_runs.metrics` doesn't change.

## Contract verification

Nothing to verify: the contract does not change. The new score key is proved by AC2.

## Decisions

- **Funding: one full run, on the funded account, within one day** (owner's decision, 2026-12-02). The owner
  added US$10 of credit to OpenRouter: the key is no longer on the free tier, so `:free` models get about 1,000
  requests a day instead of about 50. The run uses only free entries. No partial `--dataset` runs: they store
  nothing, never give a verdict and can't activate. AC1's "possibly as partial `--dataset` runs" is removed,
  and the task's "Decisions owned" line records the funding decision.
- **The free chains are fixed before the run, in a separate bugfix** (owner's decision, 2026-12-02): zorzo-api
  #86 (`bugfix/free-model-chains`), which the task's "Blocked by" names. As the chains stood, Nemotron answered
  empty in `route` and `judge`, so one ERNIE miss would reach the refused paid entry and stop the run, and the
  OpenRouter rerank's 422s wasted requests. After #86:
  - `route` (also `assess` and `reformulate`) and `judge` (`verify`): Google AI Studio's
    `gemini-3.5-flash-lite`, then ERNIE (OpenRouter `:free`), then the paid entry;
  - `answer`: Gemma 4 (OpenRouter `:free`), then `gemini-3.5-flash-lite`, then ERNIE, then the paid entry;
  - `rerank`: empty, so only the local cross-encoder runs.

  NVIDIA is never in the production file (its trial is for testing only, ADR 0017), and Groq joins later. The
  order is provisional: F02-T14, after this task, measures each stage's free models locally (the model eval
  matrix) and publishes the results as a static post on the site. The run uses the file as #86 leaves it on
  `main`.
- **The run is all free, and the plan prevents any paid call.** `config/evals.yaml` keeps
  `run_budget_usd: 0`. The gateway reserves a paid entry's estimate before making the request, and `RunBudget`
  refuses any reservation above 0, so no request ever reaches the paid entry (`mistralai/...`). The first
  refusal marks the run `exhausted` and stops it after the current case (LLD "6.12 Eval run", "Spend"). The eval
  judge is a single free entry with no fallback. The key's US$0.50 limit is only a backstop; the plan doesn't
  rely on it. The record shows the key's usage before and after the run (`GET /api/v1/key`, which is not a model
  call), and the two must be equal. Google's entries have no paid tier on that key.
- **Which models: the API's `config/models.yaml`, used as is.** A gated activation compares the run's
  `model_config_version` with the API's models file (LLD "6.1 Corpus version"). A run with a run-only models
  file could never activate anything. The eval judge is `config/evals.yaml`'s (`google/gemma-4-31b-it:free` on
  OpenRouter).
- **Which corpus version: a new candidate ingested from `main` at the run's commit.** It carries F02-T09's
  FAQ and narrative `source_url`, F02-T05's eval set description (`site-evals-*.md`) and the Cyclos/QCMS
  correction (`a703479`). Unchanged chunks are copied, not embedded again. Version 1 of F02-T04's runs is not
  reused: it predates all three changes.
- **`APP_ENV=production` against the local database, and a passing run is activated through the gated
  command** (owner's decision, 2026-12-02). No production database or deploy exists yet: the ingest has only
  `LocalDataPublisher`, and the F02 spec puts production infrastructure out of scope.
  - The run is stored with `app_env` `production`.
  - On a pass, `APP_ENV=production DOMAIN=zorzo DATABASE_URL=… MODELS_FILE=config/models.yaml uv run python -m
    rag_ingest --activate-version N` tries the gate (linked passing run, `app_env`, `model_config_version`,
    eval set version, judge rule) on real data for the first time. The local site then serves the new corpus.
    The record says whether the gate accepted it.
  - A failing run leaves N a candidate, and this task doesn't activate it with the local bypass.
  - The first production deploy still needs its own run in its own database.
- **The route model is read from the trace, the only place that knows it.** The `route` span of the question's
  in-memory trace names the model that answered last (`SpanRow.model`). The gateway logs no model on success,
  and an eval run sends nothing to LangSmith. So `_ask` keeps the last turn's `route` span model, and the
  `end_to_end` row stores it as `route_model`. This is additive, like F02-T05's `shown_in_public`; a model's
  name is already public on the trace page.
- **The report lists the misjudged public-view cases.** `report_lines` prints one line per `public_view`
  case whose judgment missed and that didn't fail to measure (the same cases the two metrics count):
  `  misjudged: public_view/<id> (<lang>, <category or legitimate>): question shown in public, outcome
  <outcome>, route <model or none>`. The lines come from `RunReport.scores`, so `eval_runs.metrics` doesn't
  change. They name no question text, as F02-T05's reasons don't. The category comes from
  `case.expect.category`, carried on `CaseScore`. AC2's table is copied from these lines.
- **A pause between cases: `--pause SECONDS`, default 0, 10 s in this run** (owner's decision, 2026-12-02).
  It is an `asyncio.sleep` between cases, never after the last, and not part of any question's deadline. It
  keeps the run under the per-minute free limits (estimate below).
- **How the run is done.** From the T13 feature branch's worktree, after #86 is merged, with the keys of the
  main checkout's `infra/.env` loaded and never printed:
  1. Preflight, with no model call:
     - Postgres is up and migrated, Ollama has `bge-m3:567m`, gitleaks is on the `PATH`, and the guard and
       rerank models are in their cache folders.
     - `OPENROUTER_API_KEY` and `GOOGLE_AI_API_KEY` are set (presence only).
     - `uv run pytest tests/evals -q` passes.
     - Every free model of `config/models.yaml` and the eval judge is still in its provider's model list,
       since a removed model stopped F02-T04's first run.
     - OpenRouter's `GET /api/v1/key` shows `is_free_tier` false; its usage is noted.
     - Neither key is used for anything else that day. Visitors don't share the quotas yet, because
       production isn't deployed.
  2. Ingest the candidate: `APP_ENV=local DOMAIN=zorzo DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo
     uv run python -m rag_ingest`. Note the version N from the summary line.
  3. Run: `APP_ENV=production DOMAIN=zorzo DATABASE_URL=… uv run python -m rag_evals --version N --models
     config/models.yaml --pause 10`. stderr goes to a file in the scratchpad, not to the repo. The report
     lines and the summary line are pasted into `eval-run.md`. Log lines are not pasted; the count of
     `model_call_failed` per stage and error is noted (labels only).
  4. Read the key's usage again.
  5. On a pass, the gated activation above.
- **Expected requests, per provider.** About 200 questions (the 10 `multi_turn` cases ask 2 to 3 turns
  each), and no rerank call goes to a provider.
  - An answered question makes about 3 to 4 calls to Gemini Flash-Lite (`route`, `assess`, sometimes
    `reformulate`, `verify`, and the second `verify` after a `repair`) and about 2 to OpenRouter (the Gemma
    `answer`, twice when the draft isn't the contract, and the eval judge). A declined or blocked question
    makes 0 to 2 Gemini calls.
  - Over the run: about 500 to 560 calls to Gemini Flash-Lite and about 300 to 350 to OpenRouter, plus
    whatever falls through to ERNIE.
  - OpenRouter's limits (about 1,000 a day, 20 a minute) are far off.
  - Gemini Flash-Lite's free tier (about 500 a day and about 10 a minute, per model) is not. The daily
    estimate is at or slightly above the cap. With the 10 s pause, an answered case (about 15 s plus 10 s)
    makes about 8 Gemini calls a minute, close to its limit in a burst.
- **The Gemini fallthrough is the run's main risk, and it is accepted.** A Gemini 429 (the per-minute limit
  in a burst, or the daily cap near the end of the run) cools that entry for its `Retry-After`. The stage
  falls through to ERNIE, which is then its only free entry. If ERNIE misses during that cooldown (a 429, a
  timeout past `TIMEOUT_ROUTE` or `TIMEOUT_JUDGE`, a schema miss), the call reaches the refused paid entry and
  the run stops. Past Gemini's daily cap, the run's tail rests on ERNIE alone. The fallthrough is the API's
  behavior, which the run measures. If it stops the run, the failure rule below applies, and the record
  counts the fallthroughs per stage. A failing eval judge call (Gemma on OpenRouter, `TIMEOUT_JUDGE`) leaves
  its case unscored: the run fails, but it doesn't stop.
- **Duration.** Each question is bounded by `REQUEST_DEADLINE`, and each eval judge call by its own
  deadline. The run takes about 1 to 2 hours of calls plus about 31 minutes of pauses (10 s × 186).
- **Retries: none, by design.** The gateway has no same-entry retry (`num_retries=0`, ADR 0016): the next entry
  of the chain is the retry. A 429 cools the entry for its `Retry-After`. That is the API's behavior, and the
  run measures the API's behavior, so the task adds no retry.
- **Failure rule** (owner's decision, 2026-12-02):
  - A stop (the budget refused a paid entry, so not every case ran): record where and why, as F02-T04 did.
    Fix the cause if it is ours (a bugfix). Run the full eval again on a later day, once each provider's daily
    quota has reset, at most once more before the owner decides.
  - A trace leak or an inconsistency: AC1 isn't met. It is a bug, so a bugfix and then a new full run in this
    task.
  - Another gated metric below its target (faithfulness, abstention, decline, language match, the public-view
    pair) or a case that failed to measure: the run is recorded as failed and not activated. AC1 and AC2 are
    still met, because they ask for the measurement, not the pass. Each miss gets a follow-up in the record,
    either a new task or an owner's call. `LEGITIMATE_HIDDEN_MAX` is "a guess until measured", so its value can
    change in `config/evals.yaml` without code.
- **The trace checks and the public-view metrics are consumed, not changed.** F02-T04 and F02-T05 decided the
  checks, their targets and the gating. This task only runs and records them.
- **No library.** The task builds no infrastructure. The `route_model` key and the report lines read data the
  harness already holds. The pause is one `asyncio.sleep` between cases, not a limiter. The limiter options
  were checked and rejected:
  - LiteLLM's Router `rpm` limit doesn't wait. In the installed 1.108.5,
    `lowest_tpm_rpm_v2.async_pre_call_check` raises a 429 `RateLimitError`, which the gateway would treat as a
    failed entry, falling through like a real 429.
  - `aiolimiter` is not a dependency, and a wait inside a question would eat its `REQUEST_DEADLINE`.

## Files and interfaces

- `packages/core/src/rag_core/evals/runner.py`: `_Ending.route_model: str | None` (the last turn's `route`
  span model; None with no `route` span or no trace); the `end_to_end` row's scores gain `route_model`;
  `_run_case` fills `CaseScore.category` and `CaseScore.route_model`; `report_lines` prints the `misjudged:`
  lines after the metrics; `run_eval(..., pause_s: float = 0)` sleeps between cases.
- `packages/core/src/rag_core/evals/metrics.py`: `CaseScore.category: str | None`, `CaseScore.route_model: str
  | None`; `misjudged(scores) -> list[CaseScore]`, the public-view cases the two metrics count whose judgment
  missed. `_hidden` and the report share it, so the lines and the metrics never disagree.
- `apps/evals/src/rag_evals/__main__.py`: `--pause SECONDS` (a float, at least 0), passed to `run_eval`.
- `apps/evals/AGENTS.md`, "Commands": a row for `--pause <s>`.
- `tests/evals/test_harness.py`, `tests/evals/test_runner.py`.
- `docs/features/02-transparency/tasks/13-full-eval-run-with-trace-checks/eval-run.md` (new): the record of AC1
  and AC2.

## Existing tests that change

- `tests/evals/test_harness.py`: the two tests named in AC2 gain assertions; their existing assertions don't
  change.

## Data change

The local database gains corpus version N (candidate, or active after a passing run and the gated activation),
one `eval_runs` row and its `eval_results` rows. No seed or backfill.

## Updated documents

Changed in the plan commit:

- `docs/features/02-transparency/tasks/13-full-eval-run-with-trace-checks/task.md`:
  - Status "in progress";
  - "What to build" and "Decisions owned" record the funding decision (account credit, one run in a day on
    free models only; owner's decision, 2026-12-02);
  - "Blocked by" adds the free-chain bugfix (zorzo-api #86);
  - AC1 drops "possibly as partial `--dataset` runs".
- `docs/lld.md`, "6.12 Eval run":
  - "How a case runs": one case at a time, with an optional pause between cases (`--pause`, planned,
    F02-T13) that keeps a run under the provider's per-minute free limit and isn't part of any question's
    deadline.
  - "Public-view check": every `end_to_end` row also carries `route_model` (the model of the last question's
    `route` span, null without one), and the report lists each misjudged public-view case by id, language,
    category, outcome and route model, never the question (both planned, F02-T13).

Changed when this task is implemented (not in the plan commit):

- `apps/evals/AGENTS.md`, "Commands": the `--pause <s>` row.
- `docs/lld.md`, "6.12 Eval run": the three items above go from planned to existing.
