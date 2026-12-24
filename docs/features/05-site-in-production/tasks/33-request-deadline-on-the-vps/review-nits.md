# Review nits — F05-T33

Nits from the review rounds of the code PRs (simplify, code-review high, security), for a later cleanup task.

## zorzo-api

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/services/gateway.py` `_rerank_entry` | repeats the chat path's paid-call sequence (reserve, settle on failure, `_failed`, `_note_cooldowns`, settle, `_record`): `_paid_reservation` is tied to `messages` and `_paid_call` to `ChatResult`, so a later change to settling or cooldowns must be made twice | let `_paid_reservation` take `chars` and make `_paid_call` generic over its result; keep only the rerank window (`_RerankWalk`) apart |
| `packages/core/src/rag_core/services/retrieval.py` `rerank` / `retrieve` | two outlets for the same `model` event (`on_model`, else `sink`), chosen in `ranked_by` | `retrieve` passes one callable (`on_model or sink.record`), and `rerank` takes only it |
| `packages/core/src/rag_core/services/retrieval.py` `rerank` | `TYPE_CHECKING` imports plus a call-time import of `ModelsUnavailableError` work around the cycle models_config → domain → retrieval → gateway | move `ModelsUnavailableError` and `RerankResult` to a cycle-free module, or let `RemoteRerank` hold a callable |
| `packages/core/src/rag_core/services/retrieval.py` `rerank` | checks `remote.gateway.config.stage("rerank").chain` before calling the gateway, which already raises `ModelsUnavailableError(reason=None)` for an empty chain | drop the guard and accept one `rerank_level_failed` line, or let the gateway answer "no remote" itself |
| `packages/core/src/rag_core/services/gateway.py` `_rerank_entry` | `first = walk.window_ends_at is None` is followed by the same test (kept so mypy narrows the field) | a local `window_ends_at` variable written back to `walk` |
| `packages/core/src/rag_core/evals/runner.py` `EvalWiring.gateway` | optional only so unit tests can pass `None`; brings a branch and a `None` in `tests/evals/conftest.py` | make it required and give the tests an empty-chain gateway |
| `packages/core/src/rag_core/evals/runner.py` `_targeted_lines` | groups `report.scores` by `case_key` again after `case_tallies` did | let `case_tallies` expose each case's scores |
| `packages/core/src/rag_core/evals/metrics.py` `step_levels` | a second pass over the spans repeating `step_latency`'s `not s.is_fault_case` filter; the `timed is None` branch builds `StepLatency` without `levels` | count the levels inside `step_latency`, one constructor call |
| `packages/core/src/rag_core/agent/context.py` `remote_rerank` | a one-line factory with one call site | inline it in `retrieve_step`, or keep it as the place that names the deadline |
| `apps/dashboard/pages/activity.py` | `RERANK_STEP` repeats `rag_core.services.trace.RERANK_STEP` (the dashboard can't import core, ADR 0015), and the headline is now the third place that special-cases `rerank` (`estimate.py` `NO_MODEL_STEPS`, `views._estimated_total` via `PaidPrices.span`) | one dashboard-side list of the steps whose `model` is not a chat model |

## zorzo-site

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/e2e/privacy.spec.ts` | the comment cites `zorzo-api F05-T33`, a task reference that goes stale | say what the assertion protects without the task id |
| `src/i18n/{en,pt}.json` `askPrivacy` | the short notice under the box names only the free plans; the paid reranker is named only in the footer (the plan's item 11 changes the footer only) | owner's call whether the short notice should mention paid providers |
