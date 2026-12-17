# Review nits — F02-T50

Nits from the review rounds of the code PR (simplify, code-review high, security), for a later cleanup task.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/core/test_answer_cache.py` | Three tests build `AnswerCacheService(..., ["en"], Redactor())` with the same limits, version and embedder. | A small `service(store)` helper. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/api/test_cache.py` | The decoded-personal-data test and its degraded-mode twin repeat the same assertions (no `cache` stage, `cached` false). | A shared assertion helper. **Status (F05-T17):** fixed in zorzo-api #298 |
| `tests/core/test_trace_recorder.py` | The first-reason test derives the expected provider with `last_model.replace("m", "p")`. | A `provider` column in the parameters. **Status (F05-T17):** fixed in zorzo-api #298 |
| `packages/core/src/rag_core/services/answer_cache.py` | `skips` scans the standalone question that `route` already scanned for `public_ok`: one extra sub-millisecond pass per request. | Carry the flag on `Routed` if profiling ever shows the scans matter. **Status (F05-T17):** kept: the item's condition, a profile showing the scans matter, isn't met. |
