# Review nits left for later

Findings the F02-T08 reviews rated as nits, left out of the PR on purpose: none of them changes what a visitor
sees today. A later cleanup task picks them up.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `apps/dashboard/pages/views.py` | `activity_page` lets `figures.activity()` and `spending.budget()` each read `datetime.now(UTC)`, so a render across 00:00 UTC can show the window and the budget on different days. | Read `now` once in the view and pass it to both (both accept `now`). | open |
| `tests/dashboard/test_budget_page.py`, `tests/dashboard/test_trace_page.py` | The budget tests seed "today" with SQL `now()` and render with the server's clock, so a run across 00:00 UTC can fail (rows shift one day). | Pass a fixed `now` to the page, or derive the expected day from the same clock. | fixed in F02-T20 (the `away_from_midnight` fixture, used by the budget tests and the trace page's budget tests) |
| `apps/dashboard/pages/charts.py` | With the cutoff near 0 or 1 the gauge's cutoff label sits at x −4…224, outside the 220-wide viewBox; only `overflow: visible` shows it, and at 360 px it can touch the panel edge. | Clamp the label's x or switch `text-anchor` near the ends, or widen the viewBox margin. | open |
| `apps/dashboard/pages/views.py` | The spending chart reuses `_ChartDay` with `counts=[]`; `by_series` zips with `strict=True`, so a template that reads `day.by_series` in the spending loop would 500. | Its own small row type, or `by_series` guarded when there are no counts. | open |
| `apps/dashboard/pages/views.py` | With a tiny axis top the cost ticks repeat after rounding to six decimals; with a cap of 0 and no spending the axis runs to US$ 1 with the cap line at the bottom. | Tick precision from `top`; a sensible top for cap 0 with no spending. | open |
| `tests/dashboard/test_trace_page.py` | AC3 table: `refused` scripts two `bad_request` replies but expects one paid call; `capped` and `estimate` are checked only as `0 < spent < 1`. | One reply for `refused`; assert `capped` equals `MAX_COST_OVER_ESTIMATE` × the estimate path's spend. | fixed in F02-T20 (`refused` scripts one reply; a new test asks the estimate path, then the capped one, and compares them) |
| `apps/dashboard/rag_dashboard/limits.py`, `tests/dashboard/test_trace_page.py` | PEP 8 house rule: `ABOVE_ZERO`/`BOUNDS` come after the `Bounds` class; the AC3 constants (`REPORTED_COST`, `SETTLE_PATHS`…) sit at the end of the test module. | Move the test constants up; `Bounds` in a small module so `BOUNDS` follows the imports. | open |
| `tests/dashboard/test_activity_page.py`, `apps/dashboard/pages/templates/pages/activity.html` | The spending columns use `spend-day` instead of `col-day` because T06's test counts `col-day` across the whole page (simplify finding, out of the plan's scope). | Scope T06's count to its panel and share one column partial/class. | open |
