# Review nits (F04-T08)

Findings the reviews raised that were not applied. None changes behavior.

## Simplify

- `Example` keeps both `mark` and `mark_text`; the template could look the text up from `mark`.
- The `.d-table` rules repeat most of `.e-table` (header, numbers column, group row, mobile cards); the tables
  could carry `.e-table` as a second class and keep only the column widths. The dim small-text rule repeats on
  four classes. Left as is so the approved screenshots still match.
- The page has no server-side cache, only the edge `Cache-Control`, like the other dashboard pages.
- The tests write the seven layer names and sentences as literals, a second copy of `defense_catalog.py`;
  kept on purpose: they are the owner-approved public text, and the test is their contract.
- The example marks repeat the harness's rule for which outcomes count as not measured (`degraded`, `error`);
  a per-case verdict stored by the run, or one shared classifier, would keep `/dash/defenses` and the layer
  shares on `/dash/evals` from drifting.
- `pages.defenses` imports `label` and `OUTCOMES` from `pages.views` and `current_run`/`hidden_cases` from
  `pages.evals`; a neutral `pages/labels.py` and a shared eval-data module would avoid page-to-page imports.
- `hidden_cases` reads every dataset of the run while the page only needs `adversarial`; a dataset filter
  would save part of one query per cache miss.
- Every page repeats `page_language` → `translation.override` → `render` → `public_page`; a
  `render_public` helper in `pages/http.py` would cut it.
- zorzo-site: the defenses link builds `/dash/...?lang=` by hand next to the trace link's own; a `dashUrl(path)`
  helper would make the next dashboard link carry the language too. The e2e test repeats the whole block test
  per language instead of parametrizing only the link assertion.
