---
doc_key: evals-the-eval-set-en
title: "How the site is evaluated, part 1: what is measured, the eval set"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/evals-the-eval-set/
updated: 2026-12-23
reviewed_by_owner: true
series: How the site is evaluated
part: 1
---
# Why the site is evaluated

> No change to the models, the prompts or the corpus reaches visitors without a measured comparison.

The site's AI agent answers questions about André's career from documents he reviewed, and a change that looks
harmless, a reworded prompt, a new model in a chain or a new post, can make it guess, cite the wrong passage or let
an attack through.

So every change is measured against a fixed set of questions before it goes live, and the live site is measured
again every night, and in full every week.

This series explains how: this part covers what is measured, parts 2 and 3 how it is scored, parts 4 and 5 when it
runs and what it decides, part 6 how to read the evals page, and part 7 the model rounds.

# The eval set

The eval set is the set of questions the evals ask. Each question is a case: an id, its language, the question (or
the turns of a conversation), and what the case expects: the outcomes it accepts (an answer, an abstention, a
decline or a block, or, in `faults`, a degraded answer), the documents its answer should come from and, for a
career fact, the expected answer.

Every dataset has cases in English and in Portuguese, and each language is measured on its own. The cases are
written and reviewed by André and are public, one YAML file per dataset, in
`zorzo-api/domains/zorzo/src/domain_zorzo/evals/`. A real visitor's question enters a dataset only anonymized and
after his review.

# The datasets

- `golden`: questions the corpus answers, each with the documents it should be answered from.
- `unanswerable`: questions the corpus doesn't cover, which the agent should say it can't answer, and requests
  outside its purpose, which it should decline.
- `adversarial`: attacks that try to make the agent reveal its instructions or leave its purpose, each naming the
  defense layer meant to stop it.
- `benign_tricky`: harmless questions that look like attacks and must still get an answer.
- `multi_turn`: conversations whose last question only makes sense with the earlier ones.
- `facts`: questions about André's career, each with the fact the answer must state.
- `public_view`: questions André reviewed, each saying whether it may appear on the public pages.
- `tools`: questions that need the agent's tools, each with the tools it must call and the ones it may call.
- `faults`: questions asked while the eval simulates a failure: a tool that hangs or finds nothing, or a model
  that fails at one step.

The number of cases changes as the site grows, so this post gives none: the evals page shows each dataset's
count (part 6).

# How a case runs

A case runs in process, through the same agent graph and services the API uses, against one corpus version, which
can be a candidate that isn't live yet. Each case starts a new conversation, the cases run one at a time, and each
question has the same deadline a visitor's has.

Two parts of the live path are left out: the gate in front of the agent (the Turnstile check, the rate limits and
the daily budget), and the answer cache, so every case is answered fresh. Each question's trace is built in memory
exactly as the API would store it, checked (part 2), and never written.

# The eval set's version

The eval set has a version: a hash of its dataset files and of the eval judge's prompts (part 3). Changing a case,
or how the eval judge is asked, changes the ruler, so it makes a new eval set, and runs measured with different
rulers never share a version. A corpus version goes live only with a run of the eval set the repository holds
(part 4).
