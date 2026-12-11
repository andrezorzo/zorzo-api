# Residual risk (F04-T13)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| `TRACE_LEAKS_TARGET`, `TRACE_CONSISTENCY_TARGET` and `RECOVERED_MIN` live in `rag_core.evals.metrics`, while the other gated targets live in `EvalTargets` (`config/evals.yaml`), so gated targets have two sources (T32-03). | No visitor effect, and `tests/ingest/test_corpus_values.py` holds the corpus's stated values to these constants. | The owner wanting to tune one of these targets without a code change. (F02-T32) |
| Corpus posts cite code as `path:line`, a hand-kept line number: an edit above the line breaks the reference, and the anchor check catches it only with `ZORZO_SITE_DIR` set, which CI doesn't set (T32-05). | Symbol-based references change the shared mechanism and every post's references, which visitors read. One site reference has drifted so far (`content.config.ts:312`, fixed in F02-T16). | Another site reference going stale unnoticed until a post review. (F02-T32) |
