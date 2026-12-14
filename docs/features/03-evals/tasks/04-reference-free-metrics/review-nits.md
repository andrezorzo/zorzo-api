# Review nits (F03-T04)

Findings recorded for a later cleanup task, not fixed here (AGENTS.md, "Review findings").

## Simplify (2026-12-05)

- `packages/core/src/rag_core/evals/metrics.py`, `faithfulness()`: same body as `rate()` (older than this task); the relevancies use `rate`. Suggested fix: drop `faithfulness()` for `rate()`, or name why it differs.
  **Status (F02-T25):** fixed: dropped; the runner and `test_metrics.py` call `rate`.
- `tests/evals/test_harness.py`, `_layer_scores`: a third helper querying `eval_results` by layer next to `_end_to_end_scores` and `_multi_turn_result`. Suggested fix: fold the older two into `_layer_scores`.
  **Status (F02-T22):** fixed.
- Skipped, plan-fixed: correctness runs only on the `facts` dataset (plan "Correctness is per answer, on `facts`"), though `case.expect.answer` alone would decide it.
  **Status (F02-T19):** obsolete: a finding its review skipped as plan-fixed; it asks for no fix.

## Code review high (2026-12-05)

- `packages/core/src/rag_core/evals/judge.py`, judge usage: `calls` and tokens count the final completion only; the gateway's retry on a schema miss (`ATTEMPTS_PER_FREE_ENTRY`) and an exhausted chain's attempts aren't counted, so they are lower bounds. AC4's record reads Groq's console for the quota share. Suggested fix: per-call attempts and usage from the gateway.
  **Status (F02-T25):** sent to F02-T32: the summary's `judge` calls and tokens would count every attempt (with F02-T15.3).
  **Status (F02-T32):** dropped: the judge is one paid entry (F02-T44), only a 429 (no tokens) is asked again, and the
  counts are stored nowhere
- `packages/core/src/rag_core/evals/runner.py`, `_retrieval`: a case whose search found no passage makes no judge call and stays out of `context_relevancy`'s `n` (the share of zero passages is undefined), while recall counts it as 0. Suggested fix: decide with the owner whether it scores 0.
  **Status (F02-T18):** accepted risk, see `residual-risk.md`; revisit after launch (owner, 2026-12-09).
- `apps/evals/AGENTS.md`: the summary key list lacks `judge`, and the Costs line says `--layer retrieval` locally uses the embedder and local reranker only, but context relevancy now calls the eval judge (Groq's free tier). High tier (AGENTS.md): for the owner.
  **Status:** fixed in bugfix/langsmith-review-calls: `judge` is in the summary key list, and the Costs line names the eval judge's context relevancy call.
