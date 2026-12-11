# Plan for F02-T34: Trace page expiry, excerpt mark, order and legend

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Five review items that F02-T32 decided as fixes (its plan, "Triage" and "Fix tasks"), all on the trace page
`/dash/t/<id>`. The code was read on `main` `0ff6de1` (2026-12-11):

- T32-30: `views._trace_context` sets `expires_in` with `timeuntil(trace.expires_at, depth=EXPIRY_DEPTH)`, and
  Django's `timesince` returns "0 minutes" for any time under a minute (checked in the installed
  `django/utils/timesince.py`). `pages/http.public_page` sends `max-age=DASH_CACHE_TTL` on every page.
- T32-44: `trace_tools.TOOL_CHUNKS_SQL` reads `left(c.content, EXCERPT_READ_CHARS)` (640 characters), and
  `fmt.excerpt` adds the mark only when the flattened read is over `EXCERPT_CHARS` (160).
- T32-45: `_trace_context` orders the spans by `("started_at", "id")`. The recorder (`rag_core/services/trace.py`,
  `TraceRecorder`) appends a tool span when the call ends and the `tools` span when the step ends, so a tool
  span always has the lower id: at a tie of `started_at` it sorts above its `tools` row.
- T32-46: the cited badge is `<span class="ref solid">[n]</span>` in the first cell (`source_cells.html`), and
  `.found td` has `overflow-wrap: anywhere` in a fixed 44 px column (`.found--detailed th:nth-child(1)`).
- T32-47: the legend in `trace.html` (the `has_marks` paragraph), with its PT msgstr in `django.po`.

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given a stored trace with 30 seconds left to its `expires_at`, when `/dash/t/<id>` renders in
English and in Portuguese, then the header reads "the link expires in less than a minute" and "o link expira
em menos de um minuto", and never "0 minutes" or "0 minutos"; given a trace with 90 seconds left, then it
reads "1 minute", as before.

**Planned test:** HTTP, `tests/dashboard/test_trace_page.py`, "a trace near its expiry says less than a
minute and is cached no longer than its time left" (parametrized on `lang`; the trace inserted by SQL with
`expires_at = now() + interval '<n> seconds'`, as `test_every_tool_status_shows_its_label` does).

### AC2

**Mark:** HTTP test

**Scenario:** Given `DASH_CACHE_TTL` of 37 s (the file's `TEST_CACHE_TTL_S`) and a stored trace with 20 seconds
left, when `/dash/t/<id>` renders, then `Cache-Control` is `public, max-age=<n>` with `0 <= n <= 20`; given a
trace with 90 seconds left, then `max-age` is 37; the 404 and 410 notices keep `max-age=37`
(`test_pages_send_the_cache_and_security_headers`, unchanged).

**Planned test:** HTTP, the same case as AC1, with `override_settings(DASH_CACHE_TTL=TEST_CACHE_TTL_S)`.

### AC3

**Mark:** HTTP test

**Scenario:** Given three chunks of a `candidate` corpus version (never live, so no search finds them), each a
tool passage of a stored trace (a `tool` end returning their ids, none among the hits):
- one 700 characters long whose first 640 flatten to under `EXCERPT_CHARS` (a short sentence, then a
  whitespace run);
- one longer than 640 characters whose first 640 flatten to exactly `EXCERPT_CHARS`;
- one 600 characters long that flattens to under `EXCERPT_CHARS` (read whole);

when `/dash/t/<id>` renders, then the first two excerpts end with "..." and are at most `EXCERPT_CHARS` long,
and the third shows whole, with no mark.

**Planned test:** HTTP, `tests/dashboard/test_trace_page.py`, "a tool excerpt cut by the read keeps its mark".
The version, document and chunks are inserted with the SQL of `tests/dashboard/test_retention.py`
`seed_version` and deleted in the fixture's teardown, since the corpus database is shared by the session.

### AC4

**Mark:** HTTP test

**Scenario:** Given a stored trace whose `tool` span and `tools` span have the same `started_at`, the `tool`
span inserted first (the lower id, as the recorder writes them), when `/dash/t/<id>` renders, then the
timeline shows the `tools` row, then the tool row, then the next step.

**Planned test:** HTTP, `tests/dashboard/test_trace_page.py`, "a tool span that starts with its tools span
sorts after it" (spans inserted by SQL, as `test_every_tool_status_shows_its_label` does; the order read with
`timeline(text)`).

### AC5

**Mark:** human review

**Scenario:** Given the dashboard served on the branch over the database `tools/browser-check/seed.py` seeds
(its trace cites sources `[1]` to `[3]`), when the reviewer opens the trace at 1536 px, then each cited badge
in the sources table is on one line. The screenshot of the sources panel is in this folder
(`sources-1536.png`), with the commands in `visual-check.md`.

### AC6

**Mark:** HTTP test

**Scenario:** Given the trace of `ask_projects` (tool passages with marks), when `/dash/t/<id>` renders in
English and in Portuguese, then the mark legend is the new wording ("Decisions") and the old clause ("and
its excerpt is read from the corpus" / "e o texto dele é lido do corpus") appears nowhere; given a trace with
no tool span, no sentence of the legend shows in either language. The Portuguese case reads the compiled
`.mo`, so it fails if the catalog isn't rebuilt.

**Planned test:** HTTP, `tests/dashboard/test_trace_page.py`, the existing "each tool call shows in the
timeline and its passages next to the retrieved chunks" (both languages) and "a trace with no tool span renders
as before", with `TOOL_TEXT["en"|"pt"]["legend"]` set to the new wording.

### AC7

**Mark:** document

**Scenario:** Given the PR's diff, when the reviewer greps `F02-T34` in the two source files, then each item
carries its fixed status:
- F02-T01 `01-trace-page/review-nits.md`, the "in 0 minutes" row: the Status cell ends with "; fixed
  (F02-T34)";
- F04-T04 `04-tool-steps-on-site-and-trace/review-nits.md`, the `TOOL_CHUNKS_SQL`, timeline order, cited badge
  and mark legend bullets: a line `**Status (F02-T34):** fixed`.

## Contract

### GET /dash/t/<id> · altered

| Item | Before | After |
| --- | --- | --- |
| Response headers, 200 | `Cache-Control: public, max-age=<DASH_CACHE_TTL>` | `Cache-Control: public, max-age=<min(DASH_CACHE_TTL, whole seconds left to expires_at)>` |

The 404 and 410 notices, and every other `/dash/*` page, keep `max-age=<DASH_CACHE_TTL>`. No API route, event
or table changes.

## Contract verification

- `GET /dash/t/<id>`, 200, `max-age` capped at the time left: AC2.
- `GET /dash/t/<id>`, 200 with more time left than `DASH_CACHE_TTL`, and the 404 and 410 notices:
  `max-age=DASH_CACHE_TTL`, AC2 (with the existing headers test).

## Decisions

- **Time left, one clock.** `trace_page` takes `now = datetime.now(UTC)` once; the header and `max-age` both
  use it. `_find` filters on the database's `now()`; the two clocks are the same host in production (Postgres
  in the VPS's compose), and the time left is clamped at 0, so a skew can only shorten the cache.
- **`max-age` is whole seconds, rounded down,** so it never exceeds the time left. With under a second left it
  is 0, and the edge function stores no answer whose `max-age` isn't above zero (LLD "Dashboard pages",
  *Window*), so the next request reaches the dashboard and gets the 404.
- **Only the trace page is capped.** The 410 notice of a removed trace shows nothing of the trace, so serving
  it up to `DASH_CACHE_TTL` past expiry hides nothing; the 404 has no expiry.
- **"Less than a minute"** replaces Django's text when the time left is under 60 s: a new msgid with a
  `pgettext` context, in the existing "the link expires in %(expires_in)s" sentence, so that sentence's msgid
  doesn't change. From 60 s up, `timeuntil` stays (with `now=` passed).
- **The read cut decides the mark.** `TOOL_CHUNKS_SQL` also selects `length(c.content) > %(read)s` (the
  review's fix), and `fmt.excerpt(text, cut=True)` ends the excerpt with the mark: the flattened read whole plus
  the mark when it fits in `EXCERPT_CHARS - len(EXCERPT_MARK)`, otherwise the SSE rule's cut at the last space.
  So the excerpt stays at most `EXCERPT_CHARS`. When the 640-character window ends inside a word, that word's
  start shows before the mark; the mark says the text goes on, and dropping the last word would also drop a
  whole one when the window ends at a space. Reading the whole chunk and flattening it in SQL (exact `Hit.excerpt`
  over the full text) was set aside: Postgres's `\s` and Python's `str.split()` differ on some Unicode spaces,
  and the bounded read was a F04-T04 choice.
- **Tie-break by stage.** The spans are sorted in Python by `(started_at, step == "tool", id)`: at the same
  instant, a step's span sorts before a tool span, as the review proposed and the LLD now says. A tool span
  starts inside its `tools` span and before `assess`, so the rule can't move it past a later step unless the
  clock can't tell two instants apart (Linux's has microseconds).
- **The badge doesn't wrap.** `.found .ref { white-space: nowrap; }`. The column stays 44 px: a two-digit
  badge ("[12]", about 34 px at 1536 px) fits the cell's content and right padding, so no other layout moves
  and F02-T38 recaptures one change only.
- **Catalog.** The `.po` gets the new legend msgid and "less than a minute", the old legend msgid is removed,
  and the `.mo` is rebuilt with the command of `apps/dashboard/AGENTS.md`.
- No library is involved: no infrastructure is built (`patch_cache_control` already sets the header).
- **The legend's wording** (owned by this task; owner, 2026-12-11), in two sentences so the claim about the
  corpus is limited to a document: a web link and a `list_projects` passage have no excerpt, and a deleted
  chunk shows "—".
  - EN: "A mark names the tool call (the tool and its argument) that returned the passage. A passage with no
    scores came only from a tool; a document's excerpt is read from the corpus, which is public."
  - PT: "Uma marca indica a chamada de ferramenta (a ferramenta e seu argumento) que retornou o trecho. Um
    trecho sem scores veio só de uma ferramenta; o texto de um documento é lido do corpus, que é público."
- The plan, its decisions and the LLD changes are approved as written (owner, 2026-12-11).

## Files and interfaces

- `apps/dashboard/pages/http.py`: `public_page(response, lang, max_age: int | None = None)` and
  `render_public(request, template, context, status=HTTP_OK, max_age: int | None = None)`; `None` means
  `DASH_CACHE_TTL`. Module docstring says a trace page caps it.
- `apps/dashboard/pages/views.py`: `trace_page` computes `now` and passes
  `max_age=min(settings.DASH_CACHE_TTL, _seconds_left(trace, now))`; `_seconds_left(trace, now) -> int`
  (whole seconds, at least 0); `_expires_in(expires_at, now) -> str` ("less than a minute" under
  `SECONDS_PER_MINUTE`, otherwise `timeuntil`); `_trace_context(trace, now)`; the spans sorted by
  `_timeline_order(span)`. Module docstring updated.
- `apps/dashboard/pages/trace_tools.py`: `TOOL_CHUNKS_SQL` selects the cut flag; `_chunk_rows` returns
  `dict[int, tuple[str, str, bool]]`; `_chunk_passages` passes `cut` to `fmt.excerpt`.
- `apps/dashboard/pages/format.py`: `excerpt(text: str, cut: bool = False) -> str`.
- `apps/dashboard/pages/templates/pages/trace.html`: the legend's new msgid.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`: the two new entries, the old legend
  removed.
- `apps/dashboard/pages/static/pages/styles.css`: `.found .ref` no-wrap.
- `tests/dashboard/test_trace_page.py`: the AC1/AC2, AC3 and AC4 cases, and a fixture for the `candidate`
  version's chunks.
- `docs/features/02-transparency/tasks/01-trace-page/review-nits.md` and
  `docs/features/04-agent-and-defenses/tasks/04-tool-steps-on-site-and-trace/review-nits.md`: the statuses of
  AC7.
- This folder: `visual-check.md` and `sources-1536.png` (AC5).

## Existing tests that change

`tests/dashboard/test_trace_page.py`: `TOOL_TEXT`'s two `legend` strings take the new wording (AC6), and
`test_a_trace_with_no_tool_span_renders_as_before` splits the legend into its sentences and clauses (on ". "
and "; ") instead of on "; " alone. No other expected value changes: the fixture corpus's tool chunks keep the
excerpts `excerpt(content)` gives them, and the headers test's traces have 30 days left.

## Data change

None. The `candidate` version of AC3 is test data, made and removed by its fixture.

## Documents updated

- `docs/lld.md`, section 8 "Dashboard pages", the paragraph on `Cache-Control`: a trace page's `max-age` is the
  smaller of `DASH_CACHE_TTL` and the whole seconds left to its `expires_at`.
- `docs/lld.md`, "Tool calls on the trace", *Timeline*: at the same instant, a tool span sorts after another
  step's span.
- `docs/lld.md`, "Tool calls on the trace", *Tool passages*: only the chunk's start is read, and a chunk longer
  than that read ends with the mark even when the read flattens to `EXCERPT_CHARS` or less.
- `docs/lld.md`, section 9, `DASH_CACHE_TTL` row: a trace page's `max-age` is at most its time left. Header
  date.

## Overlap with sibling tasks

- F02-T33 (evals page) and F02-T35 (charts) also edit `styles.css`; F02-T33 likely edits `django.po`/`.mo`.
  The `.mo` is binary: whichever task merges second rebuilds it from the merged `.po` instead of resolving the
  conflict by hand.
- F02-T38 recaptures the trace figure from the page this task leaves (its "Blocked by"); only the badge's
  wrapping and the legend's text change what it captures.
