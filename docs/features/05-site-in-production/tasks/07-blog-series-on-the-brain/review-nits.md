# Review nits: F05-T07

Nits from the task's review, recorded for a later cleanup task and not fixed here.

## zorzo-site

| File | Problem | Suggested fix |
| --- | --- | --- |
| `src/content.config.ts` (series slug check) | It uses a Map of arrays plus a Set per slug, where one pass storing the first `[file, name]` per slug would do. | Single-pass check, if naming only two of three or more colliding files is acceptable. **Status (F02-T28):** fixed in zorzo-site #TBD-site (names the first file of each colliding series; the two-file case reads as before) |
| `src/components/SeriesNav.astro` | `split("{series}")` relies on the key holding `{series}` exactly once. A translation without it would print "undefined". | Assert the key's shape in a build test, or fall back to the whole text. **Status (F02-T28):** fixed in zorzo-site #TBD-site |
| `src/scripts/ui/hubs.js` (`label ?? title`) | A future hub with a long title and no `label` is caught only by the overlap test, after the fact. | A comment on the hub texts, or a test that every title longer than N has a `label`. **Status (F02-T28):** fixed in zorzo-site #TBD-site |
| `src/components/SeriesPage.astro` | This is the fourth copy of the `AUTHOR` literal (also in `BlogIndex`, `BlogPost` and `CorpusPost`), and the third copy of the dated post row markup. | Export `AUTHOR` from `src/lib/site.mjs`, and add a `PostRow` component. **Status (F02-T28):** fixed in zorzo-site #TBD-site |
| `tests/build/site.test.mjs` | The regex that collects `<a href>` text pairs is pasted three times. | Add a `links(html)` helper in `tests/build/helpers.mjs`. **Status (F02-T21):** fixed: `links(html)` in `tests/build/helpers.mjs`, in zorzo-site #<n>. |
| `tools/hubs.py` | It rebuilds the `brain.json` path and repeats the compact `json.dumps` call that `pack_brain.py` also makes. | Share the path and the writer with `pack_brain.py`. **Status (F02-T28):** fixed in zorzo-site #TBD-site |
