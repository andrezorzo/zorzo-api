# 01: Trace page

**Status:** done

**What to build:** A visitor who gets an answer on the site follows the trace link next to it and opens `/dash/t/<id>`: the scrubbed question, the outcome, total time and cost, language, intent and corpus version; a timeline of the steps with each span's time, model, provider, tokens, cost and fallback reason, the cut steps marked as cut; the retrieved sources with their similarity and rerank scores, the cited ones marked; each claim with its verdict and citations. The page is server-rendered and reads in full without JavaScript, in English or Portuguese, and laid out for phone, tablet and desktop. This task also lays the dashboard's web foundation: the base template, the design tokens and vendored fonts of the prototype, the `lang` parameter with its toggle, the compose `dashboard` service serving pages, `zorzo-site`'s local server forwarding `/dash/*`, and the site's trace link carrying the interface language.

**Decisions owned:**
- The base template, the design tokens and how the dashboard serves its static assets (fonts vendored, no CDN).
- The `lang` mechanism of every page: query parameter, fallback to English, toggle, translation catalogs.
- The responsive base: breakpoints and the card pattern for tables on narrow screens.
- How costs are shown (zero as a cost, decimals for the 6-decimal column).

**Blocked by:** None (can start immediately).

- [x] **AC1** · The trace of each outcome (answered, abstained, declined, blocked, degraded, cached, error), written by the real `POST /api/v1/ask` with the fake provider, renders over HTTP with each span's time, model, provider and fallback reason, the retrieval hits with both scores, each claim with its verdict and citations, and the total time and cost, per spec "Pages", "Trace page".
  - Note: the stored trace has one score per hit, so the page shows that score; the similarity and the passage excerpt are task 12 (owner decision, 2026-12-01).
- [x] **AC2** · A step that started and never ended shows as cut; cost shows zero for free models and cached answers whose route was free.
- [x] **AC3** · An id that isn't a UUID, or has no row, or a row past `expires_at`, renders "this trace expired" with 404; a row with `removed_at` renders "this trace was removed" with 410; a row with `public_ok` false shows the hidden placeholder instead of the question and the rest of the trace.
- [x] **AC4** · `?lang=pt` renders the Portuguese interface, a missing or invalid `lang` renders English, and each page links to the other language; stored content is shown as stored.
- [x] **AC5** · Every figure and text is in the HTML with JavaScript off; responses send the `Cache-Control` of `DASH_CACHE_TTL`.
- [x] **AC6** · Locally, the trace link on the site opens the trace through `zorzo-site`'s server on one origin, and a Playwright test proves the link carries the interface language (seam 5).
- [ ] **AC7** · Human review: the page matches the prototype at 390, 820 and 1536 px with no sideways scroll at 360 px; the manual script and screenshots are in the task folder.
