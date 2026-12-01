# Review nits

Nits found in the F01-T18 reviews. None was fixed in the task; they wait for a cleanup task.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/api/test_cache.py` (`test_a_degraded_question_keeps_the_mirrored_document_in_its_own_language`) | The test never checks its premise, that `faq-en` has the better fused hit with no language; a fixture change could make it pass with `lang` dropped. `tests/api/test_ask.py`'s mirrored test has the same gap. | Add a control: search the mirrored database with `lang=None` and assert `faq-en` is kept. |
| `tests/ingest/test_corpus_values.py` | "every citation valid" / "todas as citações válidas" states `citation_validity: 1.0`, which has no row. | Add a row that requires 1.0 for that wording. |
| `tests/ingest/test_corpus_values.py` (`[value] = {...}`) | When two keys stated as one value differ, the failure is a bare unpacking `ValueError` that names no document or key. | Build the set and assert it has one value, naming the document, language and keys. |
| `packages/core/src/rag_core/services/search_only.py` (`_detected`) | No test covers a detector that raises in a degraded run (it must end search-only, with no `cache` stage). | A degraded API test with a raising detector, asserting `degraded` and `done`. |
