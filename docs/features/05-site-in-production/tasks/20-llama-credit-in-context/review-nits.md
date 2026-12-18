# Review nits (F05-T20)

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| zorzo-site `tests/build/site.test.mjs` | `ownText("/")` lists `t.footer.privacy` but not the new `t.footer.credit`, so the cross-language check doesn't cover the credit's lead-in (simplify, reuse). | Add `t.footer.credit.trim()` to the home page's `ownText`. | open |
| zorzo-site `src/components/HomePage.astro`, `src/i18n/*.json` | The credit sentence is assembled from an i18n fragment ending in "under the ", a fixed link, a fixed ". " and a fixed English span, so word order and the closing period live in the template (simplify, altitude). | A placeholder string (`"… under the {license}."`) with a small interpolation, or `creditPre`/`creditPost`, if a third locale or a reword needs it. | open |
| zorzo-site `src/components/HomePage.astro` | The new comment cites the task id "(F05-T20)", which churns as tasks come and go (simplify). | Keep the license clause reference and drop the task id. | open |
| zorzo-site `tests/build/site.test.mjs` | The order check slices the footer and counts `<p` between two ids, more machinery than "the credit is the paragraph right after the privacy one" (simplify). | List the footer's paragraph ids in order and assert `footCredit` follows `footPrivacy`. | open |
| zorzo-site `tests/build/helpers.mjs` | `textOf` turns every tag into a space, so a sentence with an inline link reads "License ." and the test strips `<a>`/`<span>` first (simplify, altitude). | An opt-in `textOf(html, { inline: [...] })` that joins inline tags without a space, done with all ~25 callers re-run. | open |
