---
doc_key: dashboard-overview-status-en
title: "The dashboard overview: status and budget"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/dashboard-overview-status/
updated: 2026-12-19
reviewed_by_owner: true
series: Reading the dashboard
part: 3
---
# Status now

The right column of [the overview](https://zorzo.dev.br/dash/) says whether the agent can answer right now, with
which models, and what it is spending. The status panel shows the state the API itself wrote, in the
`gateway_states` table, at once when a cooldown changes and again at regular intervals. The page shows it as written and never works it out
again.

- **The mode:** normal mode, or search-only mode with its reason: the models are unavailable, today's budget is
  spent, or the free quota is exhausted. In search-only mode the agent writes no answer and lists the sources it
  found. The line says when the state was taken, in UTC.
- **Unknown:** the API marks how long its state stays valid. When there is no state yet, the state is past that
  time, or it can't be read, the panel says "state unknown", with the time of the last state when there is one,
  and none of its content. An old state is never shown as the present one.
- **The providers:** each model provider, available, or each of its entries that is cooling down, with its stage,
  its model, when the cooldown ends and the status code that started it. A provider cools down after it fails or
  rate limits, and the gateway skips it until then.

# Uptime

The uptime line comes from UptimeRobot, an outside service that keeps checking that the site answers. A background
job pulls its figures into the `external_snapshots` table, and the panel shows the newest one: the share of time
up, over a window in days, with when it was taken.

The figure has one decimal and is rounded down, so it never shows more uptime than was measured. With no snapshot,
the line says the uptime is unavailable.

# Active chain

The active chain lists the models each step of the pipeline uses, read from the models file the API runs. Each
stage, such as route or answer, shows its entries as `provider/model`, in fallback order: the gateway tries the
first, and moves to the next when one fails or cools down. The paid entry is marked "paid" and comes last, so it
runs only when the free ones can't. An entry that is cooling down is shown paused.

The dashboard reads the file with its own small reader, since it never imports the API's code. The chain shows
only when the file's SHA-256 matches the one the API last loaded, as recorded in its state. Otherwise the panel
says the running chain is unknown, since a file that differs from what the API runs would mislead; a file it can't
read shows the chain as unavailable.

# Today's budget

The agent uses free models first, and a paid model only as the last entry of a chain. The paid spending has a daily
budget of US$0.10, counted per UTC day, so every visitor sees the same "today". The gauge shows today's paid
spending, from the `budget_daily` table the API writes, against that cap.

Its arc fills with the share spent and is full at or past the cap, while the figure itself shows the real amount. A
mark on the arc shows the paid cutoff, at 80% of the budget: past it the paid entries stop and the free ones keep
answering. At the cap, every question is answered in search-only mode until the next UTC day.

Free calls cost nothing in this table. The cap and the cutoff are read from the API's limits file when the
dashboard starts.

The estimated cost the panel shows beside the average cost per answer never reaches this table. Neither the
gauge nor the paid cutoff reads it, so an estimate past the cap stops nothing.

# Daily spending

One column per UTC day of the last 14, today included, with the cap as a line across the chart. A day with no
row spent nothing. It doesn't follow the window, and a changed cap redraws the past days against the new one,
since the table keeps no day's cap. A column near the line means a day the paid model was needed often.

Each day also has an outlined column, on the same scale, which grows to fit it: what that day's questions
would have cost at the paid price, and a legend names spending and estimated. It counts every question asked
that day, the hidden and removed ones included. A day only free models answered has an outline and no column.
With no paid price for every stage in the models file, the chart shows only the spending.

# Average cost per answer

The mean cost of the window's answers, as the traces store it: the questions that ended answered or as a reused
answer, in the window picked for the activity figures. It shows a dash with no answer in the window.

Beside it, the estimated cost per answer is the mean, over the same answers, of what each would have cost at
the paid price, so the two compare one for one. A reused answer counts only its own calls, such as the
router's. It shows a dash with no answer in the window, or with no paid price for every stage.

The average and the budget can disagree. A paid call that settled without a reply, such as one that timed out
after the provider may have billed it, is charged to the budget but belongs to no answer's cost. So the budget can
grow on a day when the average doesn't move.

# Estimated cost

The agent answers with free models first, so most real costs on the dashboard read US$0. The estimated cost shows,
beside them, what the same model calls would have cost had each run on the paid model.

It takes each step's stored tokens in and out and prices them at the paid entry of the stage the step calls: the route
stage for `route`, `tools`, `assess` and `reformulate`, the answer stage for `answer` and `repair`, and the judge
stage for `verify`.

The price is the one the models file the dashboard reads gives now, the most the paid entry may
charge, so the estimate leans high, and a past answer is priced at today's price. The line under each estimate names
that price.

The estimate is a figure of the pages only. It is never spending: it never reaches the `budget_daily` table,
the gauge, the paid cutoff or the cap, and nothing the API runs reads it. It counts only the model calls a
trace stored, so a step the request's deadline cut adds nothing.

It needs a paid price for each of the route, answer and judge stages. When one is missing, or the models file
can't be read, every estimate shows a dash, with the line "No estimate: the models file has no paid price for
every stage." A price is never borrowed from another stage, so an estimate shown always covers every model call
stored.
