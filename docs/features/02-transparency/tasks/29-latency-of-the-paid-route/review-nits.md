# F02-T29 review nits

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/evals/metrics.py` (`ANSWER_STEP`) | A fourth copy of a step name by value (`ROUTE_STEP`, `TOOLS_STEP` in `evals/runner.py`, `TOOL_STEP` in `services/trace.py`); `agent/nodes.py` names the `answer` stage with a bare literal, so a rename there leaves `before_answer` silently empty. | Move the step names next to `TOOL_STEP` in `services/trace.py` and use them in `agent/nodes.py` and the evals. |
| `tests/evals/test_runner.py` (step latency tests) | `CaseScore(...)` built by hand four times with the same positional arguments. | Reuse `test_metrics.py`'s `_timed` helper or a shared factory. **Status (F02-T22):** fixed. |
| `packages/core/src/rag_core/evals/runner.py` (`degraded_reason`) | Taken from any `degraded` event of the last turn, so a turn that degraded and then ended `error` counts under `degraded <reason>`. | Set it only when the outcome is `degraded`, or check the outcome in `degraded_reasons`. |
| `tests/evals/test_runner.py` | No test runs the path from a real run's trace to `CaseScore.spans` and the summary's `step_latency`. | One harness assertion that an end-to-end run over the fakes gives a non-empty `step_latency.steps` with `answer`. **Status (F02-T22):** fixed. |
| `packages/core/src/rag_core/evals/runner.py` (`report_lines`) | Count lines say "1 cases", "1 spans", as the tool line's "1 calls". | Pluralize by n. |
| `packages/core/src/rag_core/services/trace.py` (`cut`) | A tool call the deadline cuts never counts as cut: `cut` holds unended stages only, not unended calls. | Add unended calls to `cut` as `tool`, or document that only stages count. **Status (F02-T18):** fix in F02-T24 (same finding as F04-T01's). **Status:** fixed (F02-T24). |
| `packages/core/src/rag_core/evals/metrics.py` (`TOOL_STEP`) | A copy by value of `services/trace.py`'s `TOOL_STEP`; a rename there silently stops the refused/memoized filter. | Import it from `rag_core.services.trace`. |
| `packages/core/src/rag_core/evals/metrics.py`, `runner.py` (docstrings) | `step_latency`, `CaseScore.spans`, `_Ending.spans` and `report_lines` still describe the unfiltered span set and no cut count. | Update them. |
| `packages/core/src/rag_core/evals/runner.py` (step line) | `3 spans, …, 1 cut` mixes spans and cases. | Write `cut in 1 cases`. |
| `packages/core/src/rag_core/evals/metrics.py` (`StepLatency`) | Repeats `Latency`'s fields as nullable instead of composing it, so `_times` takes a union and nothing ties `n == 0` to None values. | `StepLatency(latency: Latency \| None, cut: int)`. |
| `packages/core/src/rag_core/evals/metrics.py` (`before_answer`, `step_latency`) | Pre-existing in the method: the percentiles rank only steps that ended, so a cut case drops out of the p95 it would raise. | Say so in the report, or rank cut cases at the deadline. |
| `packages/core/src/rag_core/limits.py` (`_reserve_leaves_time_before_the_answer`) | Only checks `answer_reserve < request_deadline`; a reserve at or below `TIMEOUT_JUDGE` starts. | Also require `answer_reserve > timeout_judge`, with a test; moved to task 30 (owner's decision, 2026-12-08). |
| `docs/lld.md` (values table, `ANSWER_RESERVE`) | The sizing rule of the reserve lived only in the task records. | Fixed: a sentence in 6.3 "Deadlines propagate" (owner-approved, 2026-12-08). |
