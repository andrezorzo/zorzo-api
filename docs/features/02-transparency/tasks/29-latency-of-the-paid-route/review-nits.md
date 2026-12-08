# F02-T29 review nits

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/evals/metrics.py` (`ANSWER_STEP`) | A fourth copy of a step name by value (`ROUTE_STEP`, `TOOLS_STEP` in `evals/runner.py`, `TOOL_STEP` in `services/trace.py`); `agent/nodes.py` names the `answer` stage with a bare literal, so a rename there leaves `before_answer` silently empty. | Move the step names next to `TOOL_STEP` in `services/trace.py` and use them in `agent/nodes.py` and the evals. |
| `tests/evals/test_runner.py` (step latency tests) | `CaseScore(...)` built by hand four times with the same positional arguments. | Reuse `test_metrics.py`'s `_timed` helper or a shared factory. |
| `packages/core/src/rag_core/evals/runner.py` (`degraded_reason`) | Taken from any `degraded` event of the last turn, so a turn that degraded and then ended `error` counts under `degraded <reason>`. | Set it only when the outcome is `degraded`, or check the outcome in `degraded_reasons`. |
| `tests/evals/test_runner.py` | No test runs the path from a real run's trace to `CaseScore.spans` and the summary's `step_latency`. | One harness assertion that an end-to-end run over the fakes gives a non-empty `step_latency.steps` with `answer`. |
| `packages/core/src/rag_core/evals/runner.py` (`report_lines`) | Count lines say "1 cases", "1 spans", as the tool line's "1 calls". | Pluralize by n. |
