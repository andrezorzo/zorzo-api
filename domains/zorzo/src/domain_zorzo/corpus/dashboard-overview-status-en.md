---
doc_key: dashboard-overview-status-en
title: "The dashboard overview: status and budget"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/dashboard-overview-status/
updated: 2026-12-10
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

# Daily spending

One column per UTC day of the last 14, today included, with the cap as a line across the chart. A day with no
row spent nothing. It doesn't follow the window, and a changed cap redraws the past days against the new one,
since the table keeps no day's cap. A column near the line means a day the paid model was needed often.

# Average cost per answer

The mean cost of the window's answers, as the traces store it: the questions that ended answered or as a reused
answer, in the window picked for the activity figures. It shows a dash with no answer in the window.

The average and the budget can disagree. A paid call that settled without a reply, such as one that timed out
after the provider may have billed it, is charged to the budget but belongs to no answer's cost. So the budget can
grow on a day when the average doesn't move.
