# Review nits (F04-T06)

Nits from the review loop, recorded for a later cleanup task (AGENTS.md, "Review findings").

## simplify

| File | Problem | Suggested fix |
| --- | --- | --- |
| `tests/evals/test_faults.py`, `DocumentTool` | A third copy of the `FakeTool` fake (`tests/core/test_tools.py`, `FakeTool`; `tests/evals/test_runner.py`, `OpeningTool`). | Move `FakeTool` to `tests/fakes/` and reuse it in the three modules. |
| `tests/evals/test_faults.py`, `Step` | A class that only wraps a step name in a callable. | A lambda (`lambda: "assess"`). |
| `tests/evals/test_harness.py` | Faults are special-cased in three places: `name != "faults"` in the fake provider, `fault.stage == "route"` in the routed set, `dataset not in ("tools", "faults")`. | Small helper predicates in the test module. |
| `apps/evals/src/rag_evals/__main__.py` | One `FaultSwitch` is shared by hand between `wrap_router` and `wrap_tool` (and `EvalWiring.faults`). | A factory that returns the wiring together with its switch. |
| `packages/core/src/rag_core/evals/runner.py`, `_turns` | `sink.first_at(Done)` scans the events once more for every case, faults or not. | Negligible today; compute it only for `faults` cases if it ever matters. |
| `packages/core/src/rag_core/evals/faults.py`, `FaultSwitch.router()` / `tool()` | One-line factories over the wrapper constructors. | Callers could build `FaultyRouter` / `FaultyTool` directly. |
