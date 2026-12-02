# Plan for F02-T12: Retrieval scores and excerpt in the trace

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md) · Prototype:
[prototype](../../prototype/) (`trace.html`, `assets/trace.js`, "Fontes encontradas")

Each `retrieval` hit gains two optional fields, `similarity` and `excerpt`. The hybrid search returns the
vector similarity it already computes. The stream builds the excerpt from the passage it already holds. The
stored trace keeps both, since it stores the stream's events, and the trace page shows them next to the score.
A trace stored before this task keeps T01's single score column.

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given the fixture corpus and a question whose vector is above `SEARCH_MIN_SIMILARITY` for one
fixture passage, and that shares only words with others, when the real `POST /api/v1/ask` answers it with the
fake provider, then:

- each `retrieval` hit in the stream carries `score`, `similarity` and `excerpt`;
- the passage the vector search matched has its cosine similarity to the question, at
  `SEARCH_MIN_SIMILARITY` or above;
- a passage that only the full-text search found has `similarity` null;
- each `excerpt` is the passage's text cut by the rule in "Contract";
- the stored trace's hits are the stream's hits.

Given the committed `contracts/sse-v1.schema.json`:

- `similarity` and `excerpt` are hit properties outside `required`;
- a hit recorded before them (`{id, title, score}`) still validates.

**Planned test:**

- e2e of the API, `tests/api/test_trace.py`, "a retrieval hit carries the similarity and the excerpt".
- Integration, `tests/core/test_vector_store.py`, "a vector hit carries its similarity and a full-text-only
  hit none". The fused setup has one passage that matches by meaning only, one by words only, and one by
  both.
- Unit, `tests/core/test_retrieval.py`, "a long passage's excerpt ends at a word with `...`" and "a short
  passage's excerpt is the whole text, whitespace collapsed". No fixture passage is long enough to be cut.
- Contract, `tests/contract/test_sse_schema.py`, "the hit's similarity and excerpt are optional" and "a hit
  recorded before them still validates".

### AC2

**Mark:** HTTP test

**Scenario:** Given the trace of AC1's question, when the evaluator opens `/dash/t/<id>`, then the sources
table has the document, the excerpt, the similarity and the rerank score for each hit. A full-text-only
hit's similarity shows as "—". A legend says what each score is: for "—", that only the word search found the
passage; for rerank, that it shows the fused score when no rerank level answered. The same holds in
Portuguese with `?lang=pt`.

Given an older trace whose hits carry only `score` (the same trace with the fields removed from the payload
by SQL), when it opens, then the table shows T01's single score column and no excerpt.

**Planned test:** HTTP, `tests/dashboard/test_trace_page.py`, "a trace with similarity and excerpt shows both
scores and the excerpt" and "an older trace shows its single score".

### AC3

**Mark:** HTTP test

**Scenario:** Given the API with a redactor that holds, as a secret, a word of a fixture passage, when the
real `POST /api/v1/ask` answers with that passage among its hits, then the visitor's stream carries the word in
the hit's `excerpt`, and the stored trace carries `[secret]` in its place.

Given a trace whose hit excerpt holds each kind of leak, when the eval's redaction check reads it unredacted,
then it reports `<label> in retrieval`. When the trace was redacted, the check passes.

Given the rest of the suite, the eval trace checks of F02-T04 pass unchanged.

**Planned test:**

- e2e of the API, `tests/api/test_trace.py`, "the excerpt is redacted in the stored trace".
- Unit, `tests/evals/test_trace_checks.py`: the `excerpt` part added to the parameters of "each kind of leak
  in each part of the trace fails the redaction check" and "the same trace redacted passes".

### AC4

**Mark:** Human review

**Scenario:** Given AC2's trace, when the reviewer opens `/dash/t/<id>` at 390, 820 and 1536 px, then the
sources table follows the prototype's columns ("#", document, excerpt, similarity, rerank), becomes cards on
narrow screens with each score labelled in the page's language, and nothing scrolls sideways at 360 px. The
screenshots are in the task folder (`screens/`).

## Contract

### retrieval · server → client · changed

| Item | What it is |
| --- | --- |
| Who receives | The visitor's stream of the request. The trace recorder (stored trace, redacted) and LangSmith's sink get the same event |
| Authentication | The request's gate (unchanged) |
| Confirmation | None |
| Errors | None |

**Payload.** Only the hit changes. `corpus_version` is unchanged.

Before: `hits[]: {id: integer, title: string, score: number}`, all required.

After:

| Field | Type | Required | Meaning |
| --- | --- | --- | --- |
| `id` | integer | yes | Unchanged |
| `title` | string | yes | Unchanged |
| `score` | number | yes | Unchanged value. The schema gains its description: the rerank score of the level that answered, or the fused (RRF) score when no rerank level answered |
| `similarity` | number or null | no (default null) | The cosine similarity between the question's vector and the passage's vector (1 minus pgvector's cosine distance), when the vector side of the fusion matched the passage. That means at `SEARCH_MIN_SIMILARITY` or above, and among the `RETRIEVAL_TOP_K` nearest. Null when only the full-text side found it: its fused score then has no vector term. The API always sends the key |
| `excerpt` | string or null | no (default null) | At most `EXCERPT_CHARS` characters of the passage's text as stored (Markdown marks included). Whitespace runs become one space. A longer text is cut at its last space within `EXCERPT_CHARS − 3` characters and ends with `...` (three ASCII dots, which NFKC leaves as they are, so the stored text matches the stream's). When the first word alone is longer, it is cut there. The API always sends a string. Null exists only so that streams recorded before this field stay valid |

The schema keeps `additionalProperties: false`. Old hits validate against the new schema, and new hits are
read by clients that ignore extra keys (the site reads `id`, `title` and `score` only). The site's recorded
streams validate against the copy of the schema they were recorded with (`tools/record_streams.py` copies
both together).

### public_traces.payload · zorzo Postgres · changed (JSON content; no column, constraint or migration)

The hits of each stored `retrieval` event are the stream's hits redacted, so they gain `similarity` (stored as
sent; the redactor passes numbers and null unchanged) and `excerpt` (the redactor's canonical text: it may
differ from the stream's where the redactor replaced a span). Readers find two shapes for as long as
`RETENTION_PUBLIC_TRACES` keeps a trace written before this task:

- before: `{id, title, score}`;
- after: `{id, title, score, similarity, excerpt}`, with `excerpt` always a string.

The trace page picks the layout per trace: the detailed table when the last `retrieval` event's hits carry
`excerpt`, T01's otherwise.

## Contract verification

- `similarity` set for a vector match, at or above `SEARCH_MIN_SIMILARITY`: AC1 (API and vector store tests).
- `similarity` null for a full-text-only hit: AC1 (API and vector store tests).
- `excerpt` cut rule (whitespace, word boundary, `...`, a first word longer than the limit): AC1 (unit tests).
- Both fields optional in the snapshot, and an old hit still valid: AC1 (contract tests).
- `score` keeps its value: the existing `tests/api/test_ask.py` assertion of the rerank scores, unchanged.
- Stored hits equal the stream's when nothing is redacted: AC1. `excerpt` redacted in the stored trace: AC3.
- Both stored shapes read by the trace page: AC2.

## Decisions

- **The similarity comes from the search query, not a second query.** `HYBRID_SEARCH`'s `vec` CTE already
  orders by the distance. It also returns `1 - distance` as `similarity`, `fts` returns a typed NULL in that
  column, and `fused` keeps `max(similarity)`, which ignores NULLs. `SearchHit` gains `similarity: float | None
  = None` after `authority`, so the positional constructions in tests stay valid. The rerankers build their
  output with `dataclasses.replace(score=…)`, and the fake one returns the hits as they are, so the
  similarity survives every rerank level with no change to them.
- **The excerpt is built where the event is built** (`services/stream.py`, `emit_retrieval`). The passage's
  text is already on `SearchHit.content` there, the search-only path and the agent share it, and the adapter
  stays free of display rules.
- **`EXCERPT_CHARS` = 160, a code constant in `services/stream.py`, not a `limits.yaml` value.** 160 characters
  is about one sentence: two lines in the desktop table, three or four on a phone card. That is longer than
  the prototype's one-line cells, so the page never has to cut the text with CSS (see the decision on the
  prototype's departures). It is a display value. Every `limits.yaml` change changes `model_config_version` (LLD "6.1
  Corpus version"), which would force a new eval run before the next activation for no change in answers. On
  six hits it adds about 1 KB to a stream and to a stored trace.
- **Library check for the excerpt cut:** the standard library's `textwrap.shorten` collapses whitespace and cuts
  at a word. Checked on the installed Python 3.13: when the first word is longer than the width, it returns
  only the placeholder (`'...'`), so a passage that opens with a long URL would show nothing. Verdict: not
  used. A five-line helper (`" ".join(text.split())`, `rfind(" ")`, a hard cut as the fallback) is ours. No
  Markdown library either: the excerpt is the stored passage text, as `corpus.json` publishes it.
- **Redaction needs no new code.** The recorder runs `Redactor.walk` over every stored event, so the excerpt is
  redacted like the title. The corpus already passed the ingest's gitleaks and PII scans (LLD "6.1 Corpus
  version"), and its full text is public in `corpus.json`, so the stream's unredacted excerpt shows the visitor
  nothing new. The eval redaction check reads every string of an event (`trace_strings`), so it covers the
  excerpt with no change. An excerpt that quotes a system prompt line of 40 characters or more is reported as a
  leak, as it should be. None of today's corpus does: checked against the zorzo prompts.
- **The site doesn't change.** It already has every passage's full text from `corpus.json`, and it reads only
  `id`, `title` and `score` of a hit. Its schema copy and recorded streams are refreshed together, the next
  time `tools/record_streams.py` runs.
- **LangSmith's sink doesn't change.** It keeps sending the hit's title, id and score.
- **The page's labels:**
  - the columns follow the prototype: "#", "document", "excerpt", "similarity", "rerank";
  - the rerank column shows `score`, and the legend under the table says that it holds the fused score when
    no rerank level answered;
  - on narrow screens, where the table becomes cards and the header is hidden, each score cell carries its
    own translated label in the HTML. The prototype's CSS `content: "sim "` would be English in both
    languages;
  - all new strings go in the Portuguese catalog, recompiled.
- **The similarity is formatted like the score:** three decimals with the language's decimal mark
  (`format.score`). "—" (`NO_VALUE`) stands for null.
- **No decision shared with the wave's other tasks.** T06 adds a session column to `public_traces` and writes it
  in the trace store (`TraceFacts`, `adapters/trace_store.py`, a migration). This task touches neither: it
  changes the event model, the search query and the stream helper. Only textual merge conflicts are expected
  (`tests/api/test_trace.py`, `docs/lld.md` in different sections). T05 and T09 don't read the hits' scores.
- **The similarity of a full-text-only hit is null** (owner's decision, 2026-12-02). The hit got no vector term in
  the fusion, matching the search's own rule ("a vector hit counts only at `SEARCH_MIN_SIMILARITY` or above");
  the page shows "—".
- **Scores without bars, the excerpt whole** (owner's decision, 2026-12-02). The scores show as numbers: the
  local reranker returns unbounded, often negative, numbers and the remote level 0 to 1. The excerpt shows
  whole, wrapping lines, since a touch screen can't hover. Bars may come with F02-T11.
- **AC4, the layout review** (owner's decision, 2026-12-02). Task.md gains AC4, human review: see the criterion
  below. T01's AC7 checked only the single-score table.
- **The LLD changes are approved and applied** (owner's decision, 2026-12-02), as listed in "Updated documents".
- **The `RELEVANCE_FLOOR` divergence is recorded, not fixed** (owner's decision, 2026-12-02). LLD "6.3 Agent
  run" compares `RELEVANCE_FLOOR` with the best fused score, while `retrieve_step` compares it, and
  `ASSESS_SKIP_SCORE`, with `passages[0].score`, the rerank score after a rerank level. The LLD "12. Open
  questions" line on both values notes it, to settle at the M3 calibration. No code change here.

## Files and interfaces

- `packages/core/src/rag_core/events.py`: `Hit` gains `similarity: float | None = None` and `excerpt: str |
  None = None`, with descriptions. `score` gains a description.
- `contracts/sse-v1.schema.json`: regenerated with `uv run python -m rag_core.events`.
- `packages/core/src/rag_core/ports/__init__.py`: `SearchHit.similarity: float | None = None`.
- `packages/core/src/rag_core/adapters/pgvector_store.py`: `HYBRID_SEARCH` returns `similarity` (the `vec`,
  `fts` and `fused` CTEs and the final `SELECT`), and `PgVectorStore.search` passes it to `SearchHit`.
- `packages/core/src/rag_core/services/stream.py`: `EXCERPT_CHARS`, `EXCERPT_MARK = "..."`, `excerpt(text:
  str) -> str`, and `emit_retrieval` sending `similarity` and `excerpt`.
- `apps/dashboard/pages/views.py`: `_Source` gains `excerpt: str | None` and `similarity: str`. `_sources`
  reads them, and `_trace_context` adds `detailed_sources: bool`.
- `apps/dashboard/pages/templates/pages/trace.html`: the detailed table (excerpt, similarity, rerank, the
  legend, the labels for narrow screens) when `detailed_sources` is true, T01's table otherwise.
- `apps/dashboard/pages/static/pages/styles.css`: the column widths of the detailed table, the excerpt's style,
  and the card grid below 720 px with the score labels.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`: the new strings.
- Tests: `tests/api/test_trace.py`, `tests/core/test_vector_store.py`, `tests/core/test_retrieval.py`,
  `tests/contract/test_sse_schema.py`, `tests/dashboard/test_trace_page.py`, `tests/evals/test_trace_checks.py`.

## Existing tests that change

- `tests/dashboard/test_trace_page.py`: the literals that read the sources table as "number, title, score" now
  include the excerpt and the similarity, since an API-written trace gets the detailed table:
  - `RERANKED` (AC1 of T01, the answered outcome);
  - the `sources` entries of `PORTUGUESE` and `ENGLISH` (the language test).

  The order, numbering and cited marks they check stay the same. `test_stored_text_is_escaped` gains an
  excerpt holding HTML, which must render as text.
- `tests/evals/test_trace_checks.py`: `PARTS` and `_leaky_trace` gain the `excerpt` part (AC3). The existing
  cases stay.
- None of `tests/api/test_trace.py`'s current tests change. "The stored trace comes from the stream's events"
  compares the stored events with the stream's as a whole, so it now covers the new fields too. The fixture
  passages hold nothing the redactor replaces.

## Data change

None. Traces stored before the change keep their hits as they are, and the page reads both shapes until
retention deletes them.

## Updated documents

- `docs/features/02-transparency/tasks/12-retrieval-scores-and-excerpt-in-the-trace/task.md`: Status "in
  progress"; AC4 added.
- `docs/lld.md`:
  - "2. Components and dependencies", Ports, VectorStore `search`, Returns: hits with fused scores and the
    cosine similarity of a vector match;
  - "4. Data", "Stored trace": a `retrieval` hit keeps `similarity` and `excerpt`; older hits carry only
    `score`;
  - "8. Client", "Dashboard pages", `/dash/t/<id>`, Shows: the excerpt, similarity and rerank score;
  - "9. Values and configuration": the new row `EXCERPT_CHARS` (160, code, planned);
  - "12. Open questions": the `RELEVANCE_FLOOR` and `ASSESS_SKIP_SCORE` line notes the rerank-versus-fused
    divergence.
- `docs/hld.md`: no change. It doesn't describe the hits' fields.
