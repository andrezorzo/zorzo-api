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
| Tests of this app | `uv run pytest tests/evals -q` |

The command prints the report (each metric per language, its target and verdict) on stderr, then one line
`{"summary": {...}}` (version, eval set, cases, partial, passed, stopped, metrics, judge, stored, run_id,
linked). It exits 0 on a passing run, or a partial run that finished, and 1 on a failing run, a run its budget
stopped, an expected source missing from the version (before any model call) or any other failure.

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
- A run makes no call to a paid model with the local profile and an eval config whose judge is a local Ollama
  model (`EVALS_FILE`), nor with `--layer retrieval` on the local profile (embedder and local reranker, plus
  the eval judge for context relevancy: Groq's free tier with `config/evals.yaml`).
- Tests use the fake provider server and the fake embedder, reranker and classifier: no real call.

## Practices

- The datasets live in the domain package (`domains/<name>/src/domain_<name>/evals/`); a case's expected
  sources are `doc_key`s of the version evaluated.
- An eval run never writes `public_traces`, `questions_log`, `answer_cache`, `defense_events`, `log_events`,
  `budget_daily`, `alert_states`, `gateway_states` or the conversation checkpoints.

## Full verification

Same as the repository: see `apps/api/AGENTS.md`, section "Full verification".
