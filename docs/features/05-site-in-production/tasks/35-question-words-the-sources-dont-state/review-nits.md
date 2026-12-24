# F05-T35 review nits

Recorded for a later cleanup task, not fixed here (AGENTS.md, "Review findings").

- `packages/core/src/rag_core/services/question_words.py`: `QuestionWords.marked` re-reads the passages for
  each claim, and `hold_to_question` runs the language detector on a passage once per claim that cites it.
  Measured under 5 ms per answer. Suggested fix: compute each passage's forms and language once per answer.
  (simplify, efficiency angle)
- `packages/core/src/rag_core/services/question_words.py`: `_fold` and `guard._squash` both fold text, with
  different rules (accents only vs. accents and look-alike letters). Suggested fix: a shared text helper module
  with both, named for what each keeps. (simplify, reuse angle)
- `tests/evals/test_harness.py`: `_tag` spells a case id with `_` between letters so the question-word check
  can't read the id as a word. Suggested fix: tag claims with a number instead of the case id. (simplify,
  simplification angle)
- `packages/core/src/rag_core/services/question_words.py`: `Marked` could be a `NamedTuple` or a plain tuple.
  Suggested fix: keep the dataclass unless a second field user appears. (simplify, simplification angle)
- `tests/core/test_question_words.py`: the parametrized cases repeat the same `marked(...) == 0` shape as
  single tests further down. Suggested fix: merge them into one table per expectation. (simplify)
- `packages/core/src/rag_core/agent/nodes.py`: `_publish_claims` takes `language` and pieces of `ctx` as
  arguments. Suggested fix: pass `ctx` alone once a third caller appears. (simplify, simplification angle)
