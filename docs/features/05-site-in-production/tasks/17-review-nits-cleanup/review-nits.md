# F05-T17 review nits

Nits from this task's reviews, for a later cleanup (AGENTS.md, "Review findings").

## zorzo-site

- `tests/e2e/` specs (post-byline, blog-post, results, post-cover, figures, fallback, tools) and `tools/capture_figures.mjs` still spell 1440×900 and 390×844: use `DESKTOP` and `PHONE` from `fixtures.ts` (the capture would need them in `outside.mjs`).
- `tests/build/helpers.mjs` `STRINGS`, `site.test.mjs`, `content.test.mjs`, `search.test.mjs`, `real-content.test.mjs` and the e2e specs still spell `["en", "pt"]`: read the list from one place (`LOCALES` in `src/i18n/locale.ts`, or a JS copy the `.mjs` tests can import).
- `tests/e2e/post-cover.spec.ts` reads `src/i18n/{en,pt}.json` by hand: share `STRINGS`.
- The "outside the folder" check is written three times (`insideFolder` in `src/content.config.ts`, `keepRelated` in `src/lib/post-slugs.mjs`, `isTestCopy` in `src/lib/zorzo-api.mjs`, looser): one `src/lib` helper.
- `tools/capture_figures.mjs` imports `tests/e2e/outside.mjs`: a tool depending on test code; a neutral module (e.g. `tools/` or `src/lib`) both import would not break if `tests/` moved.
- `src/styles/styles.css`: `.post-hero h1` repeats `color`, `letter-spacing` and `overflow-wrap` from `.blog > h1`; one selector list could hold them (check the cascade order first).
- `tests/e2e/answer-layout.spec.ts` AC2 (code-review, pre-existing since F05-T10): nothing checks that source [4] is out of view before the citation click, so the check may pass without `openSource`'s `scrollIntoView`. Assert the item is out of `#ansBody`'s view before the click.
- `src/lib/og-image.mjs` (security-audit note): a rejected `getImage` promise stays in the memo for the rest of the build; drop the entry on rejection if a retry ever matters.

## zorzo-api

- `tests/core/test_answer_cache.py` (its own `LIMITS` path and a `load_limits` per call, inside `cache_service()` too), `tests/core/test_zorzo_tools.py`, `tests/core/test_language.py` and `tests/evals/test_harness.py` still load `config/limits.yaml` themselves: import `LIMITS` from `tests/fakes/agent.py` as A14 did for the other ten.
- `apps/dashboard/pages/` (defenses, evals, sources, views' activity and trace pages): each page opens `translation.override(page_language(request))` to build its context, and `render_public` resolves the language and opens the override again; one helper that builds the context inside the override would hold the rule once.
