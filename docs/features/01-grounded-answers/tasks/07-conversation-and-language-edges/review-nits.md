# Review nits left for later

Findings the F01-T07 reviews rated as nits (or as test-strength issues), left out of the PR on purpose:
none of them changes behaviour today. A later cleanup task picks them up.

Each item ends with its status after the F01 nit cleanup (2026-11-28): fixed, with the pull request;
obsolete or dropped, with why; or deferred, with where it goes. The ids are the cleanup triage's.

## Conversation store and Postgres

- `packages/core/src/rag_core/adapters/postgres.py` `open_checkpoint_pool`: the statement and lock timeouts
  are built as a libpq `-c` string, while `Database.short_transaction` sets them with `set_config`; share the
  milliseconds conversion of `SHORT_STATEMENT_S`.
  **Status (T07-1):** fixed in zorzo-api #52.
- `packages/core/src/rag_core/adapters/postgres.py` `checkpoint_setup_connection`: no statement or lock
  timeout, so a stalled `CREATE INDEX CONCURRENTLY` or a concurrent `CREATE SCHEMA` hangs startup silently.
  Wrap the setup in `asyncio.timeout` with a named constant, and log it.
  **Status (T07-2):** fixed in this PR: `asyncio.timeout(CHECKPOINT_SETUP_S)` (60 s) around the setup in
  `main.py`, an error log on expiry, the API stops; LLD row `CHECKPOINT_SETUP`.
- `packages/core/src/rag_core/adapters/postgres.py`: the `-c search_path=` startup options are rejected by
  transaction-mode poolers (PgBouncer); if production ever uses one, startup fails loudly.
  **Status (T07-3):** dropped: no pooler in the HLD or compose; startup failing loudly if one is ever added is
  the right signal.
- `apps/api/src/rag_api/main.py`: `pool.close()` waits its default 5 s on top of `SHUTDOWN_DRAIN_S`, against
  Docker's 10 s; pass an explicit short timeout.
  **Status (T07-4):** fixed in zorzo-api #52.
- Every request reads and writes a checkpoint, including `no_context`, decline and block runs, and a fresh
  session id gets a row even when blocked or abstained (bounded by the rate limit). Skip the write when
  `conversation` is unchanged. Purging stale threads is F01-T15 AC4's.
  **Status (T07-5):** dropped: one write per run (`durability="exit"`) and stale threads are purged nightly by
  F01-T15; skipping writes adds a LangGraph special case for little.
- `packages/core/src/rag_core/agent/graph.py` `run_agent`: branches on `agent.checkpointer` only for the
  tests; always pass a saver (`InMemorySaver` in tests).
  **Status (T07-6):** fixed in zorzo-api #50.
- `apps/api/src/rag_api/ask.py` `AskRequest.session: UUID` accepts nil and v1 UUIDs; the nil UUID shares one
  thread among every client that sends it. Type it as `UUID4`.
  **Status (T07-7):** fixed in this PR: `session: UUID4`; nil and other versions are `422 invalid_input`; LLD
  route row updated.

## Agent run

- `packages/core/src/rag_core/agent/nodes.py`: redaction runs synchronously on the event loop in `route_step`
  and once per claim in `publish_claims` (`ask.py` runs the trace's in a thread). Measure it; redact the
  claims once, joined, or off the loop if it matters.
  **Status (T07-8):** dropped: claim texts are short and nothing shows a loop stall; revisit only with a
  profile.
- `packages/core/src/rag_core/agent/nodes.py` `_conversation(state)`: the stored dict is validated again in
  `route_step` and `verify_step`; parse it once.
  **Status (T07-9):** dropped: graph state must stay plain types for the checkpointer; re-validating a small
  dict per node is cheaper than carrying a parsed object.
- `packages/core/src/rag_core/agent/nodes.py` `publish_claims`: takes `conversation` only to return
  `with_claims`; let `verify_step` build that update.
  **Status (T07-10):** fixed in zorzo-api #50.
- `packages/core/src/rag_core/agent/nodes.py` `REMEMBERED_VERDICTS` sits mid-file; move it to the constants
  block (PEP 8 rule).
  **Status (T07-11):** fixed in zorzo-api #50 (the constant now lives in `services/conversation.py`).
- `packages/core/src/rag_core/agent/nodes.py` `route_step`: a turn is stored for `public_ok: false` and
  declined questions (`begin_turn` before the action check): noise in the history, no leak.
  **Status (T07-12):** dropped: documented behaviour (any routed question becomes a turn); context for a
  follow-up, no leak.
- `packages/core/src/rag_core/agent/nodes.py` `route_step`: `notice: other_language` is also sent on declined,
  degraded and contact outcomes (consistent with the plan; a note only).
  **Status (T07-13):** dropped: a note only, consistent with the plan.
- `packages/core/src/rag_core/agent/state.py` `AgentState`: nothing enforces that every key but
  `conversation` is an `UntrackedValue`; add a test that reads the annotations.
  **Status (T07-14):** fixed in zorzo-api #50.
- `packages/core/src/rag_core/services/conversation.py` `route_input` and `begin_turn`: the pop loops
  recompute the size on every iteration; a small trim helper is simpler.
  **Status (T07-15):** fixed in zorzo-api #50.
- `packages/core/src/rag_core/services/conversation.py` `size()`: counts the texts' tokens only, not the JSON
  around them, so the input can slightly exceed `HISTORY_MAX_TOKENS`.
  **Status (T07-16):** dropped: the token count is an estimate anyway; the JSON overhead is a few tokens
  against a budget with margin.
- `packages/core/src/rag_core/services/prompts.py` `repair_messages`: builds a throwaway user message from
  `answer_messages`; share a render helper for the system text.
  **Status (T07-17):** fixed in zorzo-api #50.

## Tests

- The `SESSION_TTL` boundary is not pinned: add a test at exactly `ttl`.
  **Status (T07-18):** fixed in zorzo-api #50.
- No test that a run cut by the deadline keeps its turn, that a failed checkpoint write ends with `error`
  before the claims, or that it keeps the ending already sent after them.
  **Status (T07-19):** fixed in zorzo-api #50.
- No test of two runs of one session at once (last write wins, accepted by the plan).
  **Status (T07-20):** dropped: a test of an accepted last-write-wins race would be flaky and pins nothing the
  plan relies on.

## zorzo-site

- `assets/js/data/api.js` `SESSION_TTL` duplicates `session_ttl` in zorzo-api's `limits.yaml` with no drift
  check (a plan decision); add a comparison test, or at least a comment naming the other copy.
  **Status (T07-S1):** fixed in zorzo-site #12 (a comment naming the other copy; no cross-repo test).
- `assets/js/data/api.js` `load()` prefers the in-memory map over `sessionStorage`: after a failed `setItem`,
  a stale id could win.
  **Status (T07-S2):** fixed in zorzo-site #12.
- `assets/js/data/api.js` `newConversation`: `store(ASKED_KEY, "")` is a sentinel; use `removeItem`.
  **Status (T07-S3):** fixed in zorzo-site #12.
- `assets/js/ui/ask.js` `showWithExamples` builds its hint `<p>` by hand instead of `noteLine`.
  **Status (T07-S4):** fixed in zorzo-site #12.
- `assets/js/ui/ask.js`: the `ansNew` handler repeats the `ansClose` steps; fold both into
  `closePanel({renew})`.
  **Status (T07-S5):** fixed in zorzo-site #12.

## From the cleanup reviews

These were found while reviewing the cleanup itself; they are open.

- `apps/api/src/rag_api/main.py`: nothing tests the checkpoint pool's 1.0 s close (`CHECKPOINT_POOL_CLOSE_S`).
  **Status (F02-T28):** fixed in zorzo-api #TBD-code (`tests/api/test_startup.py`, `test_shutdown_closes_the_checkpoint_pool_within_its_own_bound`).
