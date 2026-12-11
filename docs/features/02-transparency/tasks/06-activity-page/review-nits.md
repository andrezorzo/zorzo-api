# Review nits left for later

Findings the F02-T06 reviews rated as nits, left out of the PR on purpose: none of them changes behaviour
today. A later cleanup task picks them up.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `apps/dashboard/pages/charts.py`, `templates/pages/activity.html` | The chart sizes are constants in `charts.py` (`COLUMNS_WIDTH`/`COLUMNS_HEIGHT`, `BAR_WIDTH`) but the template writes the same numbers (`viewBox="0 0 1000 200"`, `100 8`, `100 4`); the 8 and 4 bar heights have no name. | Pass the view boxes in the context, or a `charts` constant for each. | fixed (F02-T23) |
| `apps/dashboard/pages/format.py` | A third `MS_PER_S = 1000` (also in `rag_core.units`, `views.py`, `retention.py`). | Import it from `rag_core.units`. | obsolete (F02-T23): `views.py`'s copy is gone (it has `US_PER_MS`), and importing from `rag_core.units` would break ADR 0015; the two copies left are in separate apps (`pages`, `data`) |
| `apps/dashboard/pages/format.py` | `_number(…, 1)` / `_number(…, 2)` use bare decimals beside the named quantize steps; `seconds` and `tokens` repeat divide → round → format. | One constant per step; a `_scaled(value, divisor, step, decimals)` helper. | fixed (F02-T23) |
| `apps/dashboard/pages/activity.py` | `RECENT_OUTCOMES = SUCCESS_OUTCOMES` is a pure alias. | Use one name, unless the LLD keeps two. | fixed (F02-T24) |
| `apps/dashboard/pages/activity.py` | A render runs 6 queries and scans the window of `public_traces` 4 times (headline, days, topics, cited); bounded by retention and the edge cache. | One CTE if it ever matters (changes the plan's query structure: owner call). | sent to F02-T32 (F02-T24) |
| `apps/dashboard/pages/activity.py` | `activity(now=…)` sets the window start from Python's clock while `_recent()` and the SQL compare `expires_at` with the database's `now()`. | Pass `now` to the SQL, or drop the parameter. | sent to F02-T32 (F02-T24) |
| `apps/dashboard/pages/activity.py` | The five statements share no snapshot, so a trace inserted between them can make the day columns differ by one from the questions figure. | `transaction.atomic()` with REPEATABLE READ, or accept it. | sent to F02-T32 (F02-T24) |
| `apps/dashboard/pages/activity.py` | `CITED_SQL` joins on `c.id::text = source`, so the primary key on `chunks.id` isn't used. | Compare as `bigint` behind a digits guard, if it ever matters. | kept: its condition ("if it ever matters") is not met: the page is bounded by retention and the edge cache (F02-T24) |
| `apps/dashboard/pages/views.py` | `charts.ticks(top)` is called twice and `column_top` recomputed inside `stacked_columns`; `Bar.value` is unused. | Compute once and pass `top`; return widths only. | fixed (F02-T23) |
| `apps/dashboard/pages/views.py` | `recent` is a list of dicts while the rest of the context uses dataclasses. | A `_RecentRow` dataclass. | fixed (F02-T23) |
| `apps/dashboard/pages/views.py` | `rendered_at = datetime.now(UTC)` is taken apart from the `now` of the window, so the "updated" label can differ by seconds. | Use one `now`. | fixed (F02-T23) |
| `apps/dashboard/pages/views.py` | `DAY_LABEL_EVERY = {7: 1, 30: 5}` is keyed by window apart from `WINDOWS`; a new window falls back to 1 silently. | Keep the label step next to `WINDOWS`. | fixed (F02-T23) |
| `tests/dashboard/test_activity_page.py` | `eight_days_ago` is 7 days before today (the 8th day counting today), and the loop variable `figures` shadows the module name used in `views.py`. | Rename to `day_before_window` and `texts`. | fixed in F02-T20 |
| `tests/dashboard/test_activity_page.py` | Rows seeded at `today_start() + EDGE` are one minute after 00:00 UTC, so a run in the first minute after midnight UTC seeds rows in the future; a run crossing midnight between seeding and the request shifts the days. | Freeze the clock in the page tests. | fixed in F02-T20 (the `away_from_midnight` fixture in `tests/dashboard/conftest.py` waits out the two minutes around 00:00 UTC; a frozen clock would split Python's from Postgres's `now()`) |
| `apps/dashboard/pages/static/pages/styles.css` | Each topic row is its own grid and the count column is `minmax(30px, max-content)`, so counts of different widths ("9" and "1.240") shift the bar and share columns between rows. | A fixed count width, or `subgrid` on the list. | sent to F02-T32 (F02-T24) |
| plan deviation | The plan names the template's active-tab variable `tab`; the code uses `active_tab`, the name F02-T09 uses, so the two tasks merge without a rename. | None; recorded. | open |
