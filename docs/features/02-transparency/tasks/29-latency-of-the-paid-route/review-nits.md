# F02-T29 review nits

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/evals/metrics.py` (`ANSWER_STEP`) | A fourth copy of a step name by value (`ROUTE_STEP`, `TOOLS_STEP` in `evals/runner.py`, `TOOL_STEP` in `services/trace.py`); `agent/nodes.py` names the `answer` stage with a bare literal, so a rename there leaves `before_answer` silently empty. | Move the step names next to `TOOL_STEP` in `services/trace.py` and use them in `agent/nodes.py` and the evals. |
| `tests/evals/test_runner.py` (step latency tests) | `CaseScore(...)` built by hand four times with the same positional arguments. | Reuse `test_metrics.py`'s `_timed` helper or a shared factory. |
