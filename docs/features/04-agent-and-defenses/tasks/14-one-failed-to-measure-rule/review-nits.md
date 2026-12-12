# Review nits (F04-T14)

Recorded during the task's reviews, for a later cleanup task; not fixed here.

## Simplify (2026-12-09)

| File | Problem | Suggested fix |
| --- | --- | --- |
| packages/core/src/rag_core/evals/runner.py `_run_case` | `ending is not None and end_to_end is not None` is redundant (`end_to_end` is only set where `ending` is bound); the deferred `(place, reasons, results)` tuple plus `rows.insert(place, row)` couples the row index to later appends | Build the row inline and `replace(row, guard_layer_ended=..., reason=...)` once the score is final, or key rows by layer and order them at the end **Status (F02-T25):** fixed. |
| runner.py `_guard_layer_ended` | Single-use one-line helper, then `_end_to_end_row` reads `score.guard_layer` back from the replaced `CaseScore` | Inline the expression and pass the layer to the row builder, or compute `guard_layer` in `CaseScore` itself **Status (F02-T25):** fixed. |
| runner.py `_Ending.traced` | Rename from `untraced` gives `reasons += [] if ending.traced else [...]`, which reads worse | `if not ending.traced: reasons.append(...)` **Status (F02-T25):** fixed. |
| runner.py `results` | One name holds the fault dict, then is rebuilt with the tools dict spread in | Keep `tool_results` and `fault_results`, merge once **Status (F02-T25):** fixed. |
| runner.py `failed_turns` (`outcome in FAILED_TO_MEASURE`) and the reason strings | The outcome set has a second reader, and each predicate condition is restated as a reason string by hand | A `turn_failed(outcome)` helper and the reason strings next to `failed_to_measure` in metrics.py **Status (F02-T25):** fixed: `turn_failed(outcome)` and the reason texts as named constants in `metrics.py`; the stored texts don't change. |
| apps/dashboard/pages/evals.py `unmeasured_cases` | Repeats `_run_header`'s "metrics is a dict, `failed_to_measure` is a list" guard; the single-item-list unpacking trick in the comprehension accepts an entry with no `/` | One `_failed_to_measure_list(run)` helper for both; `split("/", 1)` and drop entries without `/` **Status (F02-T23):** fixed. |
| apps/dashboard/pages/defenses.py `examples`/`_example`/`_mark` | Tri-state `bool \| None` threaded through three functions | Pass the `frozenset \| None` to `_example` and compute the bool there **Status (F02-T23):** fixed. |
| tests/dashboard/test_defenses_page.py | `example_marks` repeats the examples-table filter used twice above; the second expected-marks dict repeats the first with four changes; `seed_unmeasured` has no docstring | One `example_tables(html)` helper; build the second dict from a shared base **Status (F02-T20):** fixed in F02-T20 |
| tests/evals/test_harness.py | `_end_to_end_rows` overlaps `_end_to_end_scores`; the three new tests repeat the run/code/metrics preamble | Build `_end_to_end_scores` on `_end_to_end_rows`; a small `(run, metrics)` helper **Status (F02-T22):** fixed. |

## Code review high (2026-12-09)

| File | Problem | Suggested fix |
| --- | --- | --- |
| tests/evals/test_harness.py `Script.abstaining` | The comment says it takes adversarial case ids, but the AC3 test passes the golden case `pt-inicio`; the knob works for any case | Reword: "case ids whose answer abstains (an adversarial one is also routed to answer)" **Status (F02-T22):** fixed. |
| packages/core/src/rag_core/evals/runner.py `_run_case` | No test pins the stored row order (retrieval, end_to_end, generation) that `rows.insert(place, row)` keeps | Assert the order in one harness test, or key rows by layer and order them at the end **Status (F02-T25):** strengthened: `ROW_ORDER` in `runner.py`, and `_assert_rows_stored_in_order` in `test_harness.py` asserts the stored order, with a case that runs all three layers. |

## Security audit, focused (2026-12-09)

Nothing found. `/dash/defenses` only tests membership in the run's stored list, written by the eval runner; no list content is rendered, and the hidden-case rule is unchanged.
