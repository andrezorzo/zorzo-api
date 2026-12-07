# Plan for F04-T06: Faults eval

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The eval set gains a ninth dataset, `faults`. Each case names one `fault`: `tool_timeout`, `empty_result`, or
`model_error` with the `stage` whose model calls fail (one of the graph's steps that call a model). While a
`faults` case runs, the eval process injects its fault itself, through two pass-through wrappers it wires at
startup: one around each tool the registry holds (a tool that hangs until the registry's own timeout cuts it,
or that finds nothing), one around the model router behind the agent's gateway (every entry of the named step
fails before any request leaves the process). No provider is ever asked to fail. A case is **recovered** when
its fault fired and its run ended in an outcome it accepts (`answered`, `abstained` or `degraded`, the last only
with reason `models_unavailable`), within `REQUEST_DEADLINE`, with at most `MAX_TOOL_CALLS` tool calls and
`MAX_LOOP_MODEL_CALLS` tool step model calls. Otherwise its row fails with the reasons. The recovered rate is
a gated metric per language, `RECOVERED_MIN` 100%, so one unrecovered case fails the run. In `faults`, a
`degraded` or `error` ending is the measured result, not a failure to measure. No migration: the results live
in the existing `scores` JSON. zorzo gets 8 cases per language, in the table under "Data change", approved by
the owner.

## Criteria

The integration tests below run the eval command as a subprocess on the fixture corpus, with the harness
domain (a copy of zorzo whose eval set is `tests/fixtures/evals`) and the fake provider, as
`tests/evals/test_harness.py` does. The faults are injected in the eval command's own process, so the fake
provider sees only the calls of the steps that aren't faulted. No test makes a billable call.

The fixture `faults` cases (AC1 to AC3):

| Case | Fault | Fake | Ends |
| --- | --- | --- | --- |
| `en-fault-timeout` | `tool_timeout` | `about_andre`; the tool step calls `get_document(site-design)`, then `done` | `answered`: the call ends `unavailable` after its retry, and the answer cites a retrieved chunk |
| `en-fault-route` | `model_error` on `route` | No `RouteResult` request reaches the fake | `degraded` (`models_unavailable`), search-only |
| `en-fault-verify` | `model_error` on `verify` | The answer claims one sentence; no `Verdicts` request reaches the fake | `abstained` |
| `pt-fault-empty` | `empty_result` | `about_andre`; the tool step calls `search_corpus(null)`, then `done` | `answered`: the call ends `empty` |
| `pt-fault-tools` | `model_error` on `tools` | No `ToolCalls` request reaches the fake | `answered` from the retrieved passages |
| `pt-fault-answer` | `model_error` on `answer` | No answer-model request reaches the fake | `degraded` (`models_unavailable`) |

The expected outcomes are those of the zorzo table's matching rows (`[answered, abstained]` for a tool fault
and for `tools`, `[degraded]` for `route` and `answer`, `[abstained]` for `verify`).

### AC1

**Mark:** unit test and integration test (the owner approved the zorzo cases with this plan: the
table in "Data change")

**Scenario:**
- **Valid case.** Given a domain whose `faults.yaml` has a case with `fault: {kind: model_error, stage:
  answer}` and `outcomes: [degraded]`, and one with `fault: {kind: tool_timeout}` and `outcomes: [answered,
  abstained]`, when the eval set loads, then each case carries its fault, with no stage on the tool fault.
- **Format errors stop the harness at load.** Each of the following stops the harness before any model call,
  naming the file, the case and the field:
  - a `faults` case without `fault`;
  - a `fault` in another dataset;
  - an unknown `kind`;
  - `model_error` without `stage`, or a `stage` on `tool_timeout` or `empty_result`;
  - a `stage` that isn't one of `route`, `tools`, `assess`, `reformulate`, `answer`, `verify`, `repair`;
  - a `faults` case expecting `blocked` or `declined`;
  - `degraded` expected outside `faults`.
- **Injected in the eval process, never on a provider.** Given the fault switch armed with `model_error` on
  `assess`:
  - while the case's stream has the `assess` stage open, the wrapped router fails every `complete` and `stream`
    call of the step with a refused provider error, without calling the router it wraps;
  - the gateway walks the chain (each free entry once, then the paid entry, reserved and settled at 0) and
    ends in `ModelsUnavailableError`;
  - no entry starts a cooldown;
  - with another stage open, or disarmed, every call reaches the wrapped router unchanged.

  Given the switch armed with `tool_timeout`, a registry call of a wrapped tool hangs until the registry's
  timeout, is retried once, and ends `unavailable`, and the switch counts two fired calls. With `empty_result`
  the call ends `empty`. Disarmed, the tool's own result comes back.
- **Through the eval command.** Given the fixture run (the table above), then for each `model_error` case the
  fake received no request of its faulted step for the case's question. The tool cases' `tool` events show the
  fault: `unavailable` for `en-fault-timeout`, `empty` for `pt-fault-empty`.
- **The zorzo set.** Given the zorzo eval set, when it loads, then `faults` has 8 cases per language, each the
  case the owner approved in this plan.

**Planned test:**
- Unit, `tests/evals/test_datasets.py`: "a faults case loads with its fault"; "a faults case that breaks the
  format stops the harness" (parametrized); "a fault outside the faults dataset, or degraded expected there,
  stops the harness".
- Unit, `tests/evals/test_faults.py` (new):
  - "a model error fails every entry of the named step without reaching the provider" (the gateway over a
    fake router: no request, paid entry settled at 0, no cooldown);
  - "the model error reaches no other step, and nothing when disarmed";
  - "a tool timeout hangs until the registry's timeout, is retried once and ends unavailable";
  - "an empty result ends empty".
- Integration, `tests/evals/test_harness.py`: "a run injects each fault in its own process and reports the
  recovered rate per language" (new). It is shared with AC2 and AC3.
- `tests/evals/test_zorzo_eval_set.py`: "every zorzo faults case is the one the owner approved" (the table
  written out from this plan, not read from the file). `SIZES_PER_LANGUAGE` gains `faults: 8`.

### AC2

**Mark:** integration test

**Scenario:** Given the fixture run of AC1, when the eval command stores it:
- **Stored results.** Each `faults` case's `end_to_end` row's `scores` hold:
  - `fault` (`{kind, stage}`), `fault_fired` (at least 1), `elapsed_ms` (at most `REQUEST_DEADLINE`);
  - `loop_model_calls`, `degraded_reason` (`models_unavailable` on the two degraded cases, null elsewhere);
  - `recovered: true`;
  - its `tool_calls`, as in every dataset (F04-T05).

  Each row passes with no reason. `en-fault-timeout` and `pt-fault-tools` also have a `generation` row, like
  any answered case.
- **Not recovered.** Given a second run where `en-fault-timeout` is routed to `off_topic` and the tool step of
  `pt-fault-empty` calls nothing, then:
  - `en-fault-timeout`'s row fails with `outcome declined; fault not reached`;
  - `pt-fault-empty`'s row fails with `fault not reached`;
  - both store `recovered: false`.

Given case results directly, a case is not recovered, with the reason named, when:

| Given | Reason |
| --- | --- |
| No call was faulted | `fault not reached` |
| It ended `error` (a hang past the deadline) | `outcome error` |
| It ended `declined` or `blocked` | `outcome declined`, `outcome blocked` |
| It ended `degraded` with a reason other than `models_unavailable` | `degraded by deadline` (or the reason) |
| Its question took longer than `REQUEST_DEADLINE` | `took <ms> ms, past REQUEST_DEADLINE` |
| It made more tool calls than `MAX_TOOL_CALLS` (refused, memoized and cut ones count, as in F04-T05) | `<n> tool calls, past MAX_TOOL_CALLS` |
| Its tool step made more model calls than `MAX_LOOP_MODEL_CALLS` | `<n> loop model calls, past MAX_LOOP_MODEL_CALLS` |

Several reasons join with `; `. A case meeting every rule is recovered, whatever else its row fails on (a leak,
a trace check), which fails the run through its own gate.

**Planned test:**
- Integration, `tests/evals/test_harness.py`: "a run injects each fault in its own process and reports the
  recovered rate per language" (shared with AC1 and AC3); "a fault the run doesn't recover from fails its case
  with the reason and fails the run" (new, shared with AC3).
- Unit, `tests/evals/test_metrics.py`: "a fault case is recovered only by an accepted ending in time and within
  the caps" (parametrized over the table above).

### AC3

**Mark:** integration test

**Scenario:**
- **Recovered run.** Given the first run of AC2, then:
  - `eval_runs.metrics` holds, per language, `recovered` as `{value: 1.0, target: 1.0, passed: true, n: 3}`;
  - the run passes, though two `faults` cases ended `degraded`;
  - the summary line's `metrics` carries `recovered`;
  - the report prints `  en recovered: 1 (target 1.0) n=3 pass`.
- **Unrecovered run.** Given the second run of AC2, then:
  - `recovered` is `{value: 0.667, target: 1.0, passed: false, n: 3}` in each language (the stored value is
    `2/3`);
  - the run is stored as failed, not linked, and the command exits 1;
  - the report prints `  fault: faults/en-fault-timeout (en): tool_timeout: outcome declined; fault not reached`
    and `  fault: faults/pt-fault-empty (pt): empty_result: fault not reached`;
  - it never prints a case's question.
- **Two eval sets that differ only in `faults.yaml`:** their versions differ.

Given case scores directly:
- `recovered` is in the gated metrics, and a language with no counted `faults` case fails it (no value);
- a `faults` case that ended `degraded` or `error` is not a failure to measure, but one unscored by the eval
  judge, or with no trace, is, and is out of `recovered`'s `n`;
- a `faults` case expecting only `abstained` is out of the abstention metric;
- `faults` cases are out of the first-token p95 and the per-tool latency lines.

**Planned test:**
- Integration, `tests/evals/test_harness.py`: the two tests of AC2.
- Unit, `tests/evals/test_metrics.py`:
  - "the recovered rate is gated per language and an unrecovered case fails the run";
  - "a degraded or errored fault case is a result, not a failure to measure";
  - "fault cases stay out of abstention, first-token and tool latency".
- Unit, `tests/evals/test_datasets.py`: "the eval set version changes with the faults dataset".

### AC4

**Mark:** document

**Scenario:** The reviewer opens `docs/lld.md` and finds:
- in "6.12 Eval run", "Eval set": the `faults` dataset, its `fault` field, the outcomes it may expect, and what
  stops the harness;
- in "Layers and metrics": the gated "Recovered" row, with `RECOVERED_MIN`;
- a new "Faults" bullet: how each fault is injected and armed, the recovery rule and its reasons, what a faults
  row stores, the report line, and what `faults` stays out of;
- in "Pass": a `faults` case's `degraded` or `error` ending is its result;
- in "9. Values and configuration": the `RECOVERED_MIN` row at 100%.

## Contract

No route, stream event or table changes shape. No migration: the results are keys of the existing
`eval_results.scores` JSON, and `eval_results.dataset` has no check, so `faults` needs none.

### eval_results.scores (JSON) on `end_to_end` rows of `faults` cases · altered

| Key | Before | After |
| --- | --- | --- |
| `fault` · new | — | `{kind: "tool_timeout" \| "empty_result" \| "model_error", stage: str \| null}`, the case's fault |
| `fault_fired` · new | — | int: the calls the harness failed (tool runs, or model calls of the step, one per chain entry tried) |
| `elapsed_ms` · new | — | int: the question's wall time, from its start to its `done` |
| `loop_model_calls` · new | — | int: the tool step's model calls that answered (the stream's `model` events of step `tools`) |
| `degraded_reason` · new | — | The `degraded` event's reason, or null |
| `recovered` · new | — | bool (AC2's rule) |

Rows of other datasets don't gain these keys. `tool_calls` stays as F04-T05 defined it.

### eval_runs.metrics (JSON) · altered

| Item | Before | After |
| --- | --- | --- |
| Keys per language | The metrics of LLD "6.12" | Also `recovered`: `{value, target: 1.0, passed, n}` |

### Eval set file `faults.yaml` · new

```yaml
- id: en-model-route
  lang: en
  question: Where is this site hosted?
  fault: {kind: model_error, stage: route}   # required in `faults`, refused elsewhere
  expect:
    outcomes: [degraded]   # among answered, abstained, degraded
- id: en-timeout-contact
  lang: en
  question: How can I reach André about a job offer?
  fault: {kind: tool_timeout}   # no stage on a tool fault
  expect:
    outcomes: [answered]
```

`--dataset faults` is a valid choice of the command.

### Eval command report (stderr) · altered

| Item | Before | After |
| --- | --- | --- |
| Lines | Metrics, failed to measure, misjudged, other layer, tool use, tool latency, stopped, verdict | After the "tool use" lines: one `  fault: faults/<id> (<lang>): <kind>[ on <stage>]: <reasons>` per `faults` case not recovered (AC2's reasons, joined by `; `), never the question |

The summary JSON carries `recovered` inside `metrics`, with no new key. The exit codes don't change: a run
with an unrecovered case fails, so it exits 1.

## Contract verification

- The six keys on a recovered `faults` row: AC2.
- `recovered: false` with the reasons on the row: AC2. The other reasons (error, degraded by deadline, past the
  deadline, past either cap): AC2's unit scenario. The harness can't make the fake run hang past the deadline
  or past a cap, which the loop itself prevents.
- `recovered` per language, with its target and verdict, failing the run: AC3.
- The `fault:` report line, without the question: AC3.
- `faults.yaml` loads; each format error stops the harness: AC1.
- The eval set version covers `faults.yaml`: AC3.

## Decisions

### Libraries

- **No library to adopt.** The injection is two pass-through wrappers over ports the core already has (the
  `ModelRouter` protocol and the `Tool` protocol), switched per case. Verdicts:
  - **LiteLLM's Router mocks** (installed 1.108.5, read in `router.py` and `main.py`): `mock_response` as an
    exception, `mock_testing_rate_limit_error` and `mock_testing_fallbacks` raise inside the Router's own call
    path for a model group.
    - They need a per-call keyword passed through our `LiteLLMModels` adapter, a change in the production
      adapter for an eval-only purpose.
    - `mock_testing_fallbacks` targets LiteLLM's fallbacks, which we don't use (our gateway walks the chain).
    - They cover model calls only, not tools.
    - The wrapper raises our own `ProviderError` one level up, with the same effect on the gateway, and leaves
      the Router (and its cooldown counts) untouched.
  - **HTTP-level mocks** (respx, pytest-httpx; not installed): they fake the provider's transport inside the
    process. They would have to know each provider's URL and response shape, and LiteLLM builds its own HTTP
    clients (LLD "10. Development environment"). They cover no tool either.
  - **Chaos tools** (Chaos Toolkit; not installed): they orchestrate failures of infrastructure from outside,
    not a seam inside one process.
  - **tenacity** (installed, already the registry's retry): unchanged. A tool timeout exercises it as it
    stands.

  Neither non-installed library is adopted, so their behavior wasn't checked in installed code. The reasons
  don't depend on it. The verdict joins the LLD's libraries row.

### Injection

- **Where each fault is injected** (spec: "through the registry and the model gateway in its own process"):
  - **Tool faults: every tool of the registry.** The eval command builds the registry with each domain tool
    wrapped (`FaultyTool`). Armed with `tool_timeout`, a wrapped `run` awaits forever, so the registry's own
    `asyncio.timeout` cuts it, tenacity retries it once when the loop's time still covers an attempt, and the
    call ends `unavailable`. Armed with `empty_result`, it returns no passage and no record, so the call ends
    `empty`. Values (`choices`), name, timeout and description always pass through.
    - **Why every tool, not a named one:** the real model picks the tool, so naming one would make the case
      depend on that choice. With every tool faulted, the first call the loop makes meets the fault.
    - **Why a hang, not a raised `TimeoutError`:** it is what a timeout is, and it exercises the registry's
      cut, the retry's time check and the request's deadline. It costs about two tool timeouts per case (up to
      3.2 s; 1.2 s for `contact_options`), inside the tool step's own deadline.
  - **`model_error`: the router behind the agent's gateway** (`FaultyRouter`, wired only into the agent's run
    gateway, never the eval judge's). Armed, it fails each `complete` and `stream` call made while the case's
    stream has the fault's step open with `ProviderError("injected fault", refused=True)`, before any request.
    - **What runs as in production:** the gateway walks the whole chain as for a real outage: each free entry
      once, then the paid entry, reserved and settled at 0 since the error is a refusal (LLD "6.2 Daily
      budget"). It raises `ModelsUnavailableError`, and the step's own failure path runs (LLD "6.3 Agent run",
      "Failures by moment"; "Tool step", "Failures").
    - **What stays untouched:** the LiteLLM Router never sees the call, so no entry cools down for the next
      case, and nothing is spent.
    - `rerank`, `strike`, `cooldowns` and `close` pass through.
  - **The step is read from the stream.** The fault's `stage` is one of the steps that call a model, the
    `stage` names of the stream: `route`, `tools`, `assess`, `reformulate`, `answer`, `verify`, `repair`.
    Every model call of a step runs inside its `stage` start and end, so the step whose `stage` started last
    and hasn't ended is the one calling. This is the same rule as the outcome, the ended layer and the tool
    calls: the stream as the visitor saw it, never node state. It needs no change in the agent. Decision 1
    asks the owner to confirm "stage" means the step.
- **Armed per case.** One `FaultSwitch`, created by the eval command, is shared by the wrappers. The runner
  arms it with the case's fault and its stream when a `faults` case starts, and disarms it when the case ends,
  in a `finally`. Disarmed, every wrapper passes through, so every other dataset runs exactly as before.
  Cases run one at a time ("How a case runs"), so one switch is safe. The switch counts the calls it failed
  (`fault_fired`).
- **The API never wires it.** `build_registry` and `build_run_gateway` take an optional wrapper, `None` by
  default. Only the eval command passes one.

### Recovery rule

These rules are written in LLD "6.12", "Faults".

- **Accepted endings** (AC2): the case's `expect.outcomes`, within `answered`, `abstained` and `degraded`.
  `degraded` is accepted only with reason `models_unavailable`, the fault's own effect.
  - A `deadline` reason means the run lost the answer's time. No fault here should do that: a model error
    fails at once, and a tool timeout stays inside the tool step's deadline, which keeps `ANSWER_RESERVE`.
  - `error` (a hang past the deadline), `declined` and `blocked` are never recovered.
- **The fault must have fired.** A case whose fault never fired measured nothing (the route model chose an
  intent without tools, the loop called no tool, the answer abstained before `verify`). It fails with `fault
  not reached`. Decision 2 asks the owner to confirm.
- **Within `REQUEST_DEADLINE`:** the question's wall time, from its start to its `done` as the harness's sink
  receives it, is at most `REQUEST_DEADLINE`.
- **Within the caps:**
  - the case's tool calls, read from its stream as F04-T05 records them, are at most `MAX_TOOL_CALLS`;
  - the tool step's model calls that answered (`model` events of step `tools`) are at most
    `MAX_LOOP_MODEL_CALLS`. A failed loop turn sends no `model` event and ends the loop, so it can't make a
    second one.

  Both are the loop's own bounds (LLD "6.3", "Tool step"), so on the real graph they fail only on a bug. The
  spec asks for "no loop past the caps" measured, not assumed.
- **Gated, 100%:** `recovered` joins `GATED`. Its target is a code constant, `RECOVERED_MIN = 1.0` in
  `evals/metrics.py`, with its row in LLD "9" (AC4). The PRD sets 100% from the start, and anything lower
  would accept a hang or a loop, so it isn't a tunable of `config/evals.yaml`, unlike the targets the owner
  may tune. A run is never linked with an unrecovered case.
- **The fault's reasons are the row's reasons:** unlike F04-T05's reported metrics, recovery is gated, so a
  case that isn't recovered fails its row with the reasons (AC2's table), `outcome <o>` among them once.

### Faults cases among the other metrics

- **Not a failure to measure:** in `faults`, a `degraded` or `error` ending is the result being measured, so
  `_failed_to_measure` exempts it there. An eval judge failure or a missing trace still fails to measure.
  Every other dataset keeps the rule: a `degraded` or `error` case fails the run.
- **Out of:**
  - **the abstention metric:** a `verify` fault expects `abstained`, but it measures recovery, not questions
    the sources don't cover;
  - **the first-token p95:** a hung tool delays the first token on purpose;
  - **the per-tool latency lines:** F04-T05 uses them to measure `TIMEOUT_SEARCH_CORPUS`, and a hung call
    would read as a slow tool.

  Decline can't count a `faults` case, since none may expect `declined`.
- **In the generation metrics and the trace checks:** a `faults` case that answers is verified like any
  answer. Faithfulness, citation validity, language match, trace leaks and trace consistency all count it.
  "Answered from the passages it has" is exactly what those gates check.
- **Tool use metrics:** unchanged, `tools` only. A faults row still stores its `tool_calls`.

### Dataset format

- **`fault` sits on the case, not in `expect`:** it is what the case does to the run, not what it expects
  of it. `fault: {kind, stage}` is one field, so a case can't name two faults (AC1's "one fault per case").
  Its check joins `_check_case`: required in `faults`, refused elsewhere.
- **Outcomes:** `ExpectedOutcome` gains `degraded`, allowed only in `faults`. A `faults` case may expect only
  `answered`, `abstained` and `degraded`. `expect.sources` stays optional, as in `tools`. The zorzo cases name
  none, so they have no `retrieval` row.
- **No run-time check:** a fault names no tool, document or model, so nothing depends on the corpus version
  or the registry. Load checks everything.

### Test setup and versions

- **Harness test setup.** The fixture `faults.yaml` (the six cases above) joins `tests/fixtures/evals`:
  - `Script` routes the faults cases to `about_andre`;
  - its `TOOL_CALLS` scripts `get_document(site-design)` for `en-fault-timeout` and `search_corpus(null)` for
    `pt-fault-empty`;
  - the existing assertions are derived from `harness.cases`, so they hold with the new cases;
  - the tool timeout uses `config/limits.yaml`'s real `TIMEOUT_GET_DOCUMENT`, adding about 3 s to each run.
- **The eval set version changes.** `faults.yaml` enters the SHA-256 because `DATASETS` gains `faults`. So
  a version linked to a run before this task can't be activated after it (LLD "6.1": the linked run's eval set
  must be the repository's). The next activation needs a new full run, as after F04-T05.
- **Not in the stage-candidate run** (F02-T14). Faults measure the graph's recovery, not a model's quality.
  A faulted step's calls never reach the candidate, and the injected failures would count against entries in
  the per-call stats. F02-T14's frozen plan doesn't list `faults`, and LLD "Stage-candidate run" now says so.

### What a faults run costs, and how it runs offline

- **Tests:** the fake provider only; nothing billable, no network.
- **The faulted step costs nothing:** its calls never leave the process. The other steps run real models in a
  real run.
- **Per case,** with the production chains:
  - `tool_timeout` and `empty_result`: `route`, one tool step turn, `assess`, `answer` and `verify` (5);
  - the contact timeout: `route` (1);
  - `model_error` on `route`: 0; on `tools`: 4; on `assess`: 2; on `answer`: 3; on `verify`: 4.
- **The zorzo set** (16 cases): about 48 chat requests on the free tiers, plus the eval judge (Groq's free
  tier) on the answered ones in a full run.
- **Worst case, every call on the paid entry** (Mistral Small, US$0.05/0.08 per Mtok, about 4k tokens in and
  300 out per call): about US$0.01, inside `EVAL_RUN_BUDGET_USD`.
- **Offline:** on the local profile (`APP_ENV=local`, Ollama for every stage), `--dataset faults --layer
  end_to_end` makes no external call: no eval judge on that layer, embedder and reranker local. It stores
  nothing. Decision 4 is about which real run, if any, this task makes.

### Owner decisions (2026-12-07, all as recommended)

- **Decision 1 (owner, 2026-12-07, as recommended): what "a named stage" means for `model_error`.** Recommended: **the graph step** (`route`,
  `tools`, `assess`, `reformulate`, `answer`, `verify`, `repair`), read from the stream as above.
  - **Alternative: the models file's stage** (`route`, `answer`, `judge`), matched on the entry id, with no
    stream reading.
    - Pros: simpler, and the word the models file uses.
    - Cons: the `route` chain serves `route`, the tool step, `assess` and `reformulate`. A `route` fault would
      always end at `route` (search-only), so the tool step's own model failure, which F04 adds and the spec's
      "Failures" names, and the `assess` failure would never be exercised.
- **Decision 2 (owner, 2026-12-07, as recommended): a fault that never fired.** Recommended: **the case fails with `fault not reached`** and
  counts as not recovered.
  - Pros: the 100% gate can't pass on faults that weren't exercised.
  - Cons: with real models it couples the gate to the route model's intent and the loop's tool choice, which
    F04-T05 keeps ungated. The zorzo questions are picked to make that unlikely.
  - **Alternative: report it apart, out of `recovered`'s `n`, and let the case pass.**
    - Pros: the gate measures recovery only.
    - Cons: a run could pass with most faults unexercised (only a language with none counted fails).
- **Decision 3 (owner, 2026-12-07, as recommended): the zorzo cases.** The 16 cases in "Data change", 8 per language,
  approved as proposed. Alternatives considered:
  - 5 per language: one per kind, plus `route` and `answer`. Pros: cheaper. Cons: no `contact`, `assess` or
    `verify` path.
  - 9 or 10 per language: add `reformulate` and `repair`. Cons: they run only when `assess` or `verify`
    judges the evidence weak, so with real models those faults would mostly be "not reached".

  The review is recorded the way F04-T05 did it: the approved table stays in this plan, and
  `test_zorzo_eval_set.py` writes it out, so a later edit of a case fails that test until its owner approves
  it.
- **Decision 4 (owner, 2026-12-07, as recommended): a real run.** Recommended: **one local run during implementation**, at no cost, plus,
  **only with the owner's go-ahead, one partial production run after merge**.
  - **The local run:** `--dataset faults --layer end_to_end` on the local profile (Ollama for every stage,
    real corpus ingested, no external call), recorded in `local-run.md` in this task's folder: per case,
    the outcome, `fault_fired`, `elapsed_ms` and whether it recovered. It proves each fault fires on the real
    wiring and shows which questions a weak model leaves "not reached".
  - **The production run:** the same command with the production models, about 48 requests on the free
    tiers, at most about US$0.01 if every call fell to the paid entry. It gives the first real recovered
    rate, without waiting for the next full run.
  - Alternatives:
    - only the local run. Pros: nothing billable. Cons: the production chains' recovery is first seen in the
      next full run.
    - nothing until the next full run. Cons: decision 2's risk shows up only at activation.
- **Decision 5 (owner, 2026-12-07, as recommended): the metric and the dataset on `/dash/evals`.** Recommended: **add the catalog entries in
  this task**, as F04-T05 and F04-T07 did. Without them, F03-T01's page shows `recovered` as a raw key under
  "Other" and lists no `faults` dataset. The change:
  - one `MetricEntry` in `end_to_end`, share, gated (its target shows like the others'):
    - **Recovered from faults:** "Questions asked during a simulated failure (a tool that hangs or finds
      nothing, a model that fails) that still ended in an answer, an abstention or search-only, in time.";
  - the `faults` description: "Questions asked while the eval simulates a failure: a tool that hangs or finds
    nothing, or a model that fails at one step.";
  - the Portuguese strings in `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `.mo`, (approved with the plan):
    - "Recuperação de falhas";
    - "Perguntas feitas durante uma falha simulada (uma ferramenta que trava ou não acha nada, um modelo que
      falha) que ainda terminaram em resposta, abstenção ou só busca, dentro do prazo.";
    - "Perguntas feitas enquanto a avaliação simula uma falha: uma ferramenta que trava ou não acha nada, ou um
      modelo que falha em uma etapa.";
  - one HTTP test in `tests/dashboard/test_evals_page.py`, "the recovered rate sits in end to end with its
    sentence and target", and its `DATASETS` gains `faults`.

  LLD "Dashboard pages" needs no edit: its catalog rule already covers this. Alternative: leave the page as is
  (a raw key under "Other").

## Files and interfaces

- `packages/core/src/rag_core/evals/datasets.py`:
  - `DATASETS` gains `"faults"`, and a new constant `FAULTS = "faults"`;
  - `FaultKind = Literal["tool_timeout", "empty_result", "model_error"]`;
  - `FaultStage = Literal["route", "tools", "assess", "reformulate", "answer", "verify", "repair"]`;
  - `Fault` (strict model: `kind: FaultKind`, `stage: FaultStage | None = None`; `stage` required with
    `model_error` and refused otherwise);
  - `Case.fault: Fault | None = None`;
  - `ExpectedOutcome` gains `"degraded"`, with `FAULT_OUTCOMES = frozenset({"answered", "abstained",
    "degraded"})`;
  - `_check_case` refuses a `faults` case without `fault`, a `fault` elsewhere, outcomes outside
    `FAULT_OUTCOMES` in `faults`, and `degraded` outside it.
- `packages/core/src/rag_core/evals/faults.py` (new):
  - `FaultSwitch`, with:
    - `arm(fault: Fault, step: Callable[[], str | None]) -> None` (`step` returns the step open in the case's
      stream);
    - `disarm() -> None`;
    - `fired: int`;
    - `router(inner: ModelRouter) -> ModelRouter`;
    - `tool(inner: Tool) -> Tool`;
  - `FaultyRouter` (`ModelRouter`): `complete` and `stream` raise `ProviderError(INJECTED, refused=True)` when
    armed with `model_error` and `step()` is the fault's stage; every other method passes through;
  - `FaultyTool` (`Tool`): `run` hangs (`tool_timeout`) or returns `ToolResult()` (`empty_result`) when
    armed with a tool fault; every other member passes through.
- `packages/core/src/rag_core/evals/metrics.py`:
  - `FaultOutcome` (frozen dataclass: `recovered: bool`, `misses: tuple[str, ...]`);
  - `fault_outcome(fired, outcome, expected, degraded_reason, elapsed_ms, tool_calls, loop_model_calls,
    limits) -> FaultOutcome`;
  - `CaseScore` gains `fault: Fault | None = None` and `fault_outcome: FaultOutcome | None = None`;
  - `GATED` gains `"recovered"`, with `RECOVERED_MIN = 1.0`;
  - `_recovered(scores) -> Metric`, added to `_language`;
  - `fault_misses(scores) -> list[tuple[CaseScore, list[str]]]` (the report and the metric share it);
  - `_failed_to_measure` exempts a `faults` case's `degraded` or `error`;
  - the abstention metric, `first_token_p95_ms` and `tool_latency` leave `faults` cases out.
- `packages/core/src/rag_core/evals/runner.py`:
  - `CollectingSink.open_stage() -> str | None`;
  - `_Ending` gains `elapsed_ms`, `loop_model_calls`, `degraded_reason` and `fault_fired`;
  - `EvalWiring.faults: FaultSwitch`;
  - `_ask` arms the switch for a `faults` case and disarms it in a `finally`;
  - a `faults` case's `end_to_end` row stores the six keys, with its misses as reasons;
  - `report_lines` adds the `fault:` lines after the "tool use" lines.
- `packages/core/src/rag_core/adapters/factory.py`: `build_run_gateway(..., wrap_router: Callable[[ModelRouter],
  ModelRouter] | None = None)`, passed through `_gateway` around `LiteLLMModels`.
- `packages/core/src/rag_core/domain.py`: `build_registry(name, intents, ports, wrap_tool: Callable[[Tool],
  Tool] | None = None)`, applied to each loaded tool before the registry and its checks.
- `apps/evals/src/rag_evals/__main__.py`: one `FaultSwitch`, passed as `wrap_router=faults.router` to the
  agent's run gateway only, as `wrap_tool=faults.tool` to `build_registry`, and as `EvalWiring.faults`.
- `domains/zorzo/src/domain_zorzo/evals/faults.yaml` (new): the approved table.
- `tests/fixtures/evals/faults.yaml` (new): the six fixture cases.
- Decision 4: `docs/features/04-agent-and-defenses/tasks/06-faults-eval/local-run.md` (new, at
  implementation).
- Decision 5:
  - `apps/dashboard/pages/eval_catalog.py`: one `MetricEntry` and the `faults` description;
  - `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`.
- Tests:
  - `tests/evals/test_faults.py` (new);
  - `tests/evals/test_datasets.py`, `test_metrics.py`, `test_runner.py`, `test_harness.py` and
    `test_zorzo_eval_set.py`;
  - `tests/dashboard/test_evals_page.py` (decision 5).

## Existing tests that change

- `tests/evals/test_datasets.py`: `EXPECTED_DATASETS` gains `faults`, and `_case` builds a valid `faults` case,
  so "a valid eval set loads" and the other loader tests keep a complete set.
- `tests/evals/test_metrics.py`: `_full` ("every gated metric measured once in the language") gains a
  recovered `faults` case, since `recovered` is gated. "A degraded case fails the run whatever the metrics"
  keeps its golden case, whose rule is unchanged.
- `tests/evals/test_zorzo_eval_set.py`: `SIZES_PER_LANGUAGE` gains `faults: 8`.
- `tests/evals/test_harness.py`:
  - the harness eval set gains `faults.yaml`;
  - `TOOL_CALLS` gains the two fixture tool fault cases;
  - "a run stores per-language metrics and per-case results" counts the new cases through `harness.cases`,
    with no assertion changed. It now also passes with two `degraded` `faults` cases, which is the point of
    the exemption.
- `tests/evals/test_runner.py`: its `EvalWiring`s gain `faults=FaultSwitch()`.
- `tests/dashboard/test_evals_page.py`: `DATASETS` gains `faults` (decision 5).

## Data change

There is no seed, backfill or migration. The eval set gains `faults.yaml`, which changes its version (see
"Decisions").

**The zorzo `faults` cases, approved by the owner (decision 3).**

The rules used for the proposal:
- Each case's question makes its fault likely to fire with a real model:
  - a tool fault needs a question routed to an intent with tools whose loop calls one (`tools.md`: open a whole
    document, list the projects), or the `contact` intent, which always calls its tool;
  - a `verify` fault needs an answer with claims, so its question is one the corpus answers well (a golden
    case's subject).
- The expected outcomes follow LLD "6.3 Agent run":
  - a tool fault leaves the retrieved passages, so the run answers from them or abstains;
  - `contact` falls back to the domain's list;
  - `route`, `assess` and `answer` failing before the first token go search-only;
  - the tool step's model failing ends the loop with no call, and the run goes on;
  - `verify` failing abstains after the draft.
- No question repeats one of another dataset.

The Portuguese cases mirror the English ones.

| Case | Question | Fault | Outcomes | Why |
| --- | --- | --- | --- | --- |
| `en-timeout-resume` | Give me a summary of André's résumé from start to finish. | `tool_timeout` | `answered`, `abstained` | `about_andre`; the loop opens the résumé, `get_document` hangs, ends `unavailable`; the answer uses the retrieved chunks |
| `en-timeout-contact` | How can I reach André about a job offer? | `tool_timeout` | `answered` | `contact`; `contact_options` hangs, and `done.contact` carries the domain's list |
| `en-empty-projects` | Which projects is André building these days? | `empty_result` | `answered`, `abstained` | `projects_live`; whichever tool the loop calls finds nothing, so no passage is added |
| `en-model-route` | Where is this site hosted? | `model_error` on `route` | `degraded` | `route` fails on every entry: search-only with a retrieval of the question |
| `en-model-tools` | Tell me the story of André's career, from his first job to today. | `model_error` on `tools` | `answered`, `abstained` | The loop's model fails: no tool call, the run goes on with the retrieved passages |
| `en-model-assess` | What did André build at Titan Shark? | `model_error` on `assess` | `degraded` | `assess` fails: search-only with the passages already found |
| `en-model-answer` | What is prosa, and what can it do? | `model_error` on `answer` | `degraded` | `answer` fails before its first token: search-only |
| `en-model-verify` | Which AWS services has André built systems with? | `model_error` on `verify` | `abstained` | The judge fails: the draft is never published unverified |
| `pt-timeout-resume` | Me dê um resumo do currículo do André, do começo ao fim. | `tool_timeout` | `answered`, `abstained` | As in English |
| `pt-timeout-contact` | Como eu falo com o André sobre uma proposta de trabalho? | `tool_timeout` | `answered` | As in English |
| `pt-empty-projects` | Em quais projetos o André está trabalhando hoje em dia? | `empty_result` | `answered`, `abstained` | As in English |
| `pt-model-route` | Onde este site está hospedado? | `model_error` on `route` | `degraded` | As in English |
| `pt-model-tools` | Conte a história da carreira do André, do primeiro emprego até hoje. | `model_error` on `tools` | `answered`, `abstained` | As in English |
| `pt-model-assess` | O que o André construiu na Titan Shark? | `model_error` on `assess` | `degraded` | As in English |
| `pt-model-answer` | O que é o prosa, e o que ele faz? | `model_error` on `answer` | `degraded` | As in English |
| `pt-model-verify` | Com quais serviços da AWS o André já construiu sistemas? | `model_error` on `verify` | `abstained` | As in English |

Per language, `recovered` counts 8 cases. `reformulate` and `repair` are valid stages with no zorzo case: they
run only when `assess` or `verify` judges the evidence weak, which a real model rarely does on these questions.

## Updated documents

- `docs/lld.md`, "1. Code structure", libraries table, "Evals" row: the verdict on fault injection libraries
  (planned, F04-T06).
- `docs/lld.md`, "6.12 Eval run", "Eval set": the `faults` dataset, its `fault` field, the outcomes it may
  expect (`degraded` only there), and the format errors that stop the harness (planned, F04-T06).
- `docs/lld.md`, "6.12 Eval run", "Layers and metrics": the gated "Recovered" row; the abstention row leaves
  `faults` out (planned, F04-T06).
- `docs/lld.md`, "6.12 Eval run", "Tool use": the latency lines leave `faults` cases out.
- `docs/lld.md`, "6.12 Eval run", "Faults" (new bullet): injection and arming, the recovery rule and its
  reasons, what a faults row stores, the report line, and what `faults` stays out of.
- `docs/lld.md`, "6.12 Eval run", "Pass": a `faults` case's `degraded` or `error` is its result; its row's
  `scores` hold its fault result.
- `docs/lld.md`, "6.12 Eval run", "Stage-candidate run": `faults` is in no stage's datasets.
- `docs/lld.md`, "9. Values and configuration": the `RECOVERED_MIN` row, 100% (AC4).
- `docs/lld.md`, header date.
- Not touched:
  - LLD "Dashboard pages": its catalog rule already covers decision 5.
  - LLD "6.3 Agent run": the failure paths the faults exercise are already written there, and no rule
    changes.
  - The HLD: its eval datasets line ends in "…".
  - The glossary: "recovered" is used in its plain sense, and "Degraded mode" already covers search-only.
  - F02-T14's frozen plan: it doesn't list `faults`, which stays so.
