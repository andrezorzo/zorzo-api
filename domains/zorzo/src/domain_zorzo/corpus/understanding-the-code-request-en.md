---
doc_key: understanding-the-code-request-en
title: "Understanding the code, part 1: zorzo-api and the path of a question"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/understanding-the-code-request/
updated: 2026-12-10
reviewed_by_owner: true
series: Understanding the code
part: 1
---
# Two repositories, one workspace

The site's code lives in two public GitHub repositories under the MIT license (ADR 0010): zorzo-api holds the
backend, the infrastructure and the design documents, and zorzo-site the static front. This part follows a question
through zorzo-api; part 2 covers its tools, ingest, evals, dashboard and the rest, and part 3 covers zorzo-site.

zorzo-api is one uv workspace, its members listed at `zorzo-api/pyproject.toml:22`: the generic core (the
`rag_core` package), four apps built into three images, and the domain package (ADR 0012).

Inside the core, the services hold the rules and reach the outside only through ports, and only the adapters open
connections. The core never imports the API, ingest or evals app, or a domain, the domain never imports an adapter,
and the dashboard never imports the core: import contracts in `zorzo-api/pyproject.toml` hold this in CI.

The `DOMAIN` setting picks the domain package, loaded at startup by `load_domain` at
`zorzo-api/packages/core/src/rag_core/domain.py:84`, so another domain is another folder, not a change to the core
(ADR 0011).

# The API app

The API is a FastAPI app in `zorzo-api/apps/api/`. `create_app` at `zorzo-api/apps/api/src/rag_api/main.py:204`
validates the settings, loads the domain and wires the adapters into the core's services, so a bad setting stops it
before it serves.

`POST /api/v1/ask` is `ask` at `zorzo-api/apps/api/src/rag_api/ask.py:133`. It runs the gate first, so a refusal is
a plain HTTP error, and only then opens the stream: Server-Sent Events through sse-starlette, which brings the
heartbeat, the disconnect and the framing (ADR 0005).

Each step of a run is an event, one Pydantic model per kind. Those models are the source of the stream's JSON
Schema in `zorzo-api/contracts/`: `sse_schema` at `zorzo-api/packages/core/src/rag_core/events.py:267` generates
it, and a test fails when the committed file drifts. One fan-out sends each event to the stream, the stored trace
and LangSmith.

# The agent graph

The agent is a bounded LangGraph state machine in `zorzo-api/packages/core/src/rag_core/agent/` (ADR 0006): fixed
steps, fixed edges and a cap on every loop, never a loop where the model picks the next step.

`build_graph` at `zorzo-api/packages/core/src/rag_core/agent/graph.py:99` wires them: guard, route, cache,
retrieve, the tool step when the intent declares tools, assess, an optional reformulate, answer, verify and an
optional repair, with exits to abstain, decline, contact and a search-only answer.

Each step is a function that calls the services, which reach it through LangGraph's runtime context, and returns
only the state it changes.

> A model failure never raises: the run is marked degraded and ends with a search-only answer.

Only the conversation outlives a run: `checkpointer` at `zorzo-api/packages/core/src/rag_core/agent/memory.py:13`
keeps it in Postgres by session id, with a serializer limited to plain types (ADR 0001). Only `rag_core.agent`
imports LangGraph.

# Retrieval

`retrieve` at `zorzo-api/packages/core/src/rag_core/services/retrieval.py:114` embeds the question, searches one
corpus version and reranks the hits. The search is hybrid in one SQL query, pgvector's similarity and Postgres
full-text search in each language fused by reciprocal rank fusion, in `search` at
`zorzo-api/packages/core/src/rag_core/adapters/pgvector_store.py:158`.

The corpus lives in the same Postgres as everything else (ADR 0001), in our own tables rather than LangChain's
vector store, so every chunk carries its corpus version and activating a version is atomic (ADR 0013). The
embeddings come from bge-m3 in Ollama on the same machine (ADR 0008). The rerank is a chain (ADR 0022):

1. a paid reranker through the model gateway, within the daily budget,
2. then a local cross-encoder on ONNX,
3. then the fused order, so a failed level never fails the question.

# The model gateway

Every model call goes through `ModelGateway` at `zorzo-api/packages/core/src/rag_core/services/gateway.py:237`.
Each stage (route, rerank, answer, judge) has a chain in `zorzo-api/config/models.yaml`.

The gateway walks it: each free entry not cooling down, then the paid entry if its estimate fits what the day's
budget and the request have left, reserved in Postgres before the call and settled after it. Every call runs under
the request's deadline, and an exhausted chain raises, which the graph turns into a search-only answer.

The calls go through one LiteLLM Router, in `LiteLLMModels` at
`zorzo-api/packages/core/src/rag_core/adapters/litellm_models.py:79`: one model group per entry, LiteLLM's timeouts
and cooldowns, and no retry or fallback of its own, since the gateway walks the chain (ADR 0016). Which providers
may serve production depends on their terms (ADR 0017, which supersedes ADR 0007).

# Verification and the answer cache

The answer model writes a contract: claims, each citing passages by number. `cite` at
`zorzo-api/packages/core/src/rag_core/services/verification.py:137` maps the numbers to chunk ids, or to a tool's
source, and drops a claim that cites nothing or a passage the request never had.

A judge model then labels each claim against the passages it cites, and only those. An unsupported claim is
removed, so is a claim linking outside the allowed hosts, and a canary hidden in the prompt blocks an answer that
leaks it; a repair step may rewrite a failed answer.

`AnswerCacheService` at `zorzo-api/packages/core/src/rag_core/services/answer_cache.py:47` replays the verified
claims of a close enough earlier question: a nearest-neighbour search in Postgres filtered by language, corpus
version and models config in one query (ADR 0014), so new data never replays an old answer. A cache failure is a
miss, never a failed question.

# Gate and guard

`Gate` at `zorzo-api/packages/core/src/rag_core/services/gate.py:35` is what a question passes before the stream
opens:

- the Turnstile bot check, which fails closed,
- the normalization and length cap,
- and the rate limits, kept in Postgres.

The daily budget is not a refusal: after the gate the route asks the gateway's mode, and a spent budget answers
search-only.

The guard defends the agent in layers. Its first, `check_input` at
`zorzo-api/packages/core/src/rag_core/services/guard.py:73`, scores the question with Llama Prompt Guard 2, run
locally by `zorzo-api/packages/core/src/rag_core/adapters/prompt_guard.py`, so a blocked attack costs no model
call.

Passages enter the prompt marked as untrusted, the tools are read-only, and verification checks the output. Each
block is a row of the defense log, written in the background without the question, which the defenses page reads.
