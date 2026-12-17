# F05-T16: review nits

Nits from the review loop (simplify, code-review, security review), recorded for a later cleanup task, not fixed
here (AGENTS.md, "Review findings").

## zorzo-site

- `src/components/BlogShell.astro`: `jsonLd` is required while `Base.astro` takes it as optional, and `title` now
  passes through unchanged. Make both optional and let BlogShell forward Base's props as they are.
  **Status (F05-T17):** fixed in zorzo-site #45
- `src/lib/search-check.mjs`: `checkSite` parses each built page whole with parse5, though only `<head>` is read.
  Parse the text up to `</head>`; and build the head lookups in one pass over the elements instead of eight
  `filter` calls.
  **Status (F05-T17):** fixed in zorzo-site #45
- `tests/build/search.test.mjs`: its own `headOf`, `sitemapOf` and feed parsing re-implement what
  `src/lib/search-check.mjs` reads. Kept on purpose as an independent oracle; if that stops being wanted, assert
  `checkSite(out)` is empty and keep only the fixture-specific checks.
  **Status (F05-T17):** kept: the item keeps it as an independent oracle while that is wanted.
- `src/lib/structured-data.mjs`: `homeGraph(locale, { photo })` takes an object for one value; pass it positionally.
  **Status (F05-T17):** fixed in zorzo-site #45
- `src/pages/llms.txt.js`: the per-series grouping rebuilds an array on each push; `Map.groupBy` is simpler.
  **Status (F05-T17):** fixed in zorzo-site #45
- `src/content.config.ts`: `postSlugs()` reads the rounds folder and the corpus once per figures file that has
  `related`; hoist it to one lazy value if figures files multiply.
  **Status (F05-T17):** kept: the item's condition, "if figures files multiply", isn't met (three files with `related`).
- `src/lib/post-slugs.mjs`: `keepRelated` rewrites or deletes the file it is given and relies on its callers
  (`tools/build-test.mjs`, `tests/build/helpers.mjs`) passing a temporary copy. A guard refusing a path under
  `src/content/` would make that explicit (security review note, not a finding).
  **Status (F05-T17):** fixed in zorzo-site #45
