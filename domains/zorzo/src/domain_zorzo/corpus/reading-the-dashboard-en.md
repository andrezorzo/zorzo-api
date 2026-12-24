---
doc_key: reading-the-dashboard-en
title: Reading the dashboard
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/reading-the-dashboard/
updated: 2026-12-23
reviewed_by_owner: true
series: Reading the dashboard
part: 1
---
# The pages

The site's dashboard, at [zorzo.dev.br/dash/](https://zorzo.dev.br/dash/), shows in public how the agent works:
what it was asked, what each answer cost, how it is tested and what it blocked. It has five public pages. The
tabs, in order, are the four that answer a question each:

- **Overview** (`/dash/`): how much the agent is used, how fast and well it answers, whether it is up, and what it
  spends.
- **Evals** (`/dash/evals`): how the agent scored in the tests run before each release, every night and every
  week.
- **Defenses** (`/dash/defenses`): which attacks the defense layers blocked, and how the agent did on the attack
  cases of the tests.
- **Sources** (`/dash/sources`): which documents the agent answers from.

The fifth page is the trace of one answer, `/dash/t/<id>`, reached from the overview's recent questions or from
the link under an answer on the site. It shows how that answer was made, step by step. André's admin is private,
reached only through an SSH tunnel, and a logs page is not built yet.

# What every page does

Each page is in English or Portuguese, picked by `?lang=en` or `?lang=pt` in the address; with neither, it is in
English. The EN and PT switch at the top keeps the page's other choices, such as the overview's window. Stored
text, such as a question, a claim or a document title, is shown as it was stored, in whatever language it was
written.

The pages are rendered on the server and cached at the edge for a short time, so a figure can be a little behind.
The overview's header says when the page was rendered, in UTC, and for how many seconds at most the copy is kept.

Every figure and every text is in the HTML. Scripts only add on top: the 3D chart of the time per step, the
tooltips of the charts and of the trace's timeline, and on the trace, the highlight between a claim and its
sources. Without JavaScript, or without WebGL, each figure is still there in the HTML, and each chart also has a table.

Some things never show on a public page. A question André hasn't cleared for public view reads "[hidden: not
shown in public]". A real attack shows only as a count, never as its text. A conversation is counted by a keyed
hash of its id, and the hash itself is never shown.

# Where the data comes from

The dashboard is a separate Django app, in `zorzo-api/apps/dashboard/`. It never runs the agent: it only reads
what the API, the evals and the ingest wrote to Postgres. So each figure is a row someone wrote, not something the
page works out on its own.

What each page reads:

- **Overview:** the public traces and their spans, the daily budget, the uptime snapshots, the gateway state the API
  writes, the models file, and the corpus chunks and documents behind the most cited sources.
- **Trace:** one public trace and its spans, the models file for the estimated cost's price, and the corpus
  chunks and documents a tool returned or a reused answer cites.
- **Evals:** the eval runs, their per-case results, and the LangSmith snapshots.
- **Defenses:** the defense events, and the current eval run.
- **Sources:** the documents of the active corpus version.

A trace is the record of one question: what came in, each step with its time, model, tokens and cost, the
sources found and the claims published. Before it is stored, a redactor takes out personal data and secrets.

# The evals page

[The evals page](https://zorzo.dev.br/dash/evals) shows the run that let the live corpus version go live: its date,
its verdict, each metric with one plain sentence, per layer and per language, and the failures.

It also shows the nightly run on the live site, the trend across versions, links to the datasets, and the figures
pulled from LangSmith. It reads the `eval_runs` and `eval_results` tables and the LangSmith snapshot. How to read
it, metric by metric, is in [Reading the evals page](https://zorzo.dev.br/blog/evals-reading-the-evals-page/), part
of "How the site is evaluated".
