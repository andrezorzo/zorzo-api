# F05-T12 capture record

The capture run of the plan's "Figures: kinds, and how each is made" ("Captures"), on 2026-12-15: the eleven new
captures of the figure survey and the four existing ones retaken, each in English and Portuguese.

- zorzo-api `53471bf7` (`feature/f05-t12-post-covers`): `tools/browser-check/figures.mjs`, the defenses crops
  staged (below), on top of `e5213056` (the seed's `--evals`) and `9e67409f` (the new crops, `--lang`).
- zorzo-site `f189dc1` (same branch): `tools/capture_figures.mjs`, the answer panel's viewport and the home page's
  crop (below), on top of `523e902`; `501846f`: the 30 PNGs and the eight `figures.yaml`.

## Dashboard (zorzo-api)

From the zorzo-api root, with Postgres up, in a throwaway database (dropped afterwards):

```
docker exec zorzo-postgres-1 createdb -U zorzo zorzo_t12_check
APP_ENV=local DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo_t12_check uv run python apps/dashboard/manage.py migrate
uv run python tools/browser-check/seed.py postgresql://zorzo:zorzo@localhost:5432/zorzo_t12_check config/models.yaml --evals
APP_ENV=local DATABASE_URL=postgresql://zorzo:zorzo@localhost:5432/zorzo_t12_check MODELS_FILE=config/models.yaml \
  uv run gunicorn --chdir apps/dashboard --bind 127.0.0.1:8001 rag_dashboard.wsgi:application
cd tools/browser-check && npm ci && npx playwright install chromium
node figures.mjs http://127.0.0.1:8001 <the trace id seed.py printed> --lang en --out <dir>
node figures.mjs http://127.0.0.1:8001 <the trace id seed.py printed> --lang pt --out <dir>
```

The data: the seed's example rows (traces, spans, budget, gateway state, and with `--evals` the two pre-release
runs, the nightly run, their per-case results, the failed-to-measure list and the defense events). Captions:
"Example data from a local test database, not the live site." / "Dados de exemplo de um banco de teste local, não
do site no ar."

## Site (zorzo-site)

**home-page, brain.** The published data of a local ingest of the real corpus (this branch's
`domains/zorzo/.../corpus/`, 48 documents, 349 chunks), into a throwaway database and a scratch `DATA_DIR`, then
copied to the site worktree's `data/` (git-ignored):

```
docker exec zorzo-postgres-1 createdb -U zorzo zorzo_t12_ingest_check
APP_ENV=local DATABASE_URL=…/zorzo_t12_ingest_check uv run python apps/dashboard/manage.py migrate
docker exec zorzo-postgres-1 sh -c 'pg_dump -U zorzo -d zorzo --data-only -t corpus_versions -t documents -t chunks \
  | psql -q -U zorzo -d zorzo_t12_ingest_check'
APP_ENV=local DOMAIN=zorzo DATABASE_URL=…/zorzo_t12_ingest_check DATA_DIR=<scratch> uv run python -m rag_ingest --activate
```

No billable call: the ingest embeds only with the local Ollama (`EMBEDDER=ollama`, the default, `bge-m3:567m` in
the compose container) and publishes to a local folder (`LocalDataPublisher`); `infra/.env` wasn't loaded. A first
ingest into an empty database failed on the Ollama client's 120 s timeout (all 349 chunks in one embed call on
the CPU), so the second database got the local `zorzo` database's corpus rows first: the ingest reused their
embeddings by chunk hash and model tag (`embedded 0, copied 349`), the same vectors a fresh embedding gives.
Version 30, active, published.

Then, in the site worktree (port 4173 was held by another session's server from the main zorzo-site checkout, so
this one served on 4176):

```
ZORZO_API_DIR=<this worktree> npm run build && python3 tools/serve.py 4176
node tools/capture_figures.mjs --lang en --site http://127.0.0.1:4176 --only home-page,brain --out <dir>
node tools/capture_figures.mjs --lang pt --site http://127.0.0.1:4176 --only home-page,brain --out <dir>
```

**answer-panel.** `ZORZO_API_DIR=<this worktree> npm run build:test && python3 tools/serve.py 4174 --root dist-test`,
then `node tools/capture_figures.mjs --lang en|pt --only answer-panel --out <dir>`: `/api/v1/ask` answered by
`tests/fixtures/streams/answer.sse`, `/data/` by `tests/fixtures/data/`. The Portuguese figure shows the English
fixture answer in the Portuguese interface (decisions.md, "answer-panel, Portuguese"); its caption says so.
`build:test` without `ZORZO_API_DIR` fails in a worktree (its default `../zorzo-api` isn't a checkout there).

Captions: "The site built locally, …; not the live site." / "O site construído localmente, …; não o site no ar.",
with the data (the brain's points from a local ingest of the real corpus; a recorded example stream over the
browser tests' fixture corpus). The two brain captions also credit the model ("3D brain: Nevit Dilmen, NIH 3D,
CC BY-SA 4.0"), the credit line the home page shows under the question box and the crops leave out.

## Palette reduction

As F02-T38's, with Pillow 12.1.1, one PNG at a time:
`Image.open(f).convert("RGB").quantize(256, method=Image.Quantize.MAXCOVERAGE).save(f, optimize=True)`, on every
figure but `time-per-step` (WebGL, kept in full colour, as `figures.mjs` marks it).

## Crops adjusted (the implementer's decision)

- **attack-examples:** the whole panel was 2,474 CSS px tall (7423 px at 3×, the seed's twenty cases). Staged by
  `figures.mjs`'s `hide`: in each group the cases at the expected layer after its first
  (`.d-table--examples tbody tr:not(:first-child):has(.mark.is-expected)`), so every group (L2, L4, L6) and every
  mark (at the expected layer, at another layer, not stopped, failed to measure) still shows. The caption says the
  other cases are left out.
- **blocks-per-layer:** with each layer's sentence, 1,046–1,101 CSS px tall and the Portuguese 960 px WebP about
  180 KiB (sharp, quality 85), over `FIGURE_MAX_BYTES` (153,600). The sentences (`.d-blocks .d-sentence`) are
  hidden; the table keeps every layer, its two counts and its categories, and the post lists the sentences. The
  caption says so.
- **answer-panel:** the panel spans the viewport less 20 px, 370 px at the 390 px viewport, over the 360 px crop
  rule; `capture_figures.mjs` takes it in a 380 px viewport, where it is 360 px.
- **home-page:** the first screen (844 CSS px) gave a 960 px WebP of about 180 KiB (the brain's points are most of
  it). The crop now ends at the question box (`#ask`) plus the 6 px margin, leaving out the privacy note, the
  suggestions and the credit line. The caption says "down to the question box".

## Images

| Figure | Size en / pt (px) | Framing | 960 px WebP en / pt (bytes) |
| --- | --- | --- | --- |
| `dashboard-overview-activity/overview-activity` | 1160 × 1132 / same | `/dash/` at 600 px, 2×, F02-T38's crop | 37,276 / 36,862 |
| `dashboard-overview-activity/time-per-step` | 1080 × 1044 / same | phone, the 3D chart, full colour | 29,850 / 31,864 |
| `dashboard-overview-status/overview-status` | 856 × 1784 / same | `/dash/` at 1536 px, 2×, F02-T38's crop | (720 px) 66,958 / 68,456 |
| `dashboard-overview-status/daily-spending` | 1080 × 756 / same | phone, the spending columns | 16,790 / 16,858 |
| `dashboard-trace-and-sources/trace-header-claims` | 1080 × 2031 / same | phone, F02-T38's crop | 94,816 / 96,542 |
| `dashboard-trace-and-sources/trace-timeline` | 1080 × 2013 / 1080 × 2052 | phone, F02-T38's crop | 58,954 / 67,060 |
| `dashboard-trace-and-sources/sources-found` | 1080 × 1676 / 1080 × 1726 | phone, the trace's sources | 81,892 / 86,258 |
| `dashboard-defenses/blocks-per-layer` | 1080 × 1995 / 1080 × 1998 | phone, sentences hidden | 48,482 / 61,674 |
| `dashboard-defenses/attack-examples` | 1080 × 2543 / 1080 × 2705 | phone, repeated cases hidden | 137,572 / 142,590 |
| `evals-reading-the-evals-page/current-run` | 1080 × 2624 / 1080 × 2569 | phone, run header and Generation (Retrieval hidden) | 110,068 / 117,746 |
| `evals-reading-the-evals-page/trend` | 1080 × 1384 / 1080 × 1436 | phone, the trend's head, first chart and runs | 49,738 / 53,918 |
| `reading-the-dashboard/dashboard-pages` | 1080 × 1192 / same | phone, top bar and headline figures | 40,266 / 43,012 |
| `how-the-site-works/home-page` | 1080 × 2161 / same | phone, first screen down to the question box | 149,288 / 149,670 |
| `understanding-the-code-site/brain` | 1080 × 1098 / same | phone, the brain alone, make_poster.py's box | 113,782 / 113,930 |
| `understanding-the-code-site/answer-panel` | 1080 × 1324 / same | 380 px viewport, 3×, the panel | 98,100 / 97,552 |

The WebP column is the largest `srcset` file the build writes (widths 480, 720, 960, capped at the source), from
`dist/_astro/` of `npm run build` after the run. Each is under `FIGURE_MAX_BYTES` (153,600). The `src` fallback Astro writes at the source's own width (1080 px)
is over it for two (home-page en 191,036 and pt 186,330; attack-examples en 151,458, pt 157,916); a browser
with `srcset` never fetches it, and `figures.spec.ts` measures the file the browser chose.

The brain captures differ a little from run to run (the WebGL frame at `BRAIN_SETTLE_MS`), so a recapture moves
their WebP size by a few KB; home-page is about 4 KB under the limit.

## Tests after the run

- `ZORZO_API_DIR=<this worktree> npm run test:build`: 272 tests, 253 pass, 19 fail, all "a cover" (the 19 covers
  still missing), as expected.
- `npx playwright test tests/e2e/figures.spec.ts tests/e2e/blog-post.spec.ts --workers=2`: 10 passed.

## Clean-up

The gunicorn (8001) and the two `tools/serve.py` (4176, 4174) servers stopped by their own PIDs;
`zorzo_t12_check` and `zorzo_t12_ingest_check` dropped. The server on 4173 (another session) untouched.

## Verdict

**André's verdict:** pending (AC1's visual check).
