# AGENTS.md — apps/evals

One-shot job: runs the core eval harness on a corpus version (LLD "6.12 Eval run"). It holds no rules of its
own: the eval set, the metrics, the eval judge, the pass rule and the writes live in `rag_core.evals`. The flow
is `rag_ingest` (candidate) → `rag_evals --version N` (stores the run, links it when it passes) →
`rag_ingest --activate-version N` (the gate of LLD "6.1 Corpus version", then publishing).

## Commands

Run from the repository root, with Postgres up and migrated, and the version ingested (`apps/ingest/AGENTS.md`).

| What | Command |
| --- | --- |
| Run the eval set on a version (local profile: Ollama for every stage; the default `config/evals.yaml` judge is a paid OpenRouter model that `config/models.local.yaml` lacks, so add `EVALS_FILE=<local judge config>`) | `APP_ENV=local DOMAIN=zorzo DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo uv run python -m rag_evals --version <N>` |
| Sizing (LLD "6.12 Eval run", "Short run"; F05-T31): `--version N` compares the candidate with the active version and its linked run's fingerprints, and makes a short run (`short`: the nightly subset as base set, the cases expecting a changed or new document, the changed cases, then a retrieval sweep on both versions) when at most `short_run_max_documents` documents changed or are new, none was removed, and the models config, eval judge, ruler and embedding model are unchanged; otherwise the full run, its reasons on the report's `scope:` line. The summary's `scope` holds the choice | add `--full` to always make the full run (refused with `--dataset`, `--layer`, `--case`, `--repeat` and the stage options) |
| Only some datasets (repeatable), or one layer; prints the report, stores nothing | add `--dataset golden`, `--layer retrieval` |
| A targeted run (LLD "6.12 Eval run", "Targeted run"): only the named cases, each run R times in a row, in the eval set's order; prints, per case, its runs, its language match (matches, misses, not measured) and its outcomes, then `verdict: targeted run, not stored`; stores nothing and never counts as a pre-release run. `--dataset`, `--nightly` and the stage options are refused with `--case`, and `--repeat` without it; an id not in its dataset or a case named twice refuses it before the database or any model call | add `--case <dataset>/<id>` (repeatable) and `--repeat <R>` (at least 1, default 1); `--layer`, `--models` and `--pause` apply |
| Another models config (a paid mirror of the same models) | add `--models <file>` |
| A pause between cases (never after the last, outside every question's deadline), to stay under a provider's per-minute free limit | add `--pause <s>` (seconds, at least 0; default 0) |
| Another eval config (a local eval judge, other targets) | `EVALS_FILE=<file>` |
| The nightly run (LLD "6.12 Eval run", "Nightly run"): the domain's nightly subset (`evals/nightly.yaml`) on the active version with the API's models file, stored as a `nightly` run, never linked; opens or closes `eval_regression`. `--version`, `--models`, `--dataset`, `--layer` and the stage options (`--stage`, `--candidate`, `--results`) are refused with it. On the VPS, `infra/systemd/zorzo-nightly-eval.timer` runs it (installed only at deploy time), under the deploy lock | `APP_ENV=local DOMAIN=zorzo DATABASE_URL=… uv run python -m rag_evals --nightly [--pause <s>]`, or `docker compose -f infra/compose.yaml run --rm evals --nightly` |
| The weekly full run (LLD "6.12 Eval run", "Weekly full run"; F05-T31): the whole eval set on the active version, stored as a `nightly` run, never linked, reserving against `run_budget_usd`; opens or closes `eval_regression_full` only. On the VPS, `infra/systemd/zorzo-weekly-eval.timer` runs it on Sundays, under the deploy lock | add `--full` to `--nightly` |
| Probe one entry for one stage (`route`, `answer`, `judge`): the probe's eval cases with the stage pinned to the entry alone, plus, through the graph's own steps, every call of the stage's schema they didn't reach, in each language; one line per call, a verdict, stores nothing | `uv run python -m rag_evals.probe --version <N> --stage <stage> --entry <provider>/<model>`, plus `--repeat <n>` (default 1; 3 for `openrouter/openrouter/free`) or `--models <file>` |
| Stage-candidate run (F02-T14): the probe, then only the stage's datasets with the candidate alone in its stage (no paid entry), the other stages on the models file's chains; writes the results file, stores nothing | add `--stage <stage> --candidate <provider>/<model> --results <file>` (all three; no `--dataset` or `--layer`; `--pause` and `--models` apply) |
| The eval judge's agreement check (LLD "6.12 Eval run", "Judge agreement"): the eval config's judge over the domain's judge sample (`evals/judge_sample.yaml`, labeled by the owner), one call per item, reserved against `run_budget_usd`; writes nothing (`DATABASE_URL` must be set, never opened). Another judge is checked through `EVALS_FILE`. Its result is written to the judge's `agreement` in `config/evals.yaml` | `set -a; . infra/.env; set +a; APP_ENV=local DOMAIN=zorzo DATABASE_URL=… MODELS_FILE=config/models.yaml uv run python -m rag_evals.agreement` (the judge's provider comes from the models file) |
| Tests of this app | `uv run pytest tests/evals -q` |

The command prints the report (each metric per language, its target and verdict) on stderr, then one line
`{"summary": {...}}` (run_kind, `pre_release`, `short` or `nightly`; scope; version, eval set, cases, partial, passed,
stopped, metrics, judge, `paid_first`, the order the run used, `spent_usd`, its settled paid spend, agent and
eval judge, then stored, run_id, linked; a targeted run adds `targeted`, one object per case with `case`, `lang`,
`runs`, `language_match`, `language_missed`, `language_unmeasured` and `outcomes`). Its `metrics` carry,
besides each language's metrics, `failed_to_measure` (the cases left unmeasured after the retries), `retried`
(one object per case a retry ran again, with `case` and `retries`) and `unmeasured_allowed` (how many cases may
stay unmeasured with the run still passing, `EVAL_UNMEASURED_MAX` of its cases rounded down; null in a run that
gives no verdict), as `eval_runs.metrics` stores them (LLD "6.12 Eval run", "Retry" and "Pass"). With `paid_first` in the eval config (`EVAL_PAID_FIRST`) and a budget
above 0, a pre-release, partial or nightly run calls each stage's paid entry first, then the free ones in the
chain's order; a stage-candidate run and the probe keep the chain's order. It exits 0 on a passing run, or a partial run that finished, and 1 on a failing run, a run its budget
stopped, an expected source missing from the version (before any model call) or any other failure.

The probe prints a line per call to the entry (call, language, `valid` or `FAIL <kind>`, tokens, seconds) and
`probe: passed`, `probe: FAILED: <reasons>` (`<call> never answered valid in <lang>`, or `<n> of <m> calls
failed ...` naming each) or `probe: stopped: <reason>` (the run's budget ran out; it asks nothing more) on
stderr, then one line `{"probe": {...}}`; it exits 0 when the probe passed by the rule of `docs/lld.md`
section 3 "Configuration" (production chains), and 1 otherwise. Both commands check the expected sources of the
probe cases' datasets (and a stage-candidate run's stage's) before any model call. A stage-candidate run prints
the probe's lines, then the report and summary as above; it exits 0 when it finished (no verdict) and 1
when the probe failed (the results file then holds the probe's calls and no metrics), its budget stopped it
(no results file; the summary line has `stopped`) or anything else failed. The candidate must be a free entry of
the models config the run loads (a round's candidates come in a round file, `--models <file>`); the probe's
entry must be an entry of it, free or paid (a paid one is probed as paid, with its price, under
`run_budget_usd`). Either takes that entry's params, and its provider's key must be set.

The agreement check prints a line per item on stderr (id, language, judgment, `matched <m>/<n>` or
`FAIL <reason>`, never the item's text), the agreement per judgment and per language with `n`, the overall
agreement and `agreement: passed`, `agreement: FAILED (<value> < <min>)`, `agreement: FAILED (<k> items
failed: <ids>)` or `agreement: stopped: <reason>` (the budget); then one line `{"agreement": {...}}` (judge,
sample, overall, n, by_judgment, by_language, min, passed, spent_usd, failed). It exits 0 when every item was
judged and the overall agreement is at least `judge_agreement_min`, and 1 otherwise. It refuses to start, before
any model call, on a sample with a null label, not `labeled_by_owner`, a repeated id, an unknown judgment or
field, an empty list, an undeclared language or a judgment missing in a language; and, as the eval command, on
the judge's provider without its key or, in production, an NVIDIA provider.

## Costs

- `config/evals.yaml` spends real money: `paid_first` is on, so a run calls each stage's paid entry first (the
  free entries answer only its failures), up to `run_budget_usd` (0.50; about US$0.08-0.10 a full run), and the
  eval judge is the paid model `config/evals.yaml` names, with its decision in that file's header (the
  configured judge provider's key, here `OPENROUTER_API_KEY`, required in any environment, by the eval command
  and the agreement check: without it they refuse to start); the owner's decisions are in that file. With this
  config and the production models file, the run's paid spend comes from the production OpenRouter key's credit. A run with the production
  models file (`APP_ENV=production`, or `--models config/models.yaml`) still uses the free quotas shared with
  visitors when a paid entry fails or its budget runs out (OpenRouter's: about 50 requests a day without account credit, about 1,000 only after it; Google AI
  Studio's free tier), so it needs the owner's go-ahead (`AGENTS.md`, "Secrets, costs and
  dependencies"); keys come from `infra/.env`, never printed. Only a run with `APP_ENV=production` can
  activate a version in production.
- A short run (F05-T31) spends against `run_budget_usd` like a full run, for fewer cases; its retrieval
  sweep calls the embedder and the reranker only, never the agent's other stages nor the eval judge. The
  weekly full run (`--nightly --full`) also reserves against `run_budget_usd` (about US$0.28-0.38 a run once
  F05-T33's paid reranker is on).
- A nightly run spends against `nightly_run_budget_usd` (US$0.05, about US$0.01 a night with the paid entries
  first) instead of `run_budget_usd`: by hand it needs the owner's go-ahead like any run with the production
  models file; with the local profile and a local eval judge (`EVALS_FILE`) it spends nothing. In production it refuses to
  start without `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`; locally its alert is a log line.
- The probe and the stage-candidate runs of F02-T14's round use the production keys and the free quotas
  shared with visitors; the owner approved the round's runs once (2026-12-03). A stage-candidate run's stage
  never calls a paid entry (a probe of a paid entry spends up to `run_budget_usd`); the other stages may spend
  up to `run_budget_usd` per run on theirs, and its judged cases call the eval judge, so with the paid eval
  judge a stage-candidate run is never free: it spends from `run_budget_usd`. The probe never calls the eval
  judge. Any other run with production keys needs his go-ahead.
- A targeted run reserves against `run_budget_usd` and calls the paid entries first, like any partial run: about
  US$0.001 and 20 s a run with the production models file, the paid eval judge and `--pause 10` (from
  pre-release run 11), so five runs of four cases cost a few cents; with the production keys it needs the owner's
  go-ahead, like any run.
- A pre-release, short or nightly run runs again each case that failed to measure and didn't leak, up to
  `EVAL_RETRY_ROUNDS` (2) times, waiting `retry_wait_s` (60 s) before the first round and twice that before the
  second (LLD "6.12 Eval run", "Retry"): up to about 3 minutes more, plus each retried case's time, and about
  US$0.001 a retried case with the paid entries first, reserved against the run's budget. A partial, targeted or
  stage-candidate run retries nothing.
- With the paid eval judge, a run whose budget is 0 refuses to start (LLD "6.12 Eval run", "Spend").
- A run makes no call to a paid model with the local profile and an eval config whose judge is a local Ollama
  model (`EVALS_FILE`); `--layer retrieval` on the local profile calls only the embedder, the local reranker
  and the eval judge for context relevancy (the paid judge with `config/evals.yaml`).
- The agreement check calls the eval judge once per sample item (32 for zorzo's, well under US$0.01 with the
  paid judge, reserved against `run_budget_usd`): with the production key it needs the owner's go-ahead.
- Tests use the fake provider server and the fake embedder, reranker and classifier: no real call.

## Practices

- The datasets live in the domain package (`domains/<name>/src/domain_<name>/evals/`); a case's expected
  sources are `doc_key`s of the version evaluated.
- An eval run never writes `public_traces`, `questions_log`, `answer_cache`, `defense_events`, `log_events`,
  `budget_daily`, `alert_states`, `gateway_states` or the conversation checkpoints. The one exception: the
  nightly run writes the `eval_regression` row of `alert_states`, and the weekly full run its
  `eval_regression_full` row (LLD "6.10 Alerts").

## Full verification

Same as the repository: see `apps/api/AGENTS.md`, section "Full verification".
