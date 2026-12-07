# Residual risk (F04-T06)

Accepted risks the reviews found and this task doesn't close (AGENTS.md, "Review findings").

- **An injected model fault reserves the paid entry against the run budget.** When a `model_error` case's
  faulted step falls through to the chain's paid entry, the gateway reserves that entry's estimate before the
  call (`ModelGateway._paid_reservation` and `ModelGateway._reserve` in
  `packages/core/src/rag_core/services/gateway.py`, through `RunBudget.reserve` in
  `packages/core/src/rag_core/adapters/run_budget.py`); only then does `FaultyRouter.complete` / `stream`
  (`packages/core/src/rag_core/evals/faults.py`) fail it as a refusal, and `ModelGateway._settle_failure`
  settles it at 0. Near the run's cap (`run_budget_usd`, US$0.50) the reservation doesn't fit:
  `RunBudget.reserve` refuses it and marks the run `exhausted`, so the case ends without the paid entry and
  the run stops after it (`run_eval`'s `wiring.exhausted()` check in
  `packages/core/src/rag_core/evals/runner.py`, `BUDGET_REACHED`), though nothing was spent. Accepted
  (owner's decision, 2026-12-07): the next real paid call would stop the run the same way, and the plan asks
  for the paid entry "reserved and settled at 0", as a real outage walks the chain.
