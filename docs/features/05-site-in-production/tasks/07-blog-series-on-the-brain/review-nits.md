# Review nits: F05-T07

Nits from the task's review, recorded for a later cleanup task and not fixed here.

## zorzo-site

| File | Problem | Suggested fix |
| --- | --- | --- |
| `src/components/HomePage.astro` (`HUB_SERIES`), `src/scripts/i18n.js` (`built`, `evaluated` links) | The two hub series' slugs are written twice, so renaming a series means editing two places. The no-3D list drops a link whose slug isn't found, but the brain card's href would go stale. The e2e tests on the real corpus catch both. Throwing on an unknown slug would break the build-test fixture corpus, which has neither series. | Make the hub-to-series mapping data, for example a `series` field read by both, once the fixture corpus can carry the two series. |
| `src/content.config.ts` (series slug check) | It uses a Map of arrays plus a Set per slug, where one pass storing the first `[file, name]` per slug would do. | Single-pass check, if naming only two of three or more colliding files is acceptable. |
| `src/components/SeriesNav.astro` | `split("{series}")` relies on the key holding `{series}` exactly once. A translation without it would print "undefined". | Assert the key's shape in a build test, or fall back to the whole text. |
| `src/scripts/ui/hubs.js` (`label ?? title`) | A future hub with a long title and no `label` is caught only by the overlap test, after the fact. | A comment on the hub texts, or a test that every title longer than N has a `label`. |
| `src/components/SeriesPage.astro` | This is the fourth copy of the `AUTHOR` literal (also in `BlogIndex`, `BlogPost` and `CorpusPost`), and the third copy of the dated post row markup. | Export `AUTHOR` from `src/lib/site.mjs`, and add a `PostRow` component. |
| `tests/build/site.test.mjs` | The regex that collects `<a href>` text pairs is pasted three times. | Add a `links(html)` helper in `tests/build/helpers.mjs`. |
| `tools/hubs.py` | It rebuilds the `brain.json` path and repeats the compact `json.dumps` call that `pack_brain.py` also makes. | Share the path and the writer with `pack_brain.py`. |
