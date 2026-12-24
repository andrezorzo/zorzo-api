---
doc_key: dashboard-trace-and-sources-en
title: The trace of an answer and the sources page
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/dashboard-trace-and-sources/
updated: 2026-12-19
reviewed_by_owner: true
series: Reading the dashboard
part: 4
---
# Reaching a trace

Every question asked on the site leaves a trace: the record of how its answer was made. Its page is
`https://zorzo.dev.br/dash/t/<id>`, opened from the recent questions of the overview or from the link under an
answer on the site, in the language the visitor reads the site in. The id is a random UUID, so a trace can't be
found by guessing.

A trace stays public for 30 days, and the page's header says when it was asked and when its link expires. After
that, the page answers "This trace expired", with status 404, as it does for an id that doesn't exist.

André can also take a trace off the public pages on purpose, and the page then answers "This trace was removed",
with status 410. The page reads one row of the `public_traces` table and its spans in `trace_spans`, written by the
API when the answer ended, and, for the passages only a tool returned, their chunks and documents in the `chunks`
and `documents` tables.

# The header

The header gives the outcome (answered, reused answer, not in my sources, declined, blocked, search only or
error) and the question, or "[hidden: not shown in public]" when André hasn't cleared it for public view. Then
come the total time, the total cost, the estimated cost, the language, the intent the router gave it, the corpus version the answer
was made from and the first characters of the models config's version.

Under them, a note explains an answer that didn't come out normally:

- which guard layer blocked the question and why,
- why the agent answered in search-only mode,
- that the sources found don't cover the question,
- that the question is outside what the agent answers,
- that the answer was reused from an earlier one, so the steps after the cache didn't run, with a link to the
  earlier answer's trace while it is public,
- or that the request hit a bug.

A last line says what the defenses did: the guard let the question pass, or one of its layers failed and was
skipped while the others ran.

The total cost is what the answer's model calls cost, as the trace stores it: US$0 when free models answered. The
estimated cost is what the same calls would have cost had each run on the paid model: each stored step's tokens in and
out at the price of the paid entry of its stage, from the models file the dashboard reads now.

It is never money spent. It shows a dash, with a line saying why, when the models file has no paid price for every
stage. A reused answer's estimate covers only its own calls, not those of the answer it reused.

# Claims

An answer is published as claims, each a sentence that must be backed by the sources it cites. The page lists
every claim the verification judged, with its verdict: supported, partly supported, removed because the sources
don't support it, or not covered by the sources. Each claim carries its citations as `[n]`, the numbers of the
sources found below. Hover or tap a claim to highlight its sources, and the other way round.

# Timeline

The timeline has one row per step the request went through, in the order they started, each a bar placed on the
request's total time. A row gives the step, its time, the model that ran it and its provider, or "no model call",
the tokens in and out, and the cost; a row with a model also gives, under its cost, its estimate at the paid
price, marked "est.".

When a step had to move to the next model of its chain, the row is marked fallback, with the reason: the earlier
entry was rate limited, timed out or failed, or was skipped while it was cooling down.

When the agent called a tool, each call is a row of its own right under the tools step: the tool, its argument,
its status (ok, nothing found, unavailable or refused) and "cache hit" when the same call's result was reused. A
step the request's deadline cut is marked "cut: started and never ended". The line above the timeline counts the
steps, the tool calls, the fallbacks and the total time.

A line under the timeline names the paid price the estimates use, per million tokens in and out, one pair per
stage when the stages' prices differ, and says the estimate assumes no free model answered, so it is not money
spent.

Each row's estimate is rounded on its own and the header's once, so the rows can add up to a few
millionths of a dollar more or less than the header.

# Sources found

The sources found are the passages the search brought back, numbered in order, so a claim's `[n]` points to one
of them. Those the answer cites carry their number in brackets. Each has its document, an excerpt and two
scores:

- **Similarity:** how close the passage is to the question in meaning, the cosine of their vectors. A dash means
  only the word search found it.
- **Rerank:** the paid reranker's score, which picked the best passages, or the local cross-encoder's when the
  paid one didn't answer, or the search's fused score when no rerank level answered. The trace's rerank row
  names which.

After them, numbered on, come the passages that only a tool returned, with no scores: a document opened whole or a
search by kind, marked by the tool and argument of the call. Their excerpts are read from the corpus, which is
public.

A passage the search also found carries the same mark. A cited tool source that isn't a corpus chunk, such as a
project, is listed with its link when it has one, otherwise with its passage id, and no excerpt.

A reused answer searched nothing. Its section, "Sources of the reused answer", lists the passages its claims
cite, read from the corpus, with a dash for both scores, since the earlier search's weren't kept.

# The sources page

[The sources page](https://zorzo.dev.br/dash/sources) lists what the agent answers from: every document of the live
corpus version, with its title, kind, language and date, the date André last updated it. The header gives the
number of documents and the corpus version.

A title links to the document's page when it has one on the web, such as a post on the blog or a section of the
site. The overview's most cited sources link here. With no live version, the page says the agent has no sources
right now.
