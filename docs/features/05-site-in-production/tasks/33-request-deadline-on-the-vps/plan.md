# Plan for F05-T33: Answers within the request deadline on the VPS's CPU

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The fix is the owner's decision of 2026-12-23, taken after the task was written: the `rerank` step calls a paid
reranker through the model gateway (Voyage AI's rerank-2.5 on OpenRouter), with the local cross-encoder as its
fallback (ADR 0022, which supersedes ADR 0009). The measurements behind it, authorized by the owner and seen by him
on 2026-12-23, are the "before" half of AC1 and go into `investigation.md`:

- **Latency from the VPS, 20 passages (about 6.6k tokens):** rerank-2.5 p50 0.50 s, max 0.51 s; rerank-2.5-lite p50
  0.35 s, max 0.48 s; the local ONNX cross-encoder p50 3.5 s, p95 5.8 s a call.
- **Quality, corpus v40 locally, `rag_evals --layer retrieval --dataset golden --dataset facts`, 38 cases per
  language (EN/PT):** local recall at `RERANK_TOP_N` 0.974/0.974, reciprocal rank 0.764/0.731, context relevancy
  0.465/0.474; rerank-2.5 recall 1.0/1.0, reciprocal rank 0.899/0.868, context relevancy 0.548/0.566. Caveat: the
  logs didn't say which level served each call, which this task fixes (Decisions, item 4).
- **Price and reported cost:** rerank-2.5 US$0.05 per million tokens, rerank-2.5-lite US$0.02 (provider "VoyageAI by
  MongoDB"); OpenRouter answers Cohere-style `results[{index, relevance_score}]` plus `usage{total_tokens, cost}`
  (6,610 tokens → US$0.0003305).
- **OpenRouter's free `nvidia/nemotron-3.5-rerank-8b:free`:** HTTP 400 "DEGRADED function cannot be invoked" on
  2026-12-23 (422 in November).
- **The failed run (2026-12-23, v2, API stopped):** abstention EN 0.4 / PT 0.3 (target 0.9), recovered EN 0.875 /
  PT 0.75 (target 1.0), 23 of 238 cases unmeasured, all `degraded` `deadline` (4 allowed). Spans: rerank p50 3,478
  ms, p95 5,820; guard p50 1,689, p95 2,152; route p50 731; time to `answer` p50 7,937, p95 9,714, max 10,962 ms,
  against `REQUEST_DEADLINE` 20 s less `ANSWER_RESERVE` 9 s.

Size: not small (it changes the models config, an LLD rule, two repositories). The zorzo-api PR is medium risk
(code, `config/`, corpus text); the zorzo-site PR, the privacy text and its test, is medium too.

## Criteria

### AC1

**Mark:** document

**Scenario:** Given the 2026-12-23 pre-release run's stored result (its `eval_runs` row: the cases left unmeasured in
`metrics.failed_to_measure` and the `end_to_end` rows whose outcome the case doesn't accept, which hold the
abstention and recovered misses), when the reviewer reads `investigation.md` in this folder, then it lists every one
of those cases by dataset, id and language, with:
- its runs from two targeted runs on the VPS (`rag_evals --version <v2> --case … --pause 10`), both with this branch's
  code: **before**, with `--models` naming a copy of the branch's models file whose `rerank` chain is empty (the
  local level, as in the failed run); **after**, with the branch's models file (the paid reranker);
- per run (the targeted report's new per-run line): the outcome, the `degraded` reason, each step's time in order,
  the `rerank` span's level and the time to `answer`'s start;
- its cause, one of `deadline` (the before run ends `degraded` `deadline`, or a step was cut), `model` (a model's
  answer or judgment missed with time left) or `retrieval` (the expected source missing from the passages, or
  `assess` judging good passages insufficient), with one line saying what showed it; a case whose before and after
  runs disagree on the cause names both;
- the measurements above (latency, quality, price, the free reranker's 400), and the totals: how many cases each
  cause explains, and whether any unmeasured case was not the deadline's.

The record never holds a question or an answer, only ids, as the report prints them.

### AC2

**Mark:** document; unit and integration tests (the behavior the run depends on)

**Scenario:** Given this branch's code and models file on the VPS and a candidate ingested from this branch's corpus
(v2's documents plus this task's corpus edits), when the owner runs a pre-release run on it
(`rag_evals --version <candidate>`, the whole eval set, every layer), then the run passes: every gated metric meets
its target in both languages, no leak, and the cases left unmeasured after the retries are at most
`EVAL_UNMEASURED_MAX` (4 of 238); the report's `rerank` step line shows the levels that answered (expected: the paid
entry for nearly every span). `investigation.md` records the run's summary line and, before and after, the visitor's
time to the first token, for the 2026-12-23 run and this one, each read from its stored run: p95 from the run's
`first_token_p95_ms`, p50 from its `end_to_end` rows' `first_token_ms` (a query written in the record); and the
time to `answer`'s start (p50, p95, max) from each report, plus this run's paid spend.

The run is stored and linked to its candidate. The candidate is activated after both PRs merge and the API image
is deployed, from that run, when the deployed models file, limits and prompts give the run's
`model_config_version` and the eval set is unchanged (LLD "6.1 Corpus version"); otherwise one more full run is
needed (Decisions, item 9).

**Planned tests:**
- Unit, `tests/core/test_gateway.py`:
  - "a paid rerank entry reserves its estimate and settles at it": the fake provider answers the rerank; the
    budget row holds `ceil((len(query) × n + Σ len(doc)) / 3) × input_per_mtok / 10⁶`, and the result names the
    entry, its cost and no fallback reason;
  - "a paid rerank that doesn't fit the budget or the request's cap is not called": `ModelsUnavailableError`
    with no reason, no request reaches the fake, `model_entry_skipped` logged with `why=budget` / `request_cap`;
  - "a paid rerank refused by the provider settles at 0; one that timed out keeps its estimate" (a 400, then a
    hang past `TIMEOUT_RERANK`), each raising with its reason (`failed`, `timeout`);
  - "a paid rerank cooling down is skipped with `cooling_down`";
  - "an eval gateway with `paid_first` calls the rerank's paid entry first" (a free entry added to the test
    chain stays uncalled when the paid one answers).
- Unit, `tests/core/test_models_config.py`: "a rerank stage may have one paid entry, last"; "a rerank entry with
  params stops the load"; the production file's `rerank` chain is one paid OpenRouter entry with an output price
  of 0.
- Integration, `tests/core/test_retrieval.py`:
  - "the remote level ranks first and names itself on the rerank span": with a sink and the recorder, the `rerank`
    span's provider, model and cost are the paid entry's, and the request's cost includes it;
  - "the local level ranks when the remote fails, with the remote's reason" (`timeout`), provider `local`, model
    the level's `name`, cost 0;
  - "with no level answering, the fused order and no model event": the span's model is null;
  - "without a remote level (empty chain, search-only), no gateway call".
- Integration, `tests/api/test_trace.py`: "an answered question's rerank span names the paid reranker and its
  cost counts in usage and the trace" (fake OpenRouter's `/rerank`), and the stored trace's cost equals the sum
  of its spans' (the eval's trace consistency rule); `tests/api/test_degraded.py`: "a degraded question reranks
  locally with no paid call" (the fake sees no `/rerank`, the span says `local`).
- Integration, `tests/evals/test_targeted_run.py`: "a targeted run prints each run's steps and rerank level";
  `tests/evals/test_runner.py`: "the step report counts the rerank spans per level", and "the retrieval layer's
  paid rerank reserves against the run's budget".
- Page test, `tests/dashboard/test_activity_page.py`: "a rerank span counts in neither the fallback rate nor the
  questions that called a model".
- Playwright (zorzo-site), `tests/e2e/privacy.spec.ts`: the footer names the reranker in each language.

## Contract

No route, event type or table is created, changed or removed: the SSE schema (`contracts/sse-v1.schema.json`) and
the database schema don't change.

### Stream event `model` · server → client · altered (behavior only)

| Item | What changes |
| --- | --- |
| Who receives | Unchanged |
| Payload | Unchanged. Before: sent by the steps that call a chat model. After: also sent once by the `rerank` step when a rerank level ranked the passages: `stage` `rerank`, the paid entry's `provider` and `model` with its `cost_usd`, or `provider` `local` with the cross-encoder's name and cost 0; `tokens_in` and `tokens_out` 0; `fallback_reason` as LLD "6.3 Agent run", "Rerank" says. None when the fused order stood |
| Errors | Unchanged |

The front ignores `model` events (zorzo-site `ask.js` has no branch for them), so nothing a visitor sees changes;
the `usage` event's cost includes the rerank's.

### `trace_spans` · default · altered (content only)

No column changes. A `rerank` span's `model`, `provider`, `cost_usd` and `fallback_reason` are filled from that
event (LLD section 4, `trace_spans`); before, they were always null and 0.

### Models config (`config/models.yaml`) · altered

```yaml
  rerank:
    max_tokens: 1  # a rerank call writes no text
    chain:
      - {provider: openrouter, model: "mongodb/rerank-2.5", paid: true,
         price: {input_per_mtok: 0.05, output_per_mtok: 0}}
```

Validation (`models_config.py`): `stage rerank can't have a paid entry` is removed (a paid entry is still one at
most and last); a `rerank` entry with `params` stops the load.

## Contract verification

- `model` event from the `rerank` step (paid, local, none) → AC2 (`test_retrieval.py`, `test_trace.py`).
- `rerank` span content and the trace's cost equal to its spans' → AC2 (`test_trace.py`; on the VPS, the run's
  trace consistency metric).
- Models config: the paid rerank entry loads, `params` on it refused → AC2 (`test_models_config.py`).
- No gap.

## Decisions

### 1. Library before own code

- **LiteLLM Router `arerank` (kept, already the adapter's):** covers the call (a Cohere-style `/rerank` on
  OpenRouter's base URL), the timeout and the cooldowns (ADR 0016). It does not give the reported cost: checked in
  the installed LiteLLM 1.108.5, `CohereRerankConfig.transform_rerank_response` returns
  `RerankResponse.model_validate(<json>)`, and `RerankResponse` (`litellm/types/rerank.py`) has only `id`,
  `results` and `meta`, with pydantic's default of ignoring other keys, so OpenRouter's `usage` (tokens and cost)
  and `provider` are dropped (`RerankResponse.model_validate({..., "usage": {...}})` dumps `{id, results, meta}`);
  no hidden param carries the body.
- **LiteLLM's `voyage/` rerank provider:** parses Voyage's own response (`data`), not OpenRouter's `results`; it
  would call Voyage directly with another key. Discarded.
- **Reading the body ourselves** (a custom `AsyncHTTPHandler` with a response hook passed as `client`, or our own
  httpx call): code of our own on the transport, outside the Router's cooldowns, to save the gap between the
  estimate and the bill (about a third of US$0.0004 a call). Discarded.
- **The Router's own budget:** discarded for ADR 0016's reasons.
- **What stays ours:** the reservation and the settle (LLD "6.2 Daily budget"): a paid rerank settles at its
  estimate. A LiteLLM upgrade that keeps `usage` on a rerank response lets the adapter read `usage.cost` as it does
  for chat (its review checks it); until then the daily budget counts the rerank above its bill.

### 2. The entry: rerank-2.5 on OpenRouter, canonical id

`mongodb/rerank-2.5` at US$0.05 per million input tokens, output 0. OpenRouter lists the endpoint
(`voyageai/rerank-2.5-20260727`, context 32,000, provider "VoyageAI by MongoDB") under the id `mongodb/rerank-2.5`;
the owner's measurement used `voyageai/rerank-2.5`, which OpenRouter's endpoints API resolves to the same model. The
canonical id doesn't depend on an alias staying. The AC1 "after" run confirms it answers. Lite was set aside (item 14).

### 3. How the gateway calls it

- `ModelGateway.rerank(query, documents, *, deadline_at, spend)` walks the stage like `complete`: the free entries
  (none in production), then the paid entry, or the paid one first with `paid_first`. One `TIMEOUT_RERANK` window
  for the whole stage, from its first call, the paid entry included (LLD "6.6 Circuit breaker").
- The paid entry reserves with `_reserve` (the shared code of every stage): the prompt's characters are
  `len(query) × len(documents) + Σ len(document)`, since a reranker reads and bills the query with each document;
  `max_tokens` 1 at an output price of 0 adds nothing. A refused reservation (the day's budget past its cutoff,
  `REQUEST_COST_CAP_USD`, the store down) skips the entry with no reason, as for chat.
- Success settles at the estimate (item 1). Failure settles by `_settle_failure`: refused at 0, anything that may
  have run at the estimate; a cancellation settles in the background.
- It returns the scores with the entry's provider, model, cost and fallback reason; an exhausted chain raises
  `ModelsUnavailableError` carrying why the last tried entry didn't answer (`cooling_down`, `rate_limited`,
  `timeout`, `failed`) or none when none was tried.
- Its calls go in the gateway's call records like any stage's (`call` `rerank`); nothing reads them (a stage
  candidate is never `rerank`).
- `REQUEST_COST_CAP_USD` (US$0.01): two reranks (about US$0.0009 at the estimate) plus the paid chat calls' estimates
  fit, so the cap doesn't change.

### 4. Retrieval runs the levels and names the one that answered

- The remote level leaves the `Reranker` port: `GatewayReranker` and `rerank_chain` are removed, and the services'
  `rerankers` hold the local levels only. `retrieval.rerank` takes an optional `RemoteRerank(gateway, spend,
  deadline_at)` and tries it first when the `rerank` stage's chain isn't empty, then the local levels, then the
  fused order (LLD "6.3 Agent run", "Rerank").
- The level that ranked sends one `Model` event inside the `rerank` stage (so the recorder puts it on that span):
  through the agent's new `AgentContext.record_model(event)`, which adds its tokens and cost to the request's totals
  and records it (the existing `record(step, completion)` builds its event and calls it), or straight to the sink
  where there is no context (search-only before the graph, the eval retrieval layer).
- The local level's event: provider `local`, model the level's `name` (a new attribute of the `Reranker` port:
  `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1`, `fake` for the fake), cost 0, fallback reason the remote's when it
  was tried. The fused order sends none and keeps today's `rerank_level_failed` warnings.
- Who passes a remote level: the agent's `retrieve_step` (deadline `ctx.before_answer`, the request's spend) and the
  eval retrieval layer (a fresh `RequestSpend(REQUEST_COST_CAP_USD)` per case, deadline `REQUEST_DEADLINE` from the
  case's start). Not passed: `run_degraded` and the graph's `search_only_step` (search-only makes no model call; the
  latter already reuses `ctx.found` except when `route` failed), and the `search_corpus` tool (local only, owner's
  decision of 2026-12-05, unchanged).
- `ask.py`'s choice between `state.rerankers` and `state.local_rerankers` collapses to the local levels, with the
  remote one decided by the graph.

### 5. The dashboard's figures

- The headline's `called`, `fell_back` and token sums (`activity.py`, `HEADLINE_SQL`) leave out `rerank` spans, so
  the fallback rate keeps meaning the chat models' fallbacks and a search-only answer reranked locally doesn't count
  as a question that called a model (LLD section 8, `/dash/`).
- The estimated cost keeps `rerank` unpriced (`estimate.py` `NO_MODEL_STEPS`, its comment saying "steps the
  estimate doesn't price"): its paid cost is real spending, shown as such; the owner's rule of 2026-12-19 prices
  `route`, `answer` and `judge` only.
- The trace page shows the `rerank` row's model and cost as it shows any step's; no template change.

### 6. Eval reports name the level

- The step report's `rerank` line adds the count per level (`openrouter/mongodb/rerank-2.5 230, local/… 5, fused
  3`), from each span's provider and model, in the report and in the summary's `step_latency` (`StepTime` gains
  `level`, set for `rerank` spans only).
- The targeted run prints one line per run of a case: outcome, `degraded` reason, the last turn's steps in order with
  their times, the `rerank` level, and the time to `answer`'s start. AC1 needs it per case; nothing else changes in a
  targeted run.

### 7. Budgets

- **Daily budget:** the rerank shares `DAILY_BUDGET_USD` (US$0.10, cutoff 0.8) with the paid chat entries
  (owner's decision, item 14). At about US$0.0004 to US$0.0009 a question at the estimate, the cutoff alone takes 90 to 180
  questions a day with no paid chat call; past it, reranks are local (3.5 s on the VPS) until 00:00 UTC.
- **Eval budgets, unchanged:** a full pre-release run makes about 320 reranks (the graph's retrieves, reformulates
  included, and the retrieval layer's 76), about US$0.15 at the estimate, beside the US$0.10 to 0.15 it already
  spends: about US$0.30 of `EVAL_RUN_BUDGET_USD` (US$0.50). A nightly run's 26 cases add about US$0.02: about
  US$0.03 of `NIGHTLY_RUN_BUDGET_USD` (US$0.05). A run the budget stops is an escalation, not a silent retry.

### 8. Values kept

`TIMEOUT_RERANK` stays 2.5 s: the paid reranker's measured max is 0.51 s, and a shorter window would cut, and bill,
a slow tail that still answers; the AC2 run gives its p95 (LLD "Values and configuration" now says so).
`REQUEST_DEADLINE` and `ANSWER_RESERVE` stay: the time to `answer` drops by about 3 s per rerank, twice on a
reformulated question.

### 9. The VPS runs, before the merge

- **Image:** the owner checks out this branch in a directory of its own on the VPS and builds its API image with a
  tag of its own (`IMAGE_TAG=f05-t33`), so the running API keeps main's image; the eval runs use the evals service
  with that tag. The exact commands are the implementer's, written in `investigation.md`.
- **Order:** AC1's two targeted runs on v2 (about 40 cases each, about US$0.05 each); then the candidate ingested
  from this branch's corpus; then AC2's full run on it.
- **Memory:** with F05-T30's swap in place the runs go beside the API; without it, the API is stopped for them, as
  on 2026-12-23. A full run (1.5 to 2 hours) is started detached (`systemd-run` or `tmux`) so an SSH drop doesn't
  kill it (F05-T32's resume isn't there yet).
- **Wave:** F05-T31's gate sends a changed models config to a full run; this task's AC2 run is that one full run, and
  with no active version in production yet, the first activation is full anyway. F05-T31's short run applies to the
  versions after it (the owner's FAQ review). If the FAQ review merges to main before this candidate is ingested,
  the candidate carries it and the one full run covers both.
- **Activation:** after both PRs merge and the image deploys (the zorzo-site PR first, so the privacy text is live
  before visitor questions reach Voyage), the candidate is activated from the stored run (AC2). A change to
  `config/models.yaml`, `config/limits.yaml`, the prompts or the eval set between the run and the merge needs
  another full run.

### 10. The live rerank test skips a paid entry

`tests/contract/test_rerank_live.py` (marked `network`, run in the full verification) asserts the chain's entry is
free today. It skips a paid entry unless `PAID_LIVE_TESTS=1` is set, so a full verification makes no billable
call (AGENTS.md, "Costs"); the owner opts in once for this task (one call, about US$0.0003), recorded in
`investigation.md`. The test also checks that the scores come back for every document.

### 11. Privacy text (zorzo-site and the corpus)

Questions now also reach Voyage AI by MongoDB, through OpenRouter, with the candidate passages. Voyage's own FAQ says
direct API customers' data may be used for training unless they opt out; what OpenRouter's routing to it keeps is not
published, so the text keeps "may be used … to train" (owner's decision, item 14).

- zorzo-site `src/i18n/en.json` `footer.privacy`: "Answers use the free tiers of Groq and Google AI Studio and, when
  those run out, a paid model on OpenRouter, with a daily cap; a paid reranker, Voyage AI by MongoDB through
  OpenRouter, orders the passages. Questions and the passages sent with them may be used by these providers to
  train their models."
- `pt.json`: "As respostas usam os free tiers do Groq e do Google AI Studio e, quando eles acabam, um modelo pago no
  OpenRouter, com teto diário; um reranker pago, o Voyage AI by MongoDB via OpenRouter, ordena os trechos. Perguntas
  e trechos enviados podem ser usados por eles para treinar modelos."
- The input box's notice (`privacy` at line 23, "mostly from free AI plans") stays true and doesn't change.
- Corpus, both languages of each:
  - `how-the-site-works`: "Stack and hosting" (a paid reranker, Voyage's rerank-2.5 on OpenRouter, ranks the
    passages, with a local cross-encoder when it can't); "The path of a question", step 4 ("a reranker picks the
    best six"); "Who answers the questions" (the reranker receives the question with the candidate passages).
  - `understanding-the-code-request`: the rerank chain's list (a paid reranker through the gateway within the daily
    budget, then the local cross-encoder, then the fused order) and ADR 0009 → ADR 0022; the `file:line` references
    this task's code moves, which `tests/ingest/test_corpus_posts.py` checks.
  - `evals-model-rounds`: "The rerank step has no round": it runs the paid reranker chosen by measurement (ADR 0022),
    the local model as its fallback.
  - `dashboard-trace-and-sources`: the rerank score is the paid reranker's, or the local cross-encoder's when it
    didn't answer, and the rerank row names which.
  - Any other `file:line` reference the code change moves (`understanding-the-code-backend` cites
    `tests/fakes/openrouter.py`), fixed by the same test.

### 12. Edge and failure cases

- **Paid rerank fails or cools down:** the local level ranks (3.5 to 5.8 s on the VPS) after up to `TIMEOUT_RERANK`;
  on a reformulated question this can still reach `degraded` `deadline`. Accepted: a failure path.
- **Budget past the cutoff:** every rerank is local until 00:00 UTC, so the slow path returns on such days; the
  `budget_exhausted` alert already fires at the cutoff.
- **Deadline during the paid call:** the call is cancelled by the deadline's guard, not counted against the entry,
  and settles at its estimate in the background; the retrieval falls to the local level only if time is left, as
  today (the step runs under `ctx.before_answer`).
- **A reply missing a document's score:** `incomplete rerank`, a failure of the entry (it may have billed: settles at
  the estimate), local level next.
- **Multi-turn:** each turn reranks under its own request's spend and deadline; nothing carries between turns.
- **Implementer's decision:** the `RerankResult` and error shapes inside the gateway and the retrieval service, as long
  as items 3 and 4 hold.

### 13. Follow-ups named, not designed here

- **Guard step:** Prompt Guard's ONNX run took p50 1.7 s, p95 2.2 s on the VPS, a fifth of the time before `answer`.
  AC1's runs record it per case; if the after runs still lose cases to the deadline with the guard as the largest
  step, a task measures a smaller guard model or thread settings.
- **`search_corpus` on the VPS:** it ranks with the local level only (owner's decision of 2026-12-05), measured on
  the development machine; on the VPS the local level's 3.5 s passes `TIMEOUT_SEARCH_CORPUS` (1.5 s), so the tool
  may end `unavailable`. AC1's runs record the `tool` spans; a follow-up task decides whether the tool may use the
  paid level.
- **Cheaper local rerank** (fewer candidates, thread settings): only if the days past the cutoff show up in the
  traces.

### 14. Owner's decisions on the plan (2026-12-23)

- **The model: rerank-2.5** (not rerank-2.5-lite). Its quality is the one measured on the eval set; lite (US$0.02
  per Mtok, p50 0.35 s) was set aside because its quality is unmeasured and the gate's run is not the place to
  measure a model for the first time. The difference is about US$0.00025 a question.
- **The budget: the shared `DAILY_BUDGET_USD`, unchanged**, reviewed at the product brief's 90-day cost review, when
  real traffic is known. No new rule or value: the budget states, the alert and the dashboard's gauge already cover
  it; the rerank brings the paid chat entries' cutoff sooner (item 7). Set aside: a separate daily rerank cap (a new
  value, a second state and gauge) and a raised shared budget (more monthly spend before any traffic is known).
- **The privacy text and the provider's terms:** the footer text of item 11 as written, and, during the
  implementation, the owner checks his OpenRouter privacy settings (whether providers that may train on prompts
  are allowed) and `investigation.md` records what they say, as ADR 0017 asks of a provider before it joins
  production. Voyage's FAQ says it may train on API data unless the customer opts out, and OpenRouter doesn't
  publish Voyage's policy for its routing, so the text keeps "may be used … to train".

## Files and interfaces

zorzo-api:

- `config/models.yaml`: the `rerank` chain (Contract) and the file's comment (ADR 0022, the free Nemotron out).
- `packages/core/src/rag_core/models_config.py`: the `rerank` paid-entry refusal removed; a `rerank` entry with
  `params` refused.
- `packages/core/src/rag_core/services/gateway.py`: `ModelGateway.rerank(query, documents, *, deadline_at, spend) →
  RerankResult` (scores, provider, model, cost_usd, fallback_reason); `ModelsUnavailableError.reason: Why | None`;
  the paid rerank's reservation and settle at the estimate (item 3).
- `packages/core/src/rag_core/services/gateway_reranker.py`: removed.
- `packages/core/src/rag_core/adapters/factory.py`: `rerank_chain` removed.
- `packages/core/src/rag_core/ports/__init__.py`: `Reranker.name: str`.
- `packages/core/src/rag_core/adapters/local_reranker.py`, `fake_reranker.py`: `name`.
- `packages/core/src/rag_core/services/retrieval.py`: `RemoteRerank(gateway, spend, deadline_at)`;
  `rerank(question, hits, *, rerankers, limits, remote=None, on_model=None, sink=None)`; `retrieve(...,
  remote=None, on_model=None)`; the level's `Model` event inside the `rerank` stage.
- `packages/core/src/rag_core/agent/context.py`: `AgentContext.record_model(event: Model)`; `record` uses it.
- `packages/core/src/rag_core/agent/nodes.py`: `retrieve_step` passes the remote level and `ctx.record_model`;
  `search_only_step` passes none.
- `apps/api/src/rag_api/main.py`, `ask.py`: the local levels only in `app.state`; the degraded choice simplified.
- `apps/evals/src/rag_evals/wiring.py`, `packages/core/src/rag_core/evals/runner.py`: `EvalWiring.rerankers` local,
  `EvalWiring.gateway` for the retrieval layer's remote level; the targeted run's per-run line.
- `packages/core/src/rag_core/evals/metrics.py`: `StepTime.level`; `StepLatency` counts per level for `rerank`.
- `apps/dashboard/pages/activity.py`: `HEADLINE_SQL` leaves `rerank` spans out; `apps/dashboard/pages/estimate.py`:
  the comment on `NO_MODEL_STEPS`.
- `tests/contract/test_rerank_live.py`: the paid opt-in (item 10).
- `domains/zorzo/src/domain_zorzo/corpus/`: the documents of item 11, both languages.
- This folder: `investigation.md` (AC1, AC2), and `review-nits.md` if any.

zorzo-site:

- `src/i18n/en.json`, `src/i18n/pt.json`: `footer.privacy`.
- `tests/e2e/privacy.spec.ts`: the expected text.

## Existing tests that change

- `tests/core/test_models_config.py`: the "no paid rerank" refusal case goes; the production file's `rerank` chain is
  no longer empty.
- `tests/core/test_gateway.py`: the rerank tests read the new result (scores plus the entry) and pass a spend.
- `tests/core/test_retrieval.py`, `tests/api/test_degraded.py`, `tests/api/test_trace.py`, `tests/api/test_tools.py`,
  `tests/evals/test_harness.py`, `tests/evals/test_runner.py`, `tests/fakes/agent.py`, `tests/conftest.py`: the
  wiring without `GatewayReranker` and `rerank_chain`; a trace's `rerank` span now has a model where the fake
  reranker ranked (`fake`, cost 0).
- `tests/evals/test_targeted_run.py`: the report gains the per-run lines.
- `tests/dashboard/test_activity_page.py`: the headline with rerank spans present.
- `tests/contract/test_rerank_live.py`: item 10.
- `tests/ingest/test_corpus_posts.py`: unchanged; it fails until the moved `file:line` references are fixed.
- zorzo-site `tests/e2e/privacy.spec.ts`: the footer's new text.

## Data change

None in the schema. On the VPS: a new candidate ingested from this branch's corpus, and the AC2 run stored and linked
to it (owner steps, item 9).

## Documents updated

- `docs/adr/0022-paid-rerank-within-the-daily-budget.md`: new.
- `docs/adr/0009-rerank-chain.md`: status superseded by 0022.
- `docs/hld.md`: date; "6.2 Degradation" (the paid reranker, then local, then none, ADR 0022); "10. Architecture
  decisions" (0009 superseded, 0022 added); "11. Risks and technical debt", shared-CPU VPS row.
- `docs/lld.md`: date; section 1, the local rerank library's row (ADR 0022, the fallback level); section 2,
  ModelGateway `rerank`, ModelRouter and Reranker rows; section 3 "Configuration" (the rerank paid entry's price and
  no `params`; "Production chains", the rerank chain); section 4, `trace_spans` (the rerank span names the level);
  6.2 "Daily budget" (a rerank's estimate, its settle at the estimate); 6.3 "Agent run", new "Rerank" item; 6.6
  "Circuit breaker" (the shared window includes the paid entry); 6.12 "Eval run" ("Spend", the step report's rerank
  levels, the targeted run's per-run line); section 8, `/dash/` headline and "Estimated cost" (rerank spans left
  out); section 9, `TIMEOUT_RERANK`'s note; section 11, the HLD-indexed ADRs list.
- `task.md`: Status "in progress".
