# Plan for F02-T51: The dashboard shows what the answers would cost at the paid price

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

Every cost figure of the dashboard reads US$ 0 while the free entries answer. This task adds, beside each real
figure, an estimate: the stored span tokens priced at the paid entry of the stage each step calls, read from the
dashboard's models file (`config/models.yaml` today: OpenRouter's `openai/gpt-oss-120b`, US$ 0.10 per million
input tokens and US$ 0.50 per million output tokens, the same in `route`, `answer` and `judge`):

`span estimate = tokens_in × input_per_mtok / 10⁶ + tokens_out × output_per_mtok / 10⁶`

It is computed only in the dashboard (ADR 0015: its own reader, no `core` import), from columns that already
exist (`trace_spans.step`, `tokens_in`, `tokens_out`, `model`); no API code, table or route changes. It shows on
the trace's header and each model row of its timeline, and on the overview's average cost per answer and daily
spending (table, tooltip and chart). The gauge, `budget_daily` and everything the API runs stay the real
spending.

Size: not a small task (it changes LLD rules: section 8 "Dashboard pages", 6.2, section 3 "Models config"), so
it has this `plan.md`.

## Criteria

### AC1

**Mark:** unit test, plus HTTP test

**Scenario:** Given a dashboard models file whose `route`, `answer` and `judge` chains each end in a paid
entry with a price, when a span's estimate is computed, then it is its tokens at the paid price of its step's
stage:

| Step (tokens in / out) | Stage price (in / out per Mtok) | Estimate |
| --- | --- | --- |
| `route` 1,000 / 200 | `route` 0.10 / 0.50 | 0.0002 |
| `tools`, `assess`, `reformulate` 1,000 / 200 | `route` 0.10 / 0.50 | 0.0002 |
| `answer`, `repair` 2,000 / 500 | `answer` 1 / 4 | 0.004 |
| `verify` 1,500 / 100 | `judge` 2 / 8 | 0.0038 |
| `route` null / null | `route` | 0 |
| `tool` (a tool span), any step with no model | — | none |
| a step the dashboard's map doesn't know, with a model | — | none |

Given two `route` spans of 5 / 0 tokens at 0.10, then each row shows US$ 0.000001 and the trace's estimate is
US$ 0.000001 (the exact sum, rounded half up once). Given a file in which any of the three stages has no paid
entry (`models.local.yaml`; `models.test.yaml`, paid only in `answer`), or an unreadable file, then the
estimate is unavailable. Given every step name of the core's stream (`rag_core.events.StageName`) plus `tool`,
then each is either mapped to a stage or listed as having no model call.

Given a question answered by the real `POST /api/v1/ask` with the fake provider on free entries only (an
answer; a cached answer), and the dashboard reading a models file with paid prices that differ per stage, when
`/dash/t/<id>` is opened, then the header shows "Total cost US$ 0" and "Estimated cost" with the sum of its
stored model spans' estimates; each model row shows its real cost (US$ 0) and its own estimate, marked "est.";
a line under the timeline names the prices and says the estimate is not money spent; with `?lang=pt` the header
reads "Custo total US$ 0" and "Custo estimado US$ …" in the Portuguese number format. The cached answer's
estimate covers its own `route` call only. Given the dashboard reading `models.test.yaml`, then "Estimated cost
—" shows, with the line saying the models file has no paid price for every stage, and no row has an "est."
figure.

**Planned test:** unit, `tests/dashboard/test_estimated_cost.py`, "a span's estimate is its tokens at its
stage's paid price" (parametrized on the table), "the trace's estimate is rounded once", "the estimate is
unavailable without a paid price for every priced stage", "every step of the core is priced or has no model
call" (imports `rag_core.events.StageName`; tests may import core, as `test_trace_page.py` does); HTTP, same
file, "a trace answered by free entries shows its estimate at the paid price beside a real cost of zero" (an
answer and a cached answer, en and pt; the helpers `ask`, `stored`, `an_answer`, `a_cached_answer` and
`open_trace` imported from `tests/dashboard/test_trace_page.py`; `override_settings(MODELS_FILE=<tmp file>)`)
and "a trace shows no estimate when a stage has no paid price".

### AC2

**Mark:** HTTP test

**Scenario:** Given a limits file with a cap of US$ 0.10 and a cutoff of 0.8, today's `budget_daily` at
US$ 0.03, and seeded traces with spans of known tokens (answered, cached, abstained, and answered but hidden
and removed, today; answered 3, 10 and 20 days back; an expired answered trace today), at the prices of
`config/models.yaml`, the tokens chosen so that today's estimate is above the cap while the real spending is
below the cutoff, when `/dash/` is opened with `window=7` and `window=30`, in English and in Portuguese, then:

- the budget panel shows "average cost per answer" with the real figure, as today, and "estimated cost per
  answer" ("custo estimado por resposta") with the mean estimate of the window's `answered` and `cached` traces
  (hidden and removed included, the expired and the abstained ones not), rounded half up to six decimals;
- the daily spending's table has, per UTC day of the last 14, its spending and its estimate in an "estimated"
  ("estimado") column: the day's traces of every outcome, hidden and removed included, not expired (the 20 days
  back trace is outside the 14 days); the chart draws an outlined estimate column on each day whose estimate is
  above 0, none on the others, and its legend names "estimated";
- the gauge reads "today US$ 0.03 of US$ 0.1", its arc filled to the real share (the same end as
  `test_budget_page.py`'s `FILL_END["0.03"]`) and its cutoff mark where the cutoff is, although the estimate
  passed both the cutoff and the cap.

Given the dashboard reading `models.local.yaml`, then "estimated cost per answer —" shows with the line saying
the models file has no paid price for every stage, the daily spending table has no "estimated" column and the
chart draws no outline.

**Planned test:** HTTP, `tests/dashboard/test_budget_page.py`, "the overview shows the estimated cost beside
the real one and the gauge stays the real spending" (parametrized en/pt; rows seeded by SQL, `MODELS_FILE`
overridden to `config/models.yaml`) and "the overview shows no estimate when a stage has no paid price".

## Contract

The contract does not change: no route, stream event or table is created, changed or removed, and the models
file's schema stays the core's (`price` already exists on paid entries). The dashboard's reader of that file
now also takes a paid entry's `price` (LLD section 8 "Active chain").

## Contract verification

Nothing to verify in the contract. The reader's new field is proven by AC1 (its unit tests) and by
`test_models_file.py` (below).

## Decisions

- **Priced at the paid entry of the step's stage.** Each step maps to the models stage its calls use (`route`,
  `tools`, `assess`, `reformulate` → `route`; `answer`, `repair` → `answer`; `verify` → `judge`; LLD section 3
  "Models config", whose sentence this plan completes). The dashboard keeps that map in its own catalog
  (`pages/estimate.py`, ADR 0015), with the steps that make no model call (`guard`, `cache`, `retrieve`,
  `rerank`, `finish`, `tool`); a test holds the map to the core's `StageName`, so a new step fails the build
  until it is classified. A span with a model whose step the map lacks (only possible before that test runs)
  adds nothing and shows no estimate.
- **Price now, not stored with the trace (owner's decision, 2026-12-19).** The price is the dashboard's models
  file as it reads it at render: a past trace is priced at today's price, and a price change re-prices every
  estimate within `DASH_CACHE_TTL`. Why: no migration and no API change; the trace page, the average and the
  daily chart share one price ("one number with a plain meaning"); the line under each estimate names the price
  used. Set aside: storing the price with each trace (a new column, high risk tier, or a payload field the API
  writes), which would also mix prices in the chart and the average. The estimate isn't gated on the file's
  SHA-256 matching `gateway_states.models_sha256` (unlike the active chain): it states an assumption ("at this
  price"), not what ran.
- **All or nothing (owner's decision, 2026-12-19).** The estimate is available only when `route`, `answer` and
  `judge` each have a paid entry with a price (always true in production; the core forbids a paid `rerank`, and
  rerank makes no token call). Otherwise, or with the file unreadable, every estimate shows "—" with one line
  ("No estimate: the models file has no paid price for every stage."): no price is borrowed from another stage,
  and no stage silently counts 0, so a shown estimate always covers every model call stored. Set aside: a stage
  without a paid entry counting 0 (understates silently), borrowing another stage's price (invents a price),
  availability per trace (totals inconsistent).
- **Outlined column on the chart (owner's decision, 2026-12-19).** The daily spending draws the estimate as an
  outlined column per day on the chart's one scale, its axis top covering the estimate, though the real columns
  may then look small: the honest picture beside the cap. Set aside: the estimate only in the table and the
  tooltip, which misses the task's "daily spending chart".
- **The reader is strict on a paid entry's price.** `models_file.py` takes `price` only from a paid entry
  (`input_per_mtok`, `output_per_mtok`: each an int or float, not a bool, finite, at or above 0, read as
  `Decimal(repr(value))`); a paid entry without such a price raises `ModelsFileError`, as a malformed `paid`
  does today, so the active chain shows "unavailable" too. The core refuses that file, so the API wouldn't run
  on it either. A free entry's `price` (allowed by the core for `sort`) is not read.
- **One read per page.** `/dash/` prices from the stages `status()` already read (the estimate is unavailable
  when the chain is "unavailable"), with no second read and no second error line. `/dash/t/<id>` reads the file
  once through `read_chains` (stat-cached) and, when unreadable, logs `models_file_unreadable` at `error` as the
  status does; the page still renders.
- **What is priced:** stored spans with a model, their stored tokens (null counts 0). Calls with no stored span
  count nothing: a cut step, a paid call that settled without a reply (the spec's known difference). Steps and
  tool spans without a model add nothing. A cached answer's trace prices only its own `route` call, not the
  answer it reused (task 52 explains the reuse on that page).
- **Arithmetic** in `Decimal`; a row's estimate, the trace's total, the per-answer mean and each day's figure
  are each rounded half up to six decimals (`fmt.COST_STEP`) once, from the exact value, and shown with
  `fmt.cost` (zero as "US$ 0"). A trace's rows may differ from its total by the rounding; accepted.
- **Trace page.** The header's `dl.facts` gets "Estimated cost" right after "Total cost". Each model row's cost
  cell adds its estimate on a second line, "est. US$ …" (rows without a model: unchanged, no estimate line). A
  line under the timeline gives the prices ("US$ 0.1 per million input tokens, US$ 0.5 per million output
  tokens" when all three stages share one price; otherwise one pair per stage in `route`, `answer`, `judge`
  order), says the estimate assumes no free model answered, uses the models file's price now, and is not money
  spent. The timeline's tooltip templates don't change.
- **Overview.** `budget-facts` gets "estimated cost per answer" after "average cost per answer", over the same
  rows (the window's `answered` and `cached` traces, hidden and removed included, not expired): the sum of
  their estimates over their count, "—" with none. Each day's estimate is the traces created that UTC day
  (`created_at`), every outcome, hidden and removed included, not past `expires_at`. The daily spending's
  screen-reader table gets an "estimated" column, which the tooltip then reads (it reads the row). The chart
  draws, per day with an estimate above 0, an outlined unfilled rect (class `est`, not `seg`, after the day's
  `seg`) from the baseline to the estimate; the axis top covers the highest real column, the highest estimate
  and the cap. A legend names "spending" and "estimated", and the panel's line gives the price, as on the
  trace. With the estimate unavailable, the table, chart and tooltip are exactly today's, plus the "No
  estimate" line.
- **Two days that don't match:** `budget_daily` days by reservation time, the estimate by trace write time, so
  a request across 00:00 UTC lands on different days; accepted. The estimate needs traces to outlive
  `SPEND_DAYS` (`RETENTION_PUBLIC_TRACES` is 30 days against 14).
- **Never spending.** No code outside `apps/dashboard` (and `tools/browser-check`) changes; the dashboard never
  writes `budget_daily`; the gauge, the cutoff mark, the cap line and `Budget.fraction` keep reading
  `budget_daily`.
- **Labels** (en / pt; tests assert them): "Estimated cost" / "Custo estimado"; "estimated cost per answer" /
  "custo estimado por resposta"; "estimated" / "estimado"; "est. %(cost)s" / "est. %(cost)s". The explanatory
  lines' wording is the implementer's, with the content above.
- **Browser check.** `tools/browser-check/seed.py` writes, per spend day, the oracle's `estimated` (from its
  seeded spans' tokens and the paid prices of the models file it was given; null when unavailable);
  `values.mjs` V3 expects the tip's second figure to equal it, or one figure when null. With the default
  `models.local.yaml` the check runs as today.
- **Visual check.** The agent runs the browser check once and captures the trace header and timeline, the
  budget panel and the daily spending at 390, 820 and 1536 px, en and pt, with `config/models.yaml`, into this
  folder's `manual-check.md` and `screens/`; the owner's visual verdict comes before the merge (the spec's
  visual-layer rule).
- **The dashboard posts (owner's decision, 2026-12-19).** The corpus posts `dashboard-overview-status` and
  `dashboard-trace-and-sources` (en/pt) and their figures don't mention the estimate after this task; their
  update is task 53, not this one (post text is reviewed by the owner and needs a corpus version and an eval
  run).
- **Glossary (owner's decision, 2026-12-19):** "Estimated cost" joins `GLOSSARY.md`, "Operation", in the plan
  commit.
- **Library verdict:** the task builds no infrastructure (a formula over stored columns and a reader field).
- **Review loop and merge tier:** `simplify`, `code-review` high, then `security-review` (the diff changes a
  configuration reader and puts config values into HTML, escaped numbers only). Code, tests and tools are the
  medium tier: the owner authorizes the PR.
- **Implementer's decisions:** the CSS of the "est." line, the outline and the legend (classes only, CSP; no
  sideways scroll at 360 px); the SQL's shape (raw or ORM; it groups tokens per step before pricing); module
  and helper names; the explanatory lines' wording.

## Edge, failure and partial cases

| Case | Result |
| --- | --- |
| Free entries only | real US$ 0, estimate the tokens at the paid prices |
| A call on the paid entry | real = reported cost; estimate = tokens × the ceiling price (they may differ) |
| Blocked, degraded, guard-only trace (no model span) | estimate US$ 0 |
| Span with model and null tokens | counts 0 |
| Tool span, step without model, cut step | no estimate, adds nothing |
| Unknown step with a model | no estimate on its row, adds nothing (the map's test prevents it) |
| Cached answer | its own `route` call only |
| Hidden (`public_ok` false) trace | costs and estimate shown, as the cost is today |
| Removed trace | page 410 as today; still counted in the daily estimate and the average, like its real figures |
| Expired trace | not counted anywhere |
| Window with no answer | "estimated cost per answer —" |
| Day with no trace | estimate US$ 0, no outline |
| Estimate above the cap | the axis grows to it; gauge, cap line and cutoff mark unchanged |
| A stage of `route`, `answer`, `judge` without a paid entry | estimate unavailable everywhere ("—" plus the line) |
| A paid entry with a malformed price | the file is unreadable: the chain "unavailable" and no estimate |
| File unreadable | no estimate; `/dash/t/` logs `models_file_unreadable` at `error` |
| File differs from the API's (`models_sha256`) | estimate still shown at the dashboard file's price |
| Price changed | every estimate re-priced within `DASH_CACHE_TTL` |
| Paid prices differ per stage | each span at its own stage's price; the line lists one pair per stage |
| Price 0 | estimate 0 |

## Files and interfaces

- `apps/dashboard/rag_dashboard/models_file.py`: `Price(input_per_mtok: Decimal, output_per_mtok: Decimal)`;
  `Entry(provider, model, paid, price: Price | None = None)` (set on paid entries only; the default keeps
  `seed.py`'s use); `_entry` validates a paid entry's price; the docstring.
- `apps/dashboard/pages/estimate.py` (new): `STEP_STAGES`, `NO_MODEL_STEPS`, `PRICED_STAGES = ("route",
  "answer", "judge")`; `PaidPrices` (per stage; `span(step, tokens_in, tokens_out) -> Decimal | None`; the
  prices for the line); `paid_prices(stages: list[StageChain]) -> PaidPrices | None`;
  `read_paid_prices(path) -> PaidPrices | None` (logs on `ModelsFileError`).
- `apps/dashboard/pages/budget.py`: `Budget` gains the estimated per-answer mean and per-day estimates (None
  when unavailable); `budget(window, limits, prices, now)`; the two token-per-step queries.
- `apps/dashboard/pages/views.py`: `_Row.estimate`; `_timeline` and `_row` take the prices; `_trace_context`
  adds the estimated total and the price line; `activity_page` derives the prices from `status().stages`;
  `_budget_context` adds the estimated figure, the table column, the `est` columns and the legend.
- `apps/dashboard/pages/charts.py`: only if needed, a helper for the outline columns (reusing `stacked_columns`
  with one series is enough).
- `apps/dashboard/pages/templates/pages/trace.html`, `activity.html`; `pages/static/pages/styles.css`.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo` (recompiled).
- `tools/browser-check/seed.py`, `tools/browser-check/values.mjs` (V3).
- `tests/dashboard/test_estimated_cost.py` (new), `tests/dashboard/test_budget_page.py`,
  `tests/dashboard/test_models_file.py`.
- `docs/lld.md`, `GLOSSARY.md` (plan commit).

## Existing tests that change

- `tests/dashboard/test_models_file.py`: "the reader takes only the chains in the file's order" expects the paid
  entry with `Price(Decimal("0.15"), Decimal("0.6"))`; "the reader refuses a malformed file" gains a paid entry
  without a price, a price that isn't a mapping, a missing key, a bool, a negative, a non-finite and a string
  value.
- `tests/dashboard/test_budget_page.py`: `spend_rows` reads the first two cells of each row, so it holds with or
  without the estimate column; the existing tests run on `models.local.yaml` (no estimate) and keep their
  assertions.

No other test should change: `test_trace_page.py`'s cost assertions are substrings ("Total cost US$ 0 ",
"<in> / <out> US$ 0") that still hold, and its tests read `models.local.yaml`, so no estimate renders.

## Data change

None.

## Commits

zorzo-api, branch `feature/f02-t51-estimated-cost-at-paid-price`; each commit passes the tests of the files it
touches:

1. `feat: read the paid entries' price in the dashboard's models file reader` (`models_file.py`,
   `test_models_file.py`).
2. `feat: show a trace's cost estimated at the paid price` (`estimate.py`, `views.py`, `trace.html`, CSS,
   catalogs, AC1 tests).
3. `feat: show the estimated cost per answer and per day on the overview` (`budget.py`, `views.py`,
   `activity.html`, CSS, catalogs, browser check, AC2 tests).
4. `docs: record the visual check of the estimated cost (F02-T51)` (`manual-check.md`, `screens/`).

The PR ticks AC1 and AC2 and sets Status "done".

## Documents updated

- `docs/lld.md`, section 3 "Configuration", "Models config": the step-to-stage sentence names every call
  (`tools` and `verify` added) and points to "Estimated cost".
- `docs/lld.md`, "6.2 Daily budget": a bullet saying the dashboard's estimate never reaches the budget, the
  reservation, the cutoff, degraded mode or the gauge.
- `docs/lld.md`, section 8 "Dashboard pages", "Active chain": the reader also takes a paid entry's `price`,
  strictly.
- `docs/lld.md`, section 8, "Budget figures": the daily spending and the average carry their estimate; the gauge
  doesn't.
- `docs/lld.md`, section 8: new bullet "Estimated cost" (F02-T51).
- `GLOSSARY.md`, "Operation": the term "Estimated cost".
- `docs/features/02-transparency/tasks/53-dashboard-posts-show-the-estimated-cost/task.md`: the follow-up task
  for the posts (registered, Status "to do").
