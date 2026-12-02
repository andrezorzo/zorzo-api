# Plan for F02-T09: Sources page

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The public page of what the agent answers from, `/dash/sources`, read from the `documents` of the active
corpus version, plus the corpus change that points the FAQ and the career narrative at their sections on
`zorzo-site` (F02-T02's anchors). The prototype has no sources page; the page reuses the trace page's base,
panels and table pattern (F02-T01).

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given the fixture corpus ingested by the real ingest command and activated, when the visitor
opens `/dash/sources`, then the page answers 200 and lists each source of the active version with its title,
its kind, its language and its date (the front matter's `updated`, "—" when the document has none), the
number of sources and the corpus version. Given a second ingest without one of the documents, while it is
still a candidate, then the page is unchanged; once that candidate is activated, then the removed document is
gone and the number drops by one. Given a database with no active corpus version, then the page answers 200
and says the agent has no sources right now.

Also proved here, since every dashboard page keeps them (LLD "Dashboard pages"): the page sends
`Cache-Control: public, max-age=<DASH_CACHE_TTL>` and the security headers, has no `<script>` and no inline
style, and shows a title holding HTML (`<b>x</b>`) as text.

**Planned test:** HTTP, `tests/dashboard/test_sources_page.py`, "the page lists the active version's
sources", "a removed source disappears once its version is active", "no active version shows no sources"
and "the sources page keeps the rules of every page".

### AC2

**Mark:** HTTP test

**Scenario:** Given the domain's real corpus ingested by the real ingest command and activated, when the
visitor opens `/dash/sources`, then every source's title links to its `source_url`; the FAQ links to
`https://zorzo.dev.br/?lang=en#faq` (English) and `https://zorzo.dev.br/?lang=pt#faq` (Portuguese), and the
career narrative to `…?lang=en#narrative` and `…?lang=pt#narrative`; each row is the target of
`/dash/sources#<doc_key>`, so a citation link the active version still carries lands on its row. Given the
fixture corpus, then a document without `source_url` shows its title with no link, and a stored `source_url`
that isn't `http` or `https` (set with SQL) shows no link either.

**Planned test:** HTTP, `tests/dashboard/test_sources_page.py`, "the FAQ and the narrative link to their
sections on the site" and "a source without a web link shows no link".

### AC3

**Mark:** HTTP test

**Scenario:** Given the fixture corpus active, when `/dash/sources` is opened with `?lang=pt`, then the
interface text (heading, column names, the number of sources) is Portuguese, with `<html lang="pt">`
and `Content-Language: pt`, and the titles and kinds show as stored; with `?lang=en`, no `lang`, `?lang=xx`, `?lang=PT`
or an empty `lang`, then it is English; each language links to the same page in the other.

**Planned test:** HTTP, `tests/dashboard/test_sources_page.py`, "the interface follows lang" (one case per
value, as in `test_trace_page.py`).

### AC4

**Mark:** Human review

**Scenario:** Given the fixture corpus active, when the visitor opens `/dash/sources` at 390, 820 and 1536 px,
then the page reads well: rows are cards below 720 px, the "Sources" tab shows as active, and there is no
sideways scroll at 360 px. The screenshots are in the task folder.

**Planned test:** Manual script and screenshots in the task folder.

## Contract

### GET /dash/sources · new

| Item | What it is |
| --- | --- |
| Authentication | Public |
| Path and query parameters | `lang`: `en` or `pt`, optional; anything else is English |
| Request body | None |
| Incoming headers | None read |
| Success response | `200 text/html; charset=utf-8`: the sources of the active corpus version, or the "no sources right now" state when no version is active |
| Response headers | `Cache-Control: public, max-age=<DASH_CACHE_TTL>`; `Content-Security-Policy` allowing only `'self'` for scripts, styles, fonts and images; `X-Content-Type-Options: nosniff`; `X-Frame-Options: DENY`; `Referrer-Policy: same-origin`; `Content-Language: en \| pt` |
| Errors | None of its own: the page has no input to refuse, and no active version is a 200 state |

No table, column or stream event changes.

## Contract verification

- `GET /dash/sources` 200 with the active version's sources, the candidate left out, a removed source gone:
  AC1.
- 200 with no active version: AC1.
- Links by `source_url`, the FAQ and narrative anchors, the row targets, no link without a web URL: AC2.
- `lang` and its fallback, `Content-Language`: AC3.
- `Cache-Control`, the security headers, no script or inline style, escaped titles: AC1 ("the sources page
  keeps the rules of every page").

## Decisions

- **No library to choose:** the task builds no infrastructure (no client, retry, cache or queue); it is one
  Django view over the `data` app's models, a template and catalog entries, with what the dashboard already
  has. No new dependency.
- **The page links every source by its stored `source_url` and never builds a link itself** (F02-T02's plan,
  "The documents' `source_url`"): the FAQ and the narrative reach their site sections because their front
  matter says so. One owner, the corpus front matter, so the page, the front's citation links
  (`corpus.json`, LLD "Published data") and the agent's sources always agree; a rule by `kind` in the page
  would be a second owner that drifts.
- **The front matter change:** `source_url` of `faq-en`, `faq-pt`, `narrative-en` and `narrative-pt` becomes
  `https://zorzo.dev.br/?lang=<their lang>#faq` / `#narrative`, the section in the document's own language
  (F02-T02, "Anchors"). Only that key changes: the prose and `updated` stay, since `updated` dates the content,
  which doesn't change. Pydantic's `HttpUrl` keeps these URLs as written (checked in the installed version).
  The site's section check reads only the body, so `zorzo-site` needs no change (checked in its
  `tools/build_sections.py`).
- **Each row is the target of its `doc_key`** (`id="<doc_key>"`; the front matter's `doc_key` pattern,
  `^[a-z0-9][a-z0-9-]*$`, is a valid id): until the re-pointed version is active (see the eval run decision below), the
  active version's FAQ and narrative citations point to `https://zorzo.dev.br/dash/sources#<doc_key>`, and
  that link then lands on the row, which links to the site section. It also lets later pages link one source
  (F02-T06's most cited sources) without a new route.
- **A link only for `http` or `https`:** a stored `source_url` with another scheme shows its title with no
  link, as the front does with citation links. The ingest already accepts only web URLs (`HttpUrl`); the
  check keeps a `javascript:` URL in the table from ever becoming a link on a public page.
- **What each row shows:** the title as stored (escaped, never marked safe), the kind as stored (domain
  values have no translated labels, as in F02-T06), the language as stored (`en`, `pt`, in mono, like the trace's
  language), and `updated` as `YYYY-MM-DD`, "—" when missing. The panel head gives the number of sources and
  the corpus version.
- **Order: by `doc_key`,** which keeps each document's language versions side by side (the zorzo corpus
  names them `<name>-<lang>`) and is stable across versions.
- **One query:** the documents whose corpus version has status `active` (at most one, LLD "4. Data"). No
  active version is a 200 with one sentence, not an error: the page has nothing wrong to report about the
  request.
- **Layout:** one panel across the grid, the rows as a table with the trace's sources-table pattern (title,
  kind, language, date) that becomes one card per row below 720 px, from the tokens and breakpoints of
  `styles.css`. No JavaScript, as the trace page.
- **Shared response plumbing:** the `Content-Language` and `Cache-Control` the trace view sets move into one
  helper both views call, so every page sends the same headers  (see the active tab decision below).
- **Page tests use their own databases,** each made by `create_migrated_database()` and filled by the real
  ingest command (`run_ingest`, fake embedder): activating a version would break the session's shared
  `corpus_database`. Removal is proved with the real candidate and `--activate-version` (allowed locally
  without an eval run, LLD "6.1 Corpus version"), so the test exercises what production does on activation.
  The fixture corpus keeps its `source_url` values: they are test data, and AC2 reads the real corpus for the
  anchors.
- **The re-pointed corpus version and its eval run (owner's decision, 2026-12-02):** T09 closes without the
  eval run. The `source_url` change rides the next full eval run, which F02-T13 owns (the owner decides its
  funding there); one full run covers F02-T05 and T09. Partial runs can't activate a version, so activation
  waits for that run. No AC of T09 needs the version active in production, so none moves. Until then the
  active version's FAQ and narrative citations land on their rows here, one click from the site section.
- **The active tab in the shared top bar (owner's decision, 2026-12-02):** T09 adds `active_tab` (`overview`,
  `sources`) read by `base.html`, and the prototype's `.tab.is-active` rule with `aria-current="page"`. The
  rule is the same as F02-T06's: whichever task merges first adds the shared pieces (active tab, test
  fixture, `.po` catalog) and the other rebases. Domain values (document kinds) are shown as stored, with no
  translated labels (same rule as T06).
- **A visual check for this page (owner's decision, 2026-12-02):** AC4 in `task.md`, human review of the
  page at 390, 820 and 1536 px with screenshots in the task folder.
- **The LLD text changed by this plan (owner's decision, 2026-12-02):** approved as written in `docs/lld.md`.

## Files and interfaces

- `apps/dashboard/pages/sources.py` (new): `sources_page(request: HttpRequest) -> HttpResponse`; inside, the
  query of the active version's documents and the row shape (title, link or none, kind label, language,
  date, `doc_key`).
- `apps/dashboard/pages/http.py` (new): `public_page(response: HttpResponse, lang: str) -> HttpResponse`, the
  `Content-Language` and `Cache-Control` every page sends; `views.trace_page` calls it instead of setting them
  itself.
- `apps/dashboard/pages/urls.py`: `path("sources", sources.sources_page, name="sources")`.
- `apps/dashboard/pages/templates/pages/sources.html` (new), extending `base.html`.
- `apps/dashboard/pages/templates/pages/base.html`: the active tab (`active_tab`).
- `apps/dashboard/pages/static/pages/styles.css`: the sources table and its cards below 720 px; `.tab.is-active`.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`: the page's strings (shared pieces: whichever of T06 and T09 merges first adds the catalog).
- `apps/dashboard/AGENTS.md`, "Commands": the sources page test next to the trace page test.
- `domains/zorzo/src/domain_zorzo/corpus/faq-en.md`, `faq-pt.md`, `narrative-en.md`, `narrative-pt.md`: the
  `source_url` line only.
- `tests/dashboard/test_sources_page.py` (new). `visible_text` is imported from `test_trace_page.py`.

## Existing tests that change

None. The trace page tests keep their assertions; the header helper changes how the view sets the headers,
not which headers it sends.

## Data change

The four corpus files' `source_url`. The next ingest of the domain corpus writes a new candidate whose
documents carry the new URLs; every chunk is copied by hash (the chunk hash covers `doc_key`, heading path
and content, not the front matter), so nothing is embedded again, and its published `corpus.json` lands in a
new folder. Its activation follows the eval run decision above (the next full run, F02-T13). No seed or backfill.

## Updated documents

- `docs/lld.md`, header: date.
- `docs/lld.md`, "5. Interfaces", "Published data", "FAQ and career narrative on the site": a "Planned
  change (F02-T09)" bullet, since that paragraph is existing: the FAQ and narrative documents' `source_url` is
  their section's link in their own language, so the front's citations and `/dash/sources` open the text on
  the site.
- `docs/lld.md`, "8. Client", "Dashboard pages", `/dash/sources` row: title, kind, language, date and the
  total; links by `source_url`, `http` or `https` only; rows as `#<doc_key>` targets; the state with no active
  version. Status stays `planned`.
- `task.md`: Status "in progress"; AC4 (visual review at 390, 820 and 1536 px); the "Decisions owned" line
  says the eval run moves to F02-T13 (owner's decision, 2026-12-02).
