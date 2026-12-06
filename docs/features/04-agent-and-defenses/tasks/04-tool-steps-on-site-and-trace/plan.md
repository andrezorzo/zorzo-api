# Plan for F04-T04: Tool steps on the site and on the trace page

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The API already sends everything this task shows. F04-T01 built the `tool` event and the tool spans, and
F04-T02 built `claim.tool_sources`. This task only reads them, on two clients:

- **zorzo-site:** each `tool` event becomes one line in the steps list, with a fixed label per tool and
  argument from `i18n.js` and the status on the end. Each tool source a checked claim cites becomes a numbered
  citation, and its item in the sources list shows the tool's fixed label and its link.
- **The trace page `/dash/t/<id>`:** each tool span becomes a timeline row with its tool, argument, status,
  time and cache hit. The tool passages are listed under the retrieved chunks, numbered after them and marked
  by tool, so the claims' citations reach them.

No stream event, route of the API or table changes.

## Criteria

zorzo-site tests are Playwright e2e over hand-written streams, as `tests/e2e/answer.spec.ts` and
`guard.spec.ts` do. The streams use the ids of the site's fixture corpus (`faq-en` "FAQ", chunks 1 to 3;
`narrativa-pt`, chunks 4 and 5; `site-design` "How this site works", chunks 6 and 7). They are validated by
`streams.spec.ts` against a fresh copy of `contracts/sse-v1.schema.json`. Each language runs under the browser
locale (`en-US`, `pt-BR`), as `guard.spec.ts` does.

### AC1

**Mark:** Playwright test

**Scenario:** Given the stream `tools.sse`, when a visitor asks, the steps list shows these lines, in this
order, before the `tools` stage line, each written in the interface language:

1. `get_document` `site-design`, `start` then `ok` 40 ms. The line is "opening “How this site works” · 40 ms"
   ("abrindo “How this site works” · 40 ms"). The title comes from `corpus.json`.
2. `search_corpus` `faq`, `ok`. The line is "searching the FAQ · <ms> ms" ("buscando nas perguntas frequentes · …").
3. `list_projects` with argument null, `ok`. The line is "listing the projects · …" ("listando os projetos · …").
4. A repeated `get_document` `site-design`, `ok` with `cached` true. The line ends "· reused" ("· reaproveitado").

Given `tool-failures.sse`, the lines are:

- a refused call with name null: "refused tool call · refused" ("chamada de ferramenta recusada · recusada"),
  with the `warn` class;
- `get_document` with an unknown `doc_key` `gone-en`, `unavailable`: "opening “gone-en” · unavailable",
  with the `warn` class;
- `search_corpus` with argument null, `empty`: "searching the sources · nothing found";
- a tool the catalogs don't know, `other_tool`, `ok`: "using other_tool · …";
- a `start` with no end: its line ends "· cut" ("· cortada") once `done` arrives.

The refreshed `contact.sse` now carries the `contact_options` `start` and `ok` events the API sends. It shows
"getting the contact options · 0 ms" ("buscando as opções de contato · 0 ms"), and the contact reply is
unchanged.

No line holds text that isn't in the catalogs, the corpus or the event's registry fields.

**Planned test:** Playwright, `tests/e2e/tools.spec.ts`, per language: "each tool event shows its fixed label
and status in the steps list", "a failed, refused, unknown or cut call shows its status", and "the contact
reply shows its tool step".

### AC2

**Mark:** Playwright test

**Scenario:** Given `tools.sse`, whose three checked claims are:

- claim 1 (`supported`): `sources` [6], `tool_sources` empty;
- claim 2 (`supported`): `sources` [6], `tool_sources` [`tool:list_projects::1`,
  url `https://github.com/andrezorzo/zorzo-api`];
- claim 3 (`unsupported`): `tool_sources` [`tool:list_projects::2`, url `https://github.com/andrezorzo/prosa`].

When the answer is drawn:

- the citations read `[1]`, `[1]`, `[2]`, since a claim lists its chunks first, then its tool sources;
- claim 3 is struck through and shows no citation;
- the heading reads "Sources · 2" ("Fontes · 2");
- item `[2]` reads "[2] Projects list" ("[2] Lista de projetos"), with a link whose `href` is the URL, whose
  text is the URL, and which opens in a new tab with `rel="noopener"`;
- clicking citation `[2]` opens that item.

Given `tool-failures.sse`, whose claim cites one tool source with url null and one with url
`javascript:alert(1)`, each item shows its label and no link.

**Planned test:** Playwright, `tests/e2e/tools.spec.ts`, per language: "a tool source shows with its link
like a chunk's source" and "a tool source without a web link shows no link".

### AC3

**Mark:** HTTP test

**Scenario:**

1. **A trace from the real API.** Given the fixture corpus and the scripted fake OpenRouter, a visitor asks
   `projects_live` "What projects has he built?" (the helpers of `tests/api/test_tools.py`). The tool step's
   first turn asks `get_document` `site-design` and `list_projects`. Its second turn repeats `get_document`
   `site-design`, which is memoized and ends the step. The answer cites one `site-design` chunk that isn't a
   retrieval hit, and the `list_projects` passage, and the judge labels both supported. When
   `/dash/t/<id>?lang=en` is opened, then:
   - right after the `tools` row, the timeline shows three tool rows:
     - `get_document` · `site-design` · ok, with its time;
     - `list_projects` · — · ok;
     - `get_document` · `site-design` · ok · cache hit;
   - the header counts the steps without those rows, plus "3 tool calls";
   - under the retrieved chunks, the `site-design` chunk shows with its document title and excerpt, "—" for
     both scores, and the mark "get_document · site-design". It is numbered after the hits, and the claim's
     reference carries that number;
   - after it, the `list_projects` tool source shows marked "list_projects", with a link to `site-design`'s
     `source_url`, and the claim citing it shows its number.

   With `?lang=pt`, the statuses and marks' labels are Portuguese.
2. **Seeded statuses.** Given a trace seeded with SQL (as the `error` outcome is seeded) that holds:
   - tool spans `empty`, `unavailable` and `refused`, the last with tool and argument null;
   - one argument holding `<b>`;
   - a stored `tool` `start` with no end;
   - a claim whose tool source has no `ok` end;

   then:
   - each row shows its status label ("nothing found", "unavailable", "refused") and the refused row reads
     "refused call" · —;
   - the `<b>` argument is escaped;
   - the cut call is a cut row with its tool and argument;
   - the claim's reference is the passage id, with no row;
   - no `fetched_at` value appears.
3. **No tool.** The existing trace tests pass unchanged. A trace with no tool span renders no tool row, no tool
   mark and no tool count, so it renders as before.

**Planned test:** HTTP, `tests/dashboard/test_trace_page.py`: "each tool call shows in the timeline and its
passages next to the retrieved chunks", "every tool status shows its label", and "a trace with no tool span
renders as before".

### AC4

**Mark:** human review

**Scenario:** The reviewer opens `manual-check.md` in the task folder. It records the script and its run, in
two parts:

1. **The site.** A throwaway Playwright script, not committed, serves the page with the e2e fixtures' routes
   and `tools.sse`. Screenshots at 1536, 820 and 390 px in English, and at 390 px in Portuguese, show:
   - the steps list with every tool line readable and not cut off;
   - the answer panel with the projects-list source and its link.
2. **The trace page.** A seeded throwaway database (the trace of AC3, part 1, written with SQL and no model
   call) is opened at 1536, 820 and 390 px in English, and at 390 px in Portuguese. The screenshots show:
   - the tool rows set apart from the steps, with argument, status and cache hit readable;
   - the tool passages with their marks and link;
   - nothing scrolling sideways at 360 px.

The screenshots are in the task folder, and André's verdict is written in `manual-check.md`.

### AC5

**Mark:** document

**Scenario:** In the task's PR, the reviewer opens `docs/lld.md`, "8. Client", and finds:

- in "Front against the API", the `tool` reaction and the tool source in the `claim` reaction, no longer
  marked planned;
- in "Dashboard pages", the `/dash/t/<id>` row and the "Tool calls on the trace" bullet, no longer marked
  planned.

zorzo-site's `docs/lld.md`, "Answer panel", describes the tool lines and the tool source items.

## Contract

No stream event, API route or table changes. The task reads the `tool` event, `claim.tool_sources`, the
`trace_spans` tool columns and the stored `tool` and `claim` events as F04-T01 and F04-T02 left them.

### GET /dash/t/<id> · altered

| Item | Before | After |
| --- | --- | --- |
| Success response (`200 text/html`) | Tool spans are plain timeline rows (step `tool`, time only). Citations are numbered from the retrieval hits only, so a cited tool chunk or tool source shows no number | Tool rows carry tool, argument, status and cache hit, and a cut tool call is a cut row. Tool passages (tool chunks, then cited tool sources whose call ended `ok`) are numbered after the hits and marked by tool. A tool source carries its link (LLD "Tool calls on the trace") |

Everything else stays the same: the parameters (`lang`), the headers, and the 404 and 410 pages. The page
also reads `chunks.content` and `documents.title` by chunk id, as `/dash/` already does for its most cited
documents.

### Site steps list and sources list · altered (zorzo-site)

| Item | Before | After |
| --- | --- | --- |
| `tool` event | Ignored | One line in `#telemetry`, with a fixed label and status (LLD "Front against the API", `tool`) |
| `claim.tool_sources` | Ignored | Numbered citations, and items in `#ansSources` with the tool's label and an `http(s)` link |

## Contract verification

- `/dash/t/<id>` tool rows with tool, argument, status (`ok`) and cache hit: AC3 part 1. Statuses `empty`,
  `unavailable` and `refused`, the null name and argument, the cut call, escaping, and no `fetched_at`: AC3
  part 2.
- Tool chunks numbered after the hits with title, excerpt and mark; cited tool sources with link; references
  numbered: AC3 part 1. A tool source with no `ok` end keeps its id: AC3 part 2.
- No tool span renders as before: AC3 part 3.
- The site's `tool` lines, every status and cut: AC1. The tool sources as citations and items, with the link
  rule: AC2.
- The hand-written streams match the API's contract: `streams.spec.ts`, against the refreshed schema copy
  (with AC1 and AC2).

## Decisions

- **No library to choose.** No infrastructure is built: one event branch and catalog entries on the site;
  template rows, one SQL lookup and translation entries on the dashboard. No new dependency on either side.
- **The site's tool lines are drawn from registry fields and reviewed data only.** The label is a catalog
  template filled with:
  - the document's title from `corpus.json` (the doc key `get_document` validated);
  - a kind name from the catalog (`search_corpus`);
  - or nothing.

  An unknown tool shows its registry name, and an unknown `doc_key` or kind shows as sent. Both are registry
  values, never model text, since a refused call carries no argument and names only registered tools
  (F04-T01). Every value goes in as a text node, as everywhere in the panel.
- **The steps list line is updated in place.** The `start` draws "<label>…", and the end with the same `i`
  replaces it with "<label> · <status>". Refused and unavailable lines take the existing `warn` class. At the
  end of the stream, a line still open is marked "cut", which is the LLD's reading of a `start` with no end.
- **Lines and sources keep the language they were drawn in.** Every other steps-list line and the "Sources ·
  n" heading already work that way. A language switch keeps redrawing only what it redraws today, the trace
  and defenses links. The tests prove each language under its own locale.
- **No brain effect from tool events.** The spec asks for none. A cited `get_document` chunk already fires its
  point when its source item draws (`sourceItem`).
- **Tool source numbering on the site:** chunks and tool sources share the first-use order. Within a claim the
  chunks come first, then the tool sources, because the event carries them as two arrays and their relative
  order is lost. Keys are the chunk id (a number) and the passage id (a string), so they can't collide. A
  cached answer replays `tool_sources` and draws them the same way, since nothing is looked up.
- **Tool source items:** a row with "[n] <label>" and, when the URL is `http` or `https`, the URL as a link
  (`target="_blank"`, `rel="noopener"`), the same rule as a chunk's `source_url`. There is no expandable text,
  because the stream carries no passage text, and no brain point.
- **Trace page numbering:** first the retrieval hits as today, then the tool chunks not among the hits, then
  the cited tool sources whose call ended `ok`. One number space, so `trace.js`'s claim–source highlight
  (`data-cites`, `data-source`) works unchanged.
- **Tool chunks are read from the database, not from the stored trace.** The stored `tool` end carries only
  chunk ids. The dashboard already joins stored chunk ids to `chunks` and `documents` (`CITED_SQL` of
  `/dash/`). A trace's chunks outlive it: a trace expires after `RETENTION_PUBLIC_TRACES` from its write,
  while its version lives at least `RETENTION_RETIRED_VERSIONS` from the next activation, and both are 30 days.
  A missing chunk still shows its id. The excerpt follows the `Hit.excerpt` rule at `EXCERPT_CHARS` with
  the dashboard's own small function and constant, since it can't import the core (ADR 0015). The owner's decision
  below covers the redaction side.
- **A cited tool source is listed only when its call is in the trace**, which is the consistency rule of LLD
  "6.5". A cached answer's trace has no `tool` events, so its tool sources keep their ids as references, as
  its chunks already do.
- **Tool rows are shown apart from the steps, and the header counts them apart:** "N steps · N tool calls ·
  N fallbacks". The tool count shows only when there are tool calls, so a trace without them reads as before.
- **A cut tool call is a cut row.** This comes from the stored `tool` `start` with no end, in the same style
  as the existing cut steps. It costs one loop over the events and shows what the deadline stopped.
- **`fetched_at` is never read.** It is reserved and always null (LLD "4. Data").
- **The trace page's argument and tool names show as stored**, in mono type, like the intent and the
  document kinds: the page is technical. Only the statuses, "cache hit", "refused call" and the marks' wording
  are translated.
- **No change to `tools/browser-check`.** AC4 seeds its own throwaway database, as F04-T08 did. The trace's
  timeline tooltip and highlight scripts read the same markup.
- **Decided (owner, 2026-12-06): the tool step shows in the steps list, and AC1 says so.** The tool events
  all arrive before the first `token`, and the answer panel opens only on that token (or after the token
  flight, at the end), so nothing could show there while the tools run. The steps list (`#telemetry`) is
  where every step already shows live, and LLD "8" calls it the steps list. Spec story 10 asks for "a step
  while the answer streams". AC1's text changed from "The site's answer panel shows" to "The site's steps list
  shows", ID kept. Discarded: a second, summary line in the answer panel (the same text in two places), and
  keeping "answer panel" read loosely.
- **Decided (owner, 2026-12-06): `get_document`'s label is "opening “<title>”", the title from
  `corpus.json`.** It says which document, from reviewed corpus data, in the document's own language, the same
  title a citation shows. Discarded: a catalog phrase per document kind ("opening the résumé"), which loses
  which document when a kind has several (seven `site_doc` pairs, two projects), and both together, too long
  at 390 px.
- **Decided (owner, 2026-12-06): a tool source is named by the tool's fixed label ("Projects list") with the
  URL as the link text.** No API change, and it is what F04-T02 decided the source carries ("no title and no
  model text"). Discarded: looking up a project title in `corpus.json` by matching the URL to a chunk's
  `source_url` (relies on no two documents sharing a link), and an optional `title` on `ToolSource` (a core
  and contract change, against F04-T02's decision).
- **Decided (owner, 2026-12-06): the trace shows the tool passages that are stored.** Every tool chunk, and
  the non-chunk passages a claim cites (`claim.tool_sources`). A `list_projects` passage no claim cites is not
  stored, since the `tool` end carries chunk ids only; its call still shows in the timeline with its status,
  and the LLD bullet says the rest isn't stored. Discarded: a new field on the `tool` end listing every
  non-chunk passage, an API contract change outside a front task.
- **Decided (owner, 2026-12-06), against the spec's "the trace's redaction applies as today": tool chunk
  excerpts are read from the database, not run through the trace's redactor.** Hit excerpts in the stored
  trace pass the redactor; tool chunk excerpts are read from `chunks` at render time. That is corpus text that
  passed the ingest's secret and PII gate (LLD "1", "Secret scan") and is already public, whole, in
  `corpus.json`; the redactor exists for what the visitor and the run produce (LLD "Trace redaction"), so
  nothing it guards appears. The LLD bullet records that these excerpts are corpus text. Discarded: titles
  only, with no excerpt (less to read than a hit), and storing a redacted excerpt per tool chunk in the stored
  `tool` event (a change to the stored trace's shape in core).

## Files and interfaces

zorzo-api:

- `apps/dashboard/pages/trace_tools.py` (new):
  - `tool_rows(spans, events) -> (rows, cut_rows)`, the timeline rows of tool spans and of cut calls;
  - `tool_passages(events, hits, claims) -> list[ToolPassage]`, the tool chunks not among the hits (with
    their marks), then the cited tool sources whose call ended `ok`;
  - `TOOL_CHUNKS_SQL`, which reads `chunks.content` and `documents.title` by id;
  - `TOOL_STATUSES`, the translated status labels.
- `apps/dashboard/pages/format.py`: `excerpt(text) -> str` and `EXCERPT_CHARS = 160`, following the SSE
  contract's `Hit.excerpt` rule.
- `apps/dashboard/pages/views.py`:
  - `_Row` gains `tool`, `argument`, `status`, `status_label` and `cache_hit`, plus an `is_tool` flag;
  - `_row` fills them for step `tool`;
  - `_Source` gains `marks: list[str]` and `link: str | None`;
  - `_trace_context` adds the tool rows, the tool count and the tool passages;
  - `_claims` numbers the tool chunks and tool sources, reading `claim.get("tool_sources", [])`, since claims
    stored before F04-T02 have none.
- `apps/dashboard/pages/templates/pages/trace.html`: the tool row branch (step cell, argument, status, cache
  hit, tooltip template), the tool count in the header, the marks and link in the sources table, and one
  legend sentence for the marks, shown only with tool passages.
- `apps/dashboard/pages/static/pages/styles.css`: `.wf-row--tool` (indented under `tools`), `.wf-status`,
  `.via` (the mark) and their narrow-screen layout.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`: the new strings.
- `tests/dashboard/test_trace_page.py`: the three tests of AC3.
- `docs/features/04-agent-and-defenses/tasks/04-tool-steps-on-site-and-trace/manual-check.md` and the
  screenshots (AC4, written during implementation).

zorzo-site (its PR names F04-T04):

- `assets/js/ui/ask.js`:
  - a `tool` branch in `run` (`toolLine(ev)`, keyed by `i`), and the cut mark at the end of the stream;
  - `showClaims` numbers `tool_sources` with the chunks;
  - `toolSourceItem(source, n)` draws a tool source's item;
  - a `doc_key` → title map from `corpus.json`.
- `assets/js/i18n.js`, in both languages:
  - `toolLabel(name, argument, docTitle)` and `toolStatus(status, ms, cached)`;
  - the `kinds` names (`resume`, `narrative`, `faq`, `repo`, `project_doc`, `site_doc`, `post`) and
    `toolSource(name)`.
- `assets/styles.css`: the tool source item (`.src--tool`), if the existing `.src` styles don't fit.
- `tests/e2e/tools.spec.ts` (new); `tests/e2e/fixtures.ts`, where the `stream` names gain `tools` and
  `tool-failures`.
- `tests/fixtures/streams/tools.sse` and `tool-failures.sse` (new, hand-written);
  `tests/fixtures/streams/contact.sse` gains the `contact_options` `start` and `ok` events.
- `tests/fixtures/sse-v1.schema.json`: refreshed from zorzo-api's `contracts/sse-v1.schema.json`. The copy
  predates the `tool` event and `tool_sources`.
- `tests/e2e/streams.spec.ts`: the stream file list gains the two streams.
- `tools/record_streams.py`: the docstring's list of hand-written streams.
- `docs/lld.md`: see "Updated documents".

## Existing tests that change

- zorzo-site, `tests/e2e/streams.spec.ts`, "every recorded stream validates against the SSE schema": the file
  list gains `tool-failures.sse` and `tools.sse`, and the schema copy is refreshed.
- zorzo-site, `contact.sse`: the stream gains its tool events. The tests that read it (`guard.spec.ts`, the
  contact reply) keep their assertions, and the steps list gains one line they don't check.
- None in zorzo-api. A trace with no tool renders as before, and no existing trace test writes a tool span.

## Data change

None.

For AC4, a throwaway database gets one trace seeded with SQL, with no model call and no billable call.

## Updated documents

- `docs/lld.md`, "8. Client", "Front against the API", reactions table:
  - a new `tool` row (planned, F04-T04): the steps-list line, its catalog label per tool and argument, the
    statuses, the cut mark and no model text;
  - the `claim` row: tool sources as numbered citations with the tool's label and an `http(s)` link (planned,
    F04-T04).
- `docs/lld.md`, "8. Client", "Dashboard pages":
  - the `/dash/t/<id>` row's "Shows" adds the tool calls and the tool passages (planned, F04-T04);
  - a new bullet, "Tool calls on the trace" (planned, F04-T04), covers the timeline rows, statuses, cache hit,
    no `fetched_at`, cut calls and the header count. It also covers the tool passages: numbering, the
    database lookup and excerpt (corpus text, not passed through the redactor: owner's decision of 2026-12-06), the link rule, the consistency rule, the marks, the passages that aren't
    stored, and the trace with no tool rendering as before.
- `docs/lld.md`, header: date 2026-12-06.
- Another document, not edited here: zorzo-site's `docs/lld.md`, to change in that repository's PR.
  - "Answer panel" gains two bullets: the tool lines in the steps list (drawn on `start`, completed on the end
    with the same `i`, cut at the end of the stream, kept in the language they were drawn in), and the tool
    source items (numbered with the chunks, chunks first within a claim; label and `http(s)` link; no text or
    brain point).
  - "5. Development data and tests": the hand-written streams gain `tools.sse` and `tool-failures.sse`, and
    `contact.sse` carries its tool events.
- `task.md`: Status "in progress"; AC1's "answer panel" becomes "steps list" (owner, 2026-12-06), ID and the rest of the text kept.
