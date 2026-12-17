# Review nits (F05-T19)

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `tests/api/test_startup.py` | `_HungEmbedder` and `_RecordingEmbedder` join `tests/core/test_suggestion.py`'s `Flaky` as embedder fakes written per file (simplify, reuse). | Move the embedder fakes to `tests/fakes/` if a third file needs one. | open |
| `tests/api/test_startup.py` | The hung-embed test times `_warm_suggestions` with a wrapper and a `took` list, the same shape as the tools' warm-up test (simplify). | Extract one helper that times a startup warm-up, used by both tests. | open |
| `tests/core/test_suggestion.py` | `HANG_S` is a second "far past the test" constant beside `test_startup.py`'s `SLOW_WARM_UP_S` (simplify). | Share one constant in a tests helper module. | open |
