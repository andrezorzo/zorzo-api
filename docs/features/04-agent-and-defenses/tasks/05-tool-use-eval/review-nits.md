# Review nits (F04-T05)

Nits from the review loop, recorded for a later cleanup task (AGENTS.md, "Review findings").

## code-review high, round 1

- **`packages/core/src/rag_core/evals/datasets.py`, `Expect`:** `args` is a read-only `MappingProxyType` (dumped
  as a plain dict by a field serializer), so `hash()`, `copy.deepcopy`, `model_copy(deep=True)` and `pickle` of a
  case with `args` fail, and `model_copy(update={"args": ...})` skips the validator and leaves a plain dict; the
  serialization-mode JSON schema also drops `args`' null default. Nothing hashes, copies or schema-dumps cases
  today. Fix if one ever needs to: store `args` as a sorted tuple of pairs, exposing a mapping property.
  **Status (F02-T25):** kept: "Fix if one ever needs to". Nothing hashes, deep-copies, pickles or schema-dumps a case (checked in `packages/` and `apps/`).
- **`tests/evals/test_datasets.py`, frozen-args test:** pins the JSON dump only; also assert
  `type(case.expect.model_dump()["args"]) is dict`.
  **Status (F02-T22):** fixed.
- **`packages/core/src/rag_core/evals/runner.py`, `_check_tools`:** a store error or timeout while reading a tool's
  values escapes as a bare `eval_failed error=<type>`, naming neither the tool nor the pre-run check. Fix: catch
  around `registry.argument_values` and raise `ToolExpectationError` naming the tool and case.
  **Status (F02-T25):** sent to F02-T32: a store error or a timeout would be refused as a `ToolExpectationError` naming the tool and the case.
  **Status (F02-T32):** dropped: it fails loudly before any model call
- **`packages/core/src/rag_core/evals/metrics.py`, `tool_use`:** only the tests call it; production uses
  `tool_outcome`. Fix: point the tests at `tool_outcome(...).use` and drop `tool_use`, or note it exists for the
  plan's interface.
  **Status (F02-T25):** fixed: dropped; `test_metrics.py` reads `tool_outcome(...).use` with the same assertions.
- **`apps/evals/AGENTS.md`:** the exit-1 list doesn't name a `tools` case whose tool or argument the registry
  lacks (`ToolExpectationError`). High tier (AGENTS.md): the owner decides.
  **Status (F02-T18):** dropped: "or any other failure" already covers it; no behavior or instruction gap.

## simplify (skipped, noted)

- `_tool_calls` repeats the start/end pairing `TraceRecorder` does; not reused because cut calls (a start with no
  end) are kept here and not in trace spans.
  **Status (F02-T19):** obsolete: a simplify note the task kept on purpose; it asks for no fix.
- `ToolCall.end: ToolEnd | None` in place of three nullable fields: moderate test churn.
  **Status (F02-T19):** obsolete: a simplify note the task kept on purpose; it asks for no fix.
- Per-group report lines in `report_lines`: the existing style is per-section.
  **Status (F02-T19):** obsolete: a simplify note the task kept on purpose; it asks for no fix.
- `asyncio.gather` for the cold value reads in `_check_tools`: a few milliseconds, once per run.
  **Status (F02-T19):** obsolete: a simplify note the task kept on purpose; it asks for no fix.
