# Plan for F02-T01: Trace page

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md) · Prototype:
[prototype](../../prototype/) (`trace.html`, `screens/trace-*.jpg`)

The first public dashboard page, and with it the dashboard's web foundation: a Django app that renders pages
from the database, its base template and design tokens, the `lang` parameter, the static files, the security
and cache headers, a `dashboard` service that serves the pages in compose, and the site's trace link opening
the page on one origin.

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given a trace written by the real `POST /api/v1/ask` with the fake provider, for each outcome
(answered, abstained, declined, blocked, degraded, cached; `error` seeded with SQL, since only a bug produces
it), when the evaluator opens `/dash/t/<id>`, then the page answers 200 and shows the outcome, the total time
and cost, the language, intent and corpus version; one timeline row per `trace_spans` row with its time,
model, provider, tokens, cost and fallback reason; each `retrieval` hit with its similarity and rerank
scores, the cited ones marked; each `claim` with its verdict and the numbers of the sources it cites; and,
by outcome, the guard's layer and category (blocked), the search-only notice (degraded) or the
"not in my sources" note (abstained).

**Planned test:** HTTP, `tests/dashboard/test_trace_page.py`, "the trace of each outcome renders" (one case
per outcome) and "a fallback shows its reason".

### AC2

**Mark:** HTTP test

**Scenario:** Given a request whose `answer` step hangs past the deadline, when its trace opens, then the
step is listed as cut, after the steps that ended, with no time. Given an answer served only by free models,
and a cached answer whose route was free, when their traces open, then each shows a total cost of US$ 0.

**Planned test:** HTTP, `tests/dashboard/test_trace_page.py`, "a cut step shows as cut" and "free and cached
answers cost zero".

### AC3

**Mark:** HTTP test

**Scenario:** Given an id that isn't a UUID, a UUID with no row, and a row past `expires_at`, when each is
opened, then the page says "this trace expired" with 404. Given a row with `removed_at`, then it says "this
trace was removed" with 410. Given a row with `public_ok` false, then the question shows as the hidden
placeholder and the rest of the trace is shown.

**Planned test:** HTTP, `tests/dashboard/test_trace_page.py`, "expired and unknown ids are 404", "a removed
trace is 410" and "a hidden question keeps the rest of the trace".

### AC4

**Mark:** HTTP test

**Scenario:** Given a Portuguese answer's trace, when it is opened with `?lang=pt`, then the interface text is
Portuguese and the question and claims are shown as stored; with `?lang=en`, no `lang` or `?lang=xx`, then
the interface is English; and each page links to itself with the other language.

**Planned test:** HTTP, `tests/dashboard/test_trace_page.py`, "the interface follows lang" and "a missing or
invalid lang is English".

### AC5

**Mark:** HTTP test

**Scenario:** Given any trace page, when it is fetched, then the response has no `<script>`, every figure of
AC1 is in the HTML, and it sends `Cache-Control: public, max-age=<DASH_CACHE_TTL>` and the Content Security
Policy; the 404 and 410 pages send the same `Cache-Control`. Given a question holding HTML (`<b>x</b>`), then
it is shown as text.

**Planned test:** HTTP, `tests/dashboard/test_trace_page.py`, "the page reads without JavaScript", "pages
send the cache and security headers" and "stored text is escaped".

### AC6

**Mark:** Playwright test

**Scenario:** Given the site in Portuguese and a recorded stream that ends in `done` with a `trace_id`, when
the answer is shown, then it carries a link to `/dash/t/<id>?lang=pt` (also on a failure), and switching the
site to English changes the link to `?lang=en`. That the link opens the trace through the site's local
server on one origin is checked in AC7's manual script, with compose up.

**Planned test:** Playwright, `zorzo-site` `tests/e2e/trace-link.spec.ts`, "the trace link carries the
interface language".

### AC7

**Mark:** human review

**Scenario:** The reviewer opens the traces of AC1 locally through the site at 390, 820 and 1536 px and
compares them with `prototype/screens/trace-*.jpg`, following each trace link from the site so the request
goes through `tools/serve.py`: the same panels, tokens and type, cards on narrow
screens, and no sideways scroll at 360 px. The manual script and the screenshots are in the task folder
(`manual-check.md`, `screens/`).

## Contract

### GET /dash/t/{id} · new

| Item | What it is |
| --- | --- |
| Authentication | Public; the random UUID is the only key (LLD "4. Data") |
| Path and query parameters | `id`: any string; a valid UUID is looked up, anything else is the expired page. `lang`: `en` or `pt`, optional; anything else is English |
| Request body | None |
| Incoming headers | None read |
| Success response | `200 text/html; charset=utf-8`: the trace page |
| Response headers | `Cache-Control: public, max-age=<DASH_CACHE_TTL>`; `Content-Security-Policy` allowing only `'self'` for scripts, styles, fonts and images; `X-Content-Type-Options: nosniff`; `X-Frame-Options: DENY`; `Referrer-Policy: same-origin`; `Content-Language: en \| pt` |
| Errors | `404 text/html` "this trace expired" (not a UUID, no row, or past `expires_at`); `410 text/html` "this trace was removed" (`removed_at` set). Both send the same headers as the 200 |

### GET /dash/static/{path} · new

| Item | What it is |
| --- | --- |
| Authentication | Public |
| Path and query parameters | `path`: a collected static file with a hashed name (CSS, fonts) |
| Success response | `200` with the file's type, gzip or Brotli when the client accepts it |
| Response headers | `Cache-Control: max-age=31536000, public, immutable` for hashed names |
| Errors | `404` for an unknown path |

No table, column or stream event changes.

## Contract verification

- `GET /dash/t/{id}` 200 with the trace: AC1, AC2, AC4.
- 404 for a non-UUID, an unknown UUID and an expired row: AC3.
- 410 for a removed row: AC3.
- `lang` and its fallback, `Content-Language`: AC4.
- `Cache-Control` on 200, 404 and 410, the security headers, escaping: AC5.
- `GET /dash/static/{path}`: AC7 (the page loads its CSS and fonts) and AC5 (the CSP allows only `'self'`).
  The year-long cache of hashed files is WhiteNoise's default, checked in the installed code during the
  task, not by a test of ours.

## Decisions

- **A `pages` Django app** for views, URLs, templates, translations and static files, apart from `data`,
  which keeps only the schema: later page tasks add views without touching the schema owner.
- **Serving: gunicorn 27.0.1 (sync workers), not uvicorn or granian.** The pages are plain WSGI views with no
  async work; gunicorn is the maintained default for Django under WSGI. The dashboard image runs it; the
  compose file splits today's one-shot `dashboard` service into `migrate` (the API keeps depending on its
  success) and `dashboard`, which serves on `127.0.0.1:8001`.
- **Static files: WhiteNoise 6.12.0**, `STATIC_URL = /dash/static/`, `CompressedManifestStaticFilesStorage`,
  `collectstatic` in the image build. It serves hashed, compressed files from the same process, so no second
  static server. Checked in the installed code during the task: the `immutable` header on hashed names and
  that the manifest storage fails the build on a missing file.
- **Headers: django-csp 4.0** for the CSP, with `default-src 'self'` and no inline styles or scripts (the
  templates use classes only); Django's `SecurityMiddleware` (nosniff, `Referrer-Policy: same-origin`) and
  `XFrameOptionsMiddleware` (`DENY`). Writing the CSP header by hand was discarded: django-csp is maintained
  and keeps the policy as settings; Django 6.2 LTS will replace it natively (LLD "Libraries").
- **`lang` per request, not `LocaleMiddleware`:** a helper reads `lang` from the query (`en` or `pt`, else
  English) and renders inside `translation.override`; no cookie or `Accept-Language`, as the spec decides.
  Catalogs (`.po` and the compiled `.mo`) are committed, since the image has no `gettext`; the dashboard's
  `AGENTS.md` gets the `compilemessages` command.
- **`DASH_CACHE_TTL` is a dashboard setting** (env, default 60, an integer above zero, checked at startup),
  not read from `limits.yaml`: the pages never depend on that file (dashboard settings). The CloudFront
  behavior honors the origin's `max-age`; that wiring is production infrastructure, out of scope.
- **Visual identity from the prototype:** the design tokens, panels and breakpoints (720 and 1280 px) of
  `prototype/assets/styles.css` move into the dashboard's base stylesheet; Roboto 400/500 and JetBrains Mono
  400/500 are vendored as woff2 (latin and latin-ext, from `@fontsource`, OFL-1.1, with the licenses beside
  them). No JavaScript in this task: the light, tooltips and the claim ↔ source highlight are F02-T11's.
- **The timeline** places each span at its `started_at` minus the earliest span's, with its `latency_ms` as
  width, on a scale of the trace's `latency_ms`. Each bar is an inline SVG `rect` whose `x` and `width` are
  attributes, so the page needs no inline `style` and the CSP stays `'self'` only. The cut steps (`payload.cut`) follow the spans, marked as
  cut, with no time. A fallback shows as a badge with its reason worded per value (`cooling_down`: skipped
  while cooling down; `rate_limited`, `timeout`, `failed`: the earlier entry was rate limited, timed out,
  failed), in both languages.
- **Costs:** zero shows as "US$ 0"; any other value with up to six decimals, trailing zeros dropped, the
  decimal mark of the page's language. A span with no model call (no `model`) shows "—" for tokens and cost.
- **Citations:** a claim's sources are numbered by their order among the `retrieval` hits, so "[2]" in a claim
  points to the second hit in the sources list; a cited hit carries its number.
- **The hidden placeholder** is translated ("[hidden: not shown in public]" / "[oculta: não exibida em
  público]"), like the rest of the interface text.
- **Page tests run Django in-process** with `django.test.Client`, settings bound once to a migrated test
  database per module, tables reset between tests, the API built against the same database (`build_app`), as
  `tests/api` does. The spec said a database per test; Django binds its connection at setup, and a reset per
  test gives the same isolation.
- **The site** shows the trace link on every answer whose `done` has a `trace_id` (today only failures
  show it), with `?lang=` the interface language, updated when the visitor switches language;
  `tools/serve.py` forwards `/dash/*` to `DASH_URL` (default `http://127.0.0.1:8001`).

## Files and interfaces

- `apps/dashboard/pages/` (new app): `views.trace_page(request, id)`, `urls.py` (`/dash/t/<str:id>`),
  `language.page_language(request) -> str`, `format.py` (cost and time formatting), `templates/pages/`
  (`base.html`, `trace.html`, `expired.html`, `removed.html`), `locale/pt/LC_MESSAGES/django.{po,mo}`,
  `static/pages/` (`styles.css`, `fonts/`).
- `apps/dashboard/rag_dashboard/settings.py`: `INSTALLED_APPS` (`pages`, `csp`), `MIDDLEWARE`, `TEMPLATES`,
  `STATIC_URL`, `STATIC_ROOT`, `STORAGES`, `LANGUAGES`, `LOCALE_PATHS`, `CONTENT_SECURITY_POLICY`,
  `DASH_CACHE_TTL`.
- `apps/dashboard/rag_dashboard/urls.py`: the `pages` routes under `/dash/`.
- `apps/dashboard/rag_dashboard/wsgi.py` (new): the WSGI application for gunicorn.
- `apps/dashboard/pyproject.toml`: gunicorn, whitenoise, django-csp, pinned.
- `apps/dashboard/AGENTS.md`: serve, `compilemessages` and page-test commands.
- `infra/Dockerfile` (`dashboard` target): `collectstatic` at build, gunicorn as the command.
- `infra/compose.yaml`: `migrate` (one-shot) and `dashboard` (serves on `127.0.0.1:8001`); `api` depends on
  `migrate`.
- `tests/dashboard/test_trace_page.py` (new) and a page-test fixture in `tests/conftest.py`.
- `zorzo-site`: `assets/js/ui/ask.js` (trace link on every answer, with `lang`), `assets/js/i18n.js`,
  `tools/serve.py` (`/dash/*`), `tests/e2e/trace-link.spec.ts`, its `docs/lld.md` where it describes the
  local server.

## Existing tests that change

- None in `zorzo-api`: the retention timer runs `compose run --rm -T dashboard python …/manage.py retention`,
  which overrides the service's command, so it keeps working when the `dashboard` service starts serving.
- `zorzo-site` tests that assert the trace link appears only on failures now expect it on every answer.

## Data change

None.

## Updated documents

- `docs/lld.md`, "1. Code structure", libraries table: rows "Dashboard serving" (gunicorn, WhiteNoise) and
  "Dashboard security headers" (django-csp).
- `docs/lld.md`, "8. Client", "Dashboard pages": the `Cache-Control` of pages and static files, the `lang`
  rule, reading without JavaScript, stored text always escaped.
- `docs/lld.md`, "8. Client", "Front against the API", "Interface language": the trace link carries `lang`.
- `docs/lld.md`, "9. Values and configuration": `DASH_CACHE_TTL` now set by the dashboard's settings; the
  variable added to the environment variables table.
- `docs/lld.md`, "10. Development environment": the `migrate` and `dashboard` services and the site's
  `/dash/*` forwarding.
