# Plan for F02-T45: Eval judge timeout

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

## Criteria

### AC1

**Mark:** unit test

**Scenario:** Given an eval config whose judge has `timeout: 15` and limits whose `timeout_judge` is 5, when
the run's config is read and the eval judge's gateway is built, then that gateway's `judge` stage times out at
15 s, and the run's own gateway (the agent's, with the production `judge` stage) still times out at 5 s; the
limits read from `config/limits.yaml` are not changed.

**Planned test:** `tests/evals/test_config.py`, "the judge's limits carry its timeout and leave the base ones
unchanged"; `tests/evals/test_agreement.py` or a wiring test, "the eval judge's gateway times out at the judge's
timeout, the run's gateway at timeout_judge".

### AC2

**Mark:** unit test

**Scenario:** Given an eval config whose judge has no `timeout`, a `timeout` of 0 or a negative one, when it is
loaded, then loading raises; given a judge `timeout` not shorter than `request_deadline` (each judge call's
deadline), when the run's config is read, then reading raises, since the deadline would cut the call first.

**Planned test:** `tests/evals/test_config.py`, "a judge without a positive timeout is refused" and "a judge
timeout not shorter than the request deadline is refused".

### AC3

**Mark:** document

**Scenario:** Given `docs/lld.md`, the reviewer finds the judge's `timeout` in section 3 "Configuration", "Eval
config"; in section 6.12 "Eval judge", that each judge call is cut at `EVAL_JUDGE_TIMEOUT` and not at
`TIMEOUT_JUDGE`, and why; and in "Values and configuration", the `EVAL_JUDGE_TIMEOUT` row with its value, its
bound and what it was set from.

## Contract

The contract doesn't change. (The eval config's shape changes; the LLD owns it, see "Documents updated".)

## Contract verification

None.

## Decisions

- **The timeout lives on the judge's entry in the eval config.** `EvalJudge.timeout: float`, required and
  positive, next to `max_tokens`: the judge's ruler and how long it may take a call are set in one place, and a
  missing value is refused rather than silently falling back to the production 5 s.
- **It reaches the gateway through a copy of the limits.** `EvalJudge.limits(base)` returns
  `base.model_copy(update={"timeout_judge": self.timeout})`, mirroring `EvalJudge.models(base)`; `read_config`
  stores it as `RunConfig.judge_limits`, and `build_judge_gateway` builds the judge's gateway with it. The run's
  own gateway, the API and the eval's agent keep `config.limits`. The copy skips the `Limits` validators on
  purpose: `answer_reserve > timeout_judge` and `verify_reserve <= timeout_judge` bound one production request,
  and the judge's gateway runs no `answer` or verification. Discarded: a timeouts override threaded through
  `build_run_gateway`, `_gateway` and `ModelGateway` (three signatures for one stage of one gateway), and
  raising `timeout_judge` (it changes production verification and breaks `answer_reserve`).
- **Shorter than the request deadline.** `EvalJudge`'s `_ask` gives each attempt `request_deadline` (20 s), and
  the gateway cuts a call at the deadline when it comes first, so a judge timeout at or over it would be dead
  config; `limits()` refuses it, and `read_config`, which every eval command reads its config through (`start`), raises.
- **Agreement doesn't change.** The timeout decides whether a call is answered, not what the judge answers, so
  it is not part of the judge's name (`eval_runs.judge_model`) and needs no new agreement check.
- **Library before own code:** nothing new is built; LiteLLM already takes the gateway's per-call timeout.
- **15 s (owner's decision, 2026-12-11).** The only measure is GLM 5.3 Flash's average, 4.4 s a call,
  sequential, in F02-T44's agreement check (32 calls in 142 s); no per-call distribution was recorded. 15 s is
  about 3.4 times that average and leaves 5 s under the 20 s deadline. Measuring the distribution would need a
  paid run; the next full run's per-call stats (`ModelGateway.stats`) can revise it.

## Files and interfaces

- `packages/core/src/rag_core/evals/config.py`: `EvalJudge.timeout: float = Field(gt=0)`;
  `EvalJudge.limits(base: Limits) -> Limits`, raising `ValueError` when the timeout isn't shorter than
  `base.request_deadline`.
- `apps/evals/src/rag_evals/wiring.py`: `RunConfig.judge_limits: Limits`, set in `read_config`;
  `build_judge_gateway` uses it.
- `config/evals.yaml`: the judge gets `timeout: 15`, with a line in the header saying why it isn't
  `timeout_judge`.
- `tests/evals/test_config.py`: AC1 and AC2 cases; the AC1 gateway case where the eval wiring tests build
  gateways.

## Existing tests that change

Eval configs built in tests (fixtures and inline YAML) gain the judge's `timeout`, now required.

## Data change

None.

## Documents updated

- `docs/lld.md`, section 3 "Configuration", "Eval config": the judge's `timeout`.
- `docs/lld.md`, section 6.12 "Eval run", "Eval judge": each judge call is cut at `EVAL_JUDGE_TIMEOUT`, not at
  `TIMEOUT_JUDGE`, and why.
- `docs/lld.md`, "Values and configuration": new row `EVAL_JUDGE_TIMEOUT`.
