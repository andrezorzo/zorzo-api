# Review nits: F02-T21

Nits from the simplify review of the code PR, for a later cleanup task.

| File | Problem | Suggested fix | Status |
| --- | --- | --- | --- |
| `tests/core/test_faults.py`, `test_judge.py`, `test_metrics.py`, `test_conversation.py`, `test_prompts.py`, `test_models_config.py`, `test_gateway.py`, `test_alerts.py`, `test_question.py`, `test_retrieval.py` | About ten test files each define their own `LIMITS = load_limits(...)`, next to `tests/fakes/agent.py`'s. | One shared `LIMITS`. | fixed in zorzo-api #298 (F05-T17) |
| `tests/api/test_ask.py` | A local `Recorder` duplicates `tests.fakes.agent.Recorder`. | Use the shared one. | fixed in zorzo-api #298 (F05-T17) |
| `tests/core/test_answer_deadlines.py` | `RecordingGateway` grew the `stream_fails` and `before_failing` flags. | Two small fakes. | fixed in zorzo-api #298 (F05-T17) |
| `tests/conftest.py` (`build_app`) | The `ToolCalls` default reply sits mid-wiring, with its constants far above. | Keep the default responders in `tests/fakes/openrouter.py`. | fixed in zorzo-api #298 (F05-T17) |
| `domains/zorzo/src/domain_zorzo/corpus/` (the posts) and `tests/ingest/test_corpus_posts.py` | The posts cite production code by line number, which forces line-preserving edits (`main.py`, `openrouter.py`). | Cite symbols instead of lines. | dropped (owner, 2026-12-17): citing symbols changes corpus text visitors read (a new ingest) and the reference form the LLD fixes (F05-T17) |
