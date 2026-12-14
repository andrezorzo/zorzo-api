# Review nits (F04-T02)

Findings the reviews raised that were not applied. None changes behavior.

## Simplify

- `search_corpus` re-embeds the standalone question on each call: `retrieval.pipeline` calls `search` without
  the request's `ctx.vectors` memo. Passing the memo through (a `vectors` field on the scope, or on `Search`)
  saves one embedder call per tool search; it touches the `ToolScope` contract, which F04-T03 would have consumed; F04-T03 is cancelled (2026-12-05), so nothing blocks it.
  **Status (F02-T18):** dropped: fixed in F04-T02's review round 2 (`ToolScope.vectors` carries the request's memo).
- `search_corpus` with a null argument and the intent's own kinds repeats the retrieval `retrieve` already ran
  (search and rerank); returning the retrieved hits in that case would save both.
  **Status (F02-T18):** fix in F02-T27: return the hits `retrieve` already has. Fixed in zorzo-api #254. (F02-T27)
- `list_projects` reads every document of the version per call and filters `status` in Python; a store query
  with `WHERE status IS NOT NULL`, or a memo per `(corpus_version, language)`, would cut it.
  **Status (F02-T28):** sent to F02-T32: a kept read per version would let `list_projects` answer from it when the store fails, instead of ending `unavailable` (owner, 2026-12-10).
  **Status (F02-T32):** accepted risk (residual-risk.md)
- The mirrored-pair rule (`<base>-<lang>`) now lives in `list_projects` (Python) and in the pgvector search SQL,
  with different tie-breaks; a shared core helper (or `VectorStore.documents(lang=...)`) would keep one rule.
  **Status (F02-T27):** sent to F02-T32: one rule would give `list_projects` and the search one tie-break, so another twin can be picked.
  **Status (F02-T32):** accepted risk (residual-risk.md)
- `retrieval.pipeline` repeats `retrieve`'s search-then-rerank without the stages.
  **Status (F02-T27):** fixed in zorzo-api #254: the pipeline calls `retrieve` with no sink, so each half is a stage only with one.
- `search_corpus` wraps any exception in `ToolUnavailableError`, partly duplicating the registry's catch-all;
  kept so a search failure gets the one retry.
  **Status (F02-T28):** kept: the registry retries only `ToolUnavailableError`, so the wrap still gives a search failure its retry.
- `ContactOptions` takes its timeout from a code constant while the other tools read `limits` (owner decision
  2 of the plan).
  **Status (F02-T18):** dropped: the plan's owner decision 2.
- The contact intent has its own node, state flag (`contact_due`) and record-to-option mapper beside the tool
  step; the flag is derivable from the routed intent's action. A tools-only run of the tool step, or a
  domain-supplied reply mapper, would avoid a second tool path. Plan-fixed shape.
  **Status (F02-T18):** dropped: plan-fixed shape (sse-v1); a change would be a new contract version.
- `contact_options` goes through timeout, retry, memo and a `tool` event for data already in memory; the plan
  makes it a registry tool on purpose (one path, visible in the trace).
  **Status (F02-T28):** kept: it is still a registry tool on purpose (one path, visible in the trace).
- `claim` splits citations into `sources` (chunks) and `tool_sources`, losing the order across the two; one
  tagged list would be simpler. Plan-fixed contract (sse-v1).
  **Status (F02-T18):** dropped: plan-fixed contract (sse-v1); a change would be a new contract version.
- `Passage = SearchHit | ToolPassage` is narrowed by type tests in several places; separate state keys for
  retrieved and tool passages, or a common passage protocol, would remove them.
  **Status (F02-T28):** kept: each narrowing left (`chunks_of`, `ToolSession.tool_passages`, `contact_step`, `verification`) reads one kind's own fields, which a common protocol wouldn't carry; separate state keys are the agent's (F02-T27's files).
- `Menu` carries the request scope only so `call` can reach it; binding the scope to `ToolSession` would keep
  `Menu` about choices.
  **Status (F02-T28):** sent to F02-T27: binding the scope to `ToolSession` changes how `agent/nodes.py` builds and passes it, and that file is F02-T27's (owner, 2026-12-10).
  **Status (F02-T27):** fixed in zorzo-api #254: `ToolSession.bind` holds the scope and `ToolRegistry.menu` takes the corpus version.
- `argument` plus `argument_optional` allow an inconsistent pair; a single `ToolArgument(name, required)` or
  `None` would not. No-argument tools repeat `choices -> []` and `argument_optional = False`. Plan-fixed
  protocol.
  **Status (F02-T18):** dropped: plan-fixed shape (sse-v1); a change would be a new contract version.
- `documents()` now returns `status` and `source_url` to every caller, including `GetDocument.choices`.
  **Status (F02-T28):** kept: an observation; it asks for no change.
- `ToolRegistry.menu` reads cold `choices` one tool after another (warm at startup; only the first request
  after a version change pays it).
  **Status (F02-T28):** fixed in zorzo-api #208 (read together, with F04-T01's `menu()` / `warm()` item).
- `tests/api/test_tools.py`: `PROJECT_EN` / `PROJECT_PT` are near-duplicates; `corpus_database_with` takes a
  `strip_status` flag only one test uses.
  **Status (F02-T21):** fixed: one `project_document` builder for both languages; the `strip_status` flag is already the one test's own `change` callback of `fixture_corpus_database`, in zorzo-api #<n>.
- `list_projects`'s description lists the four statuses by hand; it could be built from `ProjectStatus`.
  **Status (F02-T27):** fixed in zorzo-api #254: built from `ProjectStatus`, the same text byte for byte.

## Code review, round 1

- `services/tool_loop.py` `tools_text`: an optional argument reads "optional (or null)"; the plan's wording
  says what null means ("null: every kind the question may read"). The meaning went into `search_corpus`'s
  description to keep the core generic; a per-tool label for null would restore the plan's text.
  **Status (F02-T27):** sent to F02-T32: a per-tool label for null would change the tool step's prompt text.
  **Status (F02-T32):** dropped: the meaning is in `search_corpus`'s description, with no measured miss
- `evals/runner.py`: the failure reason stays "a cited chunk was not retrieved" when a cited tool source has
  no `ok` call; say "a cited chunk or tool source was not returned".
  **Status (F02-T25):** sent to F02-T32: the stored reason, which `/dash/evals` shows, would read "a cited chunk or tool source was not returned".
  **Status (F02-T32):** accepted risk (residual-risk.md)
- `tools/list_projects.py`: ignores `scope.kinds`, unlike `search_corpus` ("a tool never widens what an intent
  reads"); latent while only `projects_live` (every kind) declares it. Filter by kinds or record the exemption.
  **Status (F02-T28):** fixed in zorzo-api #208 (the exemption is recorded in `ListProjects`'s docstring; the filter would change behavior).
- Tests: `CountingSearches` reads `kinds` as `args[4]`; module constants sit mid-file in `test_tools.py`,
  `test_sse_schema.py`, `test_runner.py`, `test_trace_checks.py`.
  **Status (F02-T21):** fixed: `CountingSearches` binds the call's signature to read `kinds`; the constants moved under the imports in all four files, in zorzo-api #<n>.
- `ToolSession.tool_passages()` and the module function `tool_passages(...)` share a name and do different
  things; `prompts.fitting` returns a count.
  **Status (F02-T27):** fixed in zorzo-api #254: the module function is `records_as_passages`, and `fitting` is `fitting_count`.

## Code review, round 2 (local rerank and the embedding reuse)

- `rag_core/tools.py`: `ToolScope.vectors` hands every tool the request's mutable embedding memo, which also
  feeds the answer-cache row and the abstention suggestion; a read-only mapping, or only the question's vector,
  would keep a tool from writing into it.
  **Status (F02-T28):** sent to F02-T32: a read-only memo would stop a tool's search from storing the question's embedding, so a request whose retrieval didn't embed it would embed it again for the answer-cache row and the suggestion.
  **Status (F02-T32):** dropped: a read-only memo costs an extra embed call per request, and the shared memo is F04-T02's own decision
- `tests/api/test_tools.py` `test_search_corpus_reranks_locally_and_reuses_the_requests_embedding`: passes the
  same whether retrieval or the cache lookup stored the vector, and doesn't check the tool's search reached the
  store with it; a case with the cache skipped (personal data) would cover the retrieval-only path.
  **Status (F02-T21):** fixed: a case with the cache skipped for personal data, and the store's searches get the same vector, in zorzo-api #<n>.
