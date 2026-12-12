# Review nits — F03-T02

Recorded for a later cleanup task; none blocks this task.

## simplify

- `apps/dashboard/pages/evals.py`, `previous_run`: the "version went live" condition (`active` or `retired`
  with a linked run) is an `Exists` in the page layer. Suggested fix: a `CorpusVersion` queryset method, so
  task 05 reads it instead of rebuilding it.
  **Status (F02-T23):** fixed.
- `apps/dashboard/pages/templates/pages/eval_question.html`: the hidden-question markup repeats
  `trace.html`'s (same class and msgid). Suggested fix: one shared include for the placeholder.
  **Status (F02-T24):** fixed.
- `tests/evals/test_harness.py`, `_assert_questions_stored`, and `tests/schema/test_migrations.py`, the new
  migration test: a few asserts are implied by others (the non-`public_view` null set; the `information_schema`
  default check next to the null insert). Kept as explicit AC1 evidence; drop them in a cleanup if wanted.
  **Status (F02-T22):** fixed.

## code-review high, round 1

- `apps/dashboard/pages/evals.py`, `_shown`: an empty stored answer (a retrieval row with no hits stores `""`)
  counts as present, so the fold reads "expected and answer" over an empty answer. Suggested fix: treat `""`
  as missing.
  **Status (F02-T32):** fix in F02-T33
  **Status (F02-T33):** fixed.
- `apps/dashboard/pages/templates/pages/evals.html` and `eval_side.html`: a flipped career-fact row prints the
  "not shown" note three times (question cell and both sides). Suggested fix: show it once, in the question
  cell.
  **Status (F02-T24):** sent to F02-T32.
  **Status (F02-T32):** fix in F02-T33
  **Status (F02-T33):** fixed.
- `tests/dashboard/test_evals_page.py`: `FAILURES`, `FLIPPED`, `HIDDEN` and `CAREER_NOTE` sit mid-module, not in
  the constants block after the imports (PEP 8 project rule). Suggested fix: move them up.
  **Status (F02-T20):** fixed in F02-T20

## code-review high, later rounds

- `apps/dashboard/pages/evals.py`: with a current row stored by an image before the question column and a
  previous row holding the question, the failures list shows the case id (plan, AC2) while the flipped list
  shows the previous row's question (plan, "Decisions"). Both rules are plan-fixed; the text differs, the hidden
  decision doesn't. Suggested fix: the failures list falls back to the previous row's question too.
  **Status (F02-T18):** dropped: the production database starts after the column exists, and the hidden or shown decision is the same either way.
- `apps/dashboard/pages/evals.py`, `_Shown.hidden`: the field's comment says the flag comes from
  `_hides_question`; it now comes from the per-case set `_hidden_cases` builds. Suggested fix: point the comment
  there.
  **Status (F02-T23):** fixed.
- `packages/core/src/rag_core/evals/runner.py`, `_case_fields`: built with `dict(...)` keywords so
  `test_the_core_names_no_domain_intent` (which matches only quoted names) passes; `career_fact` is really the
  core's `eval_results` column, whose name matches the zorzo intent, and the docstring says otherwise. The
  keyword form was already used before this task. Suggested fix: exempt the column name in the test with a
  comment, or rename the column to a domain-neutral name, and fix the docstring.
  **Status (F02-T25):** fixed: docstring only; no test exemption (plan "Decisions").
