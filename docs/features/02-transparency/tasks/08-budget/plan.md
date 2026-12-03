# Plan for F02-T08: Budget

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md) · Prototype:
[prototype](../../prototype/) (`index.html` panels `p-budget` and `p-spend`, `assets/app.js` `drawGauge` and
`drawSpend`, `screens/dash-*.jpg`)

The two budget panels of `/dash/` in the third column of F02-T06's grid: today's budget (a gauge of today's paid
spending against `DAILY_BUDGET_USD` with the `BUDGET_PAID_CUTOFF` mark, the cutoff and the average cost per
answer over the window) and the daily spending chart against the cap. Plus the page test proving that a trace's
cost equals what its request settled in `budget_daily`, on each settle path of spec "Testing decisions", seam 1.
The API and the schema don't change.

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given a limits file with a cap of US$ 0.10 and a cutoff of 0.8, and today's (UTC) `budget_daily`
row seeded with SQL at US$ 0.03 (below half the cap), US$ 0.07 (above half, below the cutoff) and US$ 0.12 with
`paid_disabled_at` and `degraded_at` set (above the cap), one case each, when the evaluator opens `/dash/`, then
the budget panel shows today's spending as given (US$ 0.03, US$ 0.07, US$ 0.12: never clamped to the cap), "of
US$ 0.1", the paid cutoff as 80% with its mark labelled 80% on the gauge, and the gauge is an inline `<svg>`
drawn on the server. Given no row for today (a row only for yesterday), then today shows US$ 0. Given the
gauge's geometry for 30%, 70% and 120% of the cap, then the filled arc ends at its share of the half circle,
past the top for 70%, at the far end for 120%, and the cutoff mark sits at 80%. Given a limits file whose cap is
missing, below 0, or whose cutoff is 0 or above 1, when the served dashboard starts (`rag_dashboard.wsgi`), then
it stops with an error naming the value; given a cap of 0, it starts (as the core accepts it).

**Planned test:** HTTP, `tests/dashboard/test_budget_page.py`, "the gauge shows today's spending against the
cap with the cutoff mark" (one case per spend) and "a day with no row spent nothing"; unit,
`tests/dashboard/test_charts.py` (new), "the gauge's arc fills its share, stops at the cap and marks the
cutoff"; integration, `tests/dashboard/test_budget_page.py`, "an invalid budget value stops the served
dashboard" (a subprocess importing `rag_dashboard.wsgi`, as `test_retention.py` runs its command).

### AC2

**Mark:** HTTP test

**Scenario:** Given `budget_daily` rows seeded with SQL on known UTC days inside the last `SPEND_DAYS`, a day
without a row among them, and a row the day before the first day, when `/dash/` is fetched, then the daily
spending panel holds, as text, each of the `SPEND_DAYS` UTC days (today the last) with its spending (US$ 0 for
the day without a row; the older row nowhere), the cap as "cap US$ 0.1", and the chart is an inline `<svg>` with
the cap line; with `?window=7` the days and figures are the same. Given `public_traces` seeded with known
`cost_usd` and outcomes, inside the 7-day window, inside only the 30-day window, past `expires_at`, and with
outcomes other than `answered` and `cached`, when `/dash/?window=7` and `/dash/?window=30` are fetched, then each
shows the average cost per answer of its own window by the rule of LLD "Dashboard pages", "Budget figures"
(rounded half up to six decimals); a window with no answer shows "—". Given no `budget_daily` row at all, then
the panel still renders its days at US$ 0 and the page answers 200.

**Planned test:** HTTP, `tests/dashboard/test_budget_page.py`, "the daily spending shows the recent UTC days
against the cap", "the average cost per answer follows the window" and "an empty budget renders both panels".

### AC3

**Mark:** HTTP test

**Scenario:** Given empty `budget_daily` and trace tables, and one question sent by the real `POST /api/v1/ask`
with the fake provider, scripted so the answer step's free entries fail and its paid entry
(`test/answer-paid`) is called, one case per settle path of LLD "6.2 Daily budget" that the spec lists (seam 1):

1. **A reply at its reported cost:** the paid stream replies with the answer and a reported `usage.cost`.
2. **A reply at usage × price:** the paid stream replies with text that isn't the answer contract (a gateway
   success the agent doesn't use, settled at its reported cost), so the answer is asked again with the contract
   as output schema and the paid entry replies (not streamed) with usage counts and no reported cost: two paid
   calls in one request.
3. **A reply at the estimate:** the paid stream replies with the answer and no reported cost (a stream's counts
   are never billed from).
4. **At the cap over the estimate:** the paid stream replies with a reported cost far above
   `MAX_COST_OVER_ESTIMATE` times the estimate.
5. **A refusal at 0:** the paid call is refused by the provider (a 400), so the answer step has no reply.

when the request ends, then the trace's `public_traces.cost_usd` equals today's `budget_daily.cost_usd` (both at
six decimals; the row exists, `requests` counts the paid reservations), its trace page `/dash/t/<id>` shows that
total cost, and `/dash/` shows it as today's spending. For 5, all three are US$ 0. With the fixture prices
(US$ 1 and US$ 4 per million tokens) every estimate is a whole number of millionths, so the equality is exact
(see the decision "Rounding below a millionth").

**Planned test:** HTTP, `tests/dashboard/test_trace_page.py`, "the trace's cost equals what its request settled
in budget_daily" (one case per path, ids `reported`, `usage_x_price`, `estimate`, `capped`, `refused`).

### AC4

**Mark:** human review

**Scenario:** The reviewer opens `/dash/` locally with seeded `budget_daily` rows and traces at 390, 820 and
1536 px and at 360 px, and compares the budget and daily spending panels with `prototype/screens/dash-*.jpg`:
they sit in their prototype cells and order at each width (third column from 1280 px; budget sixth and daily
spending ninth from 720 px; budget sixth and daily spending seventh below 720 px, per F02-T06's grid), with the
gauge's arc, amber gradient, cutoff mark and label, the two facts under it, the columns with the cap line, the
prototype's tokens and type, and no sideways scroll at 360 px. Accepted differences, from this plan's decisions:
costs in F02-T01's format (`US$ 0.1`, not `US$ 0,10`), the daily spending chart's single series (decision "Daily
spending series") and the cap's label in the panel head instead of on the line. The manual script and the
screenshots are in the task folder (`manual-check.md`, `screens/`).

## Contract

### GET /dash/ · changed

| Item | Before | After |
| --- | --- | --- |
| Success response | `200 text/html`: the activity page of the window | The same, also with the budget panel (today's paid spending against the cap, the paid cutoff, the average cost per answer of the window) and the daily spending panel (the last `SPEND_DAYS` UTC days against the cap) |

Authentication, parameters (`window`, `lang`), headers and errors don't change: the panels read only rows and
the rule values read at startup, so they add no failure of their own to a request.

No stream event, API route or table changes. `budget_daily` is read as the API writes it (LLD "4. Data").

## Contract verification

- `GET /dash/` 200 with the budget panel's figures and the gauge drawn on the server: AC1.
- `GET /dash/` 200 with the daily spending panel, not following `window`; the average cost per answer
  following `window` and falling back like the other windowed figures (F02-T06): AC2.
- The figures read from rows the real API wrote (not only seeded ones): AC3.
- The headers, CSP, no script and no inline style of `/dash/` are F02-T06's AC2, which keeps covering the page
  with the new panels in it.

## Decisions

- **No library, no new infrastructure.** The task reads the budget the gateway already controls (LLD "6.2 Daily
  budget", ADR 0016); it builds no client, retry, cache or spend control. Its charts reuse F02-T06's verdict
  (LLD "1. Code structure", libraries, "Dashboard charts": SVG written by the templates, geometry in
  `pages/charts.py`), so no library search is repeated.
- **Where the figures come from** (spec "Budget"): today's spending is the `cost_usd` of today's
  `budget_daily` row, today being the UTC date, as the gateway writes it; a day with no row spent 0 (the API
  inserts a row only with a reservation). The cap and cutoff are `DAILY_BUDGET_USD` and `BUDGET_PAID_CUTOFF`
  from `limits.yaml`, read with the dashboard's own reader (`rag_dashboard.limits.read_limits`), the way spec
  "Status" says the dashboard reads `limits.yaml` (never importing `core`, ADR 0015). The average cost per
  answer comes from the traces' `cost_usd` over the headline window's rows (LLD "Activity figures"), as the
  spec says.
- **The reader takes per-name bounds** matching the core's `Limits`: `daily_budget_usd` at or above 0 (the core
  accepts 0, so the dashboard must too) and `budget_paid_cutoff` above 0 and at most 1; the retention values
  keep "above zero and at least their floor". `test_limits.py` gains the check that the dashboard reads the same
  cap and cutoff as the core.
- **`LIMITS_FILE`'s default resolves at the repository root**: gunicorn serves the dashboard with `--chdir
  apps/dashboard` (`infra/Dockerfile`, `apps/dashboard/AGENTS.md`), so today's relative default
  `config/limits.yaml` would point at `apps/dashboard/config/limits.yaml`, which doesn't exist; only the
  retention command, run from the repository root, read it so far. The default becomes `BASE_DIR.parent.parent /
  "config" / "limits.yaml"` (the same file for the retention command); a `LIMITS_FILE` that is set is used as
  given. The settings comment "so the pages never depend on the file" goes.
- **Gauge** (prototype `drawGauge`): a half circle in a fixed `viewBox` (220 × 130) that keeps its aspect ratio,
  so its cutoff label can be SVG `<text>` without stretching (unlike F02-T06's columns, whose text is HTML).
  The filled arc covers `min(1, spent / cap)` of the half circle (with a cap of 0: empty when nothing was spent,
  full otherwise); the cutoff is a tick across the track at `BUDGET_PAID_CUTOFF` with its percent as label, and
  the track past it is tinted, as in the prototype. Geometry (`charts.gauge(fraction, cutoff) -> Gauge`, the arc
  paths and mark points, rounded like the other charts) in `pages/charts.py`; colors, gradient stops and the
  glow from the stylesheet by class (the CSP forbids the prototype's `style` filter), the gradient as a
  `<linearGradient>` with stop classes, as F02-T06's bar fill. The SVG is `aria-hidden`; the figures under it
  are HTML text ("today", the spending, "of" the cap).
- **No state label in the budget panel:** the prototype shows none, the spec doesn't ask for one, and the
  degraded mode is the status panel's (F02-T07). Where the arc stands against the cutoff mark shows the state.
- **Facts under the gauge:** "paid cutoff" with `BUDGET_PAID_CUTOFF` as a percent (`fmt.percent`, amber as in the
  prototype) and "average cost per answer" with the window's figure.
- **Daily spending chart** (prototype `drawSpend`): one column per UTC day of the last `SPEND_DAYS`, today the
  last, drawn by `charts.stacked_columns(rows, series, ceiling=cap)`, which F02-T06 made for this (the cap stays
  inside the chart), and the cap as a horizontal line at `charts.tick_y(cap, top)` with its own class. The y
  axis and day labels are HTML outside the SVG as in F02-T06; a day label every third day counted back from
  today (the prototype's `labelEvery: 3`), with a `days--14` grid class. Each column has an SVG `<title>` with
  the day and its spending, and a screen-reader table (`sr`) follows with the same figures (day, spending). The
  cap's value is the panel head's hint ("cap US$ 0.1"), not a label on the line, since text on the stretched
  SVG would distort and positioning HTML over it needs an inline style.
- **The axis tops out by F02-T06's rule** (`nice_max` of the busiest day or the cap, whichever is higher), so
  with every day under the cap the line is the top gridline; ticks at quarters in the cost format.
- **Neither the gauge nor the daily chart follows `window`**: AC2 and spec "Budget" name "recent days" apart from
  the windowed average, and F02-T06's owner decision lists what the window covers. The LLD "Window" bullet now
  names the average cost per answer too.
- **Formats:** every cost uses F02-T01's cost format (`fmt.cost`: "US$ 0" for zero, otherwise up to six
  decimals, trailing zeros dropped, the language's decimal mark), consumed as the task says: the cap shows as
  "US$ 0.1" where the prototype writes "US$ 0,10". The average is the mean of `cost_usd` (numeric, exact in
  Postgres) rounded half up to six decimals before formatting.
- **Empty states:** no `budget_daily` row today shows US$ 0 (a figure, not "nothing yet": nothing was spent);
  the daily chart with no row draws its days at 0 with the cap line; no answer in the window shows "—" for the
  average.
- **Code layout:** a new `pages/budget.py` (`SPEND_DAYS`, `budget(window, limits, now) -> Budget`), called by
  `views.activity_page` next to `activity(window)`, and the two panels as sections of `col-c` in
  `activity.html`, after the status and active chain sections F02-T07 adds (panel order from F02-T06's grid,
  whose CSS already holds `.p-budget` and `.p-spend`). The figures are read through the ORM (`BudgetDay`,
  `PublicTrace` with `Avg`), passing `now` so tests fix the day.
- **Tests:** AC1 and AC2 in a new `tests/dashboard/test_budget_page.py` (matched by the page-test command's
  `test_*_page.py`), with rows seeded by SQL (ADR 0015) and the limits file overridden per test with
  `override_settings` plus clearing the cached values; AC3 in `tests/dashboard/test_trace_page.py`, which already
  builds the real API with the fake provider (`make_api`). F02-T08 and F02-T07 both add sections to
  `activity.html`, `views.py`, the stylesheet and `django.po`; the one that merges second resolves them and
  recompiles the `.mo`, as F02-T06 and F02-T09 did.
- **Recent days of the daily spending chart** (owner's decision, 2026-12-02): 14 UTC days, fixed
  (`SPEND_DAYS`), today the last: the prototype's `SPEND_DAYS = 14`, the same span as the time-per-step chart;
  `budget_daily` is never deleted (LLD "6.11 Retention"), so every day has its row or none. Not windowed, since
  AC2 keeps "recent days" apart from the windowed average.
- **Daily spending series** (owner's decision, 2026-12-02): one series, the day's `budget_daily.cost_usd`, what
  was spent (spec "Budget"). The prototype's "answer" / "other steps" split would come from `trace_spans`, which
  is the traces' cost, not the spending (spec "Notes"), and loses days whose traces expired. Recorded as an
  accepted difference in AC4.
- **"Answer" in the average cost per answer** (owner's decision, 2026-12-02): traces with outcome `answered`
  or `cached` (GLOSSARY "Answer", "Cached answer"); free and cached ones count at their cost, often US$ 0.
- **When the pages read the cap** (owner's decision, 2026-12-02): once, when the served process starts, in
  `rag_dashboard/wsgi.py` after `get_wsgi_application()`, never in an `AppConfig.ready`, so `migrate`,
  `collectstatic` and `retention` never stop on a budget value and `test_an_invalid_limits_file_stops_the_run`
  keeps its `limits` failure row. An invalid value stops gunicorn, as an invalid file stops the API; the file is
  baked in the image (`COPY config config`), so it changes only with a deploy, which restarts the process.
- **Rounding below a millionth** (owner's decision, 2026-12-02): accepted as residual risk. Each settle writes
  the row by `_usd(actual - estimate)` after reserving `_usd(estimate)`, while the trace stores the request's
  float sum rounded once by Postgres, so with estimates or reported costs below a millionth (production prices
  aren't whole numbers per million tokens) the two can differ by up to US$ 0.000001 per paid call. No API
  change: the spec keeps F02 out of how the API accounts cost (spec "Notes"); fixing it is a later core task if
  the owner wants it. The fixture prices give whole millionths, so AC3 is exact. The risk is written during
  implementation in the task folder's `budget-rounding-residual-risk.md` and goes in the task PR.
- **The cap of past days** (owner's decision, 2026-12-02): `budget_daily` keeps no day's cap, so the daily chart
  draws every day against today's `DAILY_BUDGET_USD`; LLD "Budget figures" says so. Storing each day's cap
  would be a schema and API change the spec doesn't list.

## Files and interfaces

- `apps/dashboard/rag_dashboard/limits.py`: `read_limits` takes the bounds per name (`daily_budget_usd` ≥ 0,
  `budget_paid_cutoff` in (0, 1]; others above zero and at least their floor).
- `apps/dashboard/rag_dashboard/settings.py`: `LIMITS_FILE` default at the repository root; comment updated.
- `apps/dashboard/rag_dashboard/wsgi.py`: reads the budget values once after the application loads (decision
  "When the pages read the cap"), so an invalid value stops the served process.
- `apps/dashboard/pages/budget.py` (new): `SPEND_DAYS = 14`, `BUDGET_NAMES`; `budget_limits() -> BudgetLimits`
  (cap, cutoff; cached per process); `budget(window: int, limits: BudgetLimits, now: datetime | None = None) ->
  Budget`, a dataclass with `today: Decimal`, `cap`, `cutoff`, `days: list[SpendDay]` (`day`, `cost_usd`) and
  `per_answer: Decimal | None`.
- `apps/dashboard/pages/charts.py`: `gauge(fraction: float, cutoff: float) -> Gauge` (track, cutoff tint, filled
  arc paths, cutoff tick and label points).
- `apps/dashboard/pages/views.py`: `_activity_context` gains the budget panels' context (gauge, figures, columns,
  ticks, gridlines, cap line, day labels).
- `apps/dashboard/pages/templates/pages/activity.html`: the `p-budget` and `p-spend` sections in `col-c`.
- `apps/dashboard/pages/static/pages/styles.css`: gauge, facts, cap line, `days--14`, the gradient stops.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.{po,mo}`: the panels' strings ("Today's budget",
  "Daily spending", "today", "of", "paid cutoff", "average cost per answer", "cap", "spending").
- `tests/dashboard/test_budget_page.py` (new), `tests/dashboard/test_charts.py` (new), a case in
  `tests/dashboard/test_trace_page.py`, and a case in `tests/core/test_limits.py`.

## Existing tests that change

None in behaviour. `tests/core/test_limits.py` gains a case (the dashboard reads the same cap and cutoff as the
core); the retention tests keep passing because management commands never read the budget values (decision
"When the pages read the cap").

## Data change

None.

## Updated documents

- `docs/lld.md`, "8. Client", "Dashboard pages": the `/dash/` row lists the budget panels apart from the status
  (the status loses "budget used today"); the "Window" bullet names the average cost per answer; new bullets
  "Budget figures" (sources, today, gauge, daily chart, average cost per answer, the cap of past days) and
  "Rule values of the pages" (the reader, read once at start, management commands excluded). As the owner decided on
  2026-12-02.
- `docs/lld.md`, "9. Values and configuration": the `SPEND_DAYS` row (14 days); the `LIMITS_FILE`
  row says the served pages read the cap and cutoff and that the dashboard resolves the default at the
  repository root.
- `docs/hld.md`: no change; "6.5 Dashboard data" already lists the budget among the pages' data and
  "Observability" already names cost per answer and budget used.
- `task.md`: Status "in progress".
