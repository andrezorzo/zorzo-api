# Review nits (F02-T23)

Findings the task's reviews rated as nits, left out of the PR on purpose: none of them changes behavior. A later
cleanup task picks them up.

## Simplify (2026-12-10)

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `apps/dashboard/pages/defenses.py`, `false_blocks` | The third copy of the "metrics is a dict" guard (also in `eval_runs.failed_to_measure_list` and `evals._stored_languages`). | A `run_metrics(run)` helper in `eval_runs.py`. | fixed in zorzo-api #298 (F05-T17) |
| `apps/dashboard/pages/evals.py`, `_stored_languages` | It also sorts the languages, and `_trend_languages` throws that order away on every run. | Split the read from the ordering. | fixed in zorzo-api #298 (F05-T17) |
| `apps/dashboard/pages/eval_runs.py`, `failed_to_measure_list` and `unmeasured_cases` | Both parse the same stored metrics. | One parse that returns the list and the set. | fixed in zorzo-api #298 (F05-T17) |
| `apps/dashboard/pages/eval_runs.py`, `hidden_cases(dataset=...)` | A filter for one caller. | The caller tests `(ADVERSARIAL, id) in hidden`. | fixed in zorzo-api #298 (F05-T17) |
| `apps/dashboard/pages/http.py`, `render_public(context: Callable)` | Taking a callable forces `lambda: notice` in `views.trace_page`. | Activate the language with a context manager or middleware and pass a dict. | fixed in zorzo-api #298 (F05-T17) |
| `apps/dashboard/pages/charts.py`, `ActivityFrame` | String fields that only stringify ints. | Pass the ints and let the template render them. | kept: ints would render through Django's localization, and keeping today's output needs `\|unlocalize` at nine template spots: more code, not less. (F05-T17) |
| `apps/dashboard/data/snapshots.py`, `_iso` | The `assert utcoffset() == 0` is stripped under `python -O`. | Guarantee UTC at the writers, or drop the assert. | fixed in zorzo-api #298 (F05-T17) |
| `apps/dashboard/pages/eval_runs.py`, `current_run` | The defenses page's run read cost one more primary-key query than the old joined query. | `select_related("eval_run")` on the read path. | fixed in the review commit: `current_run` is the original joined read again, and the evals page's pick from the trend's runs is a separate function |
