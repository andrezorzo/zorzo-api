# Review nits — F05-T06

Nits from the review rounds of the code PR (simplify, code-review high, security), for a later cleanup task.

## zorzo-site

| File | Problem | Suggested fix |
| --- | --- | --- |
| `src/scripts/ui/reveal.js` | The `IntersectionObserver` stays alive after the last block has come in. | Keep a count of blocks left and call `disconnect()` at zero. **Status (F02-T28):** fixed in zorzo-site #TBD-site |
| `tests/e2e/home.spec.ts` | "every internal link lands on its section" does sixteen page loads in one test and needs `test.slow()`. | Split it per page and viewport. **Status (F02-T21):** fixed: one test per page and viewport; `test.slow()` dropped, in zorzo-site #<n>. |
| `tests/e2e/home.spec.ts` | The 15 s scroll wait follows `scroll-behavior: smooth`. | A test-only `scroll-behavior: auto` would shorten it, at the cost of not running the real scroll. **Status (F02-T21):** dropped: keeps the real scroll's coverage (owner, 2026-12-10). |
| `src/markdown/disclosure.mjs` | The section name comes from the file name by a regex of its own. | Let `allowlist.mjs` give the section name beside `modeOf`. **Status (F02-T28):** fixed in zorzo-site #TBD-site |
| `src/components/HomePage.astro` | A project's name, language and links live in `PROJECTS`, its line and details in `src/i18n/*.json`. | Keep each project's fields in one place. **Status (F02-T28):** kept: the AGENTS.md strings rule keeps the list where it is (owner, 2026-12-10) |
| `src/scripts/ui/disclose.js` | The three-way start value of `fade` is hard to read. | Read the first part's opacity whenever an animation is turned around, else 0 or 1. **Status (F02-T28):** fixed in zorzo-site #TBD-site |
