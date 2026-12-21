# Plan for F03-T09: The eval judge's provider pinned and recorded

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

**Size: not small** (a `plan.md`). It changes configuration contracts (the models and eval config's entry `params`
gain two keys), what `eval_runs.metrics`, the run summary and the agreement report hold, and LLD rules (section 3
"Configuration", section 6.12 "Eval judge" and "Judge agreement", the `eval_runs` row of section 4). One repository
(zorzo-api), medium risk tier: code, tests and `config/evals.yaml`; no migration, workflow, Dockerfile or secret. No new
dependency. AC3 makes paid calls (the agreement check, about US$0.003 at today's prices).

## What is known

Checked on 2026-12-21, with no key and no paid call:

- **The call:** `litellm_models._params` sends `extra_body.provider = {sort, max_price, require_parameters: true}` only
  when the entry's `params.sort` is set (`tests/core/test_models_config.py`,
  `test_a_sorted_paid_entry_asks_openrouter_for_the_fastest_provider_under_its_price`). Nothing else of OpenRouter's
  provider object is sent.
- **The reply:** a local server answering LiteLLM 1.108.5's `acompletion` (the installed version) with a top-level
  `"provider": "Wafer"` gives a response whose `provider` attribute (in `model_extra`) is `"Wafer"`: LiteLLM keeps the
  field. No code reads it; `Completion.provider` is the config's provider name (`openrouter`). OpenRouter's published
  response schema doesn't list the field (it lists `openrouter_metadata`, sent only with the
  `X-OpenRouter-Metadata: enabled` header); the owner's activity log names the serving provider per call. Whether a
  real reply carries it is settled by AC3's first real call (Decisions, "Reading the serving provider").
- **OpenRouter's filters** (provider selection guide, read 2026-12-21): `quantizations` (`int4`, `int8`, `fp4`,
  `mxfp4`, `nvfp4`, `fp6`, `fp8`, `mxfp8`, `fp16`, `bf16`, `fp32`, `unknown`; `fp4` includes `mxfp4` and `nvfp4`, `fp8`
  includes `mxfp8`), `only` and `ignore` (provider slugs, a base slug matching all its variants), `max_price` a hard
  filter. The guide doesn't say how an endpoint of `unknown` quantization is treated when `quantizations` is set.
- **The judge's endpoints** (`/api/v1/models/z-ai/glm-5.3-flash/endpoints`, public, 2026-12-21; US$ per million
  tokens): at or under today's ceiling 0.05 / 0.20 only Wafer `wafer/us` (nvfp4, 0.042 / 0.184) and Fireworks
  `fireworks/spot/flex` (unknown, 0.0375 / 0.125, status -2). At 8 bits or more, the cheapest are Hyperbolic
  `hyperbolic/zdr/bf16` (bf16, 0.06375 / 0.2175), Near AI `near-ai/fp8` (fp8, 0.08 / 0.50) and SiliconFlow
  `siliconflow/fp8` (fp8, 0.10 / 0.40).
- **What a run's judge costs:** run 14 (F03-T08 `run-cost.md`) made 755 judge calls, 469,338 tokens in and 96,354 out:
  about US$0.037 at Wafer's price, of the run's US$0.193. At 0.10 / 0.50 the judge's share would be about US$0.095
  (the run about US$0.25 of `EVAL_RUN_BUDGET_USD` US$0.50; a night about US$0.026 of US$0.05).
- **The judge's name** (`EvalJudge.name`, `eval_runs.judge_model`) holds the provider, the model and the params, not the
  price: today a change of ceiling, which changes which providers may serve, isn't a change of judge at activation.
- **Where the run's judge shows:** `eval_runs.judge_model` stores it; the run summary's `judge` holds each prompt's
  calls, failures and tokens (`JudgeUsage`); the agreement report names the judge (`judge`). The dashboard shows
  neither the judge nor its usage.
- **`eval_runs.metrics`** already holds keys beside the languages (`judge_agreement`, `failed_to_measure`,
  `retried`), and the dashboard reads only those it knows.

## Criteria

### AC1

**Mark:** integration test.

**Scenario:** Given an eval run whose judge calls are answered by the fake OpenRouter with `provider` `Wafer` on some
calls and `Fireworks` on others, and one reply without the field, when the run ends, then the run summary's
`judge_providers` holds each serving provider with its count of judge calls (`{"Wafer": n, "Fireworks": m,
"unreported": 1}`), the stored run's `metrics.judge_providers` holds the same, and the agreement report of a check
over the same fake holds them too. A call that failed (no reply) counts under no provider.

**Planned test:** integration (the eval command as a subprocess, seam 2 of the spec), `tests/evals/test_harness.py`,
"the run records which provider served each judge call"; `tests/evals/test_agreement.py`, "the agreement report names
the providers that served the check". The fake (`tests/fakes/openrouter.py`) gains an optional `provider` on `Reply`.

### AC2

**Mark:** unit test.

**Scenario:** Given an eval config whose judge's params hold `quantizations` or `only`, when the judge is called, then
the call's `provider` object carries them (with `sort`, `max_price` and `require_parameters` as today when it sorts);
an empty list, an unknown quantization, a blank slug, or the keys on an entry whose provider isn't of kind `openrouter`,
stops the load; and the judge's name carries them and, when it sorts, its price ceiling, so a change of any of them is
a change of judge at activation.

**Planned test:** unit, `tests/evals/test_config.py`: "the judge's provider filters reach the call", "provider filters
are refused off an OpenRouter entry", "an empty or unknown provider filter is refused", "the judge's name carries its
provider filters and its price ceiling"; `tests/core/test_models_config.py`, "an entry's provider filters reach the
call and its version".

### AC3

**Mark:** document.

**Scenario:** Given the judge's new filters in `config/evals.yaml`, when `python -m rag_evals.agreement` runs once with
the production key (the owner's go-ahead is this plan's approval), then the task's `judge-agreement.md` records the
command, the date, the spend, the result per judgment and language, and the providers that served it (from the
report); the providers are all in the filtered set; and the judge's `agreement` in `config/evals.yaml` is the measured
value. If the check doesn't pass, the config isn't adopted and the owner decides.

## Contract

No route, stream event or table is created, changed or removed. Configuration and stored shapes that change:

- **Entry `params`** (models config and eval config): two optional keys, `quantizations` (a non-empty list of
  OpenRouter quantization names) and `only` (a non-empty list of provider slugs), allowed only on an entry whose
  provider is of kind `openrouter`; left out of the dump when absent, so a file without them keeps its
  `model_config_version`.
- **`eval_runs.judge_model`:** `<provider>/<model>`, then in parentheses its params (now with `quantizations` and
  `only`) and, when it sorts, `max_price=<in>/<out>`.
- **`eval_runs.metrics.judge_providers`**, the run summary's `judge_providers` and the agreement report's `providers`:
  `{<serving provider name as OpenRouter reports it, or "unreported">: <judge calls it answered>}`.

## Contract verification

- Entry `params` keys, refusals and the call's provider object: AC2.
- `judge_model` with the filters and the ceiling: AC2.
- `metrics.judge_providers`, the summary's `judge_providers`, the report's `providers`: AC1.

## Decisions

- **The filters are entry params, `quantizations` and `only`,** beside `sort`, in the shared `EntryParams`, not a
  judge-only field. Why: the adapter already turns an entry's params into the call, the eval judge is an entry
  (`EvalJudge.stage()`), and the same rule (OpenRouter only) as `sort` applies. `ignore` isn't added: `only` names the
  allowed set, and a skip list would let a new provider in unseen.
- **Sent whenever set:** the provider object is built from `sort`, `quantizations` and `only`; `max_price` and
  `require_parameters` stay tied to `sort` as today. `allow_fallbacks` isn't sent: OpenRouter's fallbacks stay inside
  the filtered set.
- **Validation:** `quantizations` items from OpenRouter's list above, no repeat; `only` items non-blank, no repeat;
  each list non-empty. Kept in the order written (the name and the version read it as written).
- **The name carries the serving set's config:** `EvalJudge.name` adds `max_price=<in>/<out>` when the judge sorts,
  since the ceiling decides which providers may serve. The filters reach the name as params. So a change of filter or
  ceiling is a change of judge at activation (LLD 6.1), and this task's own change of judge needs AC3's agreement.
  What OpenRouter lists can still change with no config change (Relace left on its own); that is what AC1 records per
  run, and it isn't gated.
- **Reading the serving provider:** the adapter reads the reply's top-level `provider` (a non-blank string, at most 100
  characters, else `unreported`) into a new `Completion.served_by: str | None` (None off OpenRouter and on a stream);
  the gateway passes it through. It is a provider's display name and never reaches a visitor; it's printed and stored
  as written, no other field of the reply is read. If AC3's real calls all count `unreported`, the field isn't sent
  and the implementer escalates (the alternative is `openrouter_metadata` behind its header, a decision for the owner).
- **Counted in the judge's usage:** `JudgeUsage` gains `providers: dict[str, int]`, one count per judge reply
  received (a reply that doesn't validate counts: a provider served it); a call with no reply counts nowhere. The run
  summary prints it as `judge_providers`, `aggregate` stores it as `metrics.judge_providers`, and the agreement
  report as `providers`. A targeted run and a nightly run record it the same way; a run with no judge call stores `{}`.
- **The dashboard doesn't change:** it shows neither the judge nor its usage today; the stored run and the summary are
  where the judge is. A page for them is a later task if the owner wants one.
- **Production chains:** the `judge` stage of `config/models.yaml` (gpt-oss-120b, `sort`) keeps its config; the new
  keys are available to it, unused.
- **Library before code:** nothing new to build: LiteLLM already passes `extra_body` and keeps the reply's `provider`
  (checked in the installed 1.108.5 above); OpenRouter's own filters do the pinning.
- **Spend:** AC3's check reserves against `EVAL_RUN_BUDGET_USD` as today; at most two attempts. No full run in this
  task.
- **The judge's serving set (owner's decision, 2026-12-21):** `quantizations: [int8, fp8, fp16, bf16, fp32]` and the
  ceiling raised to 0.10 / 0.50, so no 4-bit build judges and several providers qualify (Hyperbolic bf16, Near AI and
  SiliconFlow fp8 on 2026-12-21), about US$0.095 of judge a full run. Rejected: `only: [hyperbolic]` at 0.07 / 0.22
  (one provider: a run fails the day it leaves); keeping 4-bit with `only: [wafer, fireworks]` (the judge stays nvfp4,
  the risk F03-T08 accepted). The implementer reads the endpoints list again (public, no key) before the change and
  records the qualifying set in `judge-agreement.md`; a set that has no provider left escalates.

## Files and interfaces

- `packages/core/src/rag_core/models_config.py`: `EntryParams.quantizations`, `EntryParams.only`, their validation and
  the OpenRouter-only rule beside `sort`'s.
- `packages/core/src/rag_core/adapters/litellm_models.py`: `_params` builds the provider object from the three keys;
  the non-stream reply's `provider` read into the completion.
- `packages/core/src/rag_core/services/gateway.py`: `Completion.served_by`, passed through.
- `packages/core/src/rag_core/evals/config.py`: `EvalJudge.name` with the ceiling.
- `packages/core/src/rag_core/evals/judge.py`: `JudgeUsage.providers`, counted per reply.
- `packages/core/src/rag_core/evals/runner.py`, `metrics.py`, `agreement.py`; `apps/evals/src/rag_evals/agreement.py`:
  `judge_providers` in the summary and the stored metrics, `providers` in the report.
- `config/evals.yaml`: the judge's `quantizations` and the 0.10 / 0.50 ceiling, then the measured `agreement` (AC3).
- `tests/fakes/openrouter.py`: `Reply.provider`.
- `docs/features/03-evals/tasks/09-pinned-judge-provider/judge-agreement.md`: AC3's record.

## Existing tests that change

- `tests/evals/test_config.py`, "the judge's name carries its params so a change of params is a change of judge": the
  expected name of a sorted judge gains `max_price=…`.
- Tests that compare the whole run summary or `metrics` dict, if any, gain `judge_providers`.

## Data change

None. Stored runs keep their `judge_model` and have no `judge_providers`; the next activation compares the new judge's
name with the active version's run and needs AC3's agreement, as any change of judge.

## Documents updated

- `docs/lld.md`, section 3 "Configuration", "Models config": the two params and their rule; "Eval config": the judge's
  filters.
- `docs/lld.md`, section 4, `eval_runs` row: `judge_model` with the filters and the ceiling; `metrics.judge_providers`.
- `docs/lld.md`, section 6.12, "Eval judge": the serving set (filters, ceiling, part of the name) and the per-call
  record; "Judge agreement": the report's `providers`.
