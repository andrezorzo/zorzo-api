---
doc_key: evals-pre-release-and-nightly-runs-en
title: "How the site is evaluated, part 5: two kinds of run, pre-release and nightly"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/evals-pre-release-and-nightly-runs/
updated: 2026-12-23
reviewed_by_owner: true
series: How the site is evaluated
part: 5
---
# A pre-release run

A pre-release run (`pre_release`) asks the whole eval set, on every layer, against a candidate corpus version. It
is the run activation needs (part 4), unless a short run (below) is enough. It is stored, one row for the run and
one per case and layer, and a passing run is linked to its candidate.

# A short run

Most corpus changes touch a few documents, and most cases can't be moved by them. Before a run, the eval command
compares the candidate with the live version: each document's hash, and fingerprints of each eval case and of the
rules that judge them (the judge's prompts, the targets).

When the candidate changes or adds at most four
documents, removes none, and keeps the models file, the eval judge, the rules and the embedding model of the live
version's run, it makes a short run (`short`). Otherwise it makes the whole pre-release run and names why in its
report; `--full` always does.

A short run asks three groups of cases:

- the nightly subset (below), its base set, so every gated metric is still measured in each language;
- each case whose expected sources include a changed or new document;
- each eval case that changed since the live version's run.

Then it makes a retrieval sweep: retrieval only, with no answer and no judge, over every case whose expected
sources are in both versions, on the live version and on the candidate. The sweep fails when a case loses an
expected source the live version found, or when a language's mean reciprocal rank drops by more than 0.05.

A short run passes when its cases pass the same rule as a full run and its sweep passes. It is stored like a
pre-release run, and a passing one is linked to its candidate.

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

# The weekly full run

Every Sunday, the weekly full run asks the whole eval set on the live version, with the same models file. It is
stored as a nightly run and activates nothing either. It catches, within a week, what a short run doesn't ask: a
case outside the base set that a small change moved anyway, in an answer more than in its retrieval.

Each eval run on the server waits for a deploy or an ingest to finish before it starts, so only one runs at a time
beside the API.

# The alert

A nightly run that misses a gated target in any language, or in which any case leaked, sends André an alert on
Telegram, naming the run, the corpus version (and the short run it went live on, if it did), each missed metric
with its language, value and target, and each leaked case by id, never a question or an answer. The weekly full
run has an alert of its own, with the same message.

The next run of the same kind that passes closes it: a passing nightly run never closes the weekly run's alert. A
run that failed only on cases it couldn't measure, even after the retries, neither opens nor closes the alert,
since free providers' rate limits would page him on most nights, and a run that stored nothing touches nothing.

# Why the two can differ

The nightly run asks fewer questions, so one miss weighs more, and it measures the live version, while a
pre-release run measures a candidate. A gap between the two isn't an error: it is why both exist.

# Spend

Each run has its own budget, separate from the daily budget the visitors' answers use, so an eval run never takes
an answer away from a visitor. The nightly run has a small budget of its own; a short run and the weekly full run
use the pre-release run's.

Pre-release, short and nightly runs call each step's paid model first, then the free ones, so the free quotas
stay with visitors; stage-candidate runs, the probe and the production chains keep their own order.
