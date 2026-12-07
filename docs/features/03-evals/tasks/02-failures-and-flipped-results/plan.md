# Plan for F03-T02: Failures and flipped results

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

The eval run starts storing each case's question text and, for `public_view` cases, the expected `public_ok`
(two nullable `eval_results` columns, one additive migration). `/dash/evals` gains two sections after the
results by layer: the failed rows of the current run, grouped by dataset, and the cases whose verdict flipped
against the previous version's run, side by side. A career-fact row never shows the expected or the given
answer; a `public_view` case expecting `public_ok` false shows its question as hidden. The previous version's
run follows the owner's new rule (only a run that let a version go live). It builds on F03-T01's page,
`current_run` and `previous_run`.

## Criteria

### AC1

**Mark:** integration test

**Scenario:** Given the fixture corpus and the fake provider, when the eval command stores a full run, then
every `eval_results` row holds its case's question (for the `multi_turn` case, the last turn's question), and
the `public_view` rows hold the case's expected `public_ok` (true or false) while every other row holds null.
Given the database after the migration, when a row is inserted with the column list of the image before it
(no question, no expected `public_ok`), then the insert succeeds and both columns are null, with no default.

**Planned test:** integration, `tests/evals/test_harness.py`, "a run stores per-language metrics and per-case
results" (extended with the two columns); `tests/schema/test_migrations.py`, "an eval result written without
the question still inserts".

### AC2

**Mark:** HTTP test

**Scenario:** Given a current run with passing rows and failed rows in two datasets (failed in more than one
layer for one case), one failed row stored before the new columns (no question), when the visitor opens
`/dash/evals`, then the failures section lists only the failed rows, grouped by dataset in the catalog's
order, each with its layer, question, expected, answer and reason as stored; the row with no question shows
its case id in its place. Given a current run with no failed row, then the section says no case failed.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "the failures list each failed row of the
current run" and "a run with no failure says so".

### AC3

**Mark:** HTTP test

**Scenario:** Given a current run and the previous version's run (by the rule in "Decisions") where one case
passed before and fails now in one layer, one failed before and passes now, one has the same verdict in both,
one exists only in the current run and one only in the previous run, when the visitor opens `/dash/evals`,
then the flipped section lists exactly the first two, each with its question and, side by side, the previous
and the current verdict, reason and answer, with both runs' corpus versions named. Given no previous
version's run, then the section says there is no earlier version to compare with. The rule itself is proved
on `previous_run`: a linked run of a retired version is found; a linked run of a rejected version, an
unlinked run and a `nightly` run are skipped; a run created after the current one is ignored; with two runs
of the same `created_at`, the lower `id` counts as earlier.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "the flipped results list the cases whose
verdict changed" and "with no earlier version there is nothing to compare"; the existing direct test
"the previous run is the newest earlier run of another version or models" rewritten as "the previous run is
the newest earlier run that let a version go live".

### AC4

**Mark:** HTTP test

**Scenario:** Given a failed `facts` row (`career_fact` true) with an expected and a given answer, and a
`facts` case whose verdict flipped, when the visitor opens `/dash/evals`, then both lists show the case's
question and reason and neither the expected nor the given answer appears anywhere in the page; the row still
holds its answer in `eval_results.answer`.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "a career fact never shows its answers".

### AC5

**Mark:** HTTP test

**Scenario:** Given a failed `public_view` row expecting `public_ok` false and a flipped `public_view` case
expecting `public_ok` false, both with their question stored, when the visitor opens `/dash/evals`, then both
lists show the trace page's placeholder ("[hidden: not shown in public]") in place of the question, the
question text appears nowhere in the page, and a `public_view` case expecting `public_ok` true shows its
question.

**Planned test:** HTTP, `tests/dashboard/test_evals_page.py`, "a question meant to be hidden is hidden in
both lists".

### AC6

**Mark:** human review

**Scenario:** Given a throwaway database seeded from a real stored run with failures and a previous version's
run, the reviewer opens `/dash/evals` at 390, 820 and 1536 px and in Portuguese at 390 px, and finds the
failures and flipped sections readable (one card per row below 720 px, long answers folded), with no sideways
scroll at 360 px. Screenshots and the manual script go in the task folder (`manual-check.md`).

### AC7

**Mark:** document

**Scenario:** The reviewer opens `docs/lld.md` and finds, in "4. Data" (`eval_results`) and in "6.12 Eval
run", the question and expected `public_ok` columns as stored by the run, and in "8. Client", "Dashboard
pages", "Evals figures", the failures, flipped results and the previous run rule.

## Contract

### eval_results · zorzo · altered

| Column | Type | Null | Default | Note |
| --- | --- | --- | --- | --- |
| `question` · new | `text` | yes | none | The case's question as asked; the last turn's for `multi_turn`; null in rows stored before this task |
| `public_ok_expected` · new | `boolean` | yes | none | The case's `expect.public_ok`, in `public_view` rows only; null elsewhere and in rows stored before this task |

No key, index or constraint changes. The migration is Django's (`apps/dashboard/data/migrations/0010_…`),
additive, no `CHECK`.

### GET /dash/evals · altered

| Item | Before | After |
| --- | --- | --- |
| Success response | The current run's results and the datasets, or "no results yet" | Also the failures of the current run and the flipped results against the previous version's run (or the state saying there is none), between the results and the datasets |

Everything else about the route is unchanged (F03-T01 plan, "Contract").

## Contract verification

- `eval_results.question` and `public_ok_expected` written by a stored run: AC1.
- Both columns nullable with no default (the image before inserts): AC1.
- `GET /dash/evals` 200 with the failures: AC2; with no failure: AC2.
- 200 with the flipped results; with no previous version's run: AC3.
- No answer of a career fact on the page: AC4. No hidden question on the page: AC5.

## Decisions

- **No library to choose:** no infrastructure; two columns, the harness's row, a view and a template. No new
  dependency.
- **The previous version's run is a run that let a version go live (owner's decision, 2026-12-04, option
  A):** the newest `eval_runs` row that is the `eval_run_id` of a corpus version whose status is `active` or
  `retired`, of another corpus version than the current run's, created before the current run; on an equal
  `created_at` the lower `id` counts as earlier. It replaces F03-T01's rule (the newest earlier `pre_release`
  run with another corpus version or `model_config_version`), which could compare against a rejected
  candidate visitors never used and skipped runs written in the same transaction. Cost, accepted: locally,
  with versions activated outside the gate, there is usually no previous run, and the section says so; once
  `retention` deletes a retired version's row, its run stops counting. The models version no longer marks a
  boundary, since only a corpus version goes live through the gate. The spec's "Flipped results" line changes
  with this plan.
- **Column names:** `question` and `public_ok_expected`, the latter matching the harness's
  `public_ok_expected` score field. Both nullable, no default, so the previous images' inserts keep working
  during a deploy and old rows read as "stored before".
- **The question stored is the one sent to the agent:** `case.question`, or the last turn's question for a
  `multi_turn` case (the turn the case's verdict is about); earlier turns aren't stored, as the trace pages
  don't show them either.
- **Every layer's row carries the question**, not only `end_to_end`, so a failed retrieval row shows its
  question without joining another row.
- **A failure is one row:** each failed `eval_results` row of the current run, with its layer, so a case
  failing in two layers shows twice; grouped by dataset in the catalog's order, then by case id, then layer
  (retrieval, generation, end to end). Every failed row is listed, including the failed measurements (their
  reason says so).
- **A flipped case is one (dataset, case id, layer):** its question comes from the current row, else the
  previous one, else the case id. Each side shows its verdict, reason and answer; the expected shows once,
  from the current row.
- **The two exceptions are applied in the view, before the template:** a career-fact row's expected and
  answer are never passed to the template; a row with `public_ok_expected` false gets no question text, only
  the placeholder flag. The template can't print what it never receives.
- **The placeholder is the trace page's** ("[hidden: not shown in public]", already in the catalogs).
- **Long texts fold:** the expected and the answer of a row sit in a `<details>` element (closed by default,
  no JavaScript), since answers run to several paragraphs; the question and the reason stay visible.
- **Order on the page:** run header, results by layer, failures, flipped results, datasets (F03-T01's section
  order, with tasks 03, 05 and 06 slotting in their places later).
- **Page tests seed rows with SQL**, as F03-T01's; the harness test reads the stored columns after a fake run.
- **Failed measurements are listed with the other failures (owner's decision, 2026-12-04):** each with its
  reason, so the page shows which cases to rerun; a run like local run 3 (85 unmeasured) shows them all.
- **The LLD and spec text this plan adds (owner's decision, 2026-12-04):** approved as written.

## Files and interfaces

- `apps/dashboard/data/models.py`: `EvalResult.question` (`TextField(null=True)`),
  `EvalResult.public_ok_expected` (`BooleanField(null=True)`).
- `apps/dashboard/data/migrations/0010_eval_result_question.py` (new): the two `AddField`s.
- `packages/core/src/rag_core/ports/__init__.py`: `EvalResultRow.question: str | None = None`,
  `EvalResultRow.public_ok_expected: bool | None = None`.
- `packages/core/src/rag_core/adapters/eval_store.py`: `INSERT_RESULT` writes both.
- `packages/core/src/rag_core/evals/runner.py`: the three row builders fill both from the case.
- `apps/dashboard/pages/evals.py`: `previous_run(current)` with the new rule; the failures and flipped rows
  (`_failures(run)`, `_flipped(current, previous)`) with the two exceptions applied.
- `apps/dashboard/pages/templates/pages/evals.html`: the two sections.
- `apps/dashboard/pages/static/pages/styles.css`: the two lists and their cards.
- `apps/dashboard/pages/locale/pt/LC_MESSAGES/django.po` and `django.mo`: the new strings.
- `tests/dashboard/test_evals_page.py`, `tests/evals/test_harness.py`, `tests/schema/test_migrations.py`.

## Existing tests that change

- `tests/dashboard/test_evals_page.py`, "the previous run is the newest earlier run of another version or
  models": rewritten for the new rule (AC3).
- `tests/evals/test_harness.py`, "a run stores per-language metrics and per-case results": also asserts the
  two columns (AC1).
- `tests/schema/test_migrations.py`, "API reflection matches the migrations": unchanged, but now covers the
  two columns (the core's reflected table must match).

## Data change

None. Rows stored before the migration keep null in both columns; the page shows their case id.

## Updated documents

- `docs/features/03-evals/spec.md`, "Flipped results": the previous version's run is the newest earlier run
  that let a version go live.
- `docs/lld.md`, header: date.
- `docs/lld.md`, "4. Data", `eval_results`: the question and the expected `public_ok` (planned, F03-T02).
- `docs/lld.md`, "6.12 Eval run", "Pass" (what a stored run holds): each row's question and, in `public_view`,
  the expected `public_ok` (planned, F03-T02).
- `docs/lld.md`, "8. Client", "Dashboard pages", "Evals figures": the previous run rule replaced; the
  failures and flipped results with the two exceptions (planned, F03-T02).
