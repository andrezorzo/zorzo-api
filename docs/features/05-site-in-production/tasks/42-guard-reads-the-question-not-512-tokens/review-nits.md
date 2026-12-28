# Review nits: F05-T42

From the `simplify` pass (2026-12-27), recorded for a later cleanup task.

- `tests/core/test_prompt_guard.py`, `test_a_short_question_is_not_padded_to_the_models_maximum`: the expected
  length `5` and mask `[1, 1, 1, 1, 1]` sit apart from `SHORT_QUESTION` and its "# 5 words" comment. Kept as
  literals on purpose (an expected value independent of the input); a cleanup could name the count once.
- `packages/core/src/rag_core/adapters/prompt_guard.py`, `_open`: the two-line comment on `no_padding()` could be one
  line.
