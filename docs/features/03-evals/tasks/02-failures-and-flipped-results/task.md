# 02: Failures and flipped results

**Status:** in progress

**What to build:** A technical evaluator sees on `/dash/evals` the questions that failed in the current run, each with the question, the expected result, the answer given and the reason, and the questions whose result changed against the previous version, with both results side by side. A failed career-fact question shows only the question and the reason; a public-view question meant to be hidden shows as hidden. The eval run now stores each case's question text and, for public-view cases, the expected `public_ok`; the owner still reads every wrong answer in the admin (spec "Failures of the latest run", "Flipped results", the two exceptions, "Schema change").

**Decisions owned:**
- The new `eval_results` columns: the question text and the expected `public_ok` (additive, nullable).

**Decisions consumed from other tasks:**
- The current and previous runs, and the page's sections (01).

**Blocked by:** 01 Evals page with the current results.

- [ ] **AC1** · An eval run stores each case's question (the last turn's in `multi_turn`) and, for `public_view` cases, the expected `public_ok`; the migration is additive and backward compatible with the previous images.
- [ ] **AC2** · The page lists each failed row of the current run, grouped by dataset, with question, expected, answer and reason; a row stored before the new columns shows its case id instead of the question.
- [ ] **AC3** · The flipped results list the cases whose verdict differs between the current run and the previous version's run, matched by dataset, case id and layer, with both results side by side; a case in only one of the runs isn't listed.
- [ ] **AC4** · A row with `career_fact` true never shows the expected or the given answer, in either list; the answer stays in `eval_results.answer`.
- [ ] **AC5** · A `public_view` case expecting `public_ok` false shows its question as hidden, never as text, in either list.
- [ ] **AC6** · The new sections are checked at 390, 820 and 1536 px with screenshots in the task folder.
- [ ] **AC7** · LLD "4. Data" and "6.12 Eval run" record the new columns.
