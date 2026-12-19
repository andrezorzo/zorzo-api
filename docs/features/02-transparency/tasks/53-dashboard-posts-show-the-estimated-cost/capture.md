# F02-T53 capture record

The capture of the four figures that show a cost, in English and Portuguese, on 2026-12-19, with the estimated
cost on the pages (F02-T51) and the spending derived from it (D3, `--paid-share 0.25`).

- zorzo-api `41250247` (`feature/f02-t53-dashboard-posts-estimated-cost`): `tools/browser-check/seed.py` with
  `--paid-share`, the comment of `figures.mjs`.
- zorzo-site `2290318` (same branch): the eight PNGs and the two `figures.yaml`.

## Dashboard (zorzo-api)

From the zorzo-api root, with Postgres up, in a throwaway database (dropped afterwards):

```
docker exec zorzo-postgres-1 createdb -U zorzo zorzo_t53_check
APP_ENV=local DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo_t53_check uv run python apps/dashboard/manage.py migrate
uv run python tools/browser-check/seed.py postgresql://zorzo:zorzo@localhost:5432/zorzo_t53_check config/models.yaml --evals --paid-share 0.25
APP_ENV=local DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo_t53_check MODELS_FILE=config/models.yaml \
  uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8001 rag_dashboard.wsgi:application
cd tools/browser-check && npm ci && npx playwright install chromium
node figures.mjs http://127.0.0.1:8001 <the trace id seed.py printed> --lang en --out <dir>
node figures.mjs http://127.0.0.1:8001 <the trace id seed.py printed> --lang pt --out <dir>
```

The scene: the seed's example rows with `config/models.yaml` (each stage ends in the paid OpenRouter entry,
US$ 0.10 / 0.50 per Mtok, so the price line names it); each model span is 1,800 / 60 tokens, estimated at
US$ 0.00021; each `budget_daily` row is 0.25 of its day's estimate; the day with no row (9 days back) shows its
outline alone. The seed's other values are as before (no `--paid-share`: the browser check's oracle is unchanged).
`figures.mjs` wrote 12 figures per language; only the four of the table below were kept (the other eight PNGs
were discarded, their figures having no cost). The trace id of this run was
`9456f55d-0962-461e-8a4e-40438fd3451e`.

## Palette reduction

As F02-T38's, with Pillow 12.1.1, one PNG at a time:
`Image.open(f).convert("RGB").quantize(256, method=Image.Quantize.MAXCOVERAGE).save(f, optimize=True)`. All four
figures were reduced; the outlines of the daily columns and the "est." text stay sharp (looked at in
`daily-spending-en` and `trace-timeline-en`), so none is kept in full colour.

## Images

| Figure | Size en / pt (px) | Written PNG en / pt (bytes) | Largest 960 px WebP en / pt (bytes) |
| --- | --- | --- | --- |
| `dashboard-overview-status/overview-status` | 856 × 1937 / same | 79,386 / 80,217 | 91,508 (720 px) / 96,740 (720 px) |
| `dashboard-overview-status/daily-spending` | 1080 × 1046 / 1080 × 1036 | 30,861 / 33,981 | 38,740 / 41,238 |
| `dashboard-trace-and-sources/trace-header-claims` | 1080 × 2166 / same | 112,179 / 106,761 | 110,334 / 112,502 |
| `dashboard-trace-and-sources/trace-timeline` | 1080 × 2579 / 1080 × 2668 | 87,694 / 97,971 | 91,044 / 104,096 |

The WebP column is the largest `srcset` file the build writes (`dist/_astro/`) of
`ZORZO_API_DIR=<this worktree> npm run build`; each is under `FIGURE_MAX_BYTES` (153,600). The sizes of the
page crops grew with the new text: overview-status was 856 × 1784 and is 856 × 1937; the daily spending was
1080 × 756 and is about 1080 × 1040 (the legend and the price line); the trace figures grew by the "est." lines
and the price line.

The PNGs are in zorzo-site `src/content/figures/<post>/`. Alt texts and captions: the plan's "Alt texts and
captions", as written; each `figures.yaml` header comment adds F02-T53.

## Tests after the run

- zorzo-site `ZORZO_API_DIR=<this worktree> npm run build`: built, 54 pages.
- zorzo-site `ZORZO_API_DIR=<this worktree> npx playwright test tests/e2e/figures.spec.ts --workers=2`: 7 passed.
- The browser check, once, on 2026-12-19, after the seed oracle refactor (a705355b), without `--paid-share`, in the
  throwaway database `zorzo_t53bc_check` (migrated, seeded with `seed.py <url> config/models.yaml --expected-out
  <file>`, dashboard on 127.0.0.1:8753, `MODELS_FILE=config/models.yaml`): `node check.mjs http://127.0.0.1:8753
  <trace id> --expected <file> --out <dir>` exited 0 with `57 PASS, 0 FAIL` (one MANUAL row: real-finger touch) and
  30 screens (PNG). Server stopped and database dropped afterwards.

## Clean-up

The gunicorn (8001) stopped; `zorzo_t53_check` dropped.

## Owner's verdict

**André's verdict:** approved on 2026-12-19 (AC2's visual check): the eight figures and the paragraph splits.
