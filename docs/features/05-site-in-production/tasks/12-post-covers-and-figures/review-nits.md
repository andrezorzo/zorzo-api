# F05-T12: review nits

Findings left for a later cleanup task (file, problem, suggested fix).

## zorzo-site

- `src/lib/figures.mjs` (`checkSvg`): nesting is not restricted (`<text><text>x</text></text>` passes) and a
  whitespace-only text node is judged by `trim()`, wider than HTML whitespace (NBSP, BOM). Neither renders. A
  per-element allowed-children map and HTML whitespace only.
  **Status (F05-T17):** dropped (owner, 2026-12-17): a per-element children map and HTML-only whitespace make the build refuse SVGs it accepts today
- `src/content.config.ts`: the `figures` and `roundFigures` collections repeat the loader, schema and checks,
  differing only in root and heading source. One collection over both roots with an origin field.
  **Status (F05-T17):** obsolete: they already share `figuresSchema`, `resolveSvgs`, `checkFiguresFile` and `checkSections`; what differs is the base folder, the file naming in errors and the after-check, and Astro's `glob` loader takes one base, so one collection would need a loader of our own.
- `src/content.config.ts`, `src/lib/figures.mjs`, tests: the allowed image extensions and the per-language image
  test (`"en" in image && "pt" in image`) are written several times. One list and one `isPerLanguage()`.
  **Status (F05-T17):** fixed in zorzo-site #45
- `tools/capture_figures.mjs`: `TURNSTILE_STUB`, the health body and the outside stubs are copies of
  `tests/e2e/fixtures.ts`. Extract them to a plain `.mjs` both import.
  **Status (F05-T17):** fixed in zorzo-site #45
- `tools/capture_figures.mjs` and zorzo-api `tools/browser-check/figures.mjs`: the capture scaffolding (args,
  `--lang`, phone width, margin, crop, per-figure loop) is copied across repos; `answerPanel` hand-rolls the
  crop. Reuse one `crop()` inside each repo.
  **Status (F05-T17):** kept: the two repositories share no module, and each has one box crop today (zorzo-api `crop()`, zorzo-site `answerPanel`); a second crop in one repo is the condition.
- Captures staged to fit the weight limit or the phone crop (`blocks-per-layer` sentences, `attack-examples`
  repeated cases, `BRAIN_ONLY`, the home page cut at the question box): selectors fail silently if the page
  changes. A shared, validated hide list per figure, failing on a stale selector.
  **Status (F05-T17):** fixed in zorzo-site #45
- `tests/e2e/figures.spec.ts`, `tests/e2e/post-cover.spec.ts`: the cover, figure-size and lazy-load sweeps load
  every post several times; byte limits and static attributes (`loading`, `fetchpriority`, `data-cover`) could be
  asserted from the built HTML and `dist-test/_astro/` in `tests/build`, keeping only drawn-size checks in the
  browser.
  **Status (F05-T17):** kept (owner, 2026-12-17): `tests/build` builds the fixture figures and can't read `dist-test`, which CI builds after it, so the limits there would stop checking the real posts' images; the browser still loads every post for the drawn-size and lazy-load checks, so nothing is saved.
- `src/lib/og-image.mjs`: `getImage` runs once per locale page with the same arguments; memoise by source.
  **Status (F05-T17):** fixed in zorzo-site #45
- `tools/import_cover.mjs`: the quality loop re-runs extract and resize on each step; resize once, loop only the
  WebP encode.
  **Status (F05-T17):** fixed in zorzo-site #45
- Raster figures: the `src` fallback Astro writes at the source's own width can exceed `FIGURE_MAX_BYTES`
  (home-page, attack-examples); browsers that read `srcset` never fetch it. Cap the fallback width.
  **Status (F05-T17):** dropped (owner, 2026-12-17): capping the fallback's width changes each figure's `src` and its image file

## zorzo-api

- `tools/browser-check/seed_evals.py` (`metric()`, `insert_run`, `insert_results`): repeats the harness's metric
  dict shape (`_gated`, `_capped`, `_reported`) and the `eval_runs`/`eval_results` column lists of
  `rag_core/adapters/eval_store.py`. Reuse the store's statements and rows, or test that the shapes agree.
  **Status (F05-T17):** fixed in zorzo-api #298
- `tools/browser-check/figures.mjs`: one context and navigation per figure; group the figures by page.
  **Status (F05-T17):** kept: grouping by page shares a page between figures whose hide styles differ, and only a capture run shows the PNGs unchanged; it waits for the next recapture.
