# Review nits — F03-T01

Recorded for a later cleanup task; none blocks this task.

## simplify

- `tests/dashboard/test_evals_page.py`, `client` fixture and `open_evals`: a copy of `test_sources_page.py`'s
  `client` and `open_sources`. Suggested fix: a shared client factory and `open_page(client, path, url, lang)`
  in `tests/dashboard/conftest.py`.
  **Status (F02-T20):** fixed in F02-T20 (`dashboard_client` and `open_page` in `tests/dashboard/conftest.py`, used by the evals, sources, defenses and growing-table tests)
- `tests/dashboard/test_evals_page.py`, `seed_version` / `seed_run`: the same `corpus_versions` and
  `eval_runs` INSERTs as `tests/evals/test_harness.py` (`_version`, `_run`). Suggested fix: one seed helper in
  `tests/conftest.py`.
  **Status (F02-T20):** fixed in F02-T20 (`seed_version` and `seed_eval_run` in `tests/conftest.py`, used by `test_harness.py`)
- `tests/dashboard/test_evals_page.py`, `_Tables`: a third hand-rolled HTMLParser next to conftest's `_Text`
  and `test_sources_page.py`'s `_Rows`. Suggested fix: move to `tests/dashboard/conftest.py` when a second page
  needs table cells.
  **Status (F02-T20):** fixed in F02-T20 (`Tables` in `tests/dashboard/conftest.py`; `test_sources_page.py`'s `_Rows` reads row ids and links, not the same cells, so it stays)
- `tests/dashboard/test_evals_page.py`, the `lang` cases and the active-tab test: each seeds the same read-only
  scene in its own database. Suggested fix: one module-scoped seeded database for read-only tests.
  **Status (F02-T20):** fixed in F02-T20 (`current_db`, a module-scoped database seeded once)
- `tests/dashboard/test_evals_page.py`, seed helpers: one `psycopg.connect` per inserted row. Suggested fix:
  seed a scene over one connection.
  **Status (F02-T20):** fixed in F02-T20 (`connection` in `tests/conftest.py`: a seed takes a URL or an open connection, and each scene holds one)
- `apps/dashboard/pages/eval_catalog.py`, `at_most`: the target's direction is declared again in the dashboard,
  while the core decides it (`rag_core/evals/metrics.py`). Suggested fix: the harness stores the bound next to
  the target and the page reads it as stored (a harness change, outside this task).
  **Status (F02-T32):** accepted risk (residual-risk.md)
- `apps/dashboard/pages/templates/pages/evals.html`: `n = {{ n }}` isn't in the catalogs (a statistics symbol,
  same in both languages); the run line's `blocktranslate` passes one value with `with` and the other bare.
  **Status (F02-T24):** fixed.

## code-review high, round 1

- `apps/dashboard/pages/evals.py`, `previous_run`: it can pick the run of a candidate that never went live (a
  rejected candidate's failed run, a `local` run), so 02's flips and 05's comparisons could compare against a
  version visitors never used. The rule is plan-fixed: an owner's call before task 02 (option: only runs that
  were linked, `corpus_versions.eval_run_id`, or that passed).
  **Status (F02-T18):** dropped: fixed in F03-T02 (`previous_run` requires a pre-release run whose version went live).
- `apps/dashboard/pages/templates/pages/evals.html`: `n` and the dataset case counts print as raw ints while
  values use `format.count` (grouping, the language's separator). Suggested fix: format both with
  `format.count`.
  **Status (F02-T24):** sent to F02-T32.
  **Status (F02-T32):** accepted risk (residual-risk.md)
- `apps/dashboard/pages/evals.py`: the language columns follow jsonb key order (Postgres sorts keys by length,
  then bytes); `en`, `pt` come out right by chance. Suggested fix: an explicit order (the domain's, or `en`,
  `pt` first).
  **Status (F02-T23):** fixed.
- `apps/dashboard/pages/templates/pages/evals.html`: every row's link reads "definition"; a screen reader's
  link list has a dozen identical entries (WCAG 2.4.4). Suggested fix: visually hidden metric label in the
  link.
  **Status (F02-T24):** sent to F02-T32.
  **Status (F02-T32):** fix in F02-T33
  **Status (F02-T33):** fixed.
- `apps/dashboard/pages/static/pages/styles.css` and `evals.html`: a reported metric renders an empty verdict
  span with margins (uneven gap); on mobile the datasets cards show the case count with no label. Suggested
  fix: render the span only with a verdict; a `data-label` on the count cell.
  **Status (F02-T24):** sent to F02-T32.
  **Status (F02-T32):** fix in F02-T33
  **Status (F02-T33):** fixed.

## manual check

- `apps/dashboard/pages/static/pages/styles.css`: at 390 and 360 px a cell with a target and a verdict wraps
  "n = 28" across two lines. Suggested fix: `white-space: nowrap` on the `n` span.
  **Status (F02-T24):** sent to F02-T32.
  **Status (F02-T32):** fix in F02-T33
  **Status (F02-T33):** fixed.

## code-review high, round 2

- `apps/dashboard/pages/evals.py`, `previous_run`: `created_at__lt` skips an earlier run with the same
  `created_at` (two runs in one transaction). Plan-fixed rule: decide ties with the owner's call above, before
  task 02 (option: `created_at` equal and a lower `id` also counts), with a test.
  **Status (F02-T18):** dropped: fixed in F03-T02 (an equal `created_at` with a lower id counts as earlier).
- `apps/dashboard/pages/evals.py`, `_is_metric`: a group whose member is named `value`, `target`, `passed` or
  `n` reads as one metric. Suggested fix: require those fields to hold scalars.
  **Status (F02-T32):** accepted risk (residual-risk.md)
- `apps/dashboard/pages/evals.py`, `_flatten`: a top-level `group.name` key and a `group` member of the same
  name overwrite each other. Suggested fix: keep both on a collision.
  **Status (F02-T32):** accepted risk (residual-risk.md)
- `apps/dashboard/pages/evals.py`: a catalog metric with a target stored as a bare value (e.g. `null`) reads
  "reported", as if it had no target. Suggested fix: show it under "other" by its raw name, or mark it
  malformed.
  **Status (F02-T32):** accepted risk (residual-risk.md)
