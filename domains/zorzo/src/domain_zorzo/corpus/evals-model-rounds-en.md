---
doc_key: evals-model-rounds-en
title: "How the site is evaluated, part 7: model rounds"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/evals-model-rounds/
updated: 2026-12-10
reviewed_by_owner: true
series: How the site is evaluated
part: 7
---
# Why the order is measured

Each step that calls a model has a chain: free models first, then one paid model, held to the daily budget, for
when the free ones are rate-limited or down.

The order of the free models decides who answers most visitors, so it is measured, not guessed: a model that passes
a quick check can still fail under real questions, and quality varies across providers and over time. A model round
measures it with the same eval harness, run in another mode.

# How a round runs

A round measures the free candidates of a step, one at a time. Each candidate first passes a probe: every call the
step makes, in English and in Portuguese.

A candidate that passes then runs alone in its step, with no paid model behind it, over the datasets that exercise
that step:

- for `route`, `golden`, `unanswerable`, `adversarial`, `benign_tricky`, `multi_turn`, `public_view` and `tools`;
- for `answer`, `golden`, `facts` and `multi_turn`;
- for `judge`, the answer's judge, `golden` and `facts`.

A rate limit, a timeout, an empty answer or a malformed reply counts against it. The other steps keep the
production chain, so a candidate isn't blamed for another step's failures. `faults` is in no round: it measures the
agent's recovery, not a model.

# What a round doesn't do

The rerank step has no round: it runs the paid reranker chosen by measurement, Voyage AI's rerank-2.5 (ADR 0022),
with the local model as its fallback. A candidate's run is a partial run: it stores nothing, gives no verdict and
can't make a corpus version go live.

# The results

Each candidate's run writes a results file: the round, the step, the candidate, the commit, the eval set and
corpus versions, the probe lines, the step's metrics per language with value, target, verdict and `n`, the
candidate's calls with their failures by kind and their latency, and the cases that failed to measure. It holds no
question or answer text, so the site publishes it as it is, in `zorzo-site/src/content/rounds/`.

# The round posts

Each round becomes a new dated post on this blog, with tables built from its results files, not typed by hand, and
older round posts stay as history.

> A chain's order changes after a round only by André's call, in the models configuration.

This post gives no round result and no current order: the round posts on the blog do.
