# Review nits: F03-T03

Nits from the reviews of this task, left for a later cleanup task (file, problem, suggested fix).

## simplify (2026-12-04)

- `apps/dashboard/pages/evals.py`, `_trend_query`: every `pre_release` run is read with its whole `metrics`
  JSON, of which the trend uses only the gated metrics' `value` and `target` per language. Suggested fix: slice
  `metrics->'languages'` in SQL, or revisit when the runs grow past the window LLD "Evals trend" foresees.
  **Status (F02-T23):** kept: the runs haven't grown past the window LLD "Evals trend" foresees.
- `apps/dashboard/pages/evals.py`, `evals_page`: the current run is read again inside the trend's runs, and
  `previous_run` is its own query. Suggested fix: pick the current run out of the trend's list by id.
  **Status (F02-T23):** fixed.
- `apps/dashboard/pages/charts.py`, `line_y`: the same value-to-y projection as `tick_y`, with a margin and a
  clamp. Suggested fix: one projection helper parametrised by height and offset.
  **Status (F02-T23):** sent to F02-T32: a shared projection changes chart geometry after rounding (about 20,000 of 20,864 sampled values differ).
  **Status (F02-T32):** dropped: a refactor whose only effect is chart geometry nobody asked to change
- `apps/dashboard/pages/evals.py` and `charts.py`: the trend's mark, cross, axis and number geometry is built in
  `evals.py`; a second line chart would copy it. Suggested fix: a generic `charts.line_chart(...)` once a second
  line chart exists.
  **Status (F02-T23):** kept: no second line chart exists.
- `apps/dashboard/pages/static/pages/styles.css`: the live and blocked states are styled in three parallel rule
  sets (`.e-mark`, `.e-dot`, `.e-run-mark`). Suggested fix: shared custom properties per state, if a state is
  added.
  **Status (F02-T24):** kept: no state was added: live and blocked only.
- `tests/dashboard/test_evals_page.py`: `trend_section` slices the raw section next to `section_text`, which
  returns visible text; the AC1 expected rows are written out by hand. Suggested fix: one raw-slice helper both
  use; zip the expected rows from the seed.
  **Status (F02-T20):** fixed in F02-T20

## code-review high, round 1 (2026-12-04)

- `apps/dashboard/pages/evals.py`, `_trend_chart`: one target line per chart, the latest stored target with
  English read first; if a run stored different en and pt targets, the pt line is drawn against the en one.
  Suggested fix: confirm targets are per metric in LLD "6.12 Eval run" (they come from one `config/evals.yaml`
  entry), or show both.
  **Status (F02-T23):** obsolete: `config/evals.yaml` holds one target per metric, applied to every language, so a run can't store two.
- `apps/dashboard/pages/charts.py`, module docstring: still says chart text is HTML outside the SVG; the gauge
  and the line chart write SVG `<text>`. Suggested fix: name the exceptions.
  **Status (F02-T23):** fixed.
- `apps/dashboard/pages/charts.py`, `LINE_NUMBER_Y = LINE_HEIGHT - 8`: a bare number. Suggested fix: a named
  offset constant, like `LINE_LABEL_GAP`.
  **Status (F02-T23):** fixed.
- `apps/dashboard/pages/evals.py`, context: one `trend` object (`_Trend` with `.runs`) and
  `line_points(values, top, xs)` instead of the plan's `trend`/`trend_runs` keys and `line_points(values, top)`
  (the plan gives them as a forecast). Suggested fix: none in code; a later task reads the code, not the plan.
  **Status (F02-T23):** kept: its suggestion is "none in code".
- `apps/dashboard/pages/charts.py`, `line_axis`: labels right-aligned at the left margin leave about 34 viewBox
  units; a wide ms label (`5,000 ms`) would overflow if an ms metric became gated. Suggested fix: widen the left
  margin per unit when one does.
  **Status (F02-T23):** kept: no ms metric is gated.

## code-review high, round 2 (2026-12-04)

- `apps/dashboard/pages/templates/pages/eval_trend.html`, legend: the "blocked" and "live, blocked" entries are
  CSS dots without the cross the chart draws on a blocked run's point. Suggested fix: small inline SVG glyphs for
  the legend marks.
  **Status (F02-T24):** sent to F02-T32.
  **Status (F02-T32):** fix in F02-T33
  **Status (F02-T33):** fixed.

## code-review high, round 3 (2026-12-04)

- `apps/dashboard/pages/templates/pages/evals.html`, no-results sentence: with no active version at all, "none
  of them is the live version's" is said while a retired version's run can carry the live mark. Suggested fix:
  a second wording when no version is active.
  **Status (F02-T24):** sent to F02-T32.
  **Status (F02-T32):** accepted risk (residual-risk.md)
- `tests/dashboard/test_evals_page.py`: no scene with stored runs but no gated metric (runs, no charts), where
  the sentence must stay hidden. Suggested fix: add it to the parametrized no-results test.
  **Status (F02-T20):** fixed in F02-T20
- `tests/dashboard/test_evals_page.py`, `test_the_legend_names_the_three_marks`: the Portuguese legend isn't
  asserted. Suggested fix: open the page with `lang=pt` too.
  **Status (F02-T20):** fixed in F02-T20
