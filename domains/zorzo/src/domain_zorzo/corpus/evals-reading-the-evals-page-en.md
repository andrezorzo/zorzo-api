---
doc_key: evals-reading-the-evals-page-en
title: "How the site is evaluated, part 6: reading the evals page"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/evals-reading-the-evals-page/
updated: 2026-12-23
reviewed_by_owner: true
series: How the site is evaluated
part: 6
---
# The current run

The evals page, `/dash/evals`, opens with the current run: the pre-release run that let the live corpus version go
live. A newer run of the same version that isn't linked to it is not current. Its header gives the run's date, the
corpus version, a short form of the models version, the verdict, and how many cases failed to measure.

When that run is a short run (part 5), the header says so, with how many of the eval set's cases it asked.

# The metrics

Below the header come the metrics, split by layer (part 2) and by language. Each row gives the metric's name, one
plain sentence saying what it measures, a link to its definition, its value, its target ("reported" when it has
none), its verdict and `n`, the number of cases it counted.

The values are shown exactly as the run stored them, never recomputed. The page's metric names and sentences come
from its own catalog, in `zorzo-api/apps/dashboard/pages/eval_catalog.py`.

# A case that failed to measure

The run decides once whether a case failed to measure (part 5), and every page reads that decision. Such a case is
in no metric's `n` and carries no misjudgment reason, since nothing was measured; the header counts it, and
Failures still lists it, with why it couldn't be measured.

The defenses page, `/dash/defenses`, reads the same list and marks such an attack "failed to measure" instead of
saying where it stopped. For an older run, stored before that list existed, an attack that ended at no layer gets
no mark; neither does an attack with no expected layer.

# Live results

After the current results comes the live results block: the newest nightly run (part 5), the weekly full run
included, whatever its corpus version, with the same header and one sentence on what each kind of run does. It
shows only the gated metrics, since reported figures over a small subset would read as measurements they aren't.

A metric that missed its target shows as failing, with the run's date as the date the drop was detected. A notice
appears when the newest nightly run is too old, so stale numbers don't pass for current ones.

# The trend

The trend has one chart per gated metric, with an English and a Portuguese line over every stored pre-release run
in order, and the target as a line. A run is marked live when a version went live with it, and blocked when it
failed. A short run is never a point: it asks only part of the set, so its figures don't compare with a full run's.

A run with no value in a language leaves a gap, not a zero. A numbered list under the charts gives each run's date,
corpus version and models version.

# Failures and flipped results

Failures lists each failed case of the current run, by dataset, with its layer, question, expected result, answer
and reason. Flipped results lists each case whose verdict changed since the run of the previous live version, full
or short, with both sides. Two exceptions: a career fact never shows its expected answer or the answer, and a
question André marked as not for public pages, in `public_view`, shows a placeholder instead of its text.

# Datasets and LangSmith

The datasets table gives each dataset (part 1) with what it covers, its number of cases in the current run and a
link to its file in the public repository. The last section shows LangSmith's figures: every answer is also traced
in LangSmith, LangChain's observability tool, and the page shows its trace count, median and p99 latency and
error rate, with the time they were pulled.

# Before the first run

With no live version, or no run for it, the page says there are no results yet and still lists the datasets. If
runs were stored, the trend still shows them, and the page says none of them is the live version's.
