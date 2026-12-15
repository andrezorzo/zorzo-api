---
doc_key: dashboard-overview-activity-en
title: "The dashboard overview: activity"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/dashboard-overview-activity/
updated: 2026-12-10
reviewed_by_owner: true
series: Reading the dashboard
part: 2
---
# The window

[The overview](https://zorzo.dev.br/dash/) opens with the activity figures: how much the agent is asked, how fast
it answers and how often it succeeds. They cover a window of 7 or 30 days, picked by the buttons above the figures
or by `?window=` in the address, and 30 by default.

A window is whole UTC days, today included, each starting at 00:00 UTC. Every question in the window counts, also
the ones hidden from public view or removed by André, since a count shows no question. A trace past its public
life, which has expired, no longer counts.

All these figures come from the `public_traces` table, one row per question, and from `trace_spans`, one row per
step of each question.

# The headline figures

- **Conversations:** how many distinct conversations asked in the window. A conversation is counted by a keyed
  hash of its id, the `session_hash` column, which is never shown.
- **Questions:** how many questions were asked, one per trace.
- **Median time and p95 time:** the time from the question to the end of the answer, over the traces that
  recorded one. Half the questions took less than the median, and 95 out of 100 took less than the p95. Both are
  real values of the window, not averages between two of them.
- **Success:** the share of questions that ended answered, as a reused answer from the cache, or with the agent
  saying the answer is not in its sources. Those are the outcomes where the agent did its job from its sources. A
  block, a decline, a search-only answer or an error is not a success.
- **Fallback:** among the questions that called a model, the share where at least one step had to fall back to
  the next model of its chain, because an earlier entry was rate limited, timed out or failed, or was skipped while it was
  cooling down.
- **Input and output tokens:** the sums of the tokens all steps sent to the models and got back.

Conversations and questions show 0 when there are none. The times, the rates and the tokens show a dash when there
is nothing to measure: no time recorded, no question in the window, or no question that called a model.

# Topics

Topics show what visitors ask about. Each question that the router gave an intent, such as `about_andre` or `about_system`,
counts once, and each bar is that intent's share of those questions. The intent names are shown as stored, in
English. A question that ended before the router, such as one the guard blocked, has no intent and isn't counted.

# Most cited sources

This list shows which documents the answers lean on most. A document counts once for each answer in the window that
published at least one claim citing one of its passages. Only published claims count: a claim the verification
judged supported or partly supported.

The page reads the claims stored in each trace and follows their chunk ids to the `chunks` and `documents` tables.
It lists the top seven, with each document's title and kind. Its link opens the sources page, with the number of
documents of the live corpus version.

# Questions per day × outcome

One column per UTC day of the window, split by how each question ended: answered, not in my sources, declined,
search only, blocked or error. A reused answer counts as answered. A tall error segment, or a run of blocked
ones, shows on this chart before anywhere else. Hover or tap a column for its numbers, and the same numbers are
in a table for screen readers.

# Time per step × day

This figure shows where the time of an answer goes. For each step of the pipeline (guard, route, cache, retrieve,
rerank, tools, assess, reformulate, answer, verify, repair, finish) and each UTC day of the last 14, it gives the
mean time of that step's spans, in milliseconds, over the questions of that day.

A step with no span that day shows a dash, and a step that never ran in those days has no column. The time of each
tool call is inside the tools step's. It doesn't follow the window.

When the browser can draw WebGL 2, a 3D chart replaces the table: days along one side, steps along the other, and
each bar's height its mean time. Drag it to turn it, or tap a bar on a touch screen. Without WebGL 2 or without
JavaScript, the table stays.

# Recent questions

The six newest public questions, whatever the window, each with its time, outcome and total time, and a link to
its trace. Only answered questions, reused answers and questions not in the sources are listed, and only those
cleared for public view, neither removed by André nor expired. A blocked question never appears here: attacks show
only as counts, on the defenses page.
