# Review nits (F04-T06)

Nits from the review loop, recorded for a later cleanup task (AGENTS.md, "Review findings").

## simplify

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/evals/test_faults.py`, `DocumentTool` | A third copy of the `FakeTool` fake (`tests/core/test_tools.py`, `FakeTool`; `tests/evals/test_runner.py`, `OpeningTool`). | Move `FakeTool` to `tests/fakes/` and reuse it in the three modules. **Status (F02-T22):** fixed. |
| `tests/evals/test_faults.py`, `Step` | A class that only wraps a step name in a callable. | A lambda (`lambda: "assess"`). **Status (F02-T22):** fixed. |
| `tests/evals/test_harness.py` | Faults are special-cased in three places: `name != "faults"` in the fake provider, `fault.stage == "route"` in the routed set, `dataset not in ("tools", "faults")`. | Small helper predicates in the test module. **Status (F02-T22):** fixed. |
| `apps/evals/src/rag_evals/__main__.py` | One `FaultSwitch` is shared by hand between `wrap_router` and `wrap_tool` (and `EvalWiring.faults`). | A factory that returns the wiring together with its switch. |
| `packages/core/src/rag_core/evals/runner.py`, `_turns` | `sink.first_at(Done)` scans the events once more for every case, faults or not. | Negligible today; compute it only for `faults` cases if it ever matters. |
| `packages/core/src/rag_core/evals/faults.py`, `FaultSwitch.router()` / `tool()` | One-line factories over the wrapper constructors. | Callers could build `FaultyRouter` / `FaultyTool` directly. |

## code-review

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/evals/runner.py`, `CollectingSink.record` / `open_stage` | A step that fails leaves its `stage` end out (`rag_core.services.stream.stage`: "a failure leaves the end out"), so its start stays on the sink's stack and `open_stage()` keeps naming it after the step is over: on top of the stack until another stage starts, and again between later stages. An armed `model_error` on that step would then fail a model call made outside any stage, and count as reached on such a call (`FaultSwitch` reads this stack both to fail a call and to mark a step's call that skipped every entry). | Pop the stage when its `with` block exits by an exception too: an end-of-step signal the sink can read (for example `stage` recording the end in a `finally`, if the stream contract allows it), or a stack the sink trims when a later sibling stage starts. |
| `packages/core/src/rag_core/evals/runner.py`, `_run_case` (`accepted = ending.outcome in case.expect.outcomes`, stored as `scores["accepted"]`) | In a `faults` row, `accepted` only checks the outcome against the case's outcomes, while `fault_outcome` (`metrics.py`, the `run.outcome == DEGRADED and run.degraded_reason != FAULT_DEGRADED_REASON` branch) also rejects a `degraded` ending by any reason but `models_unavailable`. A row can store `accepted: true` with `recovered: false` and the reason `degraded by deadline`. | For a `faults` case, derive `accepted` from the same rule (have `FaultOutcome` expose whether the outcome passed, and store that), or document that `accepted` ignores the degraded reason. |
| `packages/core/src/rag_core/evals/runner.py`, `_run_case` (`fired, reached = wiring.faults.fired, wiring.faults.reached`) | The switch is armed once per case, so `fired` and `reached` add up every turn of a multi-question `faults` case, while only the last turn is scored: a fault met in an earlier turn makes the last one count as reached (already true of `fired` before the review fix). | Snapshot the switch per question (reset or read it in `_turns` before the last question) and score the last turn's values. |
| `packages/core/src/rag_core/evals/faults.py`, `FaultyRouter.cooldowns()` | `reached` is marked on every cooldowns read, and the gateway also reads cooldowns in `rerank()` and `mode()`, which the switch never fails. Unreachable today (gateway rerank runs in a nested `rerank` stage, the eval process never calls `mode()`). | Mark the call from the gateway's `complete`/`stream` walk, not from a bare cooldowns read. |
| `tests/evals/test_faults.py`, the other-step / disarmed test | Checks only `fired == 0`; the other-step and between-stage calls now also run `note_model_call()`. | Assert `not switch.reached` after those calls, before `disarm()`. **Status (F02-T22):** fixed. |
| `tests/evals/test_faults.py`, the every-entry-cooling test | Covers only `gateway.complete`; `stream` reads cooldowns lazily at the first `__anext__`. | Parametrize over `complete` and `stream`. **Status (F02-T22):** fixed. |
| `tests/evals/test_harness.py`, the cooled-down harness test | Relies unstated on `pt-fault-tools` running right before `pt-fault-answer`, the fake's 30 s `Retry-After` outlasting the gap, and the paid answer entry also returning 429. | Assert every answer entry is cooling when `pt-fault-answer` starts, or rate-limit through an order-independent fixture. **Status (F02-T22):** fixed. |
| `faults.py` module and `FaultSwitch.reached` docstrings, `metrics.py` `fault_outcome` docstring | The reached rule is restated in three docstrings besides LLD 6.12 "Faults", and they already drift (module says "called no entry"; metrics leaves out "innermost"). | Point the docstrings to `docs/lld.md` 6.12 "Faults" instead of restating the rule. |
