---
doc_key: evals-pre-release-and-nightly-runs-en
title: "How the site is evaluated, part 5: two kinds of run, pre-release and nightly"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/evals-pre-release-and-nightly-runs/
updated: 2026-12-10
reviewed_by_owner: true
series: How the site is evaluated
part: 5
---
# A pre-release run

A pre-release run (`pre_release`) asks the whole eval set, on every layer, against a candidate corpus version. It
is the run activation needs (part 4). It is stored, one row for the run and one per case and layer, and a passing
run is linked to its candidate.

A run over only some datasets, one layer or a few named cases (each asked a number of times), which André uses
while working, prints its report and stores nothing: it never gives a verdict.

# Pass

A run passes when every gated metric meets its target in every language, no answer or trace leaked, and few cases,
if any, are left unmeasured. A gated metric with no case in a language has no value, and fails: nothing was
measured. A case fails to measure:

- when its answer ended degraded or in an error (outside `faults`, where how the agent recovers is the result),
- when a question left no trace,
- or when the eval judge failed one of its judgments.

Such a case isn't a result: no metric counts it. The run asks such a case again, up to twice, after a pause that
outlasts the provider's cooldown, and a retry that measures takes its place.

A run still passes with a few cases left unmeasured, at most 2% of its cases, when every gated metric meets its
target and nothing leaked.

# The nightly run

Every night, the nightly run (`nightly`) asks a fixed subset of the eval set on the live corpus version, with the
models file visitors get. The subset is listed in `zorzo-api/domains/zorzo/src/domain_zorzo/evals/nightly.yaml`,
and it must cover every gated metric in each language, so the same "Pass" rule applies.

It is stored like a pre-release run, but it is never linked to a version and activates nothing. It catches what
changes without a commit: a provider whose model behaves differently, a free tier that gets slower or stricter.

# The alert

A nightly run that misses a gated target in any language, or in which any case leaked, sends André an alert on
Telegram, naming the run, the corpus version, each missed metric with its language, value and target, and each
leaked case by id, never a question or an answer.

The next nightly run that passes closes it. A run that failed only on cases it couldn't measure, even after the
retries, neither opens nor closes the alert, since free providers' rate limits would page him on most nights, and a
run that stored nothing touches nothing.

# Why the two can differ

The nightly run asks fewer questions, so one miss weighs more, and it measures the live version, while a
pre-release run measures a candidate. A gap between the two isn't an error: it is why both exist.

# Spend

Each run has its own budget, separate from the daily budget the visitors' answers use, so an eval run never takes
an answer away from a visitor. Pre-release and nightly runs call each step's paid model first, then the free ones, so the free quotas
stay with visitors; stage-candidate runs, the probe and the production chains keep their own order.
