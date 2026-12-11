# F02-T24 visual check (AC2)

The check that the template, `styles.css` and trace-code refactors change no output: the same seeded database
served by `main` and by the branch, the rendered HTML compared, then screenshots compared pixel by pixel.
Run on 2026-12-10, `main` at 0dc092f.

## Setup

1. A throwaway database, migrated and seeded with `tools/browser-check/seed.py` (as in
   `../11-visual-layer/manual-check.md`, "Setup"):

   ```
   docker exec zorzo-postgres-1 createdb -U zorzo zorzo_check_t24
   APP_ENV=local DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo_check_t24 uv run python apps/dashboard/manage.py migrate
   uv run python tools/browser-check/seed.py postgresql://zorzo:zorzo@localhost:5432/zorzo_check_t24
   ```

2. Extra rows, written with the tests' own seeders: two linked eval runs (`seed_two_versions`), a failed result
   and a flipped case, a `nightly` run with stored targets (`tests/dashboard/test_evals_page.py`), the defense
   events of `seed_blocks` (`tests/dashboard/test_defenses_page.py`), and three stored traces from
   `tests/dashboard/test_trace_page.py`: `TOOL_STATUS_PAYLOAD` (every tool status, a cut call, with three
   spans), `FIRST_USE_PAYLOAD` (claims citing out of retrieval order, a tool source, a source only an
   `unsupported` claim cites) and `HIT_RETURNED_PAYLOAD` (a hit a tool also returned).
3. `main` served on port 8011 from the main checkout and the branch on port 8012 from its worktree, both
   `APP_ENV=local DATABASE_URL=<that database> uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:<port>
   rag_dashboard.wsgi:application`.

## Pages

`/dash/?window=30`, `/dash/?window=7`, `/dash/evals`, `/dash/defenses`, `/dash/sources` and `/dash/t/<id>` for
four traces (the seed's trace, with a fallback, claims and a cited source not among the hits; the three
above), each with `?lang=en` and `?lang=pt`: 18 pages.

## Rendered HTML

Each page fetched from both servers with `curl` and compared with `diff`:

| Pages | Differences |
| --- | --- |
| `/dash/` (both windows, EN and PT) | the daily spending columns' class, `spend-day` to `col-day` (14 lines), and the "updated" time of the render |
| `/dash/evals`, `/dash/defenses`, `/dash/sources` (EN and PT) | none |
| `/dash/t/<id>`, the `TOOL_STATUS_PAYLOAD` and `HIT_RETURNED_PAYLOAD` traces | none |
| `/dash/t/<id>`, the seed's trace | the uncited hit's number, 4 to 5: the cited `#99`, which the table doesn't list, takes 4 (AC3, LLD "Citation numbers on the trace") |
| `/dash/t/<id>`, the `FIRST_USE_PAYLOAD` trace | the claims' numbers and the sources' order (AC3) |

The static files are served unhashed in a local run, so their names don't differ.

## Screenshots

Full-page screenshots of the 18 pages from both servers at 1536 × 864, 390 × 844 and 360 × 780 (both phones
at device scale 2, touch), with JavaScript off and reduced motion (the still page: no beam, no chart sway), the
render time in the top bar masked, after one warm-up load per size; each pair compared byte for byte, and the
differing pairs pixel by pixel in a canvas.

- 41 of the 54 pairs are identical.
- The two traces of the AC3 numbering differ at every size (12 pairs), and only in the renumbered cells: on the
  seed's trace, rows 701–711 at 1536 px (the "4" that became "5") and the same row at 390 px.
- `/dash/evals?lang=pt` at 1536 px differs in 4 pixels of rows 32–47, inside the top bar next to the masked
  render time; its HTML is identical and the same pair was identical in an earlier run, so it is a rendering
  flake, not a change.

So the `styles.css` and template refactors draw the same pages.

## Not refactored here

The ribbon `<use>` (F02-T11) and the `.d-table` on `.e-table` (F04-T08) items went to F02-T32 without being
tried: their review-nits Status says why each would draw differently.
