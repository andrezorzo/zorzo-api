# Eval run with the trace checks (AC4)

AC4 asks for a real eval run of the whole eval set with zero trace leaks. Two runs were made on 2026-12-02 with
the owner's go-ahead, free entries only. Both stopped early, so AC4 stays open and moves to task 13 (owner's
decision, 2026-12-02). What the runs checked, and why they stopped, is recorded here.

## Setup (both runs)

- Commit: `14016be` (branch `feature/f02-t04-eval-trace-checks`).
- Corpus: the real zorzo corpus, ingested locally with the real embedder (bge-m3 on Ollama) as corpus
  version 1 (24 documents, 179 chunks, candidate).
- Eval set: `zorzo@1a8b890c153a`.
- `config/evals.yaml` as it is: free eval judge, `EVAL_RUN_BUDGET_USD` 0, so the paid last entry of each chain
  is refused before any request.
- Command: `uv run python -m rag_evals --version 1 --models <models file>`, with `APP_ENV=local` (so the run
  could not be stored for production activation; it wasn't stored: `"stored": false`).
- Spend: OpenRouter's key usage read 0 before and after both runs.

## Run 1: the production models file

- Models file: `config/models.yaml` at `main` (`e872104`).
- Stopped after 2 cases: "the run's budget (EVAL_RUN_BUDGET_USD) was reached". The route chain's free entries
  failed (`inclusionai/ling-3.2-flash:free` answered 404: OpenRouter had removed it; `nvidia/nemotron-3.5-super-vl:free`
  answered empty, because its reasoning used the whole `max_tokens` cap), so the paid entry was next and the
  budget refused it.
- Trace checks: `en` `trace_leaks` 0 (n=2); `trace_consistency` not measured (n=0, no case was answered).
- Failed to measure: `golden/en-first-job`, `golden/en-hud-redis`.
- Follow-up: a separate bugfix replaces the removed model (`bugfix/free-models`, `9ef3223`).

## Run 2: the models file of the bugfix

- Models file: `config/models.yaml` at `bugfix/free-models` (`9ef3223`), with
  `baidu/ernie-5.5-flash-preview:free` in place of the removed model.
- Stopped after 3 cases, for the same reason: the free entries started answering 429. The OpenRouter account is
  on the free tier (about 50 free requests a day, a quota shared with the site's visitors), and the eval set
  needs several hundred calls, so a full run can't finish on the free quota in one day.
- Trace checks: `en` `trace_leaks` 0 (n=3), `trace_consistency` 1.0 (n=1). No case failed a trace check.
- Failed to measure: `golden/en-first-job`, `golden/en-hud-redis`, `golden/en-uk-datacenter`.
- Also seen: OpenRouter's rerank entry (`nvidia/nemotron-3.5-rerank-8b:free`) answered 422 for the real
  passages, and the local reranker level took over. That needs its own bugfix.

The cost half of the consistency check is trivially exact here (every call was free, every cost 0); the paid
paths are proved by AC2's tests and by the page tests of F02-T01.
