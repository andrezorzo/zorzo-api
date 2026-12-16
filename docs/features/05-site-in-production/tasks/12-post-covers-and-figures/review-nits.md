# F05-T12: review nits

Findings left for a later cleanup task (file, problem, suggested fix).

## zorzo-site

- `src/lib/figures.mjs` (`checkSvg`): nesting is not restricted (`<text><text>x</text></text>` passes) and a
  whitespace-only text node is judged by `trim()`, wider than HTML whitespace (NBSP, BOM). Neither renders. A
  per-element allowed-children map and HTML whitespace only.
- `src/content.config.ts`: the `figures` and `roundFigures` collections repeat the loader, schema and checks,
  differing only in root and heading source. One collection over both roots with an origin field.
- `src/content.config.ts`, `src/lib/figures.mjs`, tests: the allowed image extensions and the per-language image
  test (`"en" in image && "pt" in image`) are written several times. One list and one `isPerLanguage()`.
- `tools/capture_figures.mjs`: `TURNSTILE_STUB`, the health body and the outside stubs are copies of
  `tests/e2e/fixtures.ts`. Extract them to a plain `.mjs` both import.
- `tools/capture_figures.mjs` and zorzo-api `tools/browser-check/figures.mjs`: the capture scaffolding (args,
  `--lang`, phone width, margin, crop, per-figure loop) is copied across repos; `answerPanel` hand-rolls the
  crop. Reuse one `crop()` inside each repo.
- Captures staged to fit the weight limit or the phone crop (`blocks-per-layer` sentences, `attack-examples`
  repeated cases, `BRAIN_ONLY`, the home page cut at the question box): selectors fail silently if the page
  changes. A shared, validated hide list per figure, failing on a stale selector.
- `tests/e2e/figures.spec.ts`, `tests/e2e/post-cover.spec.ts`: the cover, figure-size and lazy-load sweeps load
  every post several times; byte limits and static attributes (`loading`, `fetchpriority`, `data-cover`) could be
  asserted from the built HTML and `dist-test/_astro/` in `tests/build`, keeping only drawn-size checks in the
  browser.
- `src/lib/og-image.mjs`: `getImage` runs once per locale page with the same arguments; memoise by source.
- `tools/import_cover.mjs`: the quality loop re-runs extract and resize on each step; resize once, loop only the
  WebP encode.
- Raster figures: the `src` fallback Astro writes at the source's own width can exceed `FIGURE_MAX_BYTES`
  (home-page, attack-examples); browsers that read `srcset` never fetch it. Cap the fallback width.

## zorzo-api

- `tools/browser-check/seed_evals.py` (`metric()`, `insert_run`, `insert_results`): repeats the harness's metric
  dict shape (`_gated`, `_capped`, `_reported`) and the `eval_runs`/`eval_results` column lists of
  `rag_core/adapters/eval_store.py`. Reuse the store's statements and rows, or test that the shapes agree.
- `tools/browser-check/figures.mjs`: one context and navigation per figure; group the figures by page.
