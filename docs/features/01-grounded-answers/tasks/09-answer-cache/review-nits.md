# Review nits left for later

Findings the F01-T09 reviews rated as nits, left out of the PR on purpose: none of them changes behaviour
today. A later cleanup task picks them up.

Each item ends with its status after the F01 nit cleanup (2026-11-28): fixed, with the pull request;
obsolete or dropped, with why; or deferred, with where it goes. The ids are the cleanup triage's.

## Answer cache and language detection

- `packages/core/src/rag_core/adapters/language.py:15`: the comment says a broken model stops the API at
  startup; `main.py` `_warm_language_detector` only logs, and each lookup is then a miss. Fix the comment.
  **Status (T09-1):** fixed in zorzo-api #51.
- `packages/core/pyproject.toml`: `fast-langdetect==1.2.0` is listed twice. Keep one.
  **Status (T09-2):** obsolete: `packages/core/pyproject.toml` lists `fast-langdetect` once.
- `fast-langdetect` pulls `robust-downloader`, `requests`, `tqdm` and `colorlog`, unused on the lite path (more
  supply-chain surface than the feature needs). Consider vendoring the model or a lighter detector later.
  **Status (T09-3):** deferred: a dependency choice; revisit at the next dependency audit.
- Concurrent identical questions each store a row (no unique key), so hits split between the rows until they
  expire. Add one line about it to LLD "6.9 Answer cache", or add a key.
  **Status (T09-4):** fixed in this PR: one LLD 6.9 line accepts it; no unique key (rows expire, the hit split
  is harmless).
- `packages/core/src/rag_core/agent/state.py`: `query_vector`'s formatting is split by the trailing comment.
  Move the comment above the field.
  **Status (T09-5):** fixed in zorzo-api #50 (`query_vector` was already done; `cached` had the same split
  comment).
- `packages/core/src/rag_core/agent/state.py` / `context.py`: add a one-line comment that the `query_vector`
  state key flags "the lookup ran and missed", unlike `ctx.vectors`, which holds every embedded text.
  **Status (T09-6):** obsolete: the state and context comments already say it.
- `packages/core/src/rag_core/agent/graph.py` `_remember`: the guard list is redundant (`cached` is covered by
  `vector is None`; the two `outcome` checks could be one early return).
  **Status (T09-7):** fixed in zorzo-api #50.
- `packages/core/src/rag_core/agent/graph.py` `_remember`: it rebuilds `Claim` from the verified claims; reuse
  the constructor `verify` uses (`_send_claims`).
  **Status (T09-8):** fixed in zorzo-api #50.
- `packages/core/src/rag_core/adapters/answer_cache.py` `_claims` coerces a malformed row to `[]` and the
  service's `_read` validates again; validate in one place.
  **Status (T09-9):** fixed in this PR: `CachedAnswer.claims` is the stored JSON as it is, the service
  validates it with `TypeAdapter(list[Claim])`; behaviour unchanged.
- `packages/core/src/rag_core/adapters/answer_cache.py` `lookup`: `SET LOCAL hnsw.iterative_scan` is an extra
  round trip per lookup; fold it into a `set_config` call in the same statement, or set it per connection.
  **Status (T09-10):** dropped: `set_config` in the same statement isn't guaranteed to apply before the HNSW
  scan, and per connection would change the corpus search's `relaxed_order`.
- `packages/core/src/rag_core/agent/nodes.py` `cache_step`: the lookup runs strictly before retrieval on a
  miss; the two could overlap (optional).
  **Status (T09-11):** dropped: a hit would waste the embed and rerank; the latency gain is small.
- `packages/core/src/rag_core/adapters/language.py`: the fastText `detect` is sync on the event loop; use
  `anyio.to_thread` if questions get long.
  **Status (T09-12):** dropped: questions are capped at `MAX_QUESTION_CHARS`; fastText on one line takes
  microseconds.

## zorzo-site

- `assets/js/ui/ask.js`: `done?.cached` is read twice in `render`; hoist a `const`.
  **Status (T09-S1):** fixed in zorzo-site #12.

## From review round 2

- `packages/core/src/rag_core/services/search_only.py` `run_degraded`: the `link_hosts=()` default fails closed
  silently (no link is allowed, so every row with a link is refused and deleted). Make it a required
  keyword-only parameter.
  **Status (T09-r2-1):** fixed in zorzo-api #51.
- `packages/core/src/rag_core/services/answer_cache.py` `_discard` runs inside the lookup's deadline: a cut or
  failed delete leaves the bad row shadowing new ones. Optionally delete outside the timeout or in the
  background. There is no test for a failing delete.
  **Status (T09-r2-2):** fixed in this PR: the delete stays inside the lookup deadline (the next lookup
  retries it); a test now covers a failing delete.
- `packages/core/src/rag_core/adapters/answer_cache.py` `LOOKUP` bumps `hits` before the checks run, so a refused
  row inflates `hits` if its delete fails.
  **Status (T09-r2-3):** dropped: only when the delete also fails; the row is refused again on each lookup,
  and `hits` is a dashboard stat.
- `tests/api/test_cache.py` `test_a_stored_claim_with_the_canary_is_a_miss` doesn't assert the row was deleted.
  **Status (T09-r2-4):** fixed in zorzo-api #51.
- `docs/lld.md` 6.9: the "reusing the lookup's vector" line makes the degraded bullet long; split it.
  **Status (T09-r2-5):** fixed in zorzo-api #51.

## From review round 3

- `packages/core/src/rag_core/agent/graph.py` (`run_agent` tail): pre-existing, an exception raised by `sink.record` inside `end_with_hit` escapes `run_agent`, which is documented as never raising. Consider guarding the tail.
  **Status (T09-r3-1):** dropped: the primary sink is an unbounded queue's `put_nowait` and `FanOutSink`
  guards the extras, so the tail can't raise in practice.
- `apps/api/src/rag_api/ask.py` `_remember_degraded`: it reuses `limits.timeout_route` (documented as the route
  model call's timeout) for a database write; a named limit would be cleaner.
  **Status (T09-r3-2):** fixed in zorzo-api #52 (a named code constant, `DEGRADED_TURN_WRITE_S`).

## From the cleanup reviews

These were found while reviewing the cleanup itself; they are open.

- `apps/api/src/rag_api/ask.py`: `DEGRADED_TURN_WRITE_S = 3.0` repeats the `timeout_route` value (a deliberate
  decoupling; a note).
  **Status (F02-T28):** kept: a note on a deliberate decoupling; it asks for no change.
- `tests/api/test_ask.py::test_a_hung_search_in_a_degraded_mode_ends_with_error_then_done`: pre-existing flake on
  `main`; it fails when run alone (`-k hung_search`) or in a subset, and passes in the full suite.
  **Status (F02-T18):** fix in F02-T21: stub the rate-limit stage's deadline in the hung-search tests. Fixed in zorzo-api #<n>. (F02-T21)
