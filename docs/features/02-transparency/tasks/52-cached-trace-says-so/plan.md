# Plan for F02-T52: A trace served from the answer cache says so

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Today a cached trace (`public_traces.outcome` `cached`) shows only the "reused answer" chip: its timeline stops
at `cache`, "Sources found" says nothing was retrieved, and its claims cite `#<chunk id>`. It can't link to the
trace it reused: `answer_cache` has a `trace_id` column (the ER's "source of"), but nothing writes it
(`adapters/answer_cache.py` `INSERT`; F01-T09 left it null, and F01-T10 left the rule in LLD 3 "Transactions").
This task does three things:

1. **The cache entry is written with its trace.** Per LLD 3 "Transactions", the entry goes in the
   end-of-request transaction, after the trace row and its spans and before the questions-log row, with
   `trace_id` the trace's id, inside a savepoint, so a failing entry still never fails anything (LLD 6.9).
2. **A hit keeps the reused trace's id.** The lookup returns the served row's `trace_id`, and the hit's stored
   trace keeps it as `payload.reused_from`, outside the redactor and never streamed.
3. **The trace page says so.** A cached trace shows a note under its title, a sources section built from the
   chunks and tool sources its claims cite, and a link to the reused trace while that trace is public.

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given a question answered and stored in the answer cache, when the same question is asked again
(a hit, outcome `cached`) and its trace is opened with `lang=en` and with `lang=pt`, then:
- the head shows the note "Reused answer: …" ("Resposta reaproveitada: …"), with the texts of "Decisions",
  "Page texts";
- the sources section is headed "Sources of the reused answer" ("Fontes da resposta reaproveitada");
- it lists each chunk the stored claims cite, once and in citation-number order, numbered `[n]` as the site
  numbers them, with its document's title and an excerpt read from the corpus, and "—" for similarity and
  rerank;
- the legend for reused sources shows;
- every claim's chunk reference is `[n]`, never `#<id>`;
- "No sources were retrieved for this question." doesn't appear.

Supporting cases, seeded with SQL:
- a cached trace whose claim cites a chunk no longer in `chunks` lists it as `#<id>` with excerpt "—", still
  numbered;
- a cached trace whose claim cites a tool source lists it with its call mark (`<tool> · <argument>`) and its
  link under the `web_link` rule;
- a cached trace whose claims cite nothing (only a `gap` sentence) shows "The reused claims cite no source.";
- a trace of any other outcome renders as before (the existing outcome tests).

**Planned test:** dashboard over the API, `tests/dashboard/test_trace_page.py`:
- "the trace of a cached answer says it was reused and lists the chunks its claims cite" (parametrized on
  `en`/`pt`; both asks go through the real `POST /api/v1/ask` with the fake provider, as `a_cached_answer`
  does);
- "a reused source no longer in the corpus keeps its id";
- "a reused tool source is listed with its call";
- "reused claims that cite nothing say so" (the last three seeded with `seed_stored_trace`).

### AC2

**Mark:** HTTP test

**Scenario:** Given question A answered (trace T1, `public_ok` true) and asked again (trace T2, `cached`), when
T2 is opened, then its note ends with a link "See the trace of the earlier answer" to
`/dash/t/<T1>?lang=<page lang>`. When T1 is removed (`removed_at` set), past `expires_at`, never public
(`public_ok` false) or deleted (by retention: the cache row's `trace_id` becomes null, T2's payload still names
T1), T2 shows no link and reads "The trace of the earlier answer isn't available." The same line shows for a
cached trace with `reused_from` null and for one stored before this task (no `reused_from` key).

Supporting API and core cases, which prove what the page reads:
- the answered run's cache row has `trace_id` equal to `done.trace_id`;
- a hit's stored trace has `payload.reused_from` equal to the served row's `trace_id`, on the agent path and on
  the degraded-mode path;
- a hit on a row whose `trace_id` is null stores `reused_from` null;
- a non-cached trace's payload has no `reused_from` key;
- a cache entry that fails to insert is rolled back alone: the trace, its spans and the questions-log row
  commit, `cache_write_failed` is logged at `warning` with the error type only, and no row is added;
- a trace write that fails leaves no cache row.

**Planned test:**
- Dashboard over the API, `tests/dashboard/test_trace_page.py`, "a cached trace links to the trace it reused
  only while that trace is public", parametrized on public, removed, expired, hidden, deleted, `reused_from`
  null and no key. The state changes are SQL updates or deletes on T1 between the asks and the page read; the
  last two cases are seeded.
- E2e of the API, `tests/api/test_cache.py`: "an answered question stores its claims" (changed: `trace_id`
  equals the trace's id); "a hit's trace names the trace whose answer it reused"; "a hit on a row with no trace
  stores reused_from null"; "degraded mode serves a first question from the cache" (extended: `reused_from`);
  "a failing cache store is a miss" (changed, below).
- Integration, `tests/core/test_trace_store.py`: "the cache entry is written with its trace's id in the
  trace's transaction"; "a failing cache entry is rolled back alone and the trace commits"; "a trace that fails
  writes no cache entry".
- Unit, `tests/core/test_trace_recorder.py`: "reused_from is kept only on a cached trace and never redacted".

## Contract

No HTTP route, stream event or schema changes. The stream contract (`contracts/sse-v1.schema.json`) stays as it
is: `done` doesn't carry the reused trace's id. Two stored values and one page change, all read by the
dashboard (the schema is the contract between the apps, ADR 0015):

### answer_cache · postgres · changed (meaning; no migration)

- `trace_id` (uuid, null, no default; FK to `public_traces.id`, `ON DELETE SET NULL` from migration 0002,
  unchanged). Before: always null. After: the id of the trace of the run that stored the row, written in that
  trace's transaction; null on rows written before F02-T52 and after its trace is deleted (`SET NULL`).

### public_traces.payload (stored trace) · postgres · changed

- New key `reused_from` (string, a UUID, or null), only on a trace whose outcome is `cached`: the served cache
  row's `trace_id` at the hit; null when the row had none; absent on every other outcome and on cached traces
  stored before F02-T52. It doesn't pass through the redactor (an id from the database, never visitor text).
  The other keys (`question`, `events`, `cut`, `done`) don't change.

### GET /dash/t/<id> · changed (content only)

- Access, statuses (200, 404, 410), `Cache-Control` and the `max-age` rule don't change. New reads: `chunks`
  and `documents` by id for a cached trace's cited chunks, and the `public_traces` row `reused_from` names
  (`public_ok`, `removed_at`, `expires_at`).

## Contract verification

- `answer_cache.trace_id` is the storing trace's id: AC2 (`test_cache.py` "an answered question stores its
  claims"; `test_trace_store.py`).
- The FK always holds, and a trace that fails writes no entry: AC2 (`test_trace_store.py` "a trace that fails
  writes no cache entry").
- `payload.reused_from`: present and right on agent and degraded hits, null when the row has none, absent on
  other outcomes, outside the redactor: AC2 (API tests and the recorder unit).
- `/dash/t/<id>`: 200 with the note, the sources and the link, AC1 and AC2; no link when the reused trace isn't
  public or isn't known, AC2. Statuses and headers don't change and stay covered by the existing tests
  (`test_pages_send_the_cache_and_security_headers`, `test_expired_and_unknown_ids_are_404`,
  `test_a_removed_trace_is_410`).
- A failing cache entry never fails the trace (LLD 6.9's "a write that fails is a miss" in its new place): the
  AC2 supporting tests (`test_trace_store.py`, the changed `test_a_failing_cache_store_is_a_miss`).

## Decisions

- **The cache entry joins the end-of-request transaction (LLD 3 "Transactions", already the rule).**
  `run_agent`'s `_remember` no longer spawns a write: it asks the cache for an entry
  (`AnswerCaching.entry(...) -> CacheEntry | None`; `None` from `DisabledAnswerCache`) and returns it on
  `RunResult.to_cache`. Only the normal end path that calls `_remember` today sets it. `ask.py` passes it to the
  trace write (`StoredTrace.cache`), and `PostgresTraceStore.write` inserts it after the trace row and the spans
  and before the questions-log row (which stays last), inside a savepoint (`conn.begin_nested()`), with
  `trace_id` the trace's id. The savepoint keeps LLD 6.9's rule that a write that fails is a miss, never an
  error: the INSERT's error rolls back the savepoint only, is caught, and is logged `cache_write_failed` at
  `warning` with the error type only, and the trace commits. A failed trace write leaves no entry pointing at
  nothing (F01-T10's reason), so when the trace write fails the answer is no longer cached (owner,
  2026-12-19). `AnswerCacheService` loses its own background writes (`remember`, `_write`, `_writes`,
  `drain`), and `main.py`'s shutdown loses its `answer_cache` drain: the traces' drain covers the write.
- **The stream closes one INSERT later (owner, 2026-12-19).** The trace write is awaited (shielded) before the
  stream closes (LLD 3). The entry adds one row with its vector to that transaction, a few ms after `done`,
  which the visitor already has. LLD 6.9's "never holds the stream" becomes "never holds the answer".
- **`CacheEntry` carries its TTL** (`ttl_s`, set by the service from `CACHE_TTL`), so the trace store needs no
  limits. `expires_at` stays `statement_timestamp() + ttl`.
- **The INSERT stays in `adapters/answer_cache.py`** as `insert_entry(conn, entry, trace_id)`, now with
  `trace_id`, called by the trace store. The `AnswerCache` port's `store` is removed: nothing else writes.
- **The reused trace's id travels by return values, never by the stream.** The lookup's `RETURNING` adds
  `answer_cache.trace_id`, which becomes `CachedAnswer.trace_id`, then `Lookup.reused_from` (set only with
  claims). On the agent path, `cache_step` sets the state key `reused_from` (untracked, so it's never
  checkpointed into the next turn), then `RunResult.reused_from`. On the degraded path, `run_degraded` returns
  `CacheHit(claims, reused_from) | None` instead of `list[Claim] | None`. `trace_facts(..., reused_from=...)`
  fills `TraceFacts.reused_from`, which isn't sent to LangSmith (its `finish` names its fields).
  `TraceRecorder.build` writes `payload["reused_from"]` (the UUID string, or null) only when `done.cached` is
  true, outside `redactor.walk`: a UUID passed through the detectors could match a number pattern and be
  replaced. A hit cut before `end_with_hit` ends as `error` and gets no key.
- **The page reads the id from the cached trace's payload, never from `answer_cache` at page time** (a
  decision the task owns). `CACHE_TTL` is 60 days and `RETENTION_PUBLIC_TRACES` is 30, so a hit served on day 59
  of its row outlives that row by up to 30 days, and a row refused at lookup is deleted. Only the payload lives
  exactly as long as the trace that needs it.
- **When the page links** (a decision the task owns): only when the cached trace's `reused_from` parses as a
  UUID and a `public_traces` row with that id has `public_ok` true, no `removed_at` and `expires_at` after the
  database's `now()`. That is one `exists()` query, on the same expiry clock as `_find`. Otherwise (key missing,
  null, not a UUID, no row, hidden, removed, expired) there is no link, and the same neutral line shows. It
  doesn't say which case it was, so a removal or a hidden question isn't disclosed. The link is
  `/dash/t/<id>?lang=<page lang>`, like the recent questions' links. The reused trace is always an `answered`
  one (hits are never stored), so links never chain.
- **A cached trace whose own question is hidden still links (owner, 2026-12-19).** This includes every
  degraded-mode hit, whose trace has no `route` judgment. AC2 stays as written. The reused trace is public on
  its own terms (it can appear in the recent questions). Its question is a clean near-duplicate, so it shows
  nothing of what made the cached one hidden: an insult or personal data changes the text, and the cache never
  stores a question with personal data. The hidden trace already shows the same claims, which reveal the
  topic.
- **The link may outlive its target at the edge by up to `DASH_CACHE_TTL`** (60 s). A removal or expiry of T1
  shows on T2 within that time, as on the recent questions, and following the stale link reaches T1's own 404
  or 410 notice. T2's `max-age` isn't capped by T1's expiry: T2's own content stays correct.
- **The sources section of a cached trace** (a decision the task owns). The rows are built from the stored
  claims, not from hits: a hit trace has no `retrieval` and no `tool` events. Claim by claim, in order:
  - each cited chunk id, once, read from `chunks` and `documents` by id, with the tool passages' read
    (`TOOL_CHUNKS_SQL`, `fmt.excerpt`, the same `EXCERPT_CHARS` rule); corpus text, so no redactor (owner,
    2026-12-06);
  - then each cited tool source, once, with its call mark (`tool · argument`) and its link by `fmt.web_link`,
    listed from the claim itself: the run that called the tool is the reused one, and the claim passed the
    publish checks at the hit (owner, 2026-12-19).

  Numbering doesn't change (LLD "Citation numbers on the trace"): every source is cited, so each takes the
  site's number, and the table lists them in number order, including the `unsupported` claims' sources, as on an
  answered trace. A chunk no longer in `chunks` shows `#<id>` as its title and "—" as its excerpt. Similarity
  and rerank show "—": the cache doesn't store the earlier search's scores. Marking is per section, not per
  row, since every row of a cached trace comes from the stored answer: its own heading and its own legend,
  which also explains the tool marks. The tool-mark legend (`has_marks`) isn't shown on a cached trace. All
  this applies to `outcome == "cached"` only; other outcomes render as today.
- **The activity figures and the recent questions don't change** (a decision the task owns). The recent
  questions already label the row "reused answer" (`OUTCOMES["cached"]`). The questions-per-day chart and the
  success rate count `cached` as answered by the LLD rule (a reused answer is an answer), and the average cost
  per answer includes it. A link to the reused trace there would add a second link per row for no new fact.
- **The note's place:** a `note` paragraph (not `note--warn`) in the head panel's outcome chain, as
  `{% elif trace.outcome == "cached" %}`. The "Defenses" line still shows: the guard ran.
- **Page texts** (EN, then PT in `django.po`, with the `.mo` recompiled; owner, 2026-12-19):
  - Note: "<b>Reused answer:</b> this question matched an earlier one closely enough that the earlier answer
    was reused from the answer cache. The steps after <code>cache</code> (retrieval, the answer and its check)
    did not run, so the timeline ends there; the claims below are the stored ones, checked when they were first
    made." / "<b>Resposta reaproveitada:</b> esta pergunta é próxima o bastante de uma anterior para a resposta
    anterior ser reaproveitada do cache de respostas. Os passos depois de <code>cache</code> (a busca, a
    resposta e a checagem dela) não rodaram, então a linha do tempo para ali; as claims abaixo são as
    guardadas, checadas quando foram feitas."
  - Link: "See the trace of the earlier answer." / "Ver o trace da resposta anterior."
  - No link: "The trace of the earlier answer isn't available." / "O trace da resposta anterior não está
    disponível."
  - Heading: "Sources of the reused answer" / "Fontes da resposta reaproveitada".
  - Legend: "Nothing was searched for this question: these are the passages the reused claims cite, read from
    the corpus, and the tool passages with the call (its tool and argument) that returned them for the earlier
    answer. Their scores came from the earlier search and weren't kept, so they show —." / "Nada foi buscado
    para esta pergunta: estes são os trechos que as claims reaproveitadas citam, lidos do corpus, e as
    passagens de ferramenta com a chamada (a ferramenta e o argumento) que as trouxe para a resposta anterior.
    As notas vieram da busca anterior e não foram guardadas, por isso aparecem como —."
  - Empty: "The reused claims cite no source." / "As claims reaproveitadas não citam nenhuma fonte."

  The markup follows the existing notes (`<b>` inside `blocktranslate`). `<code>` is a plain element, so the
  Content Security Policy doesn't change.
- **Spec scope:** the spec says F02 "adds no agent behavior". This task changes no answering behavior: it
  records which trace an answer came from, and the answer path only moves where the cache write happens, as
  F02-T50 changed the core. The spec isn't edited.
- **No data change:** no production `answer_cache` or `public_traces` rows exist yet (no VPS before F05). Local
  rows written before this task keep `trace_id` null, and their hits show the no-link line.
- **No eval run:** evals use `DisabledAnswerCache` (no entry, no hit), and no eval check reads `reused_from`.
  No prompt or limit changes, so `model_config_version` stays the same.
- **Library verdict:** the task builds no infrastructure; it moves a write into an existing transaction with a
  SQLAlchemy savepoint. I checked `AsyncConnection.begin_nested()` in the installed SQLAlchemy 2.1.9
  (`sqlalchemy/ext/asyncio/engine.py`): its context exit delegates to the sync `Transaction.__exit__`, which
  rolls back to the savepoint on an exception and re-raises.
- **Review loop and merge tier:** medium (code, tests, LLD text). The diff builds HTML from stored data (a
  stored id in an `href`, corpus excerpts) and changes what a stored table holds, so the loop includes the
  security review. The id goes through `uuid.UUID` before the template, which escapes it.
- **Implementer's decisions** (placement only, no behavior): the names `CacheHit`, `to_cache`, `insert_entry`
  and `reused_passages`; whether `reused_from` reaches `StoredTrace` through `TraceFacts` (as planned) or as a
  `build` argument; how the failing-insert test injects its failure (patching `insert_entry`, or a `CacheEntry`
  that breaks a constraint); the test helpers' names.

## Edge, failure and partial cases

| Case | Result |
| --- | --- |
| Answered run, cache entry inserted | row with `trace_id` = the trace's id, same transaction |
| Cache entry INSERT fails (constraint, statement timeout) | savepoint rolled back; `cache_write_failed` warning (error type only); trace, spans, questions log committed; no row |
| Trace write fails | no trace, no cache row; `trace_write_failed` at `error` (unchanged) |
| Visitor leaves after `done`, before the write | the write is shielded: trace and entry both written (as before) |
| Run cancelled before `done` | no trace, no entry (as before) |
| Hit run cut before `end_with_hit` | outcome `error`, no `reused_from` key |
| Agent hit on a row with `trace_id` | `reused_from` = that id |
| Hit on a row with `trace_id` null (before F02-T52, or its trace deleted) | `reused_from` null |
| Degraded first-question hit | as the agent hit (through `CacheHit`) |
| Next identical question before the trace transaction commits | miss (the window the background write had too) |
| Eval run | `DisabledAnswerCache`: no entry, no hit |
| Page: cached trace, T1 public | note + link `?lang=<lang>` |
| Page: T1 removed, expired and not yet deleted, hidden, or deleted | note + "isn't available" |
| Page: `reused_from` null, missing (before F02-T52), or not a UUID | note + "isn't available"; no error |
| Page: cited chunk gone from `chunks` | `#<id>`, excerpt "—", numbered |
| Page: cited tool source with a non-web URL | listed with its id, no link (`web_link`) |
| Page: the same chunk cited by several claims | listed once, at its first number |
| Page: claims cite nothing (only `gap`) | heading + "The reused claims cite no source." |
| Page: cached trace with `public_ok` false | question hidden as today; note, sources and link rule unchanged |
| Page: T1 removed while T2 is in the edge cache | link stays up to `DASH_CACHE_TTL`; T1 answers 410 |
| Page: any other outcome | unchanged |

## Files and interfaces

- `packages/core/src/rag_core/ports/__init__.py`: `CachedAnswer.trace_id: UUID | None`; `CacheEntry.ttl_s:
  float`; `AnswerCache.store` removed; `TraceFacts.reused_from: UUID | None = None`; `StoredTrace.cache:
  CacheEntry | None = None`; `TraceStore.write`'s docstring.
- `packages/core/src/rag_core/adapters/answer_cache.py`: `LOOKUP` returns `answer_cache.trace_id`;
  `insert_entry(conn, entry, trace_id)` replaces `PgAnswerCache.store`.
- `packages/core/src/rag_core/adapters/trace_store.py`: `write` inserts `trace.cache` in a savepoint after the
  spans and before the questions-log row; logs `cache_write_failed` when it fails.
- `packages/core/src/rag_core/services/answer_cache.py`: `Lookup.reused_from`; `CacheHit(claims,
  reused_from)`; `AnswerCacheService.entry(question, lang, corpus_version, vector, claims) -> CacheEntry`
  replaces `remember`; `_write`, `_writes` and `drain` removed; `AnswerCaching` and `DisabledAnswerCache`
  follow (`entry` returns None).
- `packages/core/src/rag_core/agent/state.py`: `reused_from: Annotated[UUID | None, UntrackedValue]`.
- `packages/core/src/rag_core/agent/nodes.py`: `cache_step` sets `reused_from` on a hit.
- `packages/core/src/rag_core/agent/graph.py`: `RunResult.reused_from`, `RunResult.to_cache`; `_remember`
  returns the entry; `trace_facts(..., reused_from=None)`.
- `packages/core/src/rag_core/services/search_only.py`: `run_degraded` and `_served_from_cache` return
  `CacheHit | None`.
- `packages/core/src/rag_core/services/trace.py`: `TraceRecorder.build` writes `reused_from` on a cached
  trace, outside `walk`; the cache entry reaches `StoredTrace` (through `redacted_trace`'s argument or a
  `replace` in `_store_trace`).
- `apps/api/src/rag_api/ask.py`: passes `reused_from` (the agent result's or the degraded hit's) to
  `trace_facts`, `to_cache` to the trace write, and the degraded turn's claims from `CacheHit.claims`.
- `apps/api/src/rag_api/main.py`: no `answer_cache` drain at shutdown.
- `apps/dashboard/pages/trace_tools.py`: `reused_passages(claims) -> list[Source]` (chunks via `_chunk_rows`,
  then tool sources).
- `apps/dashboard/pages/views.py`: `_trace_context` for `cached` (`reused_passages`, the link, `lang`, a
  `reused` flag); `_reused_trace(payload) -> uuid.UUID | None` (parse, then `exists()` with `public_ok`,
  `removed_at__isnull`, `expires_at__gt=Now()`); `_claims`'s docstring.
- `apps/dashboard/pages/templates/pages/trace.html`: the note in the head chain; the sources heading, legend and
  empty text for a cached trace.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `.mo`: the new strings.
- `tests/conftest.py`: `wait_for_cache_writes` drains `trace_writes`.
- Tests: `tests/dashboard/test_trace_page.py`, `tests/api/test_cache.py`, `tests/core/test_trace_store.py`,
  `tests/core/test_trace_recorder.py`, `tests/core/test_answer_cache.py`.

## Existing tests that change

- `tests/api/test_cache.py::test_an_answered_question_stores_its_claims`: `trace_id` equals the done's trace id,
  not `None` (the new rule).
- `tests/api/test_cache.py::test_a_failing_cache_store_is_a_miss`: the store failure is injected into the
  insert inside the trace transaction, not `PgAnswerCache.store`, and the test also asserts that the second
  run's trace is stored.
- `tests/core/test_answer_cache.py`: the tests that seed rows with `cache.store(entry, TTL_S)` seed with
  `insert_entry` in a short transaction instead;
  `test_a_disabled_cache_looks_nothing_up_and_stores_nothing` asserts that `entry(...)` is None, replacing the
  `remember` and `drain` calls.
- `tests/dashboard/test_trace_page.py::test_the_trace_of_each_outcome_renders[cached]`: the cached case gets
  the note, and `shows_the_trace` reads a cached trace's references as `[n]`, listed from the claims, instead
  of `#<id>`.
- `tests/core/test_trace_store.py`'s `StoredTrace` builder isn't affected (the new fields default to None).

## Data change

None (decision "No data change").

## Commits

zorzo-api, branch `feature/f02-t52-cached-trace-says-so`; each commit passes the tests of the files it touches:

1. `docs: plan the cached trace that says so (F02-T52)` (the plan, the task's Status, `docs/lld.md`).
2. `feat: write the answer cache entry in its trace's transaction` (ports, the `answer_cache` adapter and
   service, `trace_store`, the graph's `_remember`, `ask.py`, `main.py`, `conftest`; the AC2 store tests).
3. `feat: keep the reused trace's id on a cached trace` (lookup, state, `cache_step`, `RunResult`,
   `trace_facts`, the recorder, `search_only`, `ask.py`; the AC2 payload tests).
4. `feat: the trace of a cached answer says so` (dashboard views, `trace_tools`, template, catalog; the AC1 and
   AC2 page tests).

The PR ticks AC1 and AC2 and sets Status "done".

## Documents updated

- `docs/lld.md`, "2. Components and dependencies": the AnswerCache `lookup` row also returns the entry's
  `trace_id`; the AnswerCache `store` row is removed; the TraceStore `write` row writes the cache entry in a
  savepoint.
- `docs/lld.md`, "3. Cross-cutting implementation concepts", "Transactions", "End of a request": where and how
  the cache entry is written (F02-T52).
- `docs/lld.md`, "4. Data": the `answer_cache` row (`trace_id`) and "Stored trace" (`reused_from`).
- `docs/lld.md`, "6.9 Answer cache": "Hit" (the trace keeps `reused_from`) and "Stored" (written with the
  trace, never holds the answer).
- `docs/lld.md`, "8. Client", "Dashboard pages": the `/dash/t/<id>` row (reads and shows) and a new bullet,
  "Reused answer on the trace" (F02-T52).
- `docs/lld.md`, "9. Values and configuration": `SHUTDOWN_DRAIN` drains the answer cache entries with the trace
  writes.
