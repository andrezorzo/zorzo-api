# Review nits — F03-T02

Recorded for a later cleanup task; none blocks this task.

## simplify

- `apps/dashboard/pages/evals.py`, `previous_run`: the "version went live" condition (`active` or `retired`
  with a linked run) is an `Exists` in the page layer. Suggested fix: a `CorpusVersion` queryset method, so
  task 05 reads it instead of rebuilding it.
- `apps/dashboard/pages/templates/pages/eval_question.html`: the hidden-question markup repeats
  `trace.html`'s (same class and msgid). Suggested fix: one shared include for the placeholder.
- `tests/evals/test_harness.py`, `_assert_questions_stored`, and `tests/schema/test_migrations.py`, the new
  migration test: a few asserts are implied by others (the non-`public_view` null set; the `information_schema`
  default check next to the null insert). Kept as explicit AC1 evidence; drop them in a cleanup if wanted.
