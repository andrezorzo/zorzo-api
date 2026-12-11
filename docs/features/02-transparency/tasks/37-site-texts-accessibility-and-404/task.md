# 37: Site texts, accessibility and 404 markup

**Status:** in progress

**What to build:** On zorzo-site, a visitor with a screen reader hears no stray marks or empty focus stops, the
results tables say which commit and config each row ran on and in which time zone, small links are larger on a
phone, and the 404 pages stay out of search results. Each item comes from a review and is listed by its F02-T32
id and source (`review-nits.md` of that task):

- T32-54 (F02-T02, `src/styles/styles.css` `.doc h4::before`): screen readers stop reading the "> " before each
  FAQ question;
- T32-55 (F02-T14, `src/components/Results.astro`): the results tables tie each commit and config hash to its
  row or stage, instead of one flat provenance list (the published round lists 27 config hashes in one line);
- T32-59 (F02-T14, `Results.astro` and `src/i18n/*.json`): the run column's header says the date is UTC;
- T32-61 (F04-T04, `src/scripts/ui/ask.js` `toolSourceItem`): a tool source in an answer's sources stops being
  a focusable `<button>` with no action;
- T32-62 (F04-T04, `src/styles/styles.css` `.src-link`): the link under a source is larger at 390 px;
- T32-72 (F05-T02, `src/components/NotFound.astro` and `src/layouts/Base.astro`): the 404 pages carry `noindex`
  and no `og:url` or hreflang alternates.

Each fix changes what a visitor sees or hears, so none was a cleanup. Added after the breakdown, by task 32's
triage (owner's decision, 2026-12-11).

**Decisions owned:**
- The provenance layout: commit and config per row or per stage (owner's value).
- The `.src-link` size at 390 px (owner's value).

**Blocked by:** none (task 32 decided these items). T32-72 waited for F05-T02 Edge on Cloudflare, which owns
the 404 pages; its site code is merged, so the owner ruled the gate met (2026-12-11).

- [ ] **AC1** · The FAQ questions' accessible names, in English and Portuguese, don't start with the ">" mark, and the
  mark still shows; the answer panel's marks (its question, its example and suggestion buttons, the steps list's
  "› ") are not read either (e2e test).
- [ ] **AC2** · Each results table shows each commit and config hash beside its row or stage, as the owner chose,
  and no flat list of all of them remains (build test on the fixture rounds).
- [ ] **AC3** · The run column's header names UTC in English and Portuguese (build test).
- [ ] **AC4** · A tool source in an answer's sources is not a button and gets no keyboard focus, with the same
  look (e2e test of the tab order; screenshot).
- [ ] **AC5** · At 390 px `.src-link` renders at the owner's size (e2e test of the computed style).
- [ ] **AC6** · The English and Portuguese 404 pages carry `<meta name="robots" content="noindex">` and no
  `og:url` or hreflang alternates, and every other page keeps them (build test).
- [ ] **AC7** · Each item's `review-nits.md` row is marked fixed with this task's id.
