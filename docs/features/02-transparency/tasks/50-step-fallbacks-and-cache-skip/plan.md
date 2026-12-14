# Plan for F02-T50: A step's fallback always counts, and the cache skip reads hidden personal data

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Two small fixes from F02-T32's second triage round (`triage-round-2.md`, T32-129 and T32-119), each where the
cause is:

1. **Step fallback:** `_span` (`services/trace.py`) takes the fallback reason of the step's last model call.
   It will take the first non-null reason among the step's calls, in order (owner's value, 2026-12-14); the
   model, provider, tokens and cost stay as they are. The dashboard reads the stored column as it is
   (`activity.py`'s `HEADLINE_SQL` `bool_or(fallback_reason IS NOT NULL)`, `views.py` `_row`), so no
   dashboard code changes.
2. **Cache skip:** `AnswerCacheService.skips` (`services/answer_cache.py`) reads the raw text with
   `rag_core.pii.personal_data`, which decodes one entity layer and removes only zero-width characters. It
   will ask the app's `Redactor.personal_data`, which reads the canonical text (hidden characters removed,
   NFKC, up to `MAX_ENTITY_LAYERS` entity layers) and fails closed on a text that still decodes. The route
   step already asks the same redactor for `public_ok` (`services/route.py`).

What the raw check misses and the redactor finds, read on today's code (zorzo's allowlist):
`joao&amp;#64;gmail.com` (two entity layers), `joao＠gmail.com` (fullwidth, NFKC), `joao@gm<U+00AD>ail.com`
(a soft hyphen), `cpf 529&amp;#46;982.247-25`, and a text that still decodes after three layers. Both agree on
`joao@gmail.com` and `joao&#64;gmail.com` (found), and on `andre_zorzo&amp;#64;yahoo.com` and
`ANDRE_ZORZO@yahoo.com` (allowlisted). The visitor's question is already NFKC and has no `Cc`/`Cf` characters
(LLD "3. Cross-cutting implementation concepts", "Security", "Input"), so entities are the gap in the raw
question; the standalone question is model text, so all of them can reach it.

## Criteria

### AC1

**Mark:** unit test

**Scenario:** Given a step whose model calls carry these fallback reasons, in order, when the step ends, then
its span holds the reason shown and the model and provider of the last call, with the calls' tokens and cost
summed:

| Calls' reasons | Span's reason |
| --- | --- |
| `rate_limited`, null, null | `rate_limited` |
| `timeout`, `failed` | `timeout` |
| null, `cooling_down` | `cooling_down` |
| null, null | null |
| `failed` | `failed` |

**Planned test:** unit, `tests/core/test_trace_recorder.py`, "a step's span keeps its first fallback reason
and its last model" (parametrized on the table; `Stage` start, `Model` events with distinct models, `Stage`
end, `Done`; the built trace's span compared whole, as `SpanRow`).

### AC2

**Mark:** HTTP test

**Scenario:** Given the route chain with a second entry (`with_two_route_entries`) and a question `route`
sends to an intent with a tool, when the tool step's first model call fails on the first entry and is
answered by the second, and its next call is answered by the first entry, then the stored `tools` span has
the first call's reason and the first entry's model; the trace page's timeline shows the `tools` row with
that fallback and counts it in its summary; and the activity page's Fallback figure counts the question
(100 % with that one trace in the window).

**Planned test:** dashboard over the API, `tests/dashboard/test_trace_page.py`, "a step whose first call fell
back shows its fallback and counts in the activity figures" (the stream's two `tools` `model` events, the
last with `fallback_reason` null, asserted first, so the test fails on the old rule; then `/dash/t/<id>` and
`/dash/`).

### AC3

**Mark:** HTTP test, plus unit test

**Scenario:** Given the zorzo domain's allowlist, when `route`'s standalone question holds an email written
with two entity layers (`joao&amp;#64;gmail.com`), asked twice, then neither run sends the `cache` stage,
both answer with tokens, and `answer_cache` has no row. Given degraded mode, when the first question of a
conversation holds the same encoded email, then no `cache` stage is sent and the run goes to search-only.
Given a standalone question whose only address is the owner's allowlisted one, also entity-encoded, then
the first run stores its row and the second is a hit. Given the service alone, when `skips` reads each text
of the list above ("What the raw check misses"), then it skips; when it reads a plain question, an
allowlisted address or a secret-shaped token alone, in a declared language, then it doesn't.

**Planned test:** HTTP, `tests/api/test_cache.py`, "a question whose personal data shows only after decoding
skips the cache", "degraded mode skips a question whose personal data shows only after decoding" and "a
question with only an allowlisted address is cached"; unit, `tests/core/test_answer_cache.py`, "the skip
reads personal data as the redactor does" (parametrized, `AnswerCacheService` with a `Redactor` built from
the zorzo allowlist and one secret; no database).

### AC4

**Mark:** document

**Scenario:** Given the plan commit, when the reviewer reads `docs/lld.md`, then section 4's `trace_spans`
row says the span keeps its step's first non-null fallback reason and the model that answered last; 6.9
"Lookup" says the skip reads personal data as the trace redactor does (after hidden characters, NFKC and the
entity layers, failing closed on a text that still decodes) and on the text it looks up, and "In degraded
mode" points to it; 6.3 "Routing" says the `public_ok` check is the redactor's reading, the same the cache
applies; all matching this plan's decisions.

## Contract

The contract does not change: no route, stream event or table is created, changed or removed. The meaning
of a stored value changes: `trace_spans.fallback_reason` holds the step's first non-null reason, not its
last call's (same column, same values). The `model` event keeps its per-call `fallback_reason`.

## Contract verification

Nothing to verify in the contract. The stored value's new meaning is proven by AC1 and AC2.

## Decisions

- **The skip reads personal data only (owner, 2026-12-14).** `skips` asks `Redactor.personal_data`: the
  owner's rule and AC3 as written, and the same reading `route` uses for `public_ok`, so a key-shaped token in
  a question (a commit hash, a model id) keeps the cache. The other option, skipping on anything the redactor
  would replace (`Redactor.findings`), was set aside: it goes beyond the owner's rule and drops the cache for
  questions quoting a long token. Accepted: a visitor who pastes a key keeps it in the private table for
  `CACHE_TTL`, as today.
- **First reason, last model (owner, 2026-12-14).** `_span` keeps the first non-null `fallback_reason` of
  `opened.models`, in order; `model` and `provider` stay the last call's, tokens and cost the sums. A step
  whose first call fell back to the second entry and whose last call the first entry answered shows the first
  entry's model with a fallback reason: the timeline row reads "the step fell back", and the per-call detail
  stays in the `model` events of the stream and LangSmith. The labels (`FALLBACK_REASONS`) don't change.
- **A call that never answered adds nothing.** A chain exhausted on a call raises with no `model` event, so
  that call has no reason in the span (as today); the skipped paid reservation gives none either (LLD 4).
- **No backfill of old spans.** The recorder keeps `model` events out of the stored payload, so a stored
  span's first reason can't be recovered; spans stored before the deploy keep their last call's reason until
  their trace expires (`RETENTION_PUBLIC_TRACES`). The Fallback figure mixes both rules over one window only.
- **The redactor is the cache's dependency.** `AnswerCacheService` takes the app's `Redactor` (allowlist and
  secrets) as a required argument in place of `pii_allowlist`, so a wiring that forgets it fails at startup
  instead of skipping with no allowlist. `main.py` builds `app.state.redactor` before the cache and passes it.
  The eval run keeps `DisabledAnswerCache` (skips everything).
- **The language is checked first.** `skips` returns at once for an undeclared language, so such a question
  is never scanned; a declared one is scanned once.
- **The skip reads the text it looks up**, as today: the standalone question in the agent's `cache` step (the
  text `remember` stores), the raw question in degraded mode, which looks up and never stores. `route`'s own
  scan reads the visitor's question for `public_ok`; it isn't reused, since the texts differ but for a
  question `route` didn't rewrite, and one more scan of a question (`MAX_QUESTION_CHARS`) costs little.
- **A text that still decodes after `MAX_ENTITY_LAYERS`** skips the cache: `Redactor.personal_data` is true
  for it (it would replace it whole).
- **Inline, not off the loop.** The scan runs where `skips` runs today; the trace redaction runs off the
  event loop because it reads a whole payload, a question is one short string. No new error handling: the
  degraded lookup already turns an exception into a miss, and in the agent's step the same redactor already
  scanned the question in `route`.
- **No data change.** No production `answer_cache` exists yet (F05-T03, AC1: the VPS isn't bought); local
  rows are development data and expire within `CACHE_TTL`.
- **No eval run.** An eval run disables the answer cache, and no eval metric reads a span's fallback reason
  (`runner.py` reads the `route` span's model, `trace_checks.py` the span strings for leaks and its cost).
  No prompt or limit changes, so `model_config_version` stays.
- **Library verdict:** the task builds no infrastructure (a field rule and a call to the app's redactor).
- **Review loop and merge tier:** code and tests are the medium tier; the owner authorizes the PR. The diff
  changes what personal data reaches a stored table and the redactor's wiring (it holds the secrets), so the
  loop of `AGENTS.md`, "Git conventions", includes the security review.
- **Implementer's decisions:** in AC2, which failure the first entry gets (it must not cool the entry, or the
  next call falls back too: the assertion on the last `model` event catches that) and which tool intent the
  question routes to; the tests' helper names. Placement only, no behavior.

## Edge, failure and partial cases

| Case | Result |
| --- | --- |
| A step with no model call | model and reason null (unchanged) |
| One call, first entry answered | reason null |
| One call that fell back | its reason |
| First call fell back, later calls answered by the first entry | first call's reason; last call's model |
| First calls by the first entry, a later one fell back | that later call's reason |
| Mixed reasons (`timeout`, then `rate_limited`) | `timeout` |
| A call whose chain is exhausted | no `model` event: adds nothing to the span |
| A step started again with no end, or cut by the deadline | as today: its calls reset, no span for the cut step |
| A tool call's span, a cache hit's spans | unchanged |
| Spans stored before the deploy | keep their last call's reason until they expire |
| A plain question in a declared language | looked up and stored as before |
| Personal data visible in the raw text, or one entity layer | skipped (as before) |
| Two or three entity layers, fullwidth, hidden characters | skipped (new) |
| Still decoding after `MAX_ENTITY_LAYERS` | skipped |
| Only the owner's allowlisted data, raw or entity-encoded | cached |
| A secret or key-shaped token alone | cached (decision "The skip reads personal data only") |
| An undeclared language | skipped, not scanned |
| Degraded mode, first question | the raw question read the same way; a skip goes to search-only |
| A follow-up whose standalone question drops the visitor's data | cached (the stored text has none) |
| An eval run | `DisabledAnswerCache`: every question skipped (unchanged) |

## Files and interfaces

- `packages/core/src/rag_core/services/trace.py`: `_span` keeps the first non-null `fallback_reason` of the
  step's calls; its docstring says so.
- `packages/core/src/rag_core/ports/__init__.py`: `SpanRow.fallback_reason`'s comment (the step's first
  reason).
- `packages/core/src/rag_core/services/answer_cache.py`: `AnswerCacheService(store, embedder, limits,
  model_config_version, languages, redactor: Redactor)` in place of `pii_allowlist`; `skips` asks
  `redactor.personal_data`; no import of `rag_core.pii`.
- `apps/api/src/rag_api/main.py`: the redactor built before the cache and passed to it.
- `tests/core/test_trace_recorder.py`, `tests/dashboard/test_trace_page.py`, `tests/api/test_cache.py`,
  `tests/core/test_answer_cache.py`: the new tests.
- `docs/lld.md` (plan commit).

## Existing tests that change

- `tests/core/test_answer_cache.py`: the three tests that build `AnswerCacheService` positionally pass a
  `Redactor()`; their behavior is unchanged.

No other test should change: `test_a_fallback_is_recorded_in_the_model_event_and_the_span`
(`tests/api/test_trace.py`) and `test_a_fallback_shows_its_reason` (`tests/dashboard/test_trace_page.py`) use
a one-call `route` step; the activity tests seed spans directly; `test_a_question_with_personal_data_skips_the_cache`
and `test_tools.py`'s "cache skipped for personal data" use a plain email, which both readings find.

## Data change

None (decision "No data change").

## Commits

zorzo-api, branch `bugfix/f02-t50-step-fallbacks-and-cache-skip`; each commit passes the tests of the files it
touches:

1. `fix: count a step's fallback whatever its later calls did` (`trace.py`, `ports`, AC1 and AC2 tests).
2. `fix: skip the answer cache on personal data the redactor finds` (`answer_cache.py`, `main.py`, AC3
   tests).

The PR ticks AC1 to AC4 and sets Status "done".

## Documents updated

- `docs/lld.md`, "4. Data", `trace_spans` row: the span keeps its step's first non-null fallback reason and
  the model that answered last.
- `docs/lld.md`, "6.9 Answer cache", "Lookup": the skip reads personal data as the trace redactor does, fails
  closed on a text that still decodes, and reads the text it looks up; "In degraded mode" points there.
- `docs/lld.md`, "6.3 Agent run", "Routing": the `public_ok` check is the trace redactor's reading (the code
  already uses `Redactor.personal_data`; the text named `rag_core.pii`), the same the cache applies.
