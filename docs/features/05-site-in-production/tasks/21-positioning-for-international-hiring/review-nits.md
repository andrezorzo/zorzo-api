# Review nits (F05-T21)

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `domains/zorzo/src/domain_zorzo/corpus/narrative-pt.md` | The Portuguese narrative is 2473 tokens against `context_max_tokens` 2500: a new sentence of about 30 tokens makes `get_document` drop its last chunk again (size measurement in `eval-run.md`). | Before the next narrative addition, cut elsewhere or raise `context_max_tokens` in `config/limits.yaml` (an owner call: it sizes every tool context). | open |
| zorzo-site `src/components/HomePage.astro` | The career strip's offsets (`left`/`width` per `.seg`, the `.seg-part` lead-in at 89.2%) and the period labels are hand-typed percentages and literals; the same dates repeat in the i18n `roles` text and the tests (simplify, altitude). | One career data list (start, end, key) that feeds the strip offsets, the role list and the tests. | open |
| zorzo-site `src/styles.css` | `.hire` repeats `.lede-sub`'s `margin: 10px 0 0; color: var(--muted)` (simplify, reuse). | Share the rule between the two selectors, leaving `max-width` on `.lede-sub`. | open |
| zorzo-site `tests/build/site.test.mjs` | The AC4 test pins the exact `career.available` strings beside the check that the page shows `t.career.available`, so a copy edit fails it twice (simplify). Kept: the plan fixes the wording. | Drop the two literal asserts if the wording stops being plan-fixed. | open |
