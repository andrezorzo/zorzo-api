# Plan for F03-T01: Evals page with the current results

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The public page `/dash/evals`, read from `eval_runs`, `eval_results` and `corpus_versions`: the current
pre-release run of the active version with each stored metric per layer and language, one plain sentence per
metric, and the datasets with their case counts and links. It fixes the metric catalog, which run is current
and which is the previous version's, and the page's sections for tasks 02 to 06. It reuses the base template,
panels, table-to-cards pattern and headers of the other pages (F02-T01, T06, T09). No harness change.

## Criteria

### AC1

**Mark:** HTTP test

**Scenario:** Given an active corpus version linked to a stored `pre_release` run whose metrics hold, per
language, a gated metric that passed, one that failed, a reported metric with no target, a gated metric with
no case (`n` 0, no value), the nested cross-lingual metrics and two failed-to-measure cases, plus an older run
of the same version and a newer run of another version, when the visitor opens `/dash/evals`, then the page
answers 200 and shows the linked run (not the older nor the other version's): its date, corpus version and
models version (first 12 hex), the run's verdict and "2 cases failed to measure"; each metric's value, target,
pass or fail and `n` as stored, formatted by its unit (share as a percentage, count as a number, time in ms),
the reported metric as reported, and the metric with no case as not measured and failed. Given an active
version with no linked run but stored `pre_release` runs of it (a local activation), then the newest of them
is shown, marked as not the activation's run.

Also proved here, as on every dashboard page: the cache header and the security headers, no inline script or
style, and a stored metric name holding HTML shown as text.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "the page shows the active version's linked
run as stored", "a local activation without a linked run shows its newest run" and "the evals page keeps the
rules of every page".

### AC2

**Mark:** HTTP test

**Scenario:** Given the run of AC1, when the visitor opens `/dash/evals`, then the metrics are grouped under
retrieval, generation and end to end, each row showing the English and the Portuguese result side by side,
its plain sentence and a link to LLD "6.12 Eval run" in the public repository; a metric name the catalog
doesn't know is shown as stored under "other", with no sentence.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "metrics are grouped by layer with both
languages" and "an unknown metric is shown as stored".

### AC3

**Mark:** HTTP test

**Scenario:** Given the current run with `eval_results` rows of four datasets (several layers per case), when
the visitor opens `/dash/evals`, then each dataset of the catalog is listed with its description, its number
of cases (distinct case ids of the current run, layers not counted twice) and a link to its file in the
public repository under the run's domain; a catalog dataset with no row shows no count; the sentence about
anonymized and reviewed visitor questions is on the page.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "the datasets list their cases and link to the
repository".

### AC4

**Mark:** HTTP test

**Scenario:** Given no active version, or an active version with no stored `pre_release` run, when the visitor
opens `/dash/evals`, then the page answers 200, says there are no results yet and still lists the datasets
with their descriptions and links, without counts.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "no results yet still lists the datasets".

### AC5

**Mark:** HTTP test

**Scenario:** Given the run of AC1, when `/dash/evals` is opened with `?lang=pt`, then the interface text
(headings, sentences, units, dataset descriptions) is Portuguese with `<html lang="pt">` and
`Content-Language: pt`; with `?lang=en`, no `lang`, `?lang=xx`, `?lang=PT` or an empty `lang`, it is English;
each language links to the same page in the other; the top bar shows the "Evals" tab as the active one.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "the interface follows lang" (one case per
value, as in `test_sources_page.py`).

### AC6

**Mark:** Human review

**Scenario:** Given seeded runs that fill every section, when the visitor opens `/dash/evals` at 390, 820 and
1536 px, then the page reads well: metric rows become cards below 720 px with both languages inside, the
"Evals" tab is active, and there is no sideways scroll at 360 px. The screenshots and the seed script are in
the task folder.

### AC7

**Mark:** Document

**Scenario:** In the task's PR, LLD "8. Client", "Dashboard pages", `/dash/evals` row is `existing` for the
current results and datasets, with the parts tasks 02 to 06 deliver still named as planned.

## Contract

### GET /dash/evals · new

| Item | What it is |
| --- | --- |
| Authentication | Public |
| Path and query parameters | `lang`: `en` or `pt`, optional; anything else is English |
| Request body | None |
| Incoming headers | None read |
| Success response | `200 text/html; charset=utf-8`: the current run's results and the datasets, or the "no results yet" state with the datasets |
| Response headers | The pages' own: `Cache-Control: public, max-age=<DASH_CACHE_TTL>`, the security headers, `Content-Language: en \| pt` |
| Errors | None of its own: the page has no input to refuse, and no result is a 200 state |

No table, column or stream event changes.

## Contract verification

- `GET /dash/evals` 200 with the active version's linked run, as stored: AC1.
- 200 with a local activation's newest run: AC1.
- Layers, both languages, sentences, LLD link, unknown metric: AC2.
- Datasets with counts and links: AC3.
- 200 with no results: AC4.
- `lang` and its fallback, `Content-Language`, active tab: AC5.
- Cache and security headers, no inline script or style, escaped stored text: AC1 ("the evals page keeps
  the rules of every page").

## Decisions

- **No library to choose:** the task builds no infrastructure; it is one Django view over the `data` app's
  models, a template, a catalog module and translation entries. No new dependency.
- **The current run is the active version's linked run** (`corpus_versions.eval_run_id`): the run that let
  visitors' version go live, so the page shows the numbers it was released with (spec "Current results").
  Production never activates without one (LLD "6.1 Corpus version"); a local activation without one shows
  the newest stored `pre_release` run of the active corpus version, marked as such, so the page can be seen
  locally. A newer run of the same version that wasn't linked (a candidate's models change still under
  evaluation) is not current.
- **The previous version's run** (consumed by 02): the newest stored `pre_release` run created before the
  current one with another corpus version or `model_config_version`. Written here as one function, so 02 and
  05 read it instead of deciding again.
- **The metric catalog is interface data in the dashboard** (it can't import the core's, ADR 0015): each
  metric's stored name, layer, unit (`share`, `count`, `ms`) and plain sentence, in the order of LLD "6.12",
  "Layers and metrics". Task 04 adds its three entries. A stored name outside the catalog is shown as stored
  under "other", so a harness metric added before its catalog entry never disappears from the page. The
  cross-lingual metrics (nested in the stored JSON) are rows of the retrieval layer.
- **Values are shown, never recomputed:** value, target, verdict and `n` come from `eval_runs.metrics` as
  stored; only the formatting is the page's (a share to one decimal percent, a count as an integer, ms as an
  integer). A gated metric with no value shows "not measured" and its stored verdict (fail).
- **The run header shows the verdict and the failed-to-measure count** (`metrics.failed_to_measure`), since a
  run fails on a failed measurement (LLD "6.12", "Pass"): without it a page of passing metrics under a failed
  run would read as a contradiction.
- **The run's identity:** created date (UTC, `YYYY-MM-DD HH:MM`), corpus version, and the first 12 hex of
  `model_config_version`, as the eval set version is shortened.
- **Links to the public repository** use one constant, `https://github.com/andrezorzo/zorzo-api/blob/main/`:
  the metric definitions link to `docs/lld.md#612-eval-run`; each dataset to
  `domains/<domain>/src/domain_<domain>/evals/<dataset>.yaml`, the domain read from the run's eval set name
  (`eval_runs.dataset`, `<domain>@<hash>`), since the dashboard has no `DOMAIN` setting. With no run, the
  datasets link under `zorzo`, the only domain deployed. Links point to `main`, not the run's commit, which
  the run doesn't store.
- **Dataset counts come from the stored rows** (distinct `question_id` per `dataset` in the current run), so
  the page never reads the YAML files. The catalog holds the seven dataset names and a one-sentence
  description each.
- **The page's sections, in order** (the sections later tasks fill are not rendered until they exist): the
  run header; the pre-release results by layer; the live block (05); the trend (03); failures and flipped
  results (02); LangSmith figures, if 06 keeps any; the datasets. The "Evals" tab joins the top bar between
  "Overview" and "Sources" (`active_tab` `evals`).
- **Layout:** one table per layer, a row per metric with the sentence and an English and a Portuguese cell
  (value, target, a pass or fail mark with its text, `n`); below 720 px each row is a card with both
  languages. Tokens, panels and breakpoints from `styles.css`; no JavaScript of its own.
- **Page tests seed rows with SQL** into a database made by `create_migrated_database()`, as
  `test_budget_page.py` does, since the schema is the contract between the eval command and the page.
- **The current run is the linked run, not the newest run of the active version (owner's decision,
  2026-12-04):** the page shows the numbers the version was released with.
- **The LLD "Evals figures" text added by this plan (owner's decision, 2026-12-04):** approved as written.

## Files and interfaces

- `apps/dashboard/pages/evals.py` (new): `evals_page(request: HttpRequest) -> HttpResponse`;
  `current_run() -> tuple[EvalRun | None, bool]` (the run and whether it is the linked one);
  `previous_run(current: EvalRun) -> EvalRun | None`; the row shapes of the metrics and datasets.
- `apps/dashboard/pages/eval_catalog.py` (new): `METRICS` (name → layer, unit, sentence), `DATASETS` (name →
  description), `REPO_URL`.
- `apps/dashboard/pages/urls.py`: `path("evals", evals.evals_page, name="evals")`.
- `apps/dashboard/pages/templates/pages/evals.html` (new), extending `base.html`.
- `apps/dashboard/pages/templates/pages/base.html`: the "Evals" tab.
- `apps/dashboard/pages/static/pages/styles.css`: the metric table and its cards.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`: the page's strings.
- `apps/dashboard/AGENTS.md`, "Commands": the evals page test.
- `tests/dashboard/test_evals_page.py` (new).

## Existing tests that change

None. The other pages gain a tab in the top bar; their tests don't assert the tab list.

## Data change

None.

## Updated documents

- `docs/lld.md`, header: date.
- `docs/lld.md`, "8. Client", "Dashboard pages": a new "Evals figures" bullet (planned, F03-T01) with the
  current and previous run rules, the run header, values as stored, the catalog and "other", the dataset
  counts and the repository links. The `/dash/evals` row stays `planned`.
- `docs/roadmap.md`: F03 "in progress" (its first plan commit).
- `task.md`: Status "in progress".
