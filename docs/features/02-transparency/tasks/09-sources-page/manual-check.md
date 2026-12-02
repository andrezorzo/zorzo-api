# F02-T09 manual check (AC4)

The reviewer opens `/dash/sources` with the fixture corpus active at 390, 820 and 1536 px and checks that the
page reads well: one panel across the grid, the rows as a table from 720 px and as one card per row below it,
the "Sources" tab marked as active in the top bar, and no sideways scroll at 360 px.

## Script

1. A migrated database with the fixture corpus ingested and active: in `zorzo-api`, create a database, run the
   migrations (`apps/dashboard/AGENTS.md`, "Apply migrations"), then
   `APP_ENV=local DATABASE_URL=… DOMAIN=zorzo EMBEDDER=fake DATA_DIR=<tmp> uv run python -m rag_ingest --source tests/fixtures/corpus --activate`.
2. Serve the pages: `APP_ENV=local DATABASE_URL=… uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8001 rag_dashboard.wsgi:application`.
3. Open http://127.0.0.1:8001/dash/sources?lang=en at 1536, 820 and 390 px, and `?lang=pt` at 390 px.
4. Check: the three fixture documents ordered by `doc_key`, with title, kind, language and date ("—" without
   `updated`); the number of sources and the corpus version in the panel head; only "FAQ" is a link; the
   "Sources" tab is highlighted; rows are cards below 720 px (title, then kind, language and date).
5. At 360 px, nothing scrolls sideways.

## Run of 2026-12-02 (implementer)

Run without compose, to leave the shared local stack alone: a throwaway database migrated and filled with
the fixture corpus by the real ingest command (fake embedder, `--activate`), gunicorn with `APP_ENV=local`,
and headless Chrome with `--force-prefers-reduced-motion`, so the tabs' colour transition doesn't catch the
first paint.

| Width | Language | Screenshot | Result |
| --- | --- | --- | --- |
| 1536 | en | [sources-en-desktop.png](sources-en-desktop.png) | table, one panel across, "Sources" tab active |
| 820 | en | [sources-en-tablet.png](sources-en-tablet.png) | table, one panel across |
| 390 | en | [sources-en-phone.png](sources-en-phone.png) | one card per row |
| 390 | pt | [sources-pt-phone.png](sources-pt-phone.png) | Portuguese interface, titles and kinds as stored |
| 360 | en | [sources-en-360.png](sources-en-360.png) | one card per row, no sideways scroll |

Reviewed by André on 2026-12-02: approved at every width (the prototype has no sources page).
