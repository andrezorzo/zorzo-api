# Spec — F03 Evals

2026-12-04 · André de Castro Zorzo · Status: draft

Builds the [F03 PRD](prd.md). Follows the [HLD](../../hld.md), the [LLD](../../lld.md) and the ADRs it points
to; where a decision here changes what the LLD records, the task that delivers it updates the LLD.

## Problem

"My AI answers are accurate" is one more claim an evaluator can't check. The system already measures itself:
every corpus version passes an eval run before it goes live, and the runs are stored (LLD "6.12 Eval run").
But nothing outside the repository shows it. An evaluator can't see whether quality is measured, how, against
what targets, what failed, or whether the live system still meets the numbers it was released with.

## Solution

A public page, `/dash/evals`, shows the eval results of the live system: the latest run of the version
visitors use now, with its date, each metric with its target, whether it passes and one plain sentence
explaining it, split by layer (retrieval, generation, end to end) and by language. Pre-release runs (the full
eval set, run before a version goes live) and live runs (a nightly subset on the models file visitors get, its paid model first) are
shown apart, with one sentence on why they can differ. A trend shows each metric across versions, with the
versions that went live and the ones the gate blocked. The page lists the questions that failed in the latest
run and the ones whose result changed between the last two versions, and links to every dataset in the
public repository. A failed question about a fact of André's career shows only the question and the reason,
never the wrong answer; the owner reads that answer in the admin. A live result past its freshness limit
shows a notice. The page is in English and Portuguese, and readable on a phone, a tablet or a desktop.

## User stories

1. As an evaluator, I want the latest quality numbers of the live system, so that I can judge whether its
   answers can be trusted.
2. As an evaluator, I want the date of the run behind the numbers, so that I know how current they are.
3. As an evaluator, I want each metric next to its target and a clear pass or fail, so that I don't need to
   know what a good value is.
4. As a recruiter, I want one plain sentence per metric, so that I understand what is measured without
   being an engineer.
5. As a technical evaluator, I want a link from each metric to its definition, so that I can check how it is
   computed.
6. As an evaluator reading in Portuguese, I want the Portuguese results apart from the English ones, so that
   I can see the system works in my language.
7. As a technical evaluator, I want the metrics split by layer (retrieval, generation, end to end), so that
   I can see whether a drop comes from search or from the model.
8. As a technical evaluator, I want every layer shown with the same version and date, so that I compare
   numbers from one run.
9. As a technical evaluator, I want each metric across corpus and model versions, so that I can see changes
   are measured.
10. As a technical evaluator, I want the versions that went live marked on the trend, so that I can see what
    the gate let through.
11. As a technical evaluator, I want a version the gate blocked shown as blocked, not hidden, so that I can
    see the gate works.
12. As a technical evaluator, I want the questions that failed in the latest run, each with its question,
    expected result, answer given and reason, so that I can see the process catches errors.
13. As André, I want a failed question about a fact of my career to show only the question and the reason
    on the public page, so that a wrong answer about me never becomes a showcase.
14. As André, I want every wrong answer, career facts included, kept where I can read it, so that I can
    review it and fix the corpus or the dataset.
15. As André, I want an offensive question of the public-view dataset never shown as text on the page, so
    that the page doesn't publish what the trace page would hide.
16. As a technical evaluator, I want the questions whose result changed between the last two versions
    (passed → failed and failed → passed), with both results side by side, so that I can see regressions and
    fixes.
17. As a technical evaluator, I want pre-release and live results shown apart, so that I read the numbers
    correctly.
18. As a technical evaluator, I want one sentence explaining what each kind of run measures and why they can
    differ, so that a gap between them doesn't look like an error.
19. As an evaluator, I want a live result worse than its target shown as such, with the date it was
    detected, so that the page doesn't hide a drop.
20. As an evaluator, I want a notice when the live results are older than their limit, so that stale numbers
    don't pass as current.
21. As André, I want an alert when a nightly run regresses, so that I hear about a drop before a visitor
    does.
22. As a developer, I want links to every dataset in the public repository, with what each covers and how
    many questions it has, so that I can see what is tested and reuse the approach.
23. As a developer, I want the attack set's results on the page, so that I can see the defenses are
    measured too.
24. As a visitor, I want to know that real visitor questions enter the datasets only anonymized and after
    André's review, so that I trust my questions aren't published.
25. As a technical evaluator, I want answer relevancy, context relevancy and correctness reported with the
    other metrics, so that quality is measured beyond faithfulness and citations.
26. As a visitor, I want the page in English or Portuguese, following my choice on the site, so that I read
    it in my language.
27. As a visitor on a phone, I want the page readable without scrolling sideways, so that I can check it
    anywhere.
28. As a visitor without JavaScript, I want every number and text on the page, so that nothing depends on a
    script.
29. As a technical evaluator, I want the numbers on the page to be exactly the stored ones, so that the page
    can't drift from the runs it cites.

## Implementation decisions

**Scope of the build**

- F03 builds the evals page in `apps/dashboard` (Django), the harness changes the page needs (the question
  text, three new metrics and the nightly run), and the LangSmith part of the snapshot pull (LLD "7.
  Background processes"). It adds no agent behavior.
- The dashboard reads Postgres directly and never imports `core` nor calls the API (ADR 0015). The schema
  stays the contract between the eval command and the page; F03 changes to it are additive and backward
  compatible with the previous images (HLD flow 6.4).

**The page** (LLD "Dashboard pages", `/dash/evals`; route, access and what it shows are recorded there)

- **Current results:** the latest stored run of the active version's linked run kind, read from
  `eval_runs.metrics` as stored: each metric per language with its value, target, verdict and `n`. The page
  never recomputes a metric or a verdict, so its numbers are the run's (story 29). A metric with no target is
  shown as reported. A gated metric with no case in a language shows no value and fails, as the run decided.
- **Version and date:** a run is identified by its corpus version, its `model_config_version` and its
  creation time; every layer of the current results comes from one run.
- **Layers:** each metric belongs to one layer, as LLD "6.12 Eval run", "Layers and metrics" lists them; the
  page groups by that list, which the dashboard holds as interface data (the metric's name, layer and plain
  sentence), since it can't import the core's.
- **Plain sentences:** one per metric, in the translation catalogs, written for a recruiter; each links to
  the metric's row in LLD "6.12 Eval run" in the public repository.
- **Pre-release and live:** `pre_release` runs (the full eval set, before activation) and `nightly` runs (a
  subset on the models file visitors get, its paid entries first, below) are shown in two blocks, each with its own latest run and
  date. The sentence that explains the difference says what each kind of run actually does, per LLD "6.12"
  and this spec (see "Notes" on the PRD's wording).
- **Trend:** one series per gated metric and language over the stored `pre_release` runs, in creation order,
  one point per run. A run linked to a corpus version that was activated (`corpus_versions.eval_run_id`,
  status `active` or `retired`) is marked as live; a stored run with `passed` false is marked as blocked and
  stays on the chart. The trend is a 2D SVG chart rendered on the server with its figures also in the HTML,
  like the other flat charts (F02 spec, "Visual layer and rendering").
- **Failures of the latest run:** each failed `eval_results` row of the current run, grouped by dataset, with
  the question, the expected result, the answer given and the reason (story 12).
- **Flipped results:** the cases whose verdict differs between the current run and the latest stored
  `pre_release` run of the previous version (the newest run created before it that let another corpus
  version go live: the linked run of an `active` or `retired` version; owner's decision, 2026-12-04), matched by dataset, case id and layer, each with both results side by side. A case
  present in only one of the two runs isn't listed.
- **Career-fact exception:** a row with `career_fact` true shows the question and the reason only, in the
  failures and in the flipped results, never the expected or the given answer. The answer is still stored in
  `eval_results.answer` and the owner reads it in `/dash/admin` (read-only, SSH tunnel only), and in the eval
  command's report (story 14).
- **Public-view exception:** a `public_view` case whose expected `public_ok` is false shows its question as
  hidden (the trace page's placeholder), never as text, in the failures and in the flipped results; its
  reason already names the miss and never the question (LLD "6.12", "Public-view check"). The harness stores
  the expected `public_ok` with the row so the page can apply the rule without reading the dataset.
- **Live drop:** the latest `nightly` run's metrics that miss their target are shown as failing, with the
  run's date as the date the drop was detected.
- **Freshness:** a notice when the latest `nightly` run is older than `EVAL_STALE_AFTER`, or when there is
  none.
- **Datasets:** each dataset of the domain with what it covers (one sentence in the catalogs) and its number
  of cases, linking to its file in the public repository. The case counts come from the stored rows of the
  current run (distinct case ids per dataset), so the page never reads the YAML files. A sentence states that
  real visitor questions enter the datasets only anonymized and after André's review (PRD S6).
- **No active version:** the page says there are no results yet, with the datasets and their links.
- **Caching, language, rendering and layout:** as the other pages (LLD "Dashboard pages"; F02 spec,
  "Language" and "Visual layer and rendering"): server-rendered, edge-cached for `DASH_CACHE_TTL`, `lang` in
  the URL, readable without JavaScript, no sideways scroll at 360 px, tables as one card per row on narrow
  screens.

**Harness changes** (LLD "6.12 Eval run")

- **Schema change:** `eval_results` gains the case's question text (the last turn's, for `multi_turn`) and,
  for `public_view` cases, the expected `public_ok`. Both nullable and additive, so rows stored before them
  show no question; the page then shows the case id instead, except for a `public_view` case with no stored
  judgment in either run, whose case id names the content: it shows the hidden placeholder (LLD "Dashboard
  pages", "Evals figures"). The eval questions are written and reviewed by
  André and are already public in the repository.
- **New metrics:** answer relevancy (the answer addresses the question), context relevancy (the retrieved
  passages are relevant to the question) and correctness (on `facts`, the answer states the expected fact),
  per language, from the eval judge. Before writing them, the task looks for maintained libraries again
  (DeepEval, RAGAS and others) against LLD section 1, "Evals", and records the verdict. They are reported, not
  gated, with no target until runs measure them; their targets are the owner's call and enter LLD "9. Values
  and configuration" then. Each adds judge calls per answered case, so the task measures what a full run then
  costs in time and in the judge's free quota.
- **Nightly run:** a mode of the eval command that runs a fixed subset of the eval set on the active version
  with the API's models file, stores it with `run_kind` `nightly`, never links it to a version, and never
  activates anything. It is a stored run, so it gives a verdict; a gated metric that misses its target opens
  the `eval_regression` alert (LLD "6.10 Alerts"), which a passing nightly run closes. The subset's size and
  which cases it holds are decided in the task, against the providers' free quotas and the eval judge's.
- **Timer:** the systemd unit and timer files of the nightly run go in `infra/systemd/`, like retention's.
  Installing them on the VPS is production infrastructure (see "Out of scope").

**LangSmith snapshot pull** (LLD "7. Background processes", "Snapshot pull")

- The snapshot pull command gains its LangSmith source: project stats and experiment results, never raw
  traces, into `external_snapshots` under their own kinds, each source on its own and skipped without its
  key, with the failure handling UptimeRobot already has. What the page shows of them is decided in the task
  that builds the pull; if they add nothing the PRD asks for, the task leaves them out of the page and
  updates the LLD and the HLD lines that name them.

## Testing decisions

- **What a good test is:** it drives the system from the outside, the way a visitor, the owner or the
  operator does, and asserts on what comes out: the HTTP status and the text of the rendered page, the rows
  other parts read, a command's exit code and output. It never asserts on template structure, query counts
  or internal helpers.
- **Seam 1, the main one: `/dash/evals` read over HTTP**, through Django's test client against a per-test
  migrated database, with `eval_runs`, `eval_results` and `corpus_versions` rows seeded with SQL, since the
  schema is the contract between the apps (ADR 0015). It covers: the current results with date, targets,
  verdicts and `n` exactly as stored (story 29); the split by layer, by language and by run kind; a metric
  with no target shown as reported; the trend with live and blocked runs marked; the failures with question,
  expected, answer and reason; the flipped results between the last two versions; the career-fact exception
  (no answer on the page) and the public-view exception (question hidden); a live drop with its date; the
  stale notice past `EVAL_STALE_AFTER` and with no nightly run; the datasets with their counts and links; no
  active version; rows stored before the question column; both languages and the fallback to English; the
  cache header.
- **Seam 2: the eval command**, run as a subprocess on the fixture corpus with the fake provider, as the
  harness tests already do: the question text and the expected `public_ok` are stored; the three new metrics
  are computed and reported per language; the nightly mode stores a `nightly` run, never links it, and opens
  and closes `eval_regression`. The real numbers come from runs with real models, outside the test suite.
- **Seam 3: the snapshot pull command**, run as the retention command is, against a fake LangSmith server: a
  good pull adds its snapshots; a failed one logs and keeps the last; no key, no call.
- **The visual layer** (layout at 390, 820 and 1536 px, the trend chart) is checked by a human with a manual
  script and screenshots in the task folder, as in F02.
- **Prior art:** `tests/dashboard/test_activity_page.py` and `test_budget_page.py` (a page over seeded rows),
  `tests/dashboard/test_snapshots.py` (the pull against a fake server), and the eval harness tests under
  `tests/evals/`.

## Out of scope

- Running evals on demand from the page; online judging of live answers (PRD non-goals).
- Comparison of models, providers and rerankers (Phase 2); the per-stage model eval round of F02-T14 is
  published on the site's blog, not here.
- The blocked attempts page (F04); the attack set's results appear here as eval results.
- Production infrastructure: installing the nightly timer on the VPS, the CloudFront behavior and Caddy
  routing of `/dash/evals` (as in F02).
- The CI eval job and the noise-band rule of the PR gate (LLD "Open questions").
- Visitor feedback on answers.

## Notes

- **PRD wording to confirm:** PRD S5 says pre-release runs "use the paid endpoints of the same models". LLD
  "6.12 Eval run" runs them on the API's models file, whose chains end in one paid entry within
  `EVAL_RUN_BUDGET_USD`, and the owner may move a paid model to the front of the chains after F02-T14's
  round. The page's sentence says what the runs actually do; the PRD line is the owner's to update.
- **PRD evaluation strategy, "checked automatically after each run":** the page reads the stored metrics and
  never recomputes them, and seam 1 proves the rendered numbers equal the stored ones; no separate check runs
  after each run.
- Before launch, the page shows the runs of F02-T13 and F02-T14 and the first nightly runs.
- Decisions a task may settle: the libraries for the new metrics, the nightly subset, what the page shows of
  the LangSmith snapshots, and the targets of the new metrics (with the owner).
