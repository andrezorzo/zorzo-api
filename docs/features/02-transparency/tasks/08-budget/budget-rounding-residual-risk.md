# F02-T08 residual risk: rounding below a millionth

Accepted by the owner on 2026-12-02 (plan, decision "Rounding below a millionth").

## The gap

The API accounts one request's paid cost in two places (LLD "6.2 Daily budget", "Stored trace"):

- `budget_daily.cost_usd`: each paid call reserves `_usd(estimate)` and settles `_usd(actual - estimate)`
  (`rag_core.adapters.budget`), each amount rounded to six decimals before it is added to the row.
- `public_traces.cost_usd`: the request's float sum of its calls' costs, rounded once, by the column's scale,
  when the trace is written.

When an estimate or a reported cost has digits below a millionth, the two roundings can differ: by up to
US$ 0.000001 per paid call. Production prices aren't whole numbers per million tokens, so a real trace's
cost and the day's spending on `/dash/` can disagree in the sixth decimal.

## Why it stays

- The spec keeps F02 out of how the API accounts cost (spec "Notes"); fixing it is an API change (settle in
  `Decimal`, or store the trace's cost as the sum of the settled amounts).
- The size is at most a millionth of a dollar per paid call, against a daily cap of US$ 0.10.

## Where it is tested

AC3 (`tests/dashboard/test_trace_page.py::test_the_traces_cost_equals_what_its_request_settled_in_budget_daily`)
uses the fixture prices (US$ 1 and US$ 4 per million tokens) and reported costs in whole millionths, so every
estimate and settle is exact and the equality holds on each settle path. A test with prices below a
millionth would show the gap; it is not written, since the gap is accepted.

## If it is fixed later

A core task: settle and sum in `Decimal` at six decimals (or derive the trace's cost from the settled
deltas), then AC3 can run with production-like prices.
