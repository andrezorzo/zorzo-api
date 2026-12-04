# Plan for F03-T03: Trend across versions

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

`/dash/evals` gains a trend section between the results by layer and the failures: one small 2D chart per
gated metric, with an English and a Portuguese line over every stored `pre_release` run in creation order, the
target as a line, and each run's point marked as live (its version went live), blocked (the run failed) or
neither. A numbered list of the runs sits under the charts, and each chart's figures are in a screen-reader
table, so the page reads in full without JavaScript. No schema or harness change; it builds on F03-T01's page
and catalog.

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given four stored `pre_release` runs in creation order: run 1 linked to a `retired` version and
passed, run 2 of a candidate that failed (`passed` false), run 3 linked to the `active` version and passed, run
4 passed and unlinked; plus a `nightly` run and a run linked to a `rejected` version; each run storing a gated
metric (with a target) and a reported one (no target) in both languages, one run with no value for the gated
metric in Portuguese; when the visitor opens `/dash/evals`, then the trend shows one chart per gated metric
and none for the reported one; each chart's figures list every `pre_release` run (the `nightly` one excluded)
in creation order with its English and Portuguese value as stored (formatted by the catalog's unit, "not
measured" where no value), and the runs list names run 1 and run 3 as live, run 2 as blocked, run 4 as
neither. The rejected version's run counts by its own `passed` (blocked when false), never as live.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "the trend has a series per gated metric and
language with live and blocked runs marked".

### AC2

**Mark:** HTTP test

**Scenario:** Given the runs of AC1, when the visitor opens `/dash/evals`, then each trend chart is an inline
`svg` hidden from assistive technology, each has a table with the same figures in the HTML, the page loads no
script of its own for the trend, and it keeps the rules of every page (no inline style or script). Given one
stored run only, the chart shows its single point; given none, the trend section isn't rendered (the page
already says there are no results yet).

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "the trend reads without JavaScript" and "a
single run is a single point".

### AC3

**Mark:** human review

**Scenario:** Given a throwaway database seeded with several real stored runs (live, blocked and neither), the
reviewer opens `/dash/evals` at 390, 820 and 1536 px and in Portuguese at 390 px and finds the charts readable:
lines, target, markers and the runs list legible, the grid of charts reflowing (three across on desktop, two on
tablet, one on phone), no sideways scroll at 360 px. Screenshots and the manual script go in the task folder
(`manual-check.md`).

## Contract

### GET /dash/evals · altered

| Item | Before | After |
| --- | --- | --- |
| Success response | Current results, failures, flipped results, datasets | Also the trend across the stored `pre_release` runs, between the results and the failures |

No table, column or event changes.

## Contract verification

- `GET /dash/evals` 200 with the trend, its series, marks and figures: AC1.
- The trend without JavaScript, one point, no runs: AC2.

## Decisions

- **No library to choose:** LLD section 1, "Dashboard charts", already decided it (SVG written by the
  templates, geometry computed in the `pages` app; pygal, matplotlib, leather, Vega-Altair, Plotly and the
  browser libraries discarded). This task adds a line-series helper to `pages/charts.py` next to the columns
  and bars helpers.
- **A gated metric is one with a stored target:** a metric shows on the trend when any stored `pre_release`
  run holds a target for it (in either language); reported metrics (no target) never do. The values come
  from `eval_runs.metrics` as stored, never recomputed (F03-T01's rule); unknown gated names show with their
  stored name, after the catalog's.
- **Small multiples, not one chart:** one chart per gated metric, its title the catalog label, with two lines
  (English, Portuguese) and the latest stored target as a dashed line, since about a dozen metrics with two
  languages each would make one chart unreadable. Charts follow the catalog's order.
- **The y axis follows the unit:** a share runs from 0 to 100%; a count from 0 to `charts.nice_max` of the
  largest value or target (at least 1), so a zero-leak line sits on the floor; ms metrics aren't gated today
  and use the count axis if one becomes gated.
- **Every stored `pre_release` run, evenly spaced, in creation order** (ties by `id`), one point per run; no
  window, since the runs are few (one per release candidate). A run with no value for a metric in a language
  leaves a gap in that line, not a zero.
- **Marks:** live is a run that is the `eval_run_id` of an `active` or `retired` version (the same "went live"
  rule as F03-T02's previous run); blocked is a run with `passed` false; any other run is plain. Live is a
  filled point, blocked a hollow point in the fail colour with a cross, plain a hollow point; the runs list
  says it in words, so colour is never the only cue.
- **The runs list:** under the charts, one line per run, numbered in creation order (the numbers are the
  charts' x positions), with its date (UTC), corpus version, the first 12 hex of its models version and
  "live" / "blocked". Numbering is right here: the runs are a sequence.
- **Figures in the HTML:** each chart has a `table class="sr"` (as the activity charts do) with one row per
  run and the English and Portuguese values; the `svg` is `aria-hidden`. No tooltip script: the figures are
  already in the runs list and the tables.
- **Layout:** a grid of chart cards, three across from 1100 px, two from 720 px, one below; each chart's
  viewBox is fixed and scales with its card. Tokens and panels from `styles.css`; the en and pt lines use the
  existing series colours.
- **Page tests seed rows with SQL**, as F03-T01's and F03-T02's.
- **Every stored `pre_release` run is drawn, with no window (owner's decision, 2026-12-04):** a few dozen
  points a year; past about 50, a window becomes a value in LLD "9. Values and configuration".
- **The LLD text this plan adds ("Evals trend") (owner's decision, 2026-12-04):** approved as written.

## Files and interfaces

- `apps/dashboard/pages/charts.py`: `line_points(values: Sequence[float | None], top: float) ->
  list[LinePoint | None]` and `polyline_segments(points) -> list[str]` (the `points` attributes, split at
  gaps), with named viewBox constants.
- `apps/dashboard/pages/evals.py`: `_trend(runs) -> list[_TrendChart]` and the runs list (`_TrendRun`: number,
  date, corpus version, models, live, blocked); the context keys `trend` and `trend_runs`.
- `apps/dashboard/pages/templates/pages/evals.html` and a new `eval_trend.html` include.
- `apps/dashboard/pages/static/pages/styles.css`: the chart grid, lines, target, markers.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`: the new strings.
- `tests/dashboard/test_evals_page.py`.

## Existing tests that change

None.

## Data change

None.

## Updated documents

- `docs/lld.md`, header: date.
- `docs/lld.md`, "8. Client", "Dashboard pages", "Evals figures": the trend's rule (gated metric = stored
  target, every `pre_release` run in creation order, live and blocked marks, gaps for missing values, figures
  in the HTML) (planned, F03-T03).
