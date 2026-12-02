# Plan for F02-T06: Activity page

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md) · Prototype:
[prototype](../../prototype/) (`index.html`, `assets/styles.css`, `screens/dash-*.jpg`)

The `/dash/` page with the panels this task owns (headline figures, questions per day, topics, most cited
sources, recent questions), the grid every `/dash/` panel goes into, the `window` parameter, and the
`public_traces.session_hash` column the API writes so the page counts conversations. The status, budget and
time-per-step panels go into this grid in F02-T07, F02-T08 and F02-T11.

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given `public_traces` rows (with their `trace_spans`) seeded by SQL on known UTC days, outcomes,
times, tokens, fallbacks and sessions, including a row just outside the 7-day window, one just outside the
30-day window and one past `expires_at` inside it, when the evaluator opens `/dash/?window=7` and
`/dash/?window=30`, then each page shows the conversations, questions, median and p95 time, success and
fallback rates and input and output tokens of its window, computed by the rules of LLD "Dashboard pages",
and marks its window as current. Given no `window`, or `window` set to `14`, `abc` or empty, then the page
shows the 30-day figures with 30 marked current. Given `/dash/?window=7`, then the language switch links to
`?lang=pt&window=7` and the window links keep the page's language.

**Planned test:** HTTP, `tests/dashboard/test_activity_page.py`, "the headline figures follow the window",
"a missing or invalid window is 30 days" and "the language switch keeps the window".

### AC2

**Mark:** HTTP test

**Scenario:** Given seeded rows whose claims cite chunks of the fixture corpus, when `/dash/` is fetched, then
the HTML holds, as text, the questions of each UTC day of the window per outcome, each topic (intent) with
its share, and the most cited sources with title, kind and the number of answers citing them; each chart is
an inline `<svg>` drawn on the server; the page has no `<script>` and no inline style, and sends the
`Cache-Control`, Content Security Policy and other headers of the trace page. Given an empty window, then
each panel says it has nothing yet and the page still answers 200. Given production's manifest static
storage, then every static file the page names was collected.

**Planned test:** HTTP, `tests/dashboard/test_activity_page.py`, "the charts' figures are in the HTML", "the
activity page reads without JavaScript and sends the cache and security headers", "an empty window renders
every panel" and "every static file the activity page names exists".

### AC3

**Mark:** HTTP test

**Scenario:** Given one seeded row per stored outcome with `public_ok` true, plus an `answered` row with
`public_ok` false, one with `removed_at`, one past `expires_at`, and more allowed rows than the list holds,
when `/dash/` is fetched, then the recent questions list shows only the newest allowed rows (outcome
`answered`, `abstained` or `cached`, `public_ok` true, no `removed_at`, not past `expires_at`), newest
first, up to the list's size, each with its outcome and time and a link to `/dash/t/<id>?lang=<lang>`; the
question text of every other row appears nowhere in the HTML.

**Planned test:** HTTP, `tests/dashboard/test_activity_page.py`, "recent questions list only public answered,
abstained and cached questions".

### AC4

**Mark:** HTTP test

**Scenario:** Given two questions sent by the real `POST /api/v1/ask` with the fake provider in one session
(one answered, one blocked by the guard) and one in another session, when their `public_traces` rows are
read, then each holds `HMAC-SHA256(SALT_SEED, session)` as lowercase hex: the same for the two questions of
one session, different for the other, and the raw session id is in no column of the row nor in its payload.
Given seeded rows in the window with two distinct hashes over three rows and one row with no hash, when
`/dash/` is fetched, then it shows 2 conversations and 4 questions, and no hash appears in the HTML of
`/dash/` or of a trace page. Given the migrated schema, when the previous image's trace `INSERT` (the column
list before this task) runs, then it succeeds and leaves `session_hash` null.

**Planned test:** HTTP, `tests/api/test_trace.py`, "the stored trace carries the session hash, never the
session"; HTTP, `tests/dashboard/test_activity_page.py`, "conversations count distinct sessions, and rows
without one count as questions only"; integration, `tests/schema/test_migrations.py`, "the previous API's
trace insert still works".

### AC5

**Mark:** human review

**Scenario:** The reviewer opens `/dash/` locally with seeded rows at 390, 820 and 1536 px and at 360 px, and
compares it with `prototype/screens/dash-*.jpg`: the panels this task builds sit in their prototype cells at
each width (three columns from 1280 px, two from 720 px with the wide panels spanning both, one below 720
px in the prototype's order), with the prototype's tokens and type, the recent questions as one card per row
on a phone, and no sideways scroll at 360 px. The cells of the status, active chain, budget, daily spending
and time-per-step panels are empty until F02-T07, F02-T08 and F02-T11 fill them (AC5 covers the panels this task
builds). The manual script and the screenshots are in the task folder (`manual-check.md`, `screens/`).

## Contract

### GET /dash/ · new

| Item | What it is |
| --- | --- |
| Authentication | Public |
| Path and query parameters | `window`: `7` or `30`, optional; missing or any other value (`14`, `abc`, empty) is 30. `lang`: `en` or `pt`, optional; anything else is English (as on the trace page). Both are read as Django reads a query value (the last one when repeated); other parameters are ignored |
| Request body | None |
| Incoming headers | None read |
| Success response | `200 text/html; charset=utf-8`: the activity page of the window, in the language |
| Response headers | As `GET /dash/t/{id}` (F02-T01): `Cache-Control: public, max-age=<DASH_CACHE_TTL>`; the `'self'`-only `Content-Security-Policy`; `X-Content-Type-Options: nosniff`; `X-Frame-Options: DENY`; `Referrer-Policy: same-origin`; `Content-Language: en \| pt` |
| Errors | None of its own: an invalid `window` or `lang` falls back and answers 200 |

`/dash` without the slash keeps Django's `APPEND_SLASH` redirect to `/dash/`, as any other path does.

### public_traces · data · changed

- New column `session_hash`: `text`, null, no default. `HMAC-SHA256(SALT_SEED, session)` as 64 lowercase hex
  characters, where `session` is the request's session id in canonical UUID form (lowercase, with hyphens);
  written by the API with the trace. Null on rows written before the migration, or by the previous API image.
- No new key, unique, foreign key, index or `CHECK`: the page counts distinct values over the window's rows,
  which the existing `created_at` index already narrows.
- Migration `0007_public_trace_session_hash`: one `AddField` (`ALTER TABLE public_traces ADD COLUMN
  session_hash text NULL`), additive, with no table rewrite and no hand-written SQL.

No stream event changes, and no other table changes.

## Contract verification

- `GET /dash/` 200 with the figures of the window: AC1 (headline), AC2 (charts), AC3 (recent questions).
- `window` `7` and `30`, and the fallback of a missing or invalid value to 30: AC1.
- `lang` on `/dash/` and the switch keeping `window`: AC1.
- `Cache-Control`, the CSP and the other headers, no script or inline style: AC2.
- `public_traces.session_hash` written by the real API as the HMAC, never the raw id: AC4.
- The column nullable with no default, so the previous image's insert still works: AC4.
- The edge cache key holding `lang` and `window` is production infrastructure (spec, "Out of scope"): recorded
  in LLD "Dashboard pages", not tested here.

## Decisions

- **No chart library: SVG written by the templates, with its geometry computed in `pages/charts.py`**, as
  F02-T01's timeline already is. Checked in the installed code (2026-12-02): pygal 3.1.3 (2026-06-18) puts
  an inline `<style>`, a `style` attribute and an inline `<script>` in every chart even with `js=[]`
  (`pygal/svg.py`, `add_scripts`), so the CSP would strip its styling, and a small stacked chart is 16 KB;
  matplotlib 3.11.2 writes a `<style>` element and `style` attributes on every element
  (`backends/backend_svg.py`) and brings about 90 MB of dependencies (numpy, fontTools, Pillow) into the
  dashboard image; leather 0.4.1 writes clean presentation attributes but has no stacked columns, fixed
  pixel sizes, its own colors and font, and is alpha; Vega-Altair (vl-convert) and Plotly (kaleido) need a JS
  engine or a headless browser to render on the server; Chart.js, Apache ECharts, uPlot and Observable Plot
  draw in the browser, and the spec puts every 2D chart in the HTML without JavaScript. What stays ours: bar
  and column geometry (a few lines of arithmetic), recorded in LLD "Libraries", "Dashboard charts".
- **SVG under the CSP:** shapes carry presentation attributes only (`x`, `y`, `width`, `height`) and a class
  per series; colors come from the stylesheet. Numbers in attributes go through `unlocalize`, so Portuguese
  pages don't write a decimal comma into SVG. Columns and bars are drawn in a fixed `viewBox` with
  `preserveAspectRatio="none"` and `vector-effect="non-scaling-stroke"` gridlines; the axis labels are HTML
  outside the SVG (a column of five tick labels spread with `space-between` over evenly spaced gridlines, and
  one class per window for the day labels' grid), so text never stretches with the panel and no inline style
  is needed. The y axis tops out at the smallest 1, 2 or 5 × 10ⁿ at or above the busiest day, with ticks at
  each quarter.
- **The figures in the HTML:** each column has an SVG `<title>` with the day and its count per outcome (the
  browser shows it on hover with no script), and the chart is followed by a table with the same figures in
  the `sr` (screen-reader) class; the SVG itself is `aria-hidden`. Topics and cited sources are lists whose
  label, share and count are visible text, with the bar as a one-rect SVG. F02-T11's tooltips go on top.
- **`pages/charts.py` is generic:** `stacked_columns` takes the rows, the series and an optional ceiling, so
  F02-T08's daily spending chart against the cap reuses it.
- **The `/dash/` grid is the prototype's**, moved from `prototype/assets/styles.css` into the dashboard
  stylesheet with every `/dash/` panel class, the ones of F02-T07, F02-T08 and F02-T11 included, so those
  tasks only add their sections: from 1280 px three columns (`432fr 576fr 416fr`), the first with headline
  figures, topics and most cited sources, the second with questions per day, time per step and recent
  questions, the third with status, active chain, budget and daily spending, each panel at the prototype's
  height; from 720 px two columns with the columns dissolved and the order headline figures, status,
  questions per day (wide), time per step (wide), topics, budget, recent questions (wide), active chain,
  daily spending, most cited sources (wide); below 720 px one column in the order headline figures, status,
  questions per day, time per step, recent questions, budget, daily spending, topics, most cited sources,
  active chain. Recent questions become one card per row below 720 px.
- **`window`:** `7` or `30` (`DASH_WINDOWS` in LLD "9. Values and configuration", constants in
  `pages/activity.py`), anything else is 30, as the spec decides. An invalid value renders the 30-day page,
  not a redirect: AC1 asks for the fallback, and a redirect would add a second response shape to cache. Each
  odd value is still its own edge entry, as an odd `lang` already is; the page's queries are a handful of
  aggregates over at most 30 days of traces, so a cache miss is cheap.
- **The window is UTC days, today included:** window N covers the rows created from the start (00:00 UTC) of
  the day N − 1 days before today, and not past `expires_at`, so the days of the questions-per-day chart are
  whole UTC days, as `budget_daily`'s are (LLD "6.2 Daily budget"). With `RETENTION_PUBLIC_TRACES` at 30 days,
  the oldest day of the 30-day window is complete; the LLD value row says the window needs that retention.
- **Toggles are links:** the window switch is two links (`?window=7&lang=<lang>`, `?window=30&lang=<lang>`)
  with `aria-current` on the current one, styled like the language switch; the language switch on `/dash/`
  carries the canonical `window` (never the raw query, so no stray parameter is echoed). `base.html` takes the
  page's extra parameters from the view (empty on the trace page), so the trace page's links stay exactly as
  F02-T01 froze them.
- **Recent questions:** the newest `RECENT_QUESTIONS_MAX` (6, the prototype's rows) allowed rows by
  `created_at`, then `id`; "when" in UTC with the page language's short date and time, the question as stored
  and escaped, the outcome as the trace page labels it (`pages.views.OUTCOMES`), the time in seconds, and a
  link to `/dash/t/<id>?lang=<lang>` labeled "Open the trace of: <question>". Not windowed: it is the latest.
- **Most cited sources:** for each `doc_key`, the number of the window's answers whose published claims
  (`supported` or `partial`) cite one of its chunks, by joining the claims' chunk ids to `chunks` and
  `documents`; title and kind from the document's row in the newest corpus version that has it; the top
  `CITED_SOURCES_MAX` (7, the prototype's rows), ties by title. Chunk ids, not the payload's hit titles,
  because a cached answer's trace has claims but no `retrieval` hits; a version's chunks outlive every trace
  that cites them (a retired version is deleted `RETENTION_RETIRED_VERSIONS` after it retires, a trace
  `RETENTION_PUBLIC_TRACES` after it is written), and a citation whose chunk is gone is not counted. The
  panel links to `/dash/sources?lang=<lang>` ("see the N sources", N the active version's documents), the
  page F02-T09 builds.
- **Topics:** each intent's share of the window's questions that have an intent, one decimal, highest first
  (ties by name); questions with no intent (`route` didn't answer: blocks, degraded mode, errors) are left
  out, and the panel's hint says so. Bars are scaled to the largest topic, as in the prototype.
- **Formats** (in `pages/format.py`, with the page language's decimal mark): counts grouped (`1,240`); times
  in seconds with one decimal, half up (`2.1 s`); rates in percent with one decimal, half up, a trailing `.0`
  dropped (`94%`, `6.2%`); tokens grouped below 10,000, then in thousands with one decimal (`15.3 k`), then
  in millions with two (`4.10 M`); a figure with nothing to compute (no question, no model call) shows "—".
- **Top bar meta:** "updated HH:MM:SS UTC · cached up to `DASH_CACHE_TTL` s", the render time, which is what
  the edge serves for up to that long.
- **Every panel has an empty state** ("no questions in this window yet", and so on), so a fresh deployment
  renders 200 with no division by zero.
- **The session hash** is computed in the core (`rag_core.services.trace.hashed_session(session, key)`: HMAC-SHA256
  with `SALT_SEED`'s bytes as the key and `str(session)`, the canonical UUID form, as the message), given to
  `trace_facts` as a new optional `session_hash`, carried by `TraceFacts` and written by the trace store's
  `INSERT`. The API keeps the key on its state (`session_key`) from `ApiSettings.salt_seed`, already required
  and refused in production when it is the published example. Every path that writes a trace (agent,
  degraded mode, error) goes through the same `trace_facts` call, so every new row has it; the eval run passes
  none and stores no trace. The LangSmith sink names the fields it sends, so the hash never reaches LangSmith.
  Not daily-salted: a conversation that crosses midnight UTC counts once, and the column dies with its row.
  Keyed with `SALT_SEED` itself, as the spec writes it: the daily IP salt is the HMAC of a date with the same
  key, and a UUID message can never equal a date, so the column never holds a salt.
- **Conversations** are counted as `COUNT(DISTINCT session_hash)` over the window's rows (nulls ignored), in
  the same aggregate query as the other headline figures.
- **Migration `0007`:** the next free number on `main`. If another migration reaches `main` first, this one
  is renumbered and re-pointed before merge, which changes no behavior here.
- **No interaction with F02-T05 or F02-T12:** the page never reads `retrieval` hits (cited sources come from
  the claims' chunk ids), so task 12's new hit fields don't touch it, and task 5 changes only the eval set.
- **Tests run as production does:** the page tests use the `pages` client of F02-T01 (DEBUG off), and one
  test renders `/dash/` with the manifest static storage after `collectstatic`.
- **Window coverage** (owner's decision, 2026-12-02): `?window=` covers the headline figures, questions per
  day, topics and most cited sources; the recent questions are the latest regardless. One window per page,
  so the columns add up to the questions figure and there is one rule to test. The LLD "Window" bullet says
  "the activity figures".
- **Outcome series and headline definitions** (owner's decision, 2026-12-02): one chart series per stored
  outcome, `cached` counted as answered: answered, not in my sources, declined, search only, blocked, error,
  in T01's chip colors (error in the faint tone, to keep it apart from blocked). Questions are every trace
  in the window, hidden and removed ones included (a count shows no question); median and p95 are
  `percentile_disc` of `latency_ms` over the window's traces that have one; success is the share of
  questions ending `answered`, `cached` or `abstained` (the agent handled them from its sources, the same
  set as the recent questions list, matching the prototype's 94% against its daily data); fallback is the
  share of questions with a model call (a span with a `model`) in which at least one span has a
  `fallback_reason`; input and output tokens are the sums of the window's spans.
- **Domain values as stored** (owner's decision, 2026-12-02): intents and document kinds show as stored
  (`career_fact`, `faq`), in the mono face, as the trace page already shows the intent, with no translated
  labels. The dashboard stays domain-free (it never reads `domains/`, ADR 0011, ADR 0015) and a new intent
  or kind shows with no dashboard change. F02-T09 follows the same rule for kinds.
- **Pieces shared with F02-T09** (owner's decision, 2026-12-02): whichever of F02-T06 and F02-T09 merges
  first lands them as written here; the other rebases onto them.
  - The top bar marks the current tab: `base.html` takes a `tab` context value (`overview`, `sources`) and
    puts `is-active` and `aria-current="page"` on that tab; nothing on the trace page, as today.
  - The `pages` test client and `visible_text` move from `tests/dashboard/test_trace_page.py` to
    `tests/dashboard/conftest.py`, unchanged, so both page test files share them.
  - The translation catalog: each task adds its strings to `django.po`; the task that merges second resolves
    the `.po` and recompiles the `.mo` (binary, it can't be merged).
- **AC5 with three panels' cells empty** (owner's decision, 2026-12-02): the prototype's status, active
  chain, budget, daily spending and time-per-step panels come with F02-T07, F02-T08 and F02-T11, so until
  then the page can't match the screenshots in full. AC5 reads "the panels this task builds match the
  prototype in their cells at 390, 820 and 1536 px, with no sideways scroll at 360 px"; F02-T11's AC5 still
  checks the whole page. This gives a check the task can pass on its own; `task.md` carries the new text.
- **LLD text** (owner's decision, 2026-12-02): written to the LLD as follows.
  - "8. Client", "Dashboard pages", a new bullet **Activity figures:** the window's rows are those created
    from 00:00 UTC of the day `window` − 1 days before today and not past `expires_at`, hidden and removed
    ones included; the definitions of "Outcome series and headline definitions"; topics and most cited
    sources as in "Decisions" above; the recent questions are the newest `RECENT_QUESTIONS_MAX` allowed rows.
  - "9. Values and configuration": `RECENT_QUESTIONS_MAX` 6 and `CITED_SOURCES_MAX` 7 (the prototype's rows),
    source Code (`pages/activity.py`).

## Files and interfaces

- `apps/dashboard/data/models.py`: `PublicTrace.session_hash = TextField(null=True)`.
- `apps/dashboard/data/migrations/0007_public_trace_session_hash.py` (new): the `AddField`.
- `apps/dashboard/pages/activity.py` (new): `WINDOWS`, `DEFAULT_WINDOW`, `RECENT_QUESTIONS_MAX`,
  `CITED_SOURCES_MAX`; `page_window(request) -> int`; `activity(window: int) -> Activity`, a dataclass with
  `headline` (conversations, questions, median and p95 ms, success and fallback ratios, tokens in and out),
  `days` (per UTC day, a count per outcome series), `topics`, `cited`, `recent` and `source_count`; the
  percentile and the cited-sources join as SQL through Django's connection, the rest through the ORM.
- `apps/dashboard/pages/charts.py` (new): `nice_max(value: float) -> float`, `ticks(top: float) ->
  list[float]`, `stacked_columns(rows, series, ceiling=None) -> list[Column]` and `bars(values) ->
  list[Bar]`, in viewBox units.
- `apps/dashboard/pages/format.py`: `seconds(ms)`, `percent(ratio)`, `tokens(count)`.
- `apps/dashboard/pages/views.py`: `activity_page(request)`, rendered inside `translation.override` with the
  trace page's headers.
- `apps/dashboard/pages/urls.py`: `path("", views.activity_page, name="activity")`.
- `apps/dashboard/pages/templates/pages/activity.html` (new); `base.html`: the language links keep the page's
  extra parameters; the current tab.
- `apps/dashboard/pages/static/pages/styles.css`: `.stage--activity`, the grid and order of every `/dash/`
  panel per width, the headline figures, window switch, horizontal bars, cited list, columns chart and
  legend, recent questions table and its phone cards.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.{po,mo}`: the page's strings.
- `apps/dashboard/AGENTS.md`: the page-test command covers every `tests/dashboard/test_*_page.py`.
- `packages/core/src/rag_core/ports/__init__.py`: `TraceFacts.session_hash: str | None = None`.
- `packages/core/src/rag_core/services/trace.py`: `hashed_session(session: UUID, key: bytes) -> str`.
- `packages/core/src/rag_core/agent/graph.py`: `trace_facts(..., session_hash: str | None = None)`.
- `packages/core/src/rag_core/adapters/trace_store.py`: `session_hash` in `INSERT_TRACE`.
- `apps/api/src/rag_api/main.py`: `app.state.session_key`; `apps/api/src/rag_api/ask.py`: the hash passed to
  `trace_facts`.
- `tests/dashboard/test_activity_page.py` (new), a SQL seeding helper for traces and spans in it;
  `tests/api/test_trace.py` and `tests/schema/test_migrations.py`: the AC4 cases.

## Existing tests that change

- `tests/schema/test_migrations.py`: `EXPECTED_COLUMNS["public_traces"]` gains `session_hash`, so the
  reflection test expects the new column.
- `tests/dashboard/test_trace_page.py`: the `pages` fixture and `visible_text` move to
  `tests/dashboard/conftest.py` with no change in behavior.

## Data change

None. Rows written before the migration keep `session_hash` null: their raw session is not stored anywhere
that could fill it, and they count as questions without a conversation until they expire.

## Updated documents

- `docs/lld.md`, "1. Code structure", libraries table: "Dashboard charts" is now the verdict (no library,
  SVG from the templates) with the discarded candidates.
- `docs/lld.md`, "4. Data", `public_traces`: the `session_hash` rule.
- `docs/lld.md`, "8. Client", "Dashboard pages": the `/dash/` row names conversations as distinct
  `session_hash` values and the recent questions' "not past `expires_at`"; the language links keep `window`;
  a new "Window" bullet with the parameter, its fallback and the edge cache key.
- `docs/lld.md`, "9. Values and configuration": the `DASH_WINDOWS` row; `SALT_SEED` is also the session
  hash's key.
- `docs/lld.md`, "8. Client", "Dashboard pages": also a new "Activity figures" bullet (the window's rows,
  the outcome series and definitions, topics and cited sources, the recent questions' size); the "Window"
  bullet says the parameter picks "the activity figures" window.
- `docs/lld.md`, "9. Values and configuration": the `RECENT_QUESTIONS_MAX` (6) and `CITED_SOURCES_MAX` (7)
  rows.
- `docs/lld.md`, "12. Open questions": the charts library question removed.
- `docs/hld.md`: no change; the session hash is a column of a table the HLD already lists ("7. Data", public
  traces, scrubbed of personal data).
- `task.md`: Status "in progress"; AC5 text reads "the panels this task builds" (ID kept).
