# Plan for F04-T01: Tool registry and the tool step, with `get_document`

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The agent graph gains one node, `tools`, between the first `retrieve` and `assess`, entered only by intents that declare `tools` in `intents.yaml`. Its loop asks the `route` stage's chain which tools to call (structured output narrowed to the intent's tools and their argument values), runs the calls through a core registry that refuses anything outside them, memoizes repeats and bounds every call, and merges the results into the passage set that `assess`, `answer` and `verify` read. Each call is a `tool` event at start and end and a tool span in `trace_spans`. The only tool built here is the domain's `get_document`, which returns a document's chunks in order, so its claims cite chunks and are verified like any other. zorzo's `about_andre`, `about_system` and `projects_live` declare it; F04-T02 adds the other tools.

## Criteria

All HTTP tests below drive `POST /api/v1/ask` with the zorzo domain, the fixture corpus (`faq-en`, `site-design`, the Portuguese narrative) and the scripted fake OpenRouter, as `tests/api/test_answer.py` does. The tool step's model call is scripted by its schema title (`ToolCalls`). Every stream is read with `tests/contract/sse.py`, so each one is also checked against the schema and the ordering rules.

### AC1

**Mark:** HTTP test

**Scenario:** Given the fixture corpus active, when a visitor asks a question that `route` sends to `about_andre`, the tool step's first turn asks `get_document` with `site-design`, its second turn chooses `done`, `assess` finds the evidence sufficient, the answer cites passages that are `site-design`'s chunks and the judge labels them supported, then:
- the tool step's request offered only `get_document`, with the active version's `doc_key`s as its argument values;
- the stream sends `tool` with status `start`, then `ok`, argument `site-design`, and the document's chunk ids in order;
- the passages of the answer request start with that document's chunks, in order;
- the claims cite those chunks, with verdict `supported`, and the run ends `answered`.

When a new corpus version with one more document is then activated, the next question's tool step offers that version's `doc_key`s, the new one included.

**Planned test:** HTTP, `tests/api/test_tools.py`, "a tool intent opens a document with get_document and its claims cite the document's chunks" and "the document values follow the active corpus version". Also:
- `tests/evals/test_trace_checks.py`, "a cited chunk a tool returned is consistent with the trace" (unit), since the eval's gated trace consistency must accept such an answer;
- `tests/core/test_tools.py`, "the core names no tool" (`named_in_core`).

### AC2

**Mark:** HTTP test

**Scenario:** Given a question routed to `about_andre` (which declares only `get_document`), when the tool step's turn asks for a call outside its schema, in two cases:
- `get_document` with `no-such-doc`, a value not among the version's documents;
- `github_activity`, a tool the registry doesn't hold;

then:
- the request offered only `get_document`;
- the stream sends `tool` `start` and then `refused`, with no chunks; the name is `get_document` in the first case and null in the second, and the argument is null in both (what the model wrote never reaches the stream);
- no document is read, the tool step makes no second model call, and the run goes on to `assess` and `answer` and ends `answered`;
- the stored trace has a tool span with status `refused`.

**Planned test:** HTTP, `tests/api/test_tools.py`, "a call outside the intent's tools or their values is refused without running and ends the step" (parametrized by the two cases). The third case, a tool the registry holds but the intent doesn't declare, can't arise with zorzo's one tool: `tests/core/test_tools.py`, "a registered tool the intent doesn't declare is refused without running" (unit, two fake tools).

### AC3

**Mark:** HTTP test

**Scenario:** Given a question routed to `about_andre`:
- **Tool cap.** With `MAX_TOOL_CALLS` set to 2 for the test, when a turn asks for three different documents, only the first two run (two `start`/`ok` pairs, no third `tool` event) and no second turn is asked.
- **Model-call cap.** When every turn asks for one new document, the step makes `MAX_LOOP_MODEL_CALLS` model calls and runs that many calls, then stops.
- **Repeat.** When a turn asks for the same document twice, the second call's end event carries the same chunks with `cached` true, the document is read once, and no second turn is asked.
- **No new passage.** When the document asked for has every chunk among the retrieved passages already, the call ends `ok` and no second turn is asked.
- **Deadline.** When the step's model call hangs, the step ends at its deadline and the run still goes through `assess` and `answer` and ends `answered`, not search-only.
- **Longest path.** A tool call, then weak evidence (`reformulate`), then an unsupported answer (`repair`), ends `answered` with no `recursion_limit` log.
- **Nothing found.** A question that retrieves no passage, with a step that chooses `done`, abstains without calling `assess`.

**Planned test:** HTTP, `tests/api/test_tools.py`: "the step stops at MAX_TOOL_CALLS", "the step stops at MAX_LOOP_MODEL_CALLS", "a repeated call returns the memoized result and ends the step", "a call that adds no passage ends the step", "the step ends at its deadline and the run still answers", "the longest path of a tool intent stays under the recursion backstop", "with no passage and no tool result the run abstains".

### AC4

**Mark:** HTTP test

**Scenario:** Given a question routed to `about_andre`:
- **Tool failure.** When `get_document` fails with a transient store error on both attempts, or hangs past `TIMEOUT_GET_DOCUMENT` on both, the call ends `unavailable` after one retry. The retrieved passages stay, and the run answers from them (`answered`, no `degraded`).
- **Loop model failure.** When the step's model call fails on every chain entry, no `tool` event is sent, and the run answers from the retrieved passages (`answered`, no `degraded`).

**Planned test:** HTTP, `tests/api/test_tools.py`, "a failing tool leaves the retrieved passages and the run answers" (parametrized: store error, hang) and "a loop model failing on every entry ends the step with no call".

### AC5

**Mark:** HTTP test

**Scenario:** Given the run of AC1, the stream's `tool` events validate against the regenerated `sse-v1.schema.json` and its ordering rules:
- each end follows the `start` with its `i`, at most once;
- every `tool` event comes before the first `token` and `claim`.

The stored trace then holds:
- one `trace_spans` row per call, `step` `tool`, with the tool, its argument, its status, `cache_hit` and its time, after the `tools` row's start;
- the `tool` events in the payload, with their chunk ids.

The database refuses a tool span without a known status and a step span with one. The time per step on `/dash/` lists `tools` after `rerank` and doesn't count tool spans as a step.

**Planned test:**
- HTTP, `tests/api/test_trace.py`, "each tool call is stored as a tool span".
- Contract, `tests/contract/test_ordering.py`: accepts a stream with tool calls, refused and cut ones included; rejects an end with no start, two ends of one call, and a `tool` after a `token`.
- Schema, `tests/schema/test_migrations.py`, "a tool span needs a known status and another step's span has none".
- HTTP, `tests/dashboard/test_activity_page.py`, "tool spans are not a step in the time per step".

### AC6

**Mark:** document

**Scenario:** The reviewer finds:
- in `config/limits.yaml`: `max_tool_calls: 3`, `max_loop_model_calls: 2`, `timeout_get_document: 1.5` and `recursion_limit: 13` (owner decisions below);
- in `docs/lld.md`: the entries this plan writes (see "Updated documents"), turned from "planned (F04-T01)" to existing in the task's PR. Sections 2, "5. Stream events", "6.3 Agent run" and "6.5 Tools" record the tool registry, the tool step, the `tool` event and `get_document`.

The app refuses to start without the new limits, since the `Limits` fields are required (`tests/core/test_limits.py` loads the real file).

## Contract

### tool · server → client · new

| Item | What it is |
| --- | --- |
| Who receives | The visitor's stream of the request. The trace recorder gets the same event: the stored trace keeps it redacted and turns each end into a tool span. LangSmith's sink ignores it (see "Decisions") |
| Authentication | The request's gate (unchanged) |
| Confirmation | None |
| Errors | None: a failed call is an end event with status `unavailable` |

**Payload.**

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `i` | integer | yes | The call's number in the request, from 0; a call's `start` and end share it |
| `name` | string or null | yes | The tool's name. Null only on a refused call whose name is not a tool the registry holds |
| `argument` | string or null | yes | The validated argument (a `doc_key` here). Null for a tool with no argument and on every refused call |
| `status` | `start`, `ok`, `empty`, `unavailable`, `refused` | yes | `start` when the call starts; one of the other four when it ends |
| `ms` | integer or null | yes | On the end: the call's time (0 when refused or memoized). Null on `start` |
| `cached` | boolean or null | yes | On the end: the result was the request's memoized one, or later a tool's own cache (F04-T03). Null on `start` |
| `chunks` | integer[] | yes | On the end: the chunk ids the call returned, in order (empty when the tool returns no chunks, or on `start`) |

`additionalProperties: false`, like every event. The schema's description gains the ordering rules below. F04-T03 may add `fetched_at` as an optional field (allowed before launch, LLD "Stream events").

### stage · server → client · changed

| Item | Before | After |
| --- | --- | --- |
| `name` | `guard` … `repair`, `finish` | Also `tools` |

### Stream ordering rules · changed

| Before | After |
| --- | --- |
| `done` last and once; `blocked` and `error` followed only by `done`; `degraded` followed only by its `retrieval` hits; tokens before the first claim; the cached answer's shape | Also: a `tool` end follows the `start` with its `i`, at most one end per call (a `start` with no end is a call the deadline cut); every `tool` event comes before the first `token` and `claim` |

### trace_spans · zorzo Postgres · changed

Migration `0011_tool_spans`: Django model fields and `CheckConstraint`s, no hand-written SQL.

| Column | Type | Null | Default | Note |
| --- | --- | --- | --- | --- |
| `tool` | text | yes | — | The tool's name on a tool span; null on other spans and on a refused call that named no registered tool |
| `argument` | text | yes | — | The validated argument; null for no argument, on refused calls and on other spans |
| `status` | text | yes | — | `ok`, `empty`, `unavailable` or `refused` on a tool span; null on other spans |
| `cache_hit` | boolean | yes | — | On a tool span: the memoized result, or a tool's own cache |
| `fetched_at` | timestamptz | yes | — | When a live tool fetched its data; null until F04-T03 (`github_activity`) |

Constraints:
- `trace_spans_tool_status_check`: `status` is null or one of the four.
- `trace_spans_tool_span_check`: `(step = 'tool') = (status IS NOT NULL)`.

No new index or key. A tool span: `step` `tool`, `started_at` at its `start`, `latency_ms` its `ms`, `model`, `provider`, `fallback_reason`, `tokens_in` and `tokens_out` null, `cost_usd` 0.

### public_traces.payload · zorzo Postgres · changed (JSON content; no column or migration)

`events` gains the `tool` events (start and end), redacted like every stored event (their strings are registry names and enum values). Traces written before keep no `tool` event.

## Contract verification

- `tool` start/ok with argument and chunks: AC1. `refused` with the name rule and a null argument: AC2. `cached` on a repeat: AC3. `unavailable`: AC4. `empty` is a store result with no chunk: `tests/core/test_tools.py` (unit), since no fixture document is empty.
- `stage` `tools`: AC1 (the stream's stages) and the changed stage-order tests.
- The new ordering rules: AC5 (contract tests), and every tool stream of AC1–AC4 through `tests/contract/sse.py`.
- `trace_spans` tool rows and both `CHECK`s: AC5. `fetched_at` is always null here: proved by F04-T03.
- Stored `tool` events: AC5.

## Decisions

**Library verdict** (read in the installed code of the main checkout's venv, 2026-12-05; nothing executed but two throwaway probes, below):
- **LangGraph's `ToolNode` (langgraph-prebuilt 1.1.1): discarded.**
  - A call to an unknown tool returns an error `ToolMessage` ("is not a valid tool, try one of …") and the loop goes on. The spec refuses it and ends the step.
  - It runs every call of a turn at once (`asyncio.gather`), with no per-request cap, memo, timeout or retry of its own.
  - It reads `tool_calls` from an `AIMessage` in a messages state, which the graph doesn't keep (only the conversation is stored).
- **`bind_tools` and `with_structured_output` (langchain-core 1.8.4): not applicable.** They are methods of a LangChain chat model; the base `with_structured_output` raises `NotImplementedError`. The graph's model calls go through the `ModelGateway` and the LiteLLM Router (ADR 0016), which already does schema-bound calls, fallbacks and spend.
- **`create_react_agent`: discarded by ADR 0006** (the free loop).
- **LangChain `BaseTool` as the `Tool` protocol: discarded.** It brings callbacks, run managers and string error handling (`ToolException`) we would not use, and its `args_schema` would be rebuilt per corpus version anyway. Our protocol has six small members.
- **LiteLLM native tool calling (`tools=`): discarded.** Support varies across the free chain, and the JSON-mode entries (`json_mode` params, F02-T14) take no tool list. Native calls also carry their arguments as strings, which would need the same validation.
- **tenacity 9.2.1 (2026-10-07, already in `uv.lock` through langchain-core): adopted** for the tool's one retry. It becomes a direct, pinned dependency of the core: `AsyncRetrying` with `stop_after_attempt(2)` combined with our own stop (the loop's deadline must leave the tool's whole timeout), `wait_random(0, TOOL_RETRY_JITTER)`, `retry_if_exception_type((TimeoutError, ToolUnavailableError))` and `reraise=True`. The only rule that stays ours is the time-left stop.
- **What stays ours:** the loop (a few dozen lines in one node), the registry (argument check, memo, events) and the loose-read schema. That is what the spec's refusal, caps and events need, and no library above does it.

**The loop's model call**
- **One schema, two readings.** The `ToolCalls` model sent to the provider is narrowed through Pydantic's callable `json_schema_extra`: `calls[]` of `{tool: enum of the intent's tools, argument: enum of their values or null}`, all required, `additionalProperties: false`. The gateway validates the reply against the same class, whose fields are loose (`tool: str`, `argument: str | None`). So an entry that ignores the schema (JSON mode, or a provider that doesn't enforce it) reaches the registry and is refused, as AC2 requires. With strict validation it would be a schema miss: retried, then the chain moves on, and the attempt never shows in the trace. A probe in the scratchpad confirmed both readings on pydantic 2.14.4. No gateway or port change.
- **No `maxItems` in the schema.** Not every provider's strict mode takes it, and a provider that refuses the schema would fail every entry with a 400. The loop keeps the cap itself: a turn's calls past `MAX_TOOL_CALLS` are dropped, not refused.
- **A turn returns a list of calls, and `done` is the empty list.** With one call per turn, `MAX_LOOP_MODEL_CALLS` (2) would make `MAX_TOOL_CALLS` (3) unreachable.
- **The argument enum is one flat union** of the intent's tools' values, and the registry checks the pair. With one tool it is the same schema as a per-tool `anyOf`, and it works on more providers. F04-T02 may move to `anyOf` if a model mixes values across tools.
- **Prompt:** a new domain prompt, `tools.md`, with exactly the slots `$tools` (each tool's description and its values with their labels, built by the core from the registry) and `$passages` (the passage set so far, in the same `<passage>` tags as `answer`). The user message is JSON: the standalone question and the calls made so far with their statuses (guard layer `L3`, LLD "6.4"). Every domain has the file, since `with_canary`, the leak check and `model_config_version` iterate every prompt. The `sample` test domain gets a short one.
- **Step name `tools`** in the `stage` and `model` events and the span, so the loop's model cost lands on the `tools` span. A loop model call is one gateway call, whatever entries it tries.

**Graph and passages**
- **Placement.** `retrieve` → `tools` → `assess`, once per run. After `reformulate`, the second `retrieve` goes to `answer` as today and keeps the tool passages: the state holds them apart (`tool_passages`) and the set is refitted. For a tool intent, the first `retrieve` doesn't abstain on an empty result; the "no passage at all" rule runs after the step, on the merged set. `RELEVANCE_FLOOR` and `ASSESS_SKIP_SCORE` (off until M3) read the best retrieved passage only, and apply only when the step added nothing.
- **Merge.** Tool passages go ahead of the retrieved ones, in call order, one copy per chunk id. The set is then fitted to `CONTEXT_MAX_TOKENS` (`fit_passages`), so an opened document pushes retrieved passages out. "A call that adds no new passage" means the fitted set's ids didn't change. That covers a repeat, a document already retrieved, and one that no longer fits.
- **Search-only keeps the retrieved hits** (`ctx.found`): a tool passage has no rank score for the `retrieval` event.
- **Sequential calls.** A turn's calls run one after another: the "no new passage" rule depends on order, and the events stay simple. The `i` field leaves room for parallel calls later without a contract change.

**Registry**
- **Protocol:** `name`, `description`, `argument` (its name, or None), `timeout`, `choices(corpus_version)` (the values with labels) and `run(argument, corpus_version) -> ToolResult` (the passages). The registry builds the Pydantic argument model per version (a `Literal` of the values) and keeps the values per corpus version. A tool whose values can't be read within the step's deadline is left out of the turn (logged at `warning`); with none left, no model call. The values are warmed at API startup for the active version, best effort.
- **"The active version's documents" means the request's corpus version.** The API serves the active one; an eval run measures a candidate, and its `get_document` must offer that version's documents.
- **The domain builds its tools.** `domain_<name>.tools.build_tools(ports)` gets `ToolPorts(store, limits)`. `rag_core.domain.load_tools` imports the module dynamically (the core never imports a domain) and returns no tools when it is absent. At startup, an intent naming a tool the registry lacks raises `DomainError`. `domain-zorzo` gains the workspace dependency on `rag-core`, and a new import contract keeps the domain off `rag_core.adapters`: the LLD rule existed, but the domain had no code until now.
- **Memo key:** the tool's name and its validated argument (a tuple key). Validation makes the argument canonical, so no normalization of our own.
- **Statuses:** `ok` with passages, `empty` without, and `unavailable` after the retry (a timeout or `ToolUnavailableError`) or at once on any other error, logged at `error` with the type only. `refused` comes before running.
- **A refused call sends `start` then `refused`,** like every call (AC5: start and end for each call), with `ms` 0. It never echoes model text: the name only when it is a registered tool, the argument never. The model's free text would otherwise be a channel to the page and to the stored trace (the same reason the spec gives for fixed labels).

**Stream, trace and dashboard**
- **The end event carries `chunks`.** The eval's trace consistency (gated, LLD "6.12") requires every cited chunk to be among the trace's `retrieval` hits. A `get_document` chunk isn't, so the check now also reads the `tool` events' chunks. F04-T04 can mark tool passages on `/dash/t/<id>` from the same field.
- **No new source kind in `claim`:** `get_document` returns chunks, cited by chunk id. The site already renders a cited chunk from `corpus.json` (its title, heading and link), whether or not it was a `retrieval` hit. Until F04-T04, the trace page numbers citations from the `retrieval` hits only, so a cited `get_document` chunk shows there without its number.
- **Tool spans are a `step` of their own (`tool`).** The time per step on `/dash/` skips them (their time is inside `tools`) and orders `tools` after `rerank`. The trace page's timeline shows them as plain rows until F04-T04 details them.
- **LangSmith:** the `tools` stage and its model calls reach the run tree like any step. Tool calls as child runs of kind `tool` are left out (no criterion asks for them).
- **The answer cache** stores runs that used `get_document` as usual (spec "Answer cache").

**Owner decisions** (approved as recommended, 2026-12-05):
- **Decided: `RECURSION_LIMIT` from 12 to 13.** The longest path grows by one step: guard, route, cache, retrieve, tools, assess, reformulate, retrieve, answer, verify, repair, verify is 12 steps. A throwaway probe on langgraph 1.2.21 with a checkpointer showed that a limit of 12 runs 11 steps and stops a run of 12 with `GraphRecursionError`. Without the change, that path would abstain and log `recursion_limit` at `error`. **Decided:** 13, the same "longest path plus one" margin as today; AC3's longest-path test guards it.
- **Decided: `TIMEOUT_GET_DOCUMENT` = 1.5 s (new, `limits.yaml`) and `TOOL_RETRY_JITTER` = up to 0.2 s (code).** LLD "9" has no timeout for `get_document`. **Decided:** 1.5 s, as `TIMEOUT_SEARCH_CORPUS` on the same store with a heavier query. The jitter is a small fraction of it, so that a retry still fits the step.
- **Decided: the step's deadline is the deadline of the steps before `answer`, less `TIMEOUT_ROUTE`.** Without that margin, a step that uses its time to the reserve leaves `assess` nothing: the run would go search-only (`deadline`), against AC3 ("answers with what it has"). **Decided:** keep one `route`-stage call's time for `assess`, as written in LLD "6.3", "Tool step".
- **Decided: `get_document`'s metadata.** The spec says it returns "metadata (title, kind, language, link) and its chunks". As planned: the title and authority ride on every chunk passage, as on a retrieved chunk; kind and language label each value in the step's prompt; the link reaches the visitor through each cited chunk's `source_url` in `corpus.json`. No passage exists outside a chunk, so `claim.sources` stays chunk ids, and the claim field for a passage that isn't a chunk (`tool:<name>:<arg>`, format recorded in LLD "6.5") is designed by F04-T02, the first task that sends one, as an optional field. **Decided:** as planned.
- **Decided: the note naming a missing source** (spec "Failures": an `unavailable` or empty result read by the answer prompt) **moves to F04-T03.** T03's AC3 is the first criterion that asks for it, and it needs a new `answer` prompt slot. Here an unavailable `get_document` just leaves the retrieved passages. **Decided:** defer to T03.
- **Decided: `fetched_at` enters `trace_spans` now** (null until T03), so the tool span's shape needs one migration, not two (each is the high-risk merge tier). **Decided:** now.

## Files and interfaces

- `packages/core/src/rag_core/tools.py` (new):
  - `Choice(value, label)`, `ToolResult(passages)`, `ToolUnavailableError`, `ToolPorts(store, limits)`;
  - the `Tool` protocol;
  - `ToolRegistry(tools)`: `names`, `menu(names, corpus_version, deadline_at) -> Menu`, `warm(corpus_version)`, `session(sink) -> ToolSession`;
  - `ToolSession.call(menu, tool, argument, deadline_at) -> CallOutcome`, which validates, memoizes, runs with timeout and the tenacity retry, and sends the `tool` events;
  - `TOOL_RETRY_JITTER_S`.
- `packages/core/src/rag_core/services/tool_loop.py` (new):
  - `tool_calls_schema(menu) -> type[ToolCalls]` (loose fields, narrowed `json_schema_extra`);
  - `run_tool_step(question, retrieved, *, menu, session, ask, limits, deadline_at) -> ToolStep` (tool passages, calls made, why it ended);
  - `merge_passages(tool_passages, retrieved, max_tokens)`.
- `packages/core/src/rag_core/services/prompts.py`: `tool_messages(template, question, calls, *, tools, passages)`.
- `packages/core/src/rag_core/events.py`:
  - `Tool` event, with `ToolStatus` (in `EVENTS`);
  - `tools` in `StageName`;
  - the ordering rules in `ORDERING`.
- `packages/core/src/rag_core/domain.py`:
  - `Intent.tools: tuple[str, ...] = ()`;
  - `Prompts.tools`, and the slot check for `tools.md` (`$tools`, `$passages`);
  - `load_tools(name, ports) -> list[Tool]`;
  - `check_domain` also checks the intents' tools against the registry's names.
- `packages/core/src/rag_core/limits.py`: `max_tool_calls`, `max_loop_model_calls` (≥ 1), `timeout_get_document` (> 0).
- `packages/core/src/rag_core/ports/__init__.py`:
  - `VectorStore.documents(version) -> list[DocumentInfo]` and `VectorStore.document_chunks(version, doc_key) -> list[SearchHit]`;
  - `DocumentInfo`;
  - `SpanRow` gains `tool`, `argument`, `status`, `cache_hit`, `fetched_at` (default None).
- `packages/core/src/rag_core/adapters/pgvector_store.py`: the two reads (chunks ordered by id; the store's unavailable error as the search raises it).
- `packages/core/src/rag_core/adapters/trace_store.py`: `INSERT_SPAN` with the five columns.
- `packages/core/src/rag_core/services/trace.py`: `TraceRecorder` opens a call on `tool` `start` (by `i`) and writes its `SpanRow` on the end.
- `packages/core/src/rag_core/agent/`:
  - `state.py`: `tool_passages`, `tools_ran`;
  - `context.py`: `AgentServices.tools` and `AgentContext.tools` (the registry), plus the request's `ToolSession`;
  - `graph.py`: the `tools` node, `_after_retrieve` to `tools` for a tool intent's first pass, `_after_tools`;
  - `nodes.py`: `tools_step`; `retrieve_step` keeps the tool passages and leaves the empty-result abstention to the step on a tool intent's first pass.
- `packages/core/src/rag_core/evals/trace_checks.py`: `consistency` counts the `tool` events' chunks as found.
- `packages/core/pyproject.toml`: `tenacity` pinned (9.2.1).
- `apps/api/src/rag_api/main.py` and `ask.py`: build the registry at startup (`load_tools` with the vector store and limits), check it against the intents, warm it, pass it to `AgentServices`.
- `apps/evals/src/rag_evals/__main__.py`: the same in `_wiring`, on the run's version.
- `apps/dashboard/data/models.py` and `data/migrations/0011_tool_spans.py`: the `TraceSpan` fields and the two `CheckConstraint`s.
- `apps/dashboard/pages/activity.py`: `tools` in `STEP_ORDER`; `STEPS_SQL` skips `step = 'tool'`.
- `domains/zorzo/`:
  - `src/domain_zorzo/tools/__init__.py`: `build_tools(ports)`;
  - `src/domain_zorzo/tools/get_document.py`: `GetDocument`, with values from `documents`, each labeled "title (kind, lang)", and chunks fitted to `CONTEXT_MAX_TOKENS`; a store failure raises `ToolUnavailableError`;
  - `src/domain_zorzo/prompts/tools.md`;
  - `src/domain_zorzo/intents.yaml`: `tools: [get_document]` on `about_andre`, `about_system`, `projects_live`;
  - `pyproject.toml`: `rag-core` dependency.
- `config/limits.yaml`: `max_tool_calls: 3`, `max_loop_model_calls: 2`, `timeout_get_document: 1.5`, `recursion_limit: 13`.
- `pyproject.toml`: the import contract "the domain never imports core adapters".
- `contracts/sse-v1.schema.json`: regenerated (`uv run python -m rag_core.events`).
- `tests/fixtures/domains/domain_sample/prompts/tools.md`: the required prompt.
- Tests: `tests/api/test_tools.py` (new), `tests/core/test_tools.py` (new), plus the changes below.

## Existing tests that change

- `tests/fakes/openrouter.py`: an unscripted request with schema title `ToolCalls` answers `{"calls": []}` (done), so every existing test of a tool intent runs the step with no call. The alternative is a schema miss walking the whole chain, the paid entry included.
- `tests/api/test_answer.py`: the two stage-order assertions gain `tools` after `rerank`, since `about_andre` now declares `get_document`.
- `tests/contract/sse.py` (the new ordering rules), `tests/contract/test_ordering.py` (tool cases), `tests/contract/test_sse_schema.py` (the event set gains `tool`).
- `tests/test_architecture.py`: five import contracts kept, not four.
- `tests/schema/test_migrations.py`: `trace_spans` expected columns gain the five.
- `tests/core/test_guard.py`, `tests/core/test_models_config.py`, `tests/evals/test_runner.py`, `tests/evals/test_trace_checks.py`: `Prompts` gains `tools`.
- `tests/core/test_graph.py`, `tests/core/test_stream_draft.py`: `AgentContext` gains the registry.
- `tests/core/test_vector_store.py`: the two new reads.
- `tests/core/test_trace_recorder.py`, `tests/core/test_trace_store.py`: tool spans.
- `tests/core/test_intents.py`, `tests/core/test_domain.py`: the `tools` field, the unknown-tool and `tools.md` startup checks.

## Data change

None. `model_config_version` changes (the intents' `tools`, the `tools.md` prompt and the limits), so the answer cache starts empty at deploy, as with any limits change. Existing spans keep the new columns null.

## Updated documents

- `docs/hld.md`, header: date. "Core and domain", "Agent graph" row: the `tools` step for the intents that declare them.
- `docs/lld.md`, section 1, libraries table: the "Agent" row gains the verdict above. New row "Tool call retry": tenacity.
- `docs/lld.md`, section 2:
  - the "Tool registry" piece;
  - the domain package reads through the ports it gets, plus the diagram arrow and the import rule;
  - VectorStore `documents` and `document_chunks` (planned);
  - the core modules line.
- `docs/lld.md`, section 3:
  - "Security", guard layer `L4`: what the tool step enforces;
  - "Concurrency and idempotency", "Tools": the memo key and the per-version values;
  - "Configuration", "Domain values": the intent's `tools`, the startup checks and `tools.md`.
- `docs/lld.md`, section 4: `trace_spans` tool spans; the stored trace keeps the `tool` events.
- `docs/lld.md`, "5. Stream events": the `tool` row and the new ordering rule.
- `docs/lld.md`, "6.3 Agent run":
  - "Routing": the intent's tools;
  - new "Tool step";
  - "Limits per request": its pointer;
  - "Retries": the tool's retry;
  - "Repeats": as an alteration `planned`;
  - "Evidence": tool intents.
- `docs/lld.md`, "6.4 Answer contract and verification", "Untrusted text in a prompt": the tool step's call.
- `docs/lld.md`, "6.5 Tools": the registry, the passages of a tool and the `tool:<name>:<arg>` id format, and the `get_document` row.
- `docs/lld.md`, "6.12 Eval run", trace consistency row: the `tool` events' chunks count.
- `docs/lld.md`, section 8, "Time per step": `tools` in the order, tool spans skipped.
- `docs/lld.md`, section 9:
  - `RECURSION_LIMIT` 13;
  - new `TIMEOUT_GET_DOCUMENT` and `TOOL_RETRY_JITTER`;
  - `CONTEXT_MAX_TOKENS` also caps `get_document`;
  - `MAX_LOOP_MODEL_CALLS` and `MAX_TOOL_CALLS` point to "Tool step".
- `docs/features/04-agent-and-defenses/tasks/01-tool-registry-and-tool-step/task.md`: Status "in progress".
