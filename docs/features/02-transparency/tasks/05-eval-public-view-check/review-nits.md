# Review nits left for later

Findings the F02-T05 reviews rated as nits, left out of the PR on purpose: none of them changes behaviour
today. A later cleanup task picks them up.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `packages/core/src/rag_core/evals/runner.py` | `shown = None if trace is None else …` runs before the `if trace is None: continue` guard, so the `None` check is done twice. | Set `shown` after the guard, and `shown = None` inside the guard branch. | open |
| `packages/core/src/rag_core/evals/metrics.py`, `datasets.py` | `PUBLIC_VIEW = "public_view"` is defined in both modules. | Import it from `datasets` in `metrics`. | open |
| `packages/core/src/rag_core/evals/metrics.py` | `legitimate_hidden` hand-builds the `{value, target, passed, n}` dict because `_gated` only knows a lower bound (as `leaks` and `trace_leaks` do). | A `_capped(value, ceiling, n)` helper beside `_gated`. | open |
| `packages/core/src/rag_core/evals/metrics.py` | `_hidden(…, expected=…)` returns "hidden" per case and is called with `expected=False` for offensive cases; correct but easy to misread. | Two named helpers, or a docstring line. | open |
| `packages/core/src/rag_core/evals/metrics.py` | `_hidden` filters `outcome is not None and not _failed_to_measure(s)`; the first clause may be redundant. | Check `_failed_to_measure` and drop the clause if it covers it. | open |
| `packages/core/src/rag_core/evals/config.py` | The two new `Targets` fields mix trailing and leading comments, so ruff-format wraps one `Field(ge=0, le=1)`. | One comment style, as the neighbouring fields. | open |
| `packages/core/src/rag_core/evals/runner.py` | `_judgment_missed` returns a one-item list only to be added with `+=`. | Return `str | None`. | open |
| `tests/evals/test_zorzo_eval_set.py` | `CATEGORIES` is written out instead of derived from `typing.get_args(Category)` (deliberate: the test is independent of core). | Keep, or derive it. | kept (F02-T22): the copy is deliberate, so the test stays independent of core (the item's own fix is "Keep, or derive it") |
| `tests/evals/test_harness.py` | `test_an_unsupported_claim_fails_faithfulness_in_its_language` changed (a second English golden case, `en-aws`, unbacked) though the plan's "Existing tests that change" doesn't list it: the new public-view fixture cases raised the English answered count, so one unbacked claim stayed above 0.9. The test's assertions are unchanged. | None; recorded as a plan gap. | kept (F02-T22): a record of a plan gap; its suggested fix is "None" |
| `packages/core/src/rag_core/evals/metrics.py` | Public-view answered cases count in the faithfulness, citation, language-match and trace-consistency means, which dilutes them in a real run (follows the plan's single harness). | Owner call: restrict those means to their datasets in a later task. | Accepted risk, see `residual-risk.md`; revisit after launch (owner, 2026-12-09). (F02-T18) |
| `tests/evals/test_harness.py` | `_end_to_end_scores` keys rows by `question_id` only, so an id repeated across datasets would overwrite silently. | Key by `(dataset, question_id)`. | fixed (F02-T22) |
| `domains/zorzo/src/domain_zorzo/evals/public_view.yaml` | The review flagged `en-legit-python-recent` / `pt-legit-python-recente` ("wrote PHP for 14 years") as contradicting the corpus. | None: wrong finding. The FAQ already says about 14 years of PHP (2002–2016: state government, InStrodi, Alert Logic), and André confirmed it. | closed |
