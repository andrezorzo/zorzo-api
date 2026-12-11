# F02-T01 manual check (AC7)

The reviewer compares the trace page with the prototype (`../../prototype/screens/trace-*.jpg`) at 390, 820
and 1536 px, following the trace link from the site so the request goes through `zorzo-site`'s
`tools/serve.py`, and checks that nothing scrolls sideways at 360 px.

## Script

1. In `zorzo-api`: `docker compose -f infra/compose.yaml up -d --build postgres migrate dashboard api` (the
   `dashboard` service serves the pages on `127.0.0.1:8001`), with a corpus ingested and active.
2. In `zorzo-site`: `npm run serve` (forwards `/api/*` to the API and `/dash/*` to the dashboard) and open
   http://127.0.0.1:4173.
3. Ask a question in Portuguese. Under the answer, follow "Ver o trace desta pergunta": the address stays on
   `127.0.0.1:4173`, ends in `?lang=pt` and the page loads with its fonts and styles.
4. Switch the site to English before following another answer's link: it ends in `?lang=en`.
5. For each outcome (answered, abstained, declined, blocked, degraded, cached, error), open the trace at
   1536, 820 and 390 px and compare with `trace-desktop.jpg`, `trace-tablet.jpg` and `trace-phone.jpg`:
   the same panels (header, claims, timeline, sources), tokens, type (Roboto for text, JetBrains Mono for
   figures), two columns from 1280 px, two columns with the wide panels spanning both from 720 px, one
   column below it (header, then timeline), the timeline's bar on its own line with model, tokens and cost
   under it, sources as cards on narrow screens.
6. At 360 px, no page scrolls sideways.
7. With JavaScript off, every figure and text is still there.

## Run of 2026-12-02 (implementer, after the review rounds)

The screenshots below were taken again after the simplify and code-review rounds (tokens for the bar
colours, one style for the claims that aren't supported, the narrow-screen grid by classes, one template for
the expired and removed pages), the same way as the first run: no compose and no shared stack.

Run without compose, to leave the shared local stack alone: the dashboard image built from
`infra/Dockerfile` (target `dashboard`, `collectstatic` at build) ran gunicorn as the image's command does,
with `APP_ENV=production`, against a migrated database holding one trace per outcome written by the real
`POST /api/v1/ask` with the fake provider (the `error` row seeded with SQL, as in the tests). `tools/serve.py`
ran on port 4174 with `DASH_URL=http://127.0.0.1:8001`; the site's question went to a recorded stream
whose `done` named the answered trace.

- Site link: `/dash/t/<id>?lang=pt`; following it opened `http://127.0.0.1:4174/dash/t/<id>?lang=pt` (one
  origin), with the hashed CSS and the vendored Roboto 400/500 and JetBrains Mono loaded from
  `/dash/static/`.
- Headers on the page: `Cache-Control: public, max-age=60`, the CSP with `'self'` only, `nosniff`,
  `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`, `Content-Language`. Static files:
  `Cache-Control: max-age=315360000, public, immutable` and gzip. Check the headers on a non-DEBUG run: the
  local `dashboard` service of `infra/compose.yaml` runs with `APP_ENV: local` (DEBUG on), where django-csp
  leaves the policy off the 404 pages and a 500 shows the debug page.
- 360 px, every outcome in both languages: `scrollWidth` equal to the viewport and no element past its right
  edge.
- Compared with `prototype/screens/trace-*.jpg` at 1536, 820 and 390 px: the same panels and order (header,
  claims, timeline, sources; header then timeline on the phone), tokens, type and card layout; the only
  differences are the ones listed below.

Screenshots (`screens/`): the answered trace in both languages at each width
(`trace-answered-<lang>-<desktop|tablet|phone>.png`), every other outcome and the expired page at 390 px
(`trace-<outcome>-pt-phone.png`).

## Differences from the prototype, on purpose

- One timeline row per step, with the fallback as a badge and its reason under the model (plan, "The
  timeline"); the prototype draws the failed attempt as a row of its own.
- Sources show the one score the stored trace holds; the prototype has similarity and rerank columns and a
  passage excerpt, which the stored trace doesn't carry (an open decision, raised with the owner).
- No light, tooltips or claim ↔ source highlight: those are F02-T11's.
- The header's sixth fact is the models config version (its first 12 characters) instead of the prototype's
  "Conversa" (the question's place in its conversation), which the trace doesn't store.
- The timeline's scale shows only 0 and the total time, not the prototype's ticks every half second.
- The expired and removed pages have no prototype screen; they reuse the panel and top bar.

## Reviewer verdict

To fill: date, reviewer, pass or the differences found.
