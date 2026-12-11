# Review nits (F04-T08)

Findings the reviews raised that were not applied. None changes behavior.

## Simplify

- `Example` keeps both `mark` and `mark_text`; the template could look the text up from `mark`.
  **Status (F02-T23):** fixed.
- The `.d-table` rules repeat most of `.e-table` (header, numbers column, group row, mobile cards); the tables
  could carry `.e-table` as a second class and keep only the column widths. The dim small-text rule repeats on
  four classes. Left as is so the approved screenshots still match.
  **Status (F02-T24):** sent to F02-T32: with `.e-table` as a second class the defenses tables take its cell padding (9 px against 8 px) and its row borders, which the blocks table doesn't draw.
  **Status (F02-T32):** dropped: a CSS dedupe whose only effect is a visual change to the approved screenshots
- The page has no server-side cache, only the edge `Cache-Control`, like the other dashboard pages.
  **Status (F02-T19):** obsolete: a simplify note the task kept on purpose; it asks for no fix.
- The tests write the seven layer names and sentences as literals, a second copy of `defense_catalog.py`;
  kept on purpose: they are the owner-approved public text, and the test is their contract.
  **Status (F02-T19):** obsolete: a simplify note the task kept on purpose; it asks for no fix.
- The example marks repeat the harness's rule for which outcomes count as not measured (`degraded`, `error`);
  a per-case verdict stored by the run, or one shared classifier, would keep `/dash/defenses` and the layer
  shares on `/dash/evals` from drifting.
  **Status (F02-T23):** obsolete: since F04-T14, `_mark` reads the run's stored `failed_to_measure` list, not the outcomes.
- `pages.defenses` imports `label` and `OUTCOMES` from `pages.views` and `current_run`/`hidden_cases` from
  `pages.evals`; a neutral `pages/labels.py` and a shared eval-data module would avoid page-to-page imports.
  **Status (F02-T23):** fixed.
- `hidden_cases` reads every dataset of the run while the page only needs `adversarial`; a dataset filter
  would save part of one query per cache miss.
  **Status (F02-T23):** fixed.
- Every page repeats `page_language` → `translation.override` → `render` → `public_page`; a
  `render_public` helper in `pages/http.py` would cut it.
  **Status (F02-T23):** fixed.
- zorzo-site: the defenses link builds `/dash/...?lang=` by hand next to the trace link's own; a `dashUrl(path)`
  helper would make the next dashboard link carry the language too. The e2e test repeats the whole block test
  per language instead of parametrizing only the link assertion.
  **Status (F02-T28):** fixed in zorzo-site #32

## Code review, round 1

- `pages/defenses.py` `examples`: `hidden_cases([run])` reads only the current run, while `/dash/evals` passes
  the current and the previous run, so a judgment stored only on the previous run hides a case there and not
  here. The plan fixes "the current run"; aligning both pages is the owner's call.
  **Status (F02-T18):** dropped: adversarial rows never carry `public_ok_expected`, so both pages get the same empty hidden set; the plan fixes "the current run".
- `pages/defenses.py` `_complement`: a stored share that isn't a number shows as is in the rate slot (and a
  stored target as "target ≤ <raw>"); show "not measured" instead.
  **Status (F02-T32):** accepted risk (residual-risk.md)
- `templates/pages/defenses.html`: block counts print as raw ints; other pages group digits per language with
  `format.count`.
  **Status (F02-T24):** sent to F02-T32.
  **Status (F02-T32):** accepted risk (residual-risk.md)
- `tests/dashboard/test_defenses_page.py`: the window-edge rows are seeded from `window_start(7)` at seed time
  while the page computes it at request time, so a run across 00:00 UTC can fail (same exposure as the
  activity tests); constants (`LAYER_ROWS`, `OTHER_QUESTION`, `OFFENSIVE`, `LANGS`) sit between tests and some
  scenario numbers are bare (`range(3)`, `timedelta(days=10)`, `timedelta(days=31)`, `rows[-3]`).
  **Status (F02-T20):** fixed in F02-T20 (the `away_from_midnight` fixture, the module's constants after the imports, the numbers named)
- zorzo-site `tests/e2e/guard.spec.ts`: the per-language cases accept either language in the block text
  (`/(layer|camada) L2/`), so a block message stuck in one language would still pass.
  **Status (F02-T18):** dropped: F05-T01's test "the page in each language draws the block in its language" checks the block is only in the page's language.

## Code review, round 2 (zorzo-site language switch)

- zorzo-site `assets/js/ui/ask.js` (pre-existing): on a language switch, `onLang` refills only the main example
  list; the answer panel's `.ans-examples` keeps the old language's questions (and its hint), and a click asks
  one of them. Refill it in `onLang` too.
  **Status (F02-T18):** obsolete: F05-T01 removed the in-place language switch (one language per page).
- zorzo-site `assets/js/ui/ask.js` (pre-existing): the panel's other notes (failure reasons, other-language
  note, reused, checking, suggestion prefix, new-conversation notice) stay in the old language after a switch;
  decide whether an open panel follows the language, and if so mark and rewrite each in `onLang`.
  **Status (F02-T18):** obsolete: F05-T01 removed the in-place language switch (one language per page).

## Code review, round 3 (zorzo-site block redraw)

- zorzo-site `assets/js/ui/ask.js` (pre-existing): the redraw reuses the contact labels `done.contact` sent in
  the question's language; only the fallback label follows the switch.
  **Status (F02-T18):** obsolete: F05-T01 removed the in-place language switch (one language per page).
- zorzo-site `tests/e2e/guard.spec.ts`: no case covers block → normal answer → switch, the path the
  `shownBlock?.nodes[0].isConnected` guard protects.
  **Status (F02-T18):** obsolete: F05-T01 removed the in-place language switch (one language per page).
- zorzo-site `assets/js/ui/ask.js`: each switch re-announces the whole block in the `aria-live` panel; updating
  the nodes in place would avoid it.
  **Status (F02-T18):** obsolete: F05-T01 removed the in-place language switch (one language per page).
- zorzo-site `assets/js/ui/ask.js`: the doc comment says the block is redrawn "like the trace link", which is
  rewritten in place, not redrawn.
  **Status (F02-T18):** obsolete: F05-T01 removed the in-place language switch (one language per page).
