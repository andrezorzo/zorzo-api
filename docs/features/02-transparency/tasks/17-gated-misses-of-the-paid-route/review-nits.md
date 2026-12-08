# F02-T17 review nits

Recorded from the simplify review (2026-12-08), for a later cleanup task.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/agent/nodes.py` (`_checked_route`), `packages/core/src/rag_core/services/route.py` | The core corrects `route()`'s `public_ok` and `language` in the graph node, so another caller of `route()` would get the model's unchecked values. Only `route_step` calls it today. | Give `route()` the redactor and the detector and return the checked `RouteResult` from it. |
| `packages/core/src/rag_core/agent/nodes.py` (`_in_another_language`), `packages/core/src/rag_core/evals/metrics.py` (`language_matches`) | Two rules decide whether a text is in a language: the agent ignores readings outside the domain below `LANGUAGE_DETECT_MIN`, the eval defers readings outside the domain below `FOREIGN_LANGUAGE_MIN`. They can drift. | One core function over the ranked readings, used by both, with the thresholds kept apart. |
| `packages/core/src/rag_core/services/answer_cache.py` (`skips`), `packages/core/src/rag_core/services/redact.py` (`personal_data`) | The cache skip reads `rag_core.pii.personal_data` on the raw question; `public_ok` reads the redactor's canonical text. Both are the same detectors and allowlist, but a question hidden only after decoding (entities, hidden characters) is hidden without skipping the cache. | Have the cache's skip call `Redactor.personal_data`. |
| `packages/core/src/rag_core/agent/nodes.py` (`route_step`) | The question is scanned for personal data in `_checked_route`, and the standalone question is redacted again in `begin_turn`: two scans when they are the same text. | Reuse the scan when the standalone question equals the question. |
| `packages/core/src/rag_core/agent/nodes.py`, `packages/core/src/rag_core/evals/runner.py` | The claims' texts are joined with a space in `_in_another_language` and in the runner's generation row. | A `claims_text(claims)` helper in `rag_core.services.verification`. |
| `packages/core/src/rag_core/evals/runner.py` (`EvalWiring`) | `foreign_language_min` and `languages` travel as two fields of `EvalWiring` used only by the language match. | One `LanguageMatch(languages, foreign_min)` value on the wiring. |
| `domains/zorzo/src/domain_zorzo/evals/faults.yaml` | Rewording the résumé cases makes the fault reachable, but a production question worded as a summary may still skip `get_document` on the paid route, which no case measures. | A `tools` case with the summary wording expecting `get_document`. |
