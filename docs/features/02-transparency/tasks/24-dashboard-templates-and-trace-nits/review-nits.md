# Review nits (F02-T24)

Findings the F02-T24 reviews rated as nits, left out of the PR on purpose: none of them changes behaviour
today. A later cleanup task picks them up.

## simplify

| File | Problem | Suggested fix |
| --- | --- | --- |
| `apps/dashboard/pages/views.py`, `_trace_context` | The AC4 skip (`if step != TOOL_STEP`) undoes the recorder's `tool` entry in `cut`, so every other reader of `cut` has to repeat the skip. The LLD and AC4 fixed this behaviour. | In a later task: one source of truth for the cut tool calls. **Status (F05-T17):** kept: the item says the LLD and AC4 fixed the behavior. |
| `apps/dashboard/pages/views.py`, `_cited` | Walked twice per claim: once for the `cited` set in `_sources`, once in `_citation_numbers`. | Compute each claim's cited keys once. **Status (F05-T17):** fixed in zorzo-api #298 |
| `apps/dashboard/pages/views.py`, `_Row.started` | A plain property, so the translation runs twice per row (once from the template, once from `tip_lines`). | `functools.cached_property`. **Status (F05-T17):** fixed in zorzo-api #298 |
| `apps/dashboard/pages/trace_tools.py`, `tool_passages` | Its `marks` argument is always `chunk_marks(events)`. | Compute the marks inside and return them with the passages. **Status (F05-T17):** fixed in zorzo-api #298 |
| `apps/dashboard/pages/static/pages/styles.css` | `.found, .catalog` repeats in several selector lists. | A shared class that both tables carry. **Status (F05-T17):** fixed in zorzo-api #298 |
| `apps/dashboard/pages/sources.py` `_NO_DATE`; `apps/dashboard/pages/templates/pages/trace.html` `default_if_none:"—"` on similarity and score | Both duplicate `views.NO_VALUE`. | One constant in `pages.format`. **Status (F05-T17):** fixed in zorzo-api #298 |
| `apps/dashboard/pages/trace_tools.py`, `MARK_SEPARATOR` | Duplicates `views.SEPARATOR` (pre-existing). | One shared separator. **Status (F05-T17):** fixed in zorzo-api #298 |
| `apps/dashboard/pages/views.py`, `_citation_numbers` | Mirrors the site's numbering (zorzo-site `showClaims`) with no shared contract test. | A contract test that both repos run on one shared fixture. **Status (F05-T17):** dropped (owner, 2026-12-17): a cross-repo contract test needs a shared fixture and an export from the site's `ask.js`: a task's size, and a new test both repositories run |
| `apps/dashboard/pages/templates/pages/base.html` | Four near-identical tab `{% if %}` blocks. | A loop over a list of tabs. **Status (F05-T17):** kept: a loop needs each tab's translated name and URL in every page's context, more code than the four blocks, and its whitespace between the inline tabs must match. |
