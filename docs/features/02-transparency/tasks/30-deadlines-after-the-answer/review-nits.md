# F02-T30 review nits

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/agent/nodes.py` (`repair_step`, `_ask_contract`, `_asked_in_language`) | Each call after the draft must remember `deadline_at=ctx.after_answer`; `ctx.call` defaults to the request's deadline, so a new call after the draft gets the old behavior silently. | A deadline chosen by the step (e.g. `ctx.call` defaulting to `after_answer` for `repair` and the answer's schema-bound calls), or one test over every call after the draft. |
| `tests/core/test_answer_deadlines.py` (`Recorder`) | Third copy of the 4-line sink recorder (`tests/core/test_stream_draft.py`, `tests/core/test_graph.py`). | One shared recorder in `tests/conftest.py` or a fakes module. |
| `tests/core/test_answer_deadlines.py` (`context`) | Third full `AgentContext(...)` builder (`tests/core/test_graph.py` `agent_context`, `tests/core/test_stream_draft.py`); every new field is edited in three places. | One shared `agent_context(**overrides)`. |
| `tests/core/test_answer_deadlines.py` (`FixedLanguage`) | Third fake language detector (`English` in `tests/evals/test_runner.py`, `SpanishDetector` in `tests/api/test_cache.py`). | One shared `FixedLanguage(language)` fake. |
| `apps/evals/src/rag_evals/probe.py` (contract fallback probe) | Calls the contract fallback with the request's deadline, not `after_answer`. It measures the fallback alone, not a live run. | Leave, or pass `after_answer` if the probe should mirror the run. |
| `tests/conftest.py` (`JUDGE_SHARE_OF_RESERVE`), `tests/core/test_limits.py` | The constant sits mid-file, not after the imports; a test compares against a bare `5`. | Move the constant to the constants block; compare against the loaded `timeout_judge`. |
| `tests/conftest.py` (`answer_reserve`) | The helper returns three limits under the name of one field, hiding that it also shrinks `timeout_judge`. | Rename, e.g. `short_reserve_limits(seconds)`. |
