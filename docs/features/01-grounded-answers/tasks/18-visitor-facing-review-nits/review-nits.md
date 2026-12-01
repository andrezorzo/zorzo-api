# Review nits

Nits found in the F01-T18 reviews. None was fixed in the task; they wait for a cleanup task.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/api/test_cache.py` (`test_a_degraded_question_keeps_the_mirrored_document_in_its_own_language`) | The test never checks its premise, that `faq-en` has the better fused hit with no language; a fixture change could make it pass with `lang` dropped. `tests/api/test_ask.py`'s mirrored test has the same gap. | Add a control: search the mirrored database with `lang=None` and assert `faq-en` is kept. |
| `tests/ingest/test_corpus_values.py` | "every citation valid" / "todas as citações válidas" states `citation_validity: 1.0`, which has no row. | Add a row that requires 1.0 for that wording. |
| `tests/ingest/test_corpus_values.py` (`[value] = {...}`) | When two keys stated as one value differ, the failure is a bare unpacking `ValueError` that names no document or key. | Build the set and assert it has one value, naming the document, language and keys. |
| `packages/core/src/rag_core/services/search_only.py` (`_detected`) | No test covers a detector that raises in a degraded run (it must end search-only, with no `cache` stage). | A degraded API test with a raising detector, asserting `degraded` and `done`. |
| `docs/lld.md` (values table, `LANGUAGE_DETECT_MIN`) | The row says full questions read 0.88 or more; short Portuguese questions read lower ("Tem LinkedIn?" `pt` at 0.34, "Qual o stack do site?" `ia` at 0.26). | Correct the measurement in the row and in 6.9; the gap is in `language-detection-residual-risk.md`. |
| `packages/core/src/rag_core/services/search_only.py` (`run_degraded`) | No test proves `run_degraded` passes `limits.language_detect_min` to the detector; dropping it passes every test. | A degraded test with a short follow-up ("e o S3?") on the mirrored corpus, asserting the `en` twin is not forced. |
| `docs/lld.md` (ports table, `LanguageDetector`) | The row lists `detect` with input "Text" only; the port now takes `min_score` and returns none below it. | Update the row through the `lld` skill. |
| `tests/core/test_guard.py` (AC1 test) | `faq[faq.index("Through LinkedIn"):]` takes the rest of the file, the no-hosts check uses a literal, and `faq-pt` is not checked. | Slice to the sentence's period, check the text read from the FAQ, parametrize over en and pt. |
| `config/limits.yaml` (`language_detect_min`), `limits.py` | The comment repeats the measurement the LLD values row owns. | Point to LLD "6.9 Answer cache" like the cache entries. |
| `docs/lld.md` (values table) | The `LANGUAGE_DETECT_MIN` row splits `CACHE_SIMILARITY` from `CACHE_TTL`. | Move it below `CACHE_TTL` or next to the degraded-mode rows. |
