# AGENTS.md — apps/evals

One-shot job: runs the core eval harness on a corpus version (LLD "6.12 Eval run"). It holds no rules of its
own: the eval set, the metrics, the eval judge, the pass rule and the writes live in `rag_core.evals`. The flow
is `rag_ingest` (candidate) → `rag_evals --version N` (stores the run, links it when it passes) →
`rag_ingest --activate-version N` (the gate of LLD "6.1 Corpus version", then publishing).

## Commands

Run from the repository root, with Postgres up and migrated, and the version ingested (`apps/ingest/AGENTS.md`).

| What | Command |
| --- | --- |
| Run the eval set on a version (local profile: Ollama for every stage) | `APP_ENV=local DOMAIN=zorzo DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo uv run python -m rag_evals --version <N>` |
| Only some datasets (repeatable), or one layer; prints the report, stores nothing | add `--dataset golden`, `--layer retrieval` |
| Another models config (a paid mirror of the same models) | add `--models <file>` |
| A pause between cases (never after the last, outside every question's deadline), to stay under a provider's per-minute free limit | add `--pause <s>` (seconds, at least 0; default 0) |
| Another eval config (a local eval judge, other targets) | `EVALS_FILE=<file>` |
| The nightly run (LLD "6.12 Eval run", "Nightly run"): the domain's nightly subset (`evals/nightly.yaml`) on the active version with the API's models file, stored as a `nightly` run, never linked; opens or closes `eval_regression`. `--version`, `--models`, `--dataset`, `--layer` and the stage options (`--stage`, `--candidate`, `--results`) are refused with it. On the VPS, `infra/systemd/zorzo-nightly-eval.timer` runs it (installed only at deploy time) | `APP_ENV=local DOMAIN=zorzo DATABASE_URL=… uv run python -m rag_evals --nightly [--pause <s>]`, or `docker compose -f infra/compose.yaml run --rm evals --nightly` |
| Probe one entry for one stage (`route`, `answer`, `judge`): the probe's eval cases with the stage pinned to the entry alone, plus, through the graph's own steps, every call of the stage's schema they didn't reach, in each language; one line per call, a verdict, stores nothing | `uv run python -m rag_evals.probe --version <N> --stage <stage> --entry <provider>/<model>`, plus `--repeat <n>` (default 1; 3 for `openrouter/openrouter/free`) or `--models <file>` |
| Stage-candidate run (F02-T14): the probe, then only the stage's datasets with the candidate alone in its stage (no paid entry), the other stages on the models file's chains; writes the results file, stores nothing | add `--stage <stage> --candidate <provider>/<model> --results <file>` (all three; no `--dataset` or `--layer`; `--pause` and `--models` apply) |
| Tests of this app | `uv run pytest tests/evals -q` |

The command prints the report (each metric per language, its target and verdict) on stderr, then one line
`{"summary": {...}}` (run_kind, `pre_release` or `nightly`; version, eval set, cases, partial, passed,
stopped, metrics, judge, stored, run_id, linked). It exits 0 on a passing run, or a partial run that finished, and 1 on a failing run, a run its budget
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

## Costs

- `config/evals.yaml` can spend real money: `run_budget_usd` is 0.50, so the chains' paid entry covers the free
  entries' 429s up to that cap (owner's decision, 2026-12-02), and the eval judge is Groq's free Qwen
  (`GROQ_API_KEY`, required in any environment: without it the command refuses to start). The run's paid
  spend comes from the production OpenRouter key's credit. A run with the production
  models file (`APP_ENV=production`, or `--models config/models.yaml`) still uses the free quotas shared with
  visitors (OpenRouter's: about 50 requests a day without account credit, about 1,000 only after it; Google AI
  Studio's free tier), so it needs the owner's go-ahead (`AGENTS.md`, "Secrets, costs and
  dependencies"); keys come from `infra/.env`, never printed. Only a run with `APP_ENV=production` can
  activate a version in production.
- A nightly run spends against `nightly_run_budget_usd` (US$0.05) instead of `run_budget_usd`, on the free
  quotas visitors share: by hand it needs the owner's go-ahead like any run with the production models file;
  with the local profile and a local eval judge (`EVALS_FILE`) it spends nothing. In production it refuses to
  start without `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`; locally its alert is a log line.
- The probe and the stage-candidate runs of F02-T14's round use the production keys and the free quotas
  shared with visitors; the owner approved the round's runs once (2026-12-03). A stage-candidate run's stage never
  calls a paid entry (a probe of a paid entry spends up to `run_budget_usd`); the other stages may spend up to `run_budget_usd` per run on theirs. Any other run with
  production keys needs his go-ahead.
- A run makes no call to a paid model with the local profile and an eval config whose judge is a local Ollama
  model (`EVALS_FILE`), nor with `--layer retrieval` on the local profile (embedder and local reranker, plus
  the eval judge for context relevancy: Groq's free tier with `config/evals.yaml`).
- Tests use the fake provider server and the fake embedder, reranker and classifier: no real call.

## Practices

- The datasets live in the domain package (`domains/<name>/src/domain_<name>/evals/`); a case's expected
  sources are `doc_key`s of the version evaluated.
- An eval run never writes `public_traces`, `questions_log`, `answer_cache`, `defense_events`, `log_events`,
  `budget_daily`, `alert_states`, `gateway_states` or the conversation checkpoints. The one exception: the
  nightly run writes the `eval_regression` row of `alert_states` (LLD "6.10 Alerts").

## Full verification

Same as the repository: see `apps/api/AGENTS.md`, section "Full verification".
