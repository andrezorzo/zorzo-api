# F05-T13 review nits

Nits from the review of zorzo-site `feature/f05-t13-results-tables` (simplify, code-review high), left unfixed:
none blocks the task.

## zorzo-site

1. `src/lib/results.mjs` `stageView`: the metric lookup (`some`/`find` by name and language) could be one small
   helper.
   **Status (F05-T17):** fixed in zorzo-site #45
2. `tests/build/site.test.mjs`: the FIRST and SECOND pages are parsed by `resultsOf` in several tests, and the
   SECOND fixture files are read twice; memoize them in `before`.
   **Status (F05-T17):** fixed in zorzo-site #45
3. `tests/e2e/*`: the "sideways scroll / past the right edge" check appears in about five specs; a shared helper in
   `fixtures.ts` would hold it once (the duplication predates this task).
   **Status (F05-T17):** fixed in zorzo-site #45
4. `tests/build/results.test.mjs`: it reads `en.json`/`pt.json` the same way `site.test.mjs` does.
   **Status (F05-T17):** fixed in zorzo-site #45
5. `tests/e2e/blog.spec.ts`, the 360 px test: it loads the two index pages in the browser only to collect links;
   they could be read from `dist-test`.
   **Status (F05-T17):** fixed in zorzo-site #45
6. `tests/e2e/results.spec.ts`: the `table-scroll` class check is redundant with the computed `overflow-x` check
   (kept, since AC1 names both).
   **Status (F05-T17):** kept: the item says AC1 of F05-T13 names both checks.

## Flaky, seen in the full verification (not from this task)

- `tests/build/content.test.mjs`, "refuses a corpus post whose twin isn't a post" and "a corpus post can't be
  named series": each expects the error to name the `-en` file, but the content checks run in parallel
  (`Promise.all`), so the `-pt` file is sometimes named first. Both failed once on 2026-12-15 and passed on the
  rerun (196/196); the first was also seen in F05-T11. Fix: assert either file of the pair, or check the pair in a
  fixed order.
  **Status (F05-T17):** fixed in zorzo-site #45
