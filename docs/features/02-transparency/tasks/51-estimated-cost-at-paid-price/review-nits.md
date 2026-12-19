# Review nits: F02-T51

Findings from the review loop that were not applied. None of them changes behavior.

## simplify (2026-12-19)

- `pages/views.py`, `_estimate_note`: the note is assembled from lazy fragments. Translators get a nested
  `%(input)s per million input tokens` message inside another one, and the stage label is not
  translatable. The plan gives the wording to the implementer, and the Portuguese catalog renders
  correctly today.
- `activity.html`: the spend panel repeats `{% if budget.has_estimate %}` four times (legend, header, cell
  and note). Building the columns and legend as lists in the view would remove these branches. This is a
  template-only change with no visible effect.
- `pages/estimate.py`, `PaidPrices.span`: it returns `None` for an unpriced step, and three callers
  convert that to zero. The `None` stays, because a row needs "no estimate" (plan, Decisions).
- `tools/browser-check/seed.py`: it repeats the stage list and formula from `pages/estimate.py`. This is
  deliberate: the seed is an independent oracle.
- `tests/dashboard/test_browser_check_seed.py`: its `cost()` helper formats `US$` by hand instead of
  calling `fmt.cost`.
