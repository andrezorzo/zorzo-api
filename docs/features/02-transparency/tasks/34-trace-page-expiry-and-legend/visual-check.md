# Visual check: the cited badge on one line at 1536 px (AC5)

Done on the branch on 2026-12-11, in headless Chromium at 1536 x 864. Result: `sources-1536.png`, the
sources panel of the seeded trace, where the cited badges `[1]` to `[3]` each sit on one line.

## Setup

As in `docs/features/02-transparency/tasks/11-visual-layer/manual-check.md`, "Setup", with a database and a
port of its own:

```
docker exec zorzo-postgres-1 createdb -U zorzo zorzo_t34_check
export APP_ENV=local DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo_t34_check
uv run python apps/dashboard/manage.py migrate
uv run python tools/browser-check/seed.py $DATABASE_URL   # prints the trace id
uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8134 rag_dashboard.wsgi:application
```

## Capture

From `tools/browser-check` (after `npm ci`), a Playwright page at 1536 x 864 opens
`http://127.0.0.1:8134/dash/t/<trace id>?lang=en`, screenshots the `section` that holds `table.found` and
prints, for each `table.found .ref`, its text and its number of line boxes (`getClientRects().length`):

```
[["[1]",1],["[2]",1],["[3]",1]]
```

One line box each: no badge wraps ("[1" over "]" before this task).

## What the reviewer checks

Open `sources-1536.png`: every number in brackets in the first column is on one line. Afterwards, the
database is dropped with `docker exec zorzo-postgres-1 dropdb -U zorzo zorzo_t34_check`.
