# Review nits left for later

Findings the F02-T09 reviews rated as nits, left out of the PR on purpose: none of them changes behaviour
today. A later cleanup task picks them up.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `apps/dashboard/pages/sources.py` | The literal `"active"` corpus status is repeated here, in `data/models.py` constraints and in `rag_ingest/__main__.py`; a typo would silently list nothing. | One shared constant for the corpus version statuses. | fixed (F02-T24) |
| `apps/dashboard/pages/sources.py` | `NO_DATE = "—"` is public-named and duplicated as `NO_DATE` in the test. | Make it private (`_NO_DATE`), or import it in the test. | fixed (F02-T24) |
| `apps/dashboard/pages/templates/pages/base.html` | Each tab repeats `{% if active_tab == ... %}` twice (class and `aria-current`). | One `{% if %}` per tab emitting both attributes. | fixed (F02-T24) |
| `apps/dashboard/pages/templates/pages/base.html` | The Overview tab's active branch is never reached: no view sets `active_tab = "overview"` yet. | Set it when the overview page ships (F02-T06). | obsolete: `views.py` sets `active_tab = "overview"` since F02-T06, so the branch is reached (F02-T24) |
| `tests/dashboard/test_sources_page.py` | The module `client` fixture duplicates the trace test's `pages` fixture, and the file imports `PLAIN_STATIC_STORAGE` and `visible_text` from another test module. | Move both helpers and the fixture to `tests/dashboard/conftest.py` (F02-T06 plans that move). | fixed in F02-T20 |
| `tests/dashboard/test_sources_page.py` | The `PORTUGUESE`/`ENGLISH` expectations hold a literal "3" in the count text, while the rest derives it from `len(FIXTURE_SOURCES)`; no test covers the Portuguese singular ("1 fonte"). | Build the count text from the fixture size; add a one-source case. | fixed in F02-T20 |
| `apps/dashboard/pages/static/pages/styles.css` | `.catalog` repeats the `.found` table pattern (cells, cards below 720 px). | A shared selector list for the common rules. | fixed (F02-T24) |
| `apps/dashboard/pages/templates/pages/sources.html` | `<tr id="{{ doc_key }}">` can collide with another id on the page (a `doc_key` such as `h-sources` passes the pattern). The plan fixes the bare `#<doc_key>` target. | Owner call: a prefixed id would change the plan's contract. | Accepted risk, see `residual-risk.md`. (F02-T18) |
